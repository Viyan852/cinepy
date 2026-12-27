"""Studio TextClip with multi-stop gradients, neon glow, 3D extrude, and per-char colors/animation."""

from __future__ import annotations

import os
import platform
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple, Union

from PIL import Image, ImageDraw, ImageFont

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.animation.motion import typewriter_text
from cinepy.animation.spring import Spring
from cinepy.clips.base import Clip, RenderContext
from cinepy.effects.composite import apply_drop_shadow
from cinepy.effects.glow import apply_glow
from cinepy.styles.color import ColorLike, multi_stop_linear_gradient, parse_color
from cinepy.styles.text_styles import TextStyle, get_text_style

FontType = ImageFont.FreeTypeFont | ImageFont.ImageFont


def _system_font_candidates(name: str) -> List[str]:
    clean = name.strip()
    candidates: List[str] = []
    if Path(clean).exists():
        candidates.append(clean)

    lower = clean.lower().replace(" ", "").replace("-", "").replace("_", "")
    is_bold = "bold" in lower or "black" in lower or "heavy" in lower
    is_serif = "georgia" in lower or "times" in lower or "serif" in lower
    is_mono = "mono" in lower or "consolas" in lower or "courier" in lower or "code" in lower

    system = platform.system()
    if system == "Windows":
        win_dir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        if is_mono:
            names = ["consolab.ttf", "consola.ttf", "courbd.ttf", "cour.ttf"]
        elif is_serif:
            names = ["georgiab.ttf", "georgia.ttf", "timesbd.ttf", "times.ttf"]
        elif is_bold:
            names = ["segoeuib.ttf", "arialbd.ttf", "calibrib.ttf", "verdanab.ttf", "impact.ttf"]
        else:
            names = ["segoeui.ttf", "arial.ttf", "calibri.ttf", "verdana.ttf"]
        candidates.extend(str(win_dir / n) for n in names)
        candidates.extend([str(win_dir / f"{clean}.ttf"), str(win_dir / f"{clean}.otf")])
    elif system == "Darwin":
        dirs = [Path("/System/Library/Fonts"), Path("/System/Library/Fonts/Supplemental"), Path("/Library/Fonts")]
        if is_mono:
            names = ["Menlo.ttc", "Courier New Bold.ttf", "Courier New.ttf"]
        elif is_serif:
            names = ["Georgia Bold.ttf", "Georgia.ttf", "Times New Roman.ttf"]
        elif is_bold:
            names = ["Arial Bold.ttf", "Helvetica.ttc", "SFNSDisplay.ttf"]
        else:
            names = ["Arial.ttf", "Helvetica.ttc"]
        for d in dirs:
            candidates.extend(str(d / n) for n in names)
            candidates.extend([str(d / f"{clean}.ttf"), str(d / f"{clean}.otf")])
    else:
        dirs = [Path("/usr/share/fonts"), Path("/usr/local/share/fonts"), Path.home() / ".fonts"]
        names = [
            "truetype/dejavu/DejaVuSans-Bold.ttf" if is_bold else "truetype/dejavu/DejaVuSans.ttf",
            "truetype/liberation/LiberationSans-Bold.ttf" if is_bold else "truetype/liberation/LiberationSans-Regular.ttf",
            "truetype/dejavu/DejaVuSansMono-Bold.ttf" if is_mono else "truetype/dejavu/DejaVuSansMono.ttf",
            "truetype/freefont/FreeSansBold.ttf" if is_bold else "truetype/freefont/FreeSans.ttf",
        ]
        for d in dirs:
            candidates.extend(str(d / n) for n in names)

    candidates.extend([
        "DejaVuSans-Bold.ttf" if is_bold else "DejaVuSans.ttf",
        "arialbd.ttf" if is_bold else "arial.ttf",
    ])
    return candidates


@lru_cache(maxsize=64)
def load_font(font: str | Path, size: int) -> FontType:
    px = max(6, int(round(size)))
    for candidate in _system_font_candidates(str(font)):
        try:
            return ImageFont.truetype(candidate, size=px)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=px)
    except TypeError:
        return ImageFont.load_default()


def wrap_text(text: str, font: FontType, max_width: int, draw: ImageDraw.ImageDraw) -> List[str]:
    if max_width <= 0:
        return text.splitlines() or [""]
    lines: List[str] = []
    for paragraph in text.splitlines():
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            bbox = draw.textbbox((0, 0), candidate, font=font)
            if (bbox[2] - bbox[0]) <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines or [""]


