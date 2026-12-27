"""Color parsing, Hex/RGBA/HSL/HSV conversions, multi-stop gradients, palettes, and WCAG contrast."""

from __future__ import annotations

import colorsys
from typing import List, Sequence, Tuple, Union

import numpy as np
from PIL import Image

RGBA = Tuple[int, int, int, int]
RGB = Tuple[int, int, int]
ColorLike = Union[str, RGB, RGBA]


def parse_color(color: ColorLike, alpha: float | None = None) -> RGBA:
    """Parse hex (``#RGB``, ``#RGBA``, ``#RRGGBB``, ``#RRGGBBAA``), basic name, or RGB/RGBA tuple."""
    if isinstance(color, tuple):
        if len(color) == 3:
            r, g, b = (int(max(0, min(255, c))) for c in color)
            a = 255 if alpha is None else int(round(max(0.0, min(1.0, alpha)) * 255))
            return (r, g, b, a)
        if len(color) == 4:
            r, g, b, a0 = (int(max(0, min(255, c))) for c in color)
            a = a0 if alpha is None else int(round(max(0.0, min(1.0, alpha)) * 255))
            return (r, g, b, a)
        raise ValueError(f"Color tuple must have 3 or 4 items, got {color!r}.")

    raw = str(color).strip().lower()
    named = {
        "transparent": (0, 0, 0, 0),
        "black": (0, 0, 0, 255),
        "white": (255, 255, 255, 255),
        "red": (239, 68, 68, 255),
        "green": (34, 197, 94, 255),
        "blue": (59, 130, 246, 255),
        "yellow": (250, 204, 21, 255),
        "cyan": (6, 182, 212, 255),
        "magenta": (217, 70, 239, 255),
        "orange": (249, 115, 22, 255),
        "purple": (168, 85, 247, 255),
        "pink": (236, 72, 153, 255),
        "gold": (245, 197, 66, 255),
        "silver": (203, 213, 225, 255),
        "gray": (156, 163, 175, 255),
        "grey": (156, 163, 175, 255),
    }
    if raw in named:
        r, g, b, a = named[raw]
        if alpha is not None:
            a = int(round(max(0.0, min(1.0, alpha)) * 255))
        return (r, g, b, a)

    if raw.startswith("#"):
        hex_str = raw[1:]
        if len(hex_str) == 3:
            r, g, b = (int(c * 2, 16) for c in hex_str)
            a = 255
        elif len(hex_str) == 4:
            r, g, b, a = (int(c * 2, 16) for c in hex_str)
        elif len(hex_str) == 6:
            r = int(hex_str[0:2], 16)
            g = int(hex_str[2:4], 16)
            b = int(hex_str[4:6], 16)
            a = 255
        elif len(hex_str) == 8:
            r = int(hex_str[0:2], 16)
            g = int(hex_str[2:4], 16)
            b = int(hex_str[4:6], 16)
            a = int(hex_str[6:8], 16)
        else:
            raise ValueError(f"Invalid hex color: {color!r}.")
        if alpha is not None:
            a = int(round(max(0.0, min(1.0, alpha)) * 255))
        return (r, g, b, a)

    raise ValueError(f"Unsupported color format: {color!r}. Use hex '#RRGGBB' or RGB/RGBA tuple.")


def rgba_to_hex(color: ColorLike, *, include_alpha: bool = False) -> str:
    r, g, b, a = parse_color(color)
    return f"#{r:02x}{g:02x}{b:02x}{a:02x}" if include_alpha else f"#{r:02x}{g:02x}{b:02x}"


def rgba_to_hsl(color: ColorLike) -> Tuple[float, float, float, float]:
    r, g, b, a = parse_color(color)
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    return (h * 360.0, s, l, a / 255.0)


def hsl_to_rgba(h_deg: float, s: float, l: float, a: float = 1.0) -> RGBA:
    r, g, b = colorsys.hls_to_rgb((h_deg % 360.0) / 360.0, max(0.0, min(1.0, l)), max(0.0, min(1.0, s)))
    return (
        int(round(r * 255)),
        int(round(g * 255)),
        int(round(b * 255)),
        int(round(max(0.0, min(1.0, a)) * 255)),
    )


def rgba_to_hsv(color: ColorLike) -> Tuple[float, float, float, float]:
    r, g, b, a = parse_color(color)
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    return (h * 360.0, s, v, a / 255.0)


