"""Anti-aliased vector shapes: rect, rounded, pill, circle, star, polygon, progress bar, callout, arrow."""

from __future__ import annotations

import math
from typing import List, Optional, Tuple

from PIL import Image, ImageDraw

from cinepy.clips.base import Clip, RenderContext
from cinepy.styles.color import ColorLike, linear_gradient_image, parse_color


def _star_points(cx: float, cy: float, outer_r: float, inner_r: float, points: int) -> List[Tuple[float, float]]:
    pts: List[Tuple[float, float]] = []
    step = math.pi / max(2, points)
    for i in range(points * 2):
        r = outer_r if i % 2 == 0 else inner_r
        ang = i * step - math.pi / 2.0
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    return pts


def _polygon_points(cx: float, cy: float, r: float, sides: int) -> List[Tuple[float, float]]:
    n = max(3, sides)
    return [
        (cx + math.cos(2.0 * math.pi * i / n - math.pi / 2.0) * r, cy + math.sin(2.0 * math.pi * i / n - math.pi / 2.0) * r)
        for i in range(n)
    ]


class ShapeClip(Clip):
    """Crisp 2x supersampled anti-aliased vector shape clip."""

    def __init__(
        self,
        shape: str = "rounded",
        *,
        width: int = 320,
        height: int = 180,
        fill: Optional[ColorLike] = "#3B82F6",
        gradient: Optional[Tuple[ColorLike, ColorLike]] = None,
        gradient_angle: float = 45.0,
        stroke: Optional[ColorLike] = None,
        stroke_width: int = 0,
        radius: float = 24.0,
        points: int = 5,
        progress: Optional[float] = None,
        track_color: ColorLike = "#FFFFFF33",
        duration: Optional[float] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(duration=duration, **kwargs)  # type: ignore[arg-type]
        self.shape = shape.strip().lower()
        self.width = max(2, int(width))
        self.height = max(2, int(height))
        self.fill = fill
        self.gradient = gradient
        self.gradient_angle = float(gradient_angle)
        self.stroke = stroke
        self.stroke_width = max(0, int(stroke_width))
        self.radius = float(radius)
        self.points = int(points)
        self._fixed_progress = progress
        self.track_color = track_color
        self._cache: Optional[Tuple[float, Image.Image]] = None

    @classmethod
    def rect(cls, width: int, height: int, fill: ColorLike = "#3B82F6", **kwargs: object) -> "ShapeClip":
        return cls("rect", width=width, height=height, fill=fill, radius=0, **kwargs)

    @classmethod
    def rounded(cls, width: int, height: int, radius: float = 24.0, fill: ColorLike = "#3B82F6", **kwargs: object) -> "ShapeClip":
        return cls("rounded", width=width, height=height, radius=radius, fill=fill, **kwargs)

    @classmethod
    def circle(cls, diameter: int, fill: ColorLike = "#3B82F6", **kwargs: object) -> "ShapeClip":
        return cls("circle", width=diameter, height=diameter, fill=fill, **kwargs)

    @classmethod
    def pill(cls, width: int, height: int, fill: ColorLike = "#3B82F6", **kwargs: object) -> "ShapeClip":
        return cls("pill", width=width, height=height, radius=height / 2.0, fill=fill, **kwargs)

    @classmethod
    def line(cls, length: int, thickness: int = 4, fill: ColorLike = "#FFFFFF", **kwargs: object) -> "ShapeClip":
        return cls("rect", width=length, height=thickness, fill=fill, radius=thickness / 2.0, **kwargs)

    @classmethod
    def star(cls, diameter: int, *, points: int = 5, fill: ColorLike = "#FACC15", **kwargs: object) -> "ShapeClip":
        return cls("star", width=diameter, height=diameter, points=points, fill=fill, **kwargs)

    @classmethod
    def polygon(cls, diameter: int, *, sides: int = 6, fill: ColorLike = "#6366F1", **kwargs: object) -> "ShapeClip":
        return cls("polygon", width=diameter, height=diameter, points=sides, fill=fill, **kwargs)

    @classmethod
    def arrow(cls, width: int = 180, height: int = 64, *, fill: ColorLike = "#00F5D4", **kwargs: object) -> "ShapeClip":
        return cls("arrow", width=width, height=height, fill=fill, **kwargs)

    @classmethod
    def callout(cls, width: int = 340, height: int = 120, *, fill: ColorLike = "#1E293BEE", radius: float = 20.0, **kwargs: object) -> "ShapeClip":
        return cls("callout", width=width, height=height, fill=fill, radius=radius, **kwargs)

    @classmethod
    def progress_bar(
        cls,
        width: int,
        height: int = 12,
        *,
        fill: ColorLike = "#22D3EE",
        track_color: ColorLike = "#FFFFFF28",
        radius: Optional[float] = None,
        progress: Optional[float] = None,
        **kwargs: object,
    ) -> "ShapeClip":
        return cls(
            "progress",
            width=width,
            height=height,
            fill=fill,
            track_color=track_color,
            radius=height / 2.0 if radius is None else radius,
            progress=progress,
            **kwargs,
        )

    def _draw_shape_on(
        self,
        draw: ImageDraw.ImageDraw,
        w: int,
        h: int,
        sw: int,
        rad: float,
        fill_rgba: Optional[Tuple[int, int, int, int]],
        stroke_rgba: Optional[Tuple[int, int, int, int]],
    ) -> None:
        pad = sw / 2.0 if stroke_rgba else 0.0
        bbox = (pad, pad, w - 1 - pad, h - 1 - pad)
        if self.shape == "circle":
            draw.ellipse(bbox, fill=fill_rgba, outline=stroke_rgba, width=sw)
        elif self.shape == "pill":
            draw.rounded_rectangle(bbox, radius=min(w, h) / 2.0, fill=fill_rgba, outline=stroke_rgba, width=sw)
        elif self.shape == "rounded" and rad > 0:
            draw.rounded_rectangle(bbox, radius=min(rad, min(w, h) / 2.0), fill=fill_rgba, outline=stroke_rgba, width=sw)
        elif self.shape == "star":
            r = min(w, h) / 2.0 - pad - 1
            pts = _star_points(w / 2.0, h / 2.0, r, r * 0.44, self.points)
            draw.polygon(pts, fill=fill_rgba, outline=stroke_rgba, width=sw)
        elif self.shape == "polygon":
            r = min(w, h) / 2.0 - pad - 1
            pts = _polygon_points(w / 2.0, h / 2.0, r, self.points)
            draw.polygon(pts, fill=fill_rgba, outline=stroke_rgba, width=sw)
        elif self.shape == "arrow":
            shaft_h = h * 0.36
            head_w = min(w * 0.42, h * 0.85)
            mid_y = h / 2.0
            pts = [
                (pad, mid_y - shaft_h / 2),
                (w - head_w, mid_y - shaft_h / 2),
                (w - head_w, pad),
                (w - 1 - pad, mid_y),
                (w - head_w, h - 1 - pad),
                (w - head_w, mid_y + shaft_h / 2),
                (pad, mid_y + shaft_h / 2),
            ]
            draw.polygon(pts, fill=fill_rgba, outline=stroke_rgba, width=sw)
        elif self.shape == "callout":
            tail_h = h * 0.22
            body_h = h - tail_h
            r = min(rad, min(w, body_h) / 2.0)
            draw.rounded_rectangle((pad, pad, w - 1 - pad, body_h), radius=r, fill=fill_rgba, outline=stroke_rgba, width=sw)
            tail = [(w * 0.18, body_h - 2), (w * 0.28, body_h - 2), (w * 0.14, h - 1 - pad)]
            draw.polygon(tail, fill=fill_rgba, outline=stroke_rgba, width=0)
        else:
            draw.rectangle(bbox, fill=fill_rgba, outline=stroke_rgba, width=sw)

    def _render_shape(self, prog: float) -> Image.Image:
        ss = 2
        w, h = self.width * ss, self.height * ss
        sw = self.stroke_width * ss
        rad = self.radius * ss
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(canvas)

        if self.shape == "progress":
            track_r = min(rad, h / 2.0)
            d.rounded_rectangle((0, 0, w - 1, h - 1), radius=track_r, fill=parse_color(self.track_color))
            fill_w = max(0, int(round(w * max(0.0, min(1.0, prog)))))
            if fill_w > 1:
                fill_img = (
                    linear_gradient_image(fill_w, h, self.gradient[0], self.gradient[1], angle_deg=self.gradient_angle)
                    if self.gradient
                    else Image.new("RGBA", (fill_w, h), parse_color(self.fill or "#22D3EE"))
                )
                bar_mask = Image.new("L", (fill_w, h), 0)
                ImageDraw.Draw(bar_mask).rounded_rectangle(
                    (0, 0, fill_w - 1, h - 1), radius=min(track_r, fill_w / 2.0), fill=255
                )
                fill_img.putalpha(bar_mask)
                canvas.alpha_composite(fill_img, (0, 0))
            return canvas.resize((self.width, self.height), Image.Resampling.LANCZOS)

        if self.gradient is not None:
            grad = linear_gradient_image(w, h, self.gradient[0], self.gradient[1], angle_deg=self.gradient_angle)
            mask = Image.new("L", (w, h), 0)
            self._draw_shape_on(ImageDraw.Draw(mask), w, h, 0, rad, 255, None)  # type: ignore[arg-type]
            grad.putalpha(mask)
            canvas.alpha_composite(grad)
            if self.stroke and sw > 0:
                self._draw_shape_on(d, w, h, sw, rad, None, parse_color(self.stroke))
        else:
            fill_rgba = parse_color(self.fill) if self.fill is not None else None
            stroke_rgba = parse_color(self.stroke) if (self.stroke and sw > 0) else None
            self._draw_shape_on(d, w, h, sw, rad, fill_rgba, stroke_rgba)

        return canvas.resize((self.width, self.height), Image.Resampling.LANCZOS)

    def render_source(self, ctx: RenderContext) -> Image.Image:
        if self.shape == "progress":
            prog = float(self._fixed_progress) if self._fixed_progress is not None else max(0.0, min(1.0, ctx.local_time / max(1e-4, ctx.clip_duration)))
            prog_key = round(prog, 4)
        else:
            prog_key = -1.0
        if self._cache is None or self._cache[0] != prog_key:
            self._cache = (prog_key, self._render_shape(max(0.0, prog_key)))
        return self._cache[1]
