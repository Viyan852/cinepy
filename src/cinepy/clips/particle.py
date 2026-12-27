"""Deterministic procedural particle emitter (confetti, sparks, snow, dust, bokeh, rain)."""

from __future__ import annotations

import math
from typing import Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw

from cinepy.clips.base import Clip, RenderContext
from cinepy.styles.color import ColorLike, parse_color

_PRESET_COLORS = {
    "confetti": ("#FF2A85", "#00F5D4", "#FFE600", "#818CF8", "#FB923C"),
    "sparks": ("#FFF3B0", "#FBBF24", "#F97316"),
    "snow": ("#FFFFFF", "#E0F2FE"),
    "dust": ("#FFFFFF66", "#CBD5E144"),
    "bokeh": ("#00F5D433", "#A855F733", "#F59E0B33", "#FFFFFF26"),
    "rain": ("#93C5FD88", "#E0F2FE66"),
}


class ParticleEmitter(Clip):
    """Pure-function procedural particle system keyed deterministically by ``(t, seed)``."""

    PRESETS = tuple(_PRESET_COLORS)

    def __init__(
        self,
        preset: str = "dust",
        *,
        size: Optional[Tuple[int, int]] = None,
        count: int = 60,
        colors: Optional[Sequence[ColorLike]] = None,
        speed: float = 1.0,
        seed: int = 42,
        duration: Optional[float] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(duration=duration, **kwargs)  # type: ignore[arg-type]
        key = preset.strip().lower()
        if key not in _PRESET_COLORS:
            raise ValueError(f"Unknown particle preset {preset!r}. Choose from: {', '.join(self.PRESETS)}.")
        self.preset = key
        self.canvas_size = size
        self.count = max(1, int(count))
        self.colors = tuple(colors) if colors else _PRESET_COLORS[key]
        self.speed = float(speed)
        self.seed = int(seed)
        self._init_rng = np.random.default_rng(self.seed)
        # Pre-generate deterministic normalized particle attributes
        self._x0 = self._init_rng.uniform(0.0, 1.0, self.count)
        self._y0 = self._init_rng.uniform(0.0, 1.0, self.count)
        self._vx = self._init_rng.uniform(-0.18, 0.18, self.count)
        self._vy = self._init_rng.uniform(0.08, 0.45, self.count)
        self._sz = self._init_rng.uniform(0.5, 1.5, self.count)
        self._phase = self._init_rng.uniform(0.0, 2.0 * math.pi, self.count)
        self._cidx = self._init_rng.integers(0, len(self.colors), self.count)

    def render_source(self, ctx: RenderContext) -> Image.Image:
        w, h = self.canvas_size or (ctx.scene_width, ctx.scene_height)
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(canvas)
        t = ctx.local_time * self.speed
        palette = [parse_color(c) for c in self.colors]

        for i in range(self.count):
            col = palette[int(self._cidx[i])]
            ph = float(self._phase[i])
            sz = float(self._sz[i])

            if self.preset == "snow":
                px = ((self._x0[i] + math.sin(t * 1.1 + ph) * 0.04) % 1.0) * w
                py = ((self._y0[i] + t * self._vy[i] * 0.45) % 1.0) * h
                r = 3.0 * sz
                draw.ellipse((px - r, py - r, px + r, py + r), fill=col)
            elif self.preset == "rain":
                px = ((self._x0[i] + t * 0.08) % 1.0) * w
                py = ((self._y0[i] + t * (0.9 + self._vy[i])) % 1.0) * h
                ln = 18.0 * sz
                draw.line((px, py, px - 3, py + ln), fill=col, width=max(1, int(round(1.5 * sz))))
            elif self.preset == "bokeh":
                px = ((self._x0[i] + math.sin(t * 0.3 + ph) * 0.05) % 1.0) * w
                py = ((self._y0[i] - t * self._vy[i] * 0.14) % 1.0) * h
                r = 28.0 * sz
                draw.ellipse((px - r, py - r, px + r, py + r), fill=col)
            elif self.preset == "sparks":
                life = (t * 0.8 + ph / (2.0 * math.pi)) % 1.0
                px = (0.5 + math.cos(ph) * life * 0.45) * w
                py = (0.72 - math.sin(abs(math.sin(ph)) * 1.2 + 0.3) * life * 0.55 + life * life * 0.25) * h
                a = int(round(col[3] * (1.0 - life)))
                r = max(1.5, 4.0 * sz * (1.0 - life * 0.5))
                draw.ellipse((px - r, py - r, px + r, py + r), fill=(col[0], col[1], col[2], a))
            elif self.preset == "confetti":
                px = ((self._x0[i] + t * self._vx[i] * 0.5 + math.sin(t * 3.0 + ph) * 0.03) % 1.0) * w
                py = ((self._y0[i] + t * self._vy[i] * 0.85) % 1.0) * h
                rw = 8.0 * sz
                rh = max(2.0, abs(math.cos(t * 4.5 + ph)) * 11.0 * sz)
                draw.rectangle((px - rw / 2, py - rh / 2, px + rw / 2, py + rh / 2), fill=col)
            else:  # dust
                px = ((self._x0[i] + math.sin(t * 0.35 + ph) * 0.06) % 1.0) * w
                py = ((self._y0[i] + math.cos(t * 0.28 + ph) * 0.06) % 1.0) * h
                r = 2.6 * sz
                draw.ellipse((px - r, py - r, px + r, py + r), fill=col)

        return canvas