def hsv_to_rgba(h_deg: float, s: float, v: float, a: float = 1.0) -> RGBA:
    r, g, b = colorsys.hsv_to_rgb((h_deg % 360.0) / 360.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return (
        int(round(r * 255)),
        int(round(g * 255)),
        int(round(b * 255)),
        int(round(max(0.0, min(1.0, a)) * 255)),
    )


def lerp_color(c1: ColorLike, c2: ColorLike, t: float) -> RGBA:
    tc = max(0.0, min(1.0, float(t)))
    a = parse_color(c1)
    b = parse_color(c2)
    return tuple(int(round(a[i] + (b[i] - a[i]) * tc)) for i in range(4))  # type: ignore[return-value]


def generate_palette(base: ColorLike, *, scheme: str = "analogous", count: int = 5) -> List[str]:
    """Generate a harmonious hex palette (analogous, complementary, triadic, monochromatic)."""
    h, s, l, _ = rgba_to_hsl(base)
    n = max(2, int(count))
    mode = scheme.strip().lower()
    colors: List[str] = []
    for i in range(n):
        if mode == "complementary":
            hue = h if i % 2 == 0 else h + 180.0
            light = max(0.18, min(0.86, l + ((i - n / 2) * 0.08)))
            colors.append(rgba_to_hex(hsl_to_rgba(hue, s, light)))
        elif mode == "triadic":
            hue = h + (i % 3) * 120.0
            light = max(0.2, min(0.85, l + (i // 3) * 0.12))
            colors.append(rgba_to_hex(hsl_to_rgba(hue, s, light)))
        elif mode == "monochromatic":
            light = 0.18 + (0.68 * i / max(1, n - 1))
            colors.append(rgba_to_hex(hsl_to_rgba(h, s, light)))
        else:
            offset = (i - (n - 1) / 2.0) * 26.0
            colors.append(rgba_to_hex(hsl_to_rgba(h + offset, s, l)))
    return colors


def relative_luminance(color: ColorLike) -> float:
    r, g, b, _ = parse_color(color)

    def _chan(c: int) -> float:
        s = c / 255.0
        return s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4

    return 0.2126 * _chan(r) + 0.7152 * _chan(g) + 0.0722 * _chan(b)


def contrast_ratio(c1: ColorLike, c2: ColorLike) -> float:
    l1, l2 = relative_luminance(c1), relative_luminance(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def pick_contrast_text(
    background: ColorLike,
    *,
    light: ColorLike = "#FFFFFF",
    dark: ColorLike = "#0F172A",
) -> RGBA:
    return parse_color(light) if contrast_ratio(background, light) >= contrast_ratio(background, dark) else parse_color(dark)


def _sample_multi_stop(t: np.ndarray, colors: Sequence[ColorLike], stops: Sequence[float] | None = None) -> np.ndarray:
    parsed = np.array([parse_color(c) for c in colors], dtype=np.float32)
    n = len(parsed)
    if n == 0:
        raise ValueError("Gradient requires at least one color.")
    if n == 1:
        return np.broadcast_to(parsed[0], (*t.shape, 4)).copy()
    if stops is None:
        pos = np.linspace(0.0, 1.0, n, dtype=np.float32)
    else:
        pos = np.asarray(stops, dtype=np.float32)
        if len(pos) != n:
            raise ValueError("stops length must match colors length.")
    t_flat = np.clip(t.ravel(), 0.0, 1.0)
    out = np.empty((t_flat.size, 4), dtype=np.float32)
    for ch in range(4):
        out[:, ch] = np.interp(t_flat, pos, parsed[:, ch])
    return out.reshape((*t.shape, 4))


def multi_stop_linear_gradient(
    width: int,
    height: int,
    colors: Sequence[ColorLike],
    *,
    stops: Sequence[float] | None = None,
    angle_deg: float = 0.0,
) -> Image.Image:
    """Generate a smooth RGBA multi-stop linear gradient image."""
    w, h = max(1, int(width)), max(1, int(height))
    rad = np.deg2rad(angle_deg)
    dx, dy = float(np.cos(rad)), float(np.sin(rad))
    xs = np.linspace(-0.5, 0.5, w, dtype=np.float32)[None, :]
    ys = np.linspace(-0.5, 0.5, h, dtype=np.float32)[:, None]
    proj = xs * dx + ys * dy
    pmin, pmax = float(proj.min()), float(proj.max())
    t = np.clip((proj - pmin) / max(1e-6, pmax - pmin), 0.0, 1.0)
    arr = np.clip(_sample_multi_stop(t, colors, stops), 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def multi_stop_radial_gradient(
    width: int,
    height: int,
    colors: Sequence[ColorLike],
    *,
    stops: Sequence[float] | None = None,
    center: Tuple[float, float] = (0.5, 0.5),
    radius: float = 0.72,
) -> Image.Image:
    """Generate a smooth RGBA multi-stop radial gradient image."""
    w, h = max(1, int(width)), max(1, int(height))
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :] - center[0]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None] - center[1]
    t = np.clip(np.sqrt(xs * xs + ys * ys) / max(1e-6, radius), 0.0, 1.0)
    arr = np.clip(_sample_multi_stop(t, colors, stops), 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def linear_gradient_image(
    width: int,
    height: int,
    start_color: ColorLike,
    end_color: ColorLike,
    *,
    angle_deg: float = 0.0,
) -> Image.Image:
    return multi_stop_linear_gradient(width, height, (start_color, end_color), angle_deg=angle_deg)


def radial_gradient_image(
    width: int,
    height: int,
    center_color: ColorLike,
    edge_color: ColorLike,
    *,
    center: Tuple[float, float] = (0.5, 0.5),
    radius: float = 0.72,
) -> Image.Image:
    return multi_stop_radial_gradient(
        width, height, (center_color, edge_color), center=center, radius=radius
    )
