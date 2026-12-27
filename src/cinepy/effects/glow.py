"""Multi-pass Gaussian bloom / neon halo glow effect."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter

from cinepy.effects.base import EffectContext
from cinepy.styles.color import ColorLike, parse_color


def apply_glow(
    image: Image.Image,
    *,
    color: ColorLike = "#00F5D4",
    radius: float = 18.0,
    intensity: float = 1.0,
    passes: int = 3,
    expand: bool = True,
) -> Image.Image:
    """Apply a smooth multi-pass neon glow / bloom halo around an RGBA image."""
    rgba = image.convert("RGBA")
    r_base = max(1.0, float(radius))
    amt = max(0.0, float(intensity))
    if amt <= 1e-4:
        return rgba

    pad = int(round(r_base * 2.5)) if expand else 0
    cw, ch = rgba.width + pad * 2, rgba.height + pad * 2
    base_canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    base_canvas.paste(rgba, (pad, pad))

    alpha = base_canvas.split()[3]
    gr, gg, gb, ga = parse_color(color)
    color_weight = ga / 255.0

    accum = np.zeros((ch, cw), dtype=np.float32)
    n_passes = max(1, int(passes))
    for i in range(n_passes):
        r = r_base * (0.45 + 0.55 * (i + 1) / n_passes)
        blurred = alpha.filter(ImageFilter.GaussianBlur(radius=r))
        weight = amt * color_weight * (0.65 / n_passes + 0.35 * (n_passes - i) / (n_passes * n_passes))
        accum += (np.asarray(blurred, dtype=np.float32) / 255.0) * weight

    accum = np.clip(accum, 0.0, 1.0)
    glow_layer = Image.new("RGBA", (cw, ch), (gr, gg, gb, 255))
    glow_layer.putalpha(Image.fromarray((accum * 255.0).astype(np.uint8), mode="L"))

    out = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    out.alpha_composite(glow_layer)
    out.alpha_composite(base_canvas)
    return out


@dataclass(frozen=True)
class Glow:
    """Composable multi-pass Gaussian bloom / neon halo effect."""

    color: ColorLike = "#00F5D4"
    radius: float = 18.0
    intensity: float = 1.0
    passes: int = 3
    expand: bool = True

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        return apply_glow(
            image,
            color=self.color,
            radius=self.radius,
            intensity=self.intensity,
            passes=self.passes,
            expand=self.expand,
        )
