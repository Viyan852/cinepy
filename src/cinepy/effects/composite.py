"""Alpha blend modes, rounded corner masks, and drop shadows."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from cinepy.effects.base import EffectContext
from cinepy.styles.color import ColorLike, parse_color


def blend_images(
    base: Image.Image,
    overlay: Image.Image,
    *,
    mode: str = "normal",
    opacity: float = 1.0,
) -> Image.Image:
    """Alpha-blend ``overlay`` onto ``base`` (same size, RGBA) using ``mode``.

    Supported modes: ``normal``, ``multiply``, ``screen``, ``overlay``, ``add``.
    """
    op = max(0.0, min(1.0, float(opacity)))
    if op <= 1e-4:
        return base.copy()

    mode_key = mode.strip().lower()
    if mode_key == "normal" and op >= 0.999:
        out = base.convert("RGBA").copy()
        out.alpha_composite(overlay.convert("RGBA"))
        return out

    b_arr = np.asarray(base.convert("RGBA"), dtype=np.float32) / 255.0
    o_arr = np.asarray(overlay.convert("RGBA"), dtype=np.float32) / 255.0

    b_rgb, b_a = b_arr[..., :3], b_arr[..., 3:4]
    o_rgb, o_a = o_arr[..., :3], o_arr[..., 3:4] * op

    if mode_key == "normal":
        blended = o_rgb
    elif mode_key == "multiply":
        blended = b_rgb * o_rgb
    elif mode_key == "screen":
        blended = 1.0 - (1.0 - b_rgb) * (1.0 - o_rgb)
    elif mode_key == "overlay":
        blended = np.where(
            b_rgb < 0.5,
            2.0 * b_rgb * o_rgb,
            1.0 - 2.0 * (1.0 - b_rgb) * (1.0 - o_rgb),
        )
    elif mode_key == "add":
        blended = np.clip(b_rgb + o_rgb, 0.0, 1.0)
    elif mode_key == "soft_light":
        blended = np.where(
            o_rgb <= 0.5,
            b_rgb - (1.0 - 2.0 * o_rgb) * b_rgb * (1.0 - b_rgb),
            b_rgb + (2.0 * o_rgb - 1.0) * (np.sqrt(np.clip(b_rgb, 0.0, 1.0)) - b_rgb),
        )
    else:
        raise ValueError(
            f"Unsupported blend mode: {mode!r}. Use normal, multiply, screen, overlay, add, or soft_light."
        )

    out_a = o_a + b_a * (1.0 - o_a)
    safe_a = np.where(out_a > 1e-6, out_a, 1.0)
    # Porter-Duff source-over with mode blending inside overlap
    out_rgb = (
        o_rgb * o_a * (1.0 - b_a)
        + blended * o_a * b_a
        + b_rgb * b_a * (1.0 - o_a)
    ) / safe_a
    out_rgb = np.where(out_a > 1e-6, np.clip(out_rgb, 0.0, 1.0), 0.0)

    result = np.concatenate([out_rgb, np.clip(out_a, 0.0, 1.0)], axis=-1)
    return Image.fromarray((result * 255.0 + 0.5).astype(np.uint8), mode="RGBA")


def apply_rounded_mask(image: Image.Image, radius: float) -> Image.Image:
    """Clip an image to a smooth anti-aliased rounded rectangle mask."""
    rgba = image.convert("RGBA")
    r = max(0.0, float(radius))
    if r <= 0.1:
        return rgba

    w, h = rgba.size
    scale = 2
    mask_hi = Image.new("L", (w * scale, h * scale), 0)
    draw = ImageDraw.Draw(mask_hi)
    draw.rounded_rectangle(
        (0, 0, w * scale - 1, h * scale - 1),
        radius=min(r * scale, min(w, h) * scale / 2.0),
        fill=255,
    )
    mask = mask_hi.resize((w, h), Image.Resampling.LANCZOS)

    rr, gg, bb, aa = rgba.split()
    aa_arr = (np.asarray(aa, dtype=np.float32) * (np.asarray(mask, dtype=np.float32) / 255.0)).astype(
        np.uint8
    )
    return Image.merge("RGBA", (rr, gg, bb, Image.fromarray(aa_arr, mode="L")))


def apply_drop_shadow(
    image: Image.Image,
    *,
    color: ColorLike = "#00000099",
    blur: float = 16.0,
    offset_x: float = 0.0,
    offset_y: float = 8.0,
) -> Image.Image:
    """Add a soft drop shadow around the alpha silhouette of ``image``.

    Expands the canvas cleanly so the shadow is never clipped.
    """
    rgba = image.convert("RGBA")
    pad = int(max(4, round(blur * 2.5 + max(abs(offset_x), abs(offset_y)))))
    cw = rgba.width + pad * 2
    ch = rgba.height + pad * 2

    sr, sg, sb, sa = parse_color(color)
    alpha = rgba.split()[3]

    shadow_alpha = Image.new("L", (cw, ch), 0)
    sx = pad + int(round(offset_x))
    sy = pad + int(round(offset_y))
    shadow_alpha.paste(alpha, (sx, sy))
    if blur > 0:
        shadow_alpha = shadow_alpha.filter(ImageFilter.GaussianBlur(radius=float(blur)))
    if sa < 255:
        factor = sa / 255.0
        shadow_alpha = shadow_alpha.point(lambda p: int(round(p * factor)))

    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    shadow_layer = Image.new("RGBA", (cw, ch), (sr, sg, sb, 255))
    shadow_layer.putalpha(shadow_alpha)
    canvas.alpha_composite(shadow_layer)
    canvas.alpha_composite(rgba, (pad, pad))
    return canvas


@dataclass(frozen=True)
class RoundedMask:
    """Effect wrapper for rounded corner masking."""

    radius: float = 20.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        return apply_rounded_mask(image, self.radius)


@dataclass(frozen=True)
class DropShadow:
    """Effect wrapper for soft drop shadows."""

    color: ColorLike = "#00000099"
    blur: float = 16.0
    offset_x: float = 0.0
    offset_y: float = 8.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        return apply_drop_shadow(
            image,
            color=self.color,
            blur=self.blur,
            offset_x=self.offset_x,
            offset_y=self.offset_y,
        )
