"""12 kinetic word-synced caption styles rendered as a composable Clip."""

from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

from cinepy.animation.spring import Spring
from cinepy.captions.layout import balance_lines, caption_position
from cinepy.captions.models import CaptionSegment
from cinepy.clips.base import Clip, RenderContext
from cinepy.clips.text import load_font
from cinepy.effects.glow import apply_glow
from cinepy.styles.color import ColorLike, parse_color
from cinepy.styles.theme import Theme

CAPTION_STYLES: Tuple[str, ...] = (
    "karaoke",
    "word_pop",
    "bounce",
    "box_pill",
    "pill_box",
    "subtitle",
    "neon_pulse",
    "highlight_swipe",
    "typewriter_glow",
    "scale_focus",
    "underline_sweep",
    "dual_tone",
)


class KineticCaptionClip(Clip):
    """Renders animated word-synced captions in 12 studio styles."""

    STYLES = CAPTION_STYLES

    def __init__(
        self,
        segments: Sequence[CaptionSegment],
        *,
        style: str = "pill_box",
        font: str = "DejaVuSans-Bold",
        font_size: int = 62,
        active_color: ColorLike = "#FFE600",
        inactive_color: ColorLike = "#FFFFFF",
        secondary_color: ColorLike = "#38BDF8",
        pill_color: ColorLike = "#000000CC",
        active_pill_color: ColorLike = "#6366F1",
        stroke_color: ColorLike = "#000000",
        stroke_width: int = 4,
        max_chars_per_line: int = 24,
        max_lines: int = 2,
        uppercase: bool = False,
        position: str = "bottom",
        mobile_safe: bool = True,
        line_spacing: float = 1.32,
        word_gap: int = 18,
        duration: Optional[float] = None,
        theme: Optional[Theme] = None,
        **kwargs: object,
    ) -> None:
        style_key = style.strip().lower()
        if style_key not in self.STYLES:
            raise ValueError(f"Unknown caption style {style!r}. Choose from: {', '.join(self.STYLES)}.")
        # Normalize alias
        self.style = "box_pill" if style_key == "pill_box" else style_key

        seg_list = list(segments)
        auto_dur = max((s.end for s in seg_list), default=0.0) if duration is None else duration
        super().__init__(duration=auto_dur, **kwargs)  # type: ignore[arg-type]

        self.segments = seg_list
        self.font_name = theme.font_heading if theme else font
        self.font_size = int(font_size)
        self.active_color = theme.caption_active_color if theme else active_color
        self.inactive_color = theme.caption_inactive_color if theme else inactive_color
        self.secondary_color = theme.accent if theme else secondary_color
        self.pill_color = theme.caption_box_color if theme else pill_color
        self.active_pill_color = theme.accent if theme else active_pill_color
        self.stroke_color = theme.stroke_color if theme else stroke_color
        self.stroke_width = int(stroke_width)
        self.max_chars_per_line = int(max_chars_per_line)
        self.max_lines = int(max_lines)
        self.uppercase = bool(uppercase)
        self.placement = position
        self.mobile_safe = bool(mobile_safe)
        self.line_spacing = float(line_spacing)
        self.word_gap = int(word_gap)
        self._spring = Spring(stiffness=340.0, damping=18.0)

    def _active_segment(self, t: float) -> Optional[CaptionSegment]:
        for seg in self.segments:
            if seg.is_active(t):
                return seg
        return None

    def evaluate_transform(self, ctx: RenderContext):
        transform = super().evaluate_transform(ctx)
        if not self._explicit_x or not self._explicit_y:
            px, py = caption_position(
                ctx.scene_width,
                ctx.scene_height,
                position=self.placement,
                mobile_safe=self.mobile_safe,
            )
            if not self._explicit_x:
                transform.x = px
            if not self._explicit_y:
                transform.y = py
        return transform

    def render_source(self, ctx: RenderContext) -> Image.Image:
        t = ctx.local_time + self.in_point
        seg = self._active_segment(t)
        if seg is None or not seg.words:
            return Image.new("RGBA", (1, 1), (0, 0, 0, 0))

        lines = balance_lines(
            seg.words,
            max_chars_per_line=self.max_chars_per_line,
            max_lines=self.max_lines,
        )
        base_font = load_font(self.font_name, self.font_size)
        dummy = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        d0 = ImageDraw.Draw(dummy)

        measured_lines: List[Tuple[List[Tuple[str, bool, bool, float, float, int, int, int]], int]] = []
        max_line_w = 1
        line_h = int(round(self.font_size * self.line_spacing))

        for line in lines:
            row = []
            row_w = 0
            for idx, w in enumerate(line):
                txt = w.text.upper() if self.uppercase else w.text
                is_active = w.is_active(t)
                is_past = t >= w.end
                elapsed = max(0.0, t - w.start) if is_active else 0.0
                prog = max(0.0, min(1.0, elapsed / max(0.05, w.duration))) if is_active else (1.0 if is_past else 0.0)
                scale = 1.0
                if is_active and self.style in ("word_pop", "bounce", "box_pill", "scale_focus"):
                    scale = 1.0 + 0.14 * min(1.3, self._spring.evaluate(elapsed))
                elif not is_active and self.style == "scale_focus":
                    scale = 0.88
                bbox = d0.textbbox((0, 0), txt, font=base_font, stroke_width=self.stroke_width)
                ww = max(1, bbox[2] - bbox[0])
                wh = max(1, bbox[3] - bbox[1])
                row.append((txt, is_active, is_past, prog, scale, ww, wh, bbox[1]))
                row_w += ww + (self.word_gap if idx > 0 else 0)
            measured_lines.append((row, row_w))
            max_line_w = max(max_line_w, row_w)

        pad_x, pad_y = 52, 36
        cw = max(16, int(round(max_line_w * 1.18)) + pad_x * 2)
        ch = max(16, line_h * len(lines) + pad_y * 2)
        canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)

        if self.style in ("subtitle", "karaoke", "typewriter_glow"):
            bg_rgba = parse_color(self.pill_color)
            if bg_rgba[3] > 0:
                draw.rounded_rectangle((12, 12, cw - 12, ch - 12), radius=22, fill=bg_rgba)

        active_rgba = parse_color(self.active_color)
        inactive_rgba = parse_color(self.inactive_color)
        secondary_rgba = parse_color(self.secondary_color)
        stroke_rgba = parse_color(self.stroke_color)
        active_pill_rgba = parse_color(self.active_pill_color)

        y = pad_y
        word_counter = 0
        for row, row_w in measured_lines:
            x = (cw - row_w) / 2.0
            for txt, is_active, is_past, prog, scale, ww, wh, by0 in row:
                word_counter += 1
                if self.style == "typewriter_glow" and not (is_active or is_past):
                    x += ww + self.word_gap
                    continue

                y_offset = 0.0
                if is_active and self.style == "bounce":
                    y_offset = -12.0 * abs(math.sin(prog * math.pi))

                if is_active and self.style == "box_pill":
                    draw.rounded_rectangle(
                        (x - 14, y - 10 + y_offset, x + ww + 14, y + wh + 14 + y_offset),
                        radius=14,
                        fill=active_pill_rgba,
                    )
                elif is_active and self.style == "highlight_swipe":
                    sw_w = max(8, int(round((ww + 20) * min(1.0, prog * 2.2))))
                    draw.rounded_rectangle(
                        (x - 10, y - 6, x - 10 + sw_w, y + wh + 12),
                        radius=10,
                        fill=active_rgba,
                    )

                if self.style == "box_pill" and is_active:
                    fill = (255, 255, 255, 255)
                elif self.style == "highlight_swipe" and is_active:
                    fill = (15, 23, 42, 255)
                elif self.style == "dual_tone":
                    fill = active_rgba if is_active else (secondary_rgba if word_counter % 2 == 0 else inactive_rgba)
                elif self.style == "karaoke" and (is_active or is_past):
                    fill = active_rgba
                elif is_active and self.style != "subtitle":
                    fill = active_rgba
                elif self.style == "scale_focus":
                    fill = (inactive_rgba[0], inactive_rgba[1], inactive_rgba[2], 175)
                else:
                    fill = inactive_rgba

                if abs(scale - 1.0) > 0.01 and self.style in ("word_pop", "bounce", "scale_focus"):
                    fnt = load_font(self.font_name, int(round(self.font_size * scale)))
                    bb = d0.textbbox((0, 0), txt, font=fnt, stroke_width=self.stroke_width)
                    sw, sh = bb[2] - bb[0], bb[3] - bb[1]
                    wx = x + (ww - sw) / 2.0
                    wy = y - bb[1] + (wh - sh) / 2.0 + y_offset
                    draw.text((wx, wy), txt, font=fnt, fill=fill, stroke_width=self.stroke_width, stroke_fill=stroke_rgba)
                else:
                    draw.text((x, y - by0 + y_offset), txt, font=base_font, fill=fill, stroke_width=self.stroke_width, stroke_fill=stroke_rgba)

                if is_active and self.style == "underline_sweep":
                    uw = max(4, int(round(ww * min(1.0, prog * 1.8))))
                    uy = y + wh + 10
                    draw.rounded_rectangle((x, uy, x + uw, uy + 8), radius=4, fill=active_rgba)

                x += ww + self.word_gap
            y += line_h

        if self.style in ("neon_pulse", "typewriter_glow"):
            pulse = 0.75 + 0.35 * abs(math.sin(t * 5.0))
            canvas = apply_glow(canvas, color=self.active_color, radius=14.0, intensity=pulse, passes=2)

        return canvas