class TextClip(Clip):
    """Studio-grade TextClip supporting multi-stop gradients, neon glow, 3D extrude,
    per-character colors, and per-character spring entrance animation.
    """

    def __init__(
        self,
        text: str,
        *,
        style: Optional[Union[str, TextStyle]] = None,
        font: Optional[str] = None,
        font_size: Optional[int] = None,
        color: Optional[ColorLike] = None,
        gradient: Optional[Sequence[ColorLike]] = None,
        gradient_angle: Optional[float] = None,
        gradient_stops: Optional[Sequence[float]] = None,
        stroke_width: Optional[int] = None,
        stroke_color: Optional[ColorLike] = None,
        glow_color: Optional[ColorLike] = None,
        glow_radius: float = 0.0,
        glow_intensity: float = 0.0,
        extrude_depth: int = 0,
        extrude_color: ColorLike = "#000000",
        char_colors: Optional[Union[Dict[int, ColorLike], Sequence[ColorLike]]] = None,
        highlight_words: Optional[Dict[str, ColorLike]] = None,
        max_width: Optional[int] = None,
        align: str = "center",
        line_spacing: float = 1.2,
        bg_color: Optional[ColorLike] = None,
        bg_padding: Tuple[int, int] = (28, 16),
        bg_radius: float = 16.0,
        duration: Optional[float] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(duration=duration, **kwargs)  # type: ignore[arg-type]
        st = get_text_style(style) if isinstance(style, str) else style
        self.text = str(text)
        self.font_name = font or (st.font if st else "DejaVuSans-Bold")
        self.font_size = int(font_size if font_size is not None else (st.font_size if st else 64))
        self.color: ColorLike = color if color is not None else (st.color if st else "#FFFFFF")
        grad_src = gradient if gradient is not None else (st.gradient if st else None)
        self.gradient: Optional[Tuple[ColorLike, ...]] = tuple(grad_src) if grad_src else None
        self.gradient_angle = float(gradient_angle if gradient_angle is not None else (st.gradient_angle if st else 0.0))
        self.gradient_stops = tuple(gradient_stops) if gradient_stops else None
        self.stroke_width = max(0, int(stroke_width if stroke_width is not None else (st.stroke_width if st else 0)))
        self.stroke_color: ColorLike = stroke_color if stroke_color is not None else (st.stroke_color if st else "#000000")
        self.glow_color: Optional[ColorLike] = glow_color if glow_color is not None else (st.glow_color if st else None)
        self.glow_radius = float(glow_radius if glow_radius > 0 else (st.glow_radius if st else 0.0))
        self.glow_intensity = float(glow_intensity if glow_intensity > 0 else (st.glow_intensity if st else 0.0))
        self.extrude_depth = max(0, int(extrude_depth if extrude_depth > 0 else (st.extrude_depth if st else 0)))
        self.extrude_color: ColorLike = extrude_color if extrude_depth > 0 else (st.extrude_color if st else extrude_color)
        self._style_shadow = (st.shadow_color, st.shadow_blur, st.shadow_offset) if (st and st.shadow_color and st.shadow_blur > 0) else None
        self.char_colors = char_colors
        self.highlight_words = {k.lower(): v for k, v in (highlight_words or {}).items()}
        self.max_width = max_width
        self.align = align
        self.line_spacing = float(line_spacing)
        self.bg_color = bg_color if bg_color is not None else (st.bg_color if st else None)
        self.bg_padding = bg_padding if bg_color is not None else (st.bg_padding if st else bg_padding)
        self.bg_radius = float(bg_radius if bg_color is not None else (st.bg_radius if st else bg_radius))

        self._typewriter_cfg: Optional[Tuple[float, float, EasingSpec]] = None
        self._per_char_cfg: Optional[Tuple[float, float, float, Spring]] = None
        self._cache: Optional[Tuple[str, Image.Image]] = None

    def typewriter(self, duration: float = 1.2, *, start: float = 0.0, easing: EasingSpec = "linear") -> "TextClip":
        self._typewriter_cfg = (float(start), max(1e-4, float(duration)), easing)
        return self

    def per_char_animate(
        self,
        *,
        start: float = 0.0,
        stagger: float = 0.04,
        rise_distance: float = 36.0,
        spring: Optional[Spring] = None,
    ) -> "TextClip":
        """Animate each character rising and settling with spring physics."""
        self._per_char_cfg = (float(start), max(0.005, float(stagger)), float(rise_distance), spring or Spring.bouncy())
        return self

    def _char_color_at(self, global_idx: int, fallback: Tuple[int, int, int, int], word_map: Dict[int, ColorLike]) -> Tuple[int, int, int, int]:
        if isinstance(self.char_colors, dict) and global_idx in self.char_colors:
            return parse_color(self.char_colors[global_idx])
        if isinstance(self.char_colors, (list, tuple)) and len(self.char_colors) > 0:
            return parse_color(self.char_colors[global_idx % len(self.char_colors)])
        if global_idx in word_map:
            return parse_color(word_map[global_idx])
        return fallback

    def _build_word_color_map(self, lines: List[str]) -> Dict[int, ColorLike]:
        if not self.highlight_words:
            return {}
        wmap: Dict[int, ColorLike] = {}
        idx = 0
        for line in lines:
            cursor = 0
            while cursor < len(line):
                if line[cursor].isspace():
                    cursor += 1
                    idx += 1
                    continue
                end = cursor
                while end < len(line) and not line[end].isspace():
                    end += 1
                token = line[cursor:end].strip(".,!?;:\"'()[]{}").lower()
                if token in self.highlight_words:
                    col = self.highlight_words[token]
                    for j in range(end - cursor):
                        wmap[idx + j] = col
                idx += end - cursor
                cursor = end
        return wmap

    def _render_styled(self, content: str, local_t: float) -> Image.Image:
        font = load_font(self.font_name, self.font_size)
        dummy = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        d0 = ImageDraw.Draw(dummy)
        lines = wrap_text(content, font, self.max_width or 0, d0) if self.max_width else (content.splitlines() or [""])

        line_metrics: List[Tuple[str, int, int, int, int]] = []
        max_w = 1
        total_h = 0
        line_h = int(round(self.font_size * self.line_spacing))
        for line in lines:
            bbox = d0.textbbox((0, 0), line or " ", font=font, stroke_width=self.stroke_width)
            lw = max(1, bbox[2] - bbox[0])
            lh = max(1, bbox[3] - bbox[1])
            line_metrics.append((line, lw, lh, bbox[0], bbox[1]))
            max_w = max(max_w, lw)
            total_h += line_h
        total_h = max(total_h, line_h)

        extra_pad = self.extrude_depth + (int(self._per_char_cfg[2]) if self._per_char_cfg else 0)
        pad_x, pad_y = (self.bg_padding if self.bg_color is not None else (self.stroke_width + 10 + extra_pad, self.stroke_width + 10 + extra_pad))
        cw = max(2, max_w + pad_x * 2)
        ch = max(2, total_h + pad_y * 2)

        canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        if self.bg_color is not None:
            draw.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=self.bg_radius, fill=parse_color(self.bg_color))

        fill_rgba = parse_color(self.color)
        stroke_rgba = parse_color(self.stroke_color)
        extrude_rgba = parse_color(self.extrude_color)
        word_map = self._build_word_color_map(lines)
        use_per_char = bool(self.char_colors or self.highlight_words or self._per_char_cfg)

        def _line_origin(lw: int, bx0: int) -> float:
            if self.align == "left":
                return pad_x - bx0
            if self.align == "right":
                return cw - pad_x - lw - bx0
            return (cw - lw) / 2.0 - bx0

        # 3D Extrude layer
        if self.extrude_depth > 0 and not self._per_char_cfg:
            for d_step in range(self.extrude_depth, 0, -1):
                y = pad_y
                for line, lw, lh, bx0, by0 in line_metrics:
                    x = _line_origin(lw, bx0)
                    draw.text(
                        (x + d_step, y - by0 + (line_h - lh) * 0.25 + d_step),
                        line,
                        font=font,
                        fill=extrude_rgba,
                        stroke_width=self.stroke_width,
                        stroke_fill=extrude_rgba,
                    )
                    y += line_h

        if use_per_char and (self.gradient is None or self._per_char_cfg):
            y = pad_y
            g_idx = 0
            for line, lw, lh, bx0, by0 in line_metrics:
                x = _line_origin(lw, bx0)
                base_y = y - by0 + (line_h - lh) * 0.25
                for ch_str in line:
                    c_rgba = self._char_color_at(g_idx, fill_rgba, word_map)
                    cy = base_y
                    alpha_scale = 1.0
                    if self._per_char_cfg is not None:
                        st_t, stag, rise, sp = self._per_char_cfg
                        elapsed = local_t - (st_t + g_idx * stag)
                        if elapsed <= 0:
                            alpha_scale = 0.0
                            cy = base_y + rise
                        else:
                            val = sp.evaluate(elapsed)
                            alpha_scale = max(0.0, min(1.0, elapsed / 0.16))
                            cy = base_y + rise * (1.0 - val)
                    adv = d0.textlength(ch_str, font=font)
                    if alpha_scale > 0.01:
                        eff_fill = (c_rgba[0], c_rgba[1], c_rgba[2], int(round(c_rgba[3] * alpha_scale)))
                        eff_stroke = (stroke_rgba[0], stroke_rgba[1], stroke_rgba[2], int(round(stroke_rgba[3] * alpha_scale)))
                        if self.extrude_depth > 0:
                            eff_ext = (extrude_rgba[0], extrude_rgba[1], extrude_rgba[2], int(round(extrude_rgba[3] * alpha_scale)))
                            for d_step in range(self.extrude_depth, 0, -1):
                                draw.text((x + d_step, cy + d_step), ch_str, font=font, fill=eff_ext, stroke_width=self.stroke_width, stroke_fill=eff_ext)
                        draw.text((x, cy), ch_str, font=font, fill=eff_fill, stroke_width=self.stroke_width, stroke_fill=eff_stroke if self.stroke_width > 0 else None)
                    x += adv
                    g_idx += 1
                y += line_h
        elif self.gradient is not None:
            if self.stroke_width > 0:
                y = pad_y
                for line, lw, lh, bx0, by0 in line_metrics:
                    draw.text(
                        (_line_origin(lw, bx0), y - by0 + (line_h - lh) * 0.25),
                        line,
                        font=font,
                        fill=stroke_rgba,
                        stroke_width=self.stroke_width,
                        stroke_fill=stroke_rgba,
                    )
                    y += line_h
            mask = Image.new("L", (cw, ch), 0)
            mdraw = ImageDraw.Draw(mask)
            y = pad_y
            for line, lw, lh, bx0, by0 in line_metrics:
                mdraw.text((_line_origin(lw, bx0), y - by0 + (line_h - lh) * 0.25), line, font=font, fill=255)
                y += line_h
            grad = multi_stop_linear_gradient(
                cw, ch, self.gradient, stops=self.gradient_stops, angle_deg=self.gradient_angle
            )
            grad.putalpha(mask)
            canvas.alpha_composite(grad)
        else:
            y = pad_y
            for line, lw, lh, bx0, by0 in line_metrics:
                draw.text(
                    (_line_origin(lw, bx0), y - by0 + (line_h - lh) * 0.25),
                    line,
                    font=font,
                    fill=fill_rgba,
                    stroke_width=self.stroke_width,
                    stroke_fill=stroke_rgba if self.stroke_width > 0 else None,
                )
                y += line_h

        if self.glow_color is not None and self.glow_radius > 0 and self.glow_intensity > 0:
            canvas = apply_glow(
                canvas,
                color=self.glow_color,
                radius=self.glow_radius,
                intensity=self.glow_intensity,
            )
        if self._style_shadow is not None:
            sc, sb, (sox, soy) = self._style_shadow
            canvas = apply_drop_shadow(canvas, color=sc, blur=sb, offset_x=sox, offset_y=soy)
        return canvas

    def render_source(self, ctx: RenderContext) -> Image.Image:
        visible = self.text
        if self._typewriter_cfg is not None:
            st, dur, easing = self._typewriter_cfg
            u = resolve_easing(easing)(max(0.0, min(1.0, (ctx.local_time - st) / dur)))
            visible = typewriter_text(self.text, u)
            if not visible:
                return Image.new("RGBA", (1, 1), (0, 0, 0, 0))

        if self._per_char_cfg is not None:
            return self._render_styled(visible, ctx.local_time)

        if self._cache is None or self._cache[0] != visible:
            self._cache = (visible, self._render_styled(visible, ctx.local_time))
        return self._cache[1]
