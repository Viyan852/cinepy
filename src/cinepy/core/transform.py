"""Anchor points, 2D affine transforms, and safe-zone layout helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple, Union

from PIL import Image

AnchorSpec = Union[str, Tuple[float, float]]

ANCHOR_PRESETS: dict[str, Tuple[float, float]] = {
    "top-left": (0.0, 0.0),
    "top_left": (0.0, 0.0),
    "tl": (0.0, 0.0),
    "top": (0.5, 0.0),
    "top-center": (0.5, 0.0),
    "top_center": (0.5, 0.0),
    "top-right": (1.0, 0.0),
    "top_right": (1.0, 0.0),
    "tr": (1.0, 0.0),
    "left": (0.0, 0.5),
    "center-left": (0.0, 0.5),
    "center": (0.5, 0.5),
    "middle": (0.5, 0.5),
    "right": (1.0, 0.5),
    "center-right": (1.0, 0.5),
    "bottom-left": (0.0, 1.0),
    "bottom_left": (0.0, 1.0),
    "bl": (0.0, 1.0),
    "bottom": (0.5, 1.0),
    "bottom-center": (0.5, 1.0),
    "bottom_center": (0.5, 1.0),
    "bottom-right": (1.0, 1.0),
    "bottom_right": (1.0, 1.0),
    "br": (1.0, 1.0),
}


def resolve_anchor(anchor: AnchorSpec) -> Tuple[float, float]:
    """Resolve an anchor preset string or normalized (ax, ay) tuple."""
    if isinstance(anchor, str):
        key = anchor.strip().lower()
        if key not in ANCHOR_PRESETS:
            valid = ", ".join(sorted(ANCHOR_PRESETS))
            raise ValueError(f"Unknown anchor {anchor!r}. Choose one of: {valid}.")
        return ANCHOR_PRESETS[key]
    ax, ay = float(anchor[0]), float(anchor[1])
    return ax, ay


@dataclass(frozen=True)
class SafeZone:
    """Margins defining a safe region inside a video frame (pixels)."""

    top: int
    right: int
    bottom: int
    left: int

    @classmethod
    def from_ratio(
        cls,
        width: int,
        height: int,
        *,
        top: float = 0.08,
        right: float = 0.08,
        bottom: float = 0.08,
        left: float = 0.08,
    ) -> "SafeZone":
        """Create a safe zone from fractional frame margins."""
        return cls(
            top=int(round(height * top)),
            right=int(round(width * right)),
            bottom=int(round(height * bottom)),
            left=int(round(width * left)),
        )

    @classmethod
    def social_vertical(cls, width: int, height: int) -> "SafeZone":
        """Safe zone tailored for Reels/Shorts/TikTok UI overlays."""
        return cls.from_ratio(width, height, top=0.12, right=0.12, bottom=0.22, left=0.06)

    def bounds(self, width: int, height: int) -> Tuple[int, int, int, int]:
        """Return ``(left, top, right, bottom)`` pixel bounds."""
        return (self.left, self.top, width - self.right, height - self.bottom)

    def inner_size(self, width: int, height: int) -> Tuple[int, int]:
        """Return ``(safe_width, safe_height)``."""
        return (max(1, width - self.left - self.right), max(1, height - self.top - self.bottom))

    def center(self, width: int, height: int) -> Tuple[float, float]:
        """Return center coordinates ``(cx, cy)`` of the safe zone."""
        l, t, r, b = self.bounds(width, height)
        return ((l + r) / 2.0, (t + b) / 2.0)


@dataclass
class TransformState:
    """Evaluated 2D transform for a clip at a specific moment in time."""

    x: float
    y: float
    scale_x: float = 1.0
    scale_y: float = 1.0
    rotation: float = 0.0
    opacity: float = 1.0
    anchor: Tuple[float, float] = (0.5, 0.5)
    flip_x: bool = False
    flip_y: bool = False


def apply_transform(
    image: Image.Image,
    transform: TransformState,
) -> tuple[Image.Image, Tuple[int, int]]:
    """Apply scale, flip, rotation, and opacity to an RGBA image.

    Returns ``(transformed_image, (paste_x, paste_y))`` where ``(paste_x, paste_y)``
    is the integer top-left coordinate on the destination canvas.
    """
    rgba = image if image.mode == "RGBA" else image.convert("RGBA")
    sx = max(0.0, float(transform.scale_x))
    sy = max(0.0, float(transform.scale_y))
    opacity = max(0.0, min(1.0, float(transform.opacity)))

    if sx <= 1e-4 or sy <= 1e-4 or opacity <= 1e-4:
        return Image.new("RGBA", (1, 1), (0, 0, 0, 0)), (0, 0)

    w, h = rgba.size
    ax, ay = transform.anchor

    if abs(sx - 1.0) > 1e-4 or abs(sy - 1.0) > 1e-4:
        new_w = max(1, int(round(w * sx)))
        new_h = max(1, int(round(h * sy)))
        rgba = rgba.resize((new_w, new_h), Image.Resampling.LANCZOS)
        w, h = rgba.size

    if transform.flip_x:
        rgba = rgba.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if transform.flip_y:
        rgba = rgba.transpose(Image.Transpose.FLIP_TOP_BOTTOM)

    # Anchor offset from image center before rotation
    dx = (0.5 - ax) * w
    dy = (0.5 - ay) * h

    angle = float(transform.rotation)
    if abs(angle) > 1e-4:
        import math

        # PIL rotates counter-clockwise for positive angles; negate for CSS/clockwise intuition
        rgba = rgba.rotate(-angle, resample=Image.Resampling.BICUBIC, expand=True)
        rad = math.radians(angle)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        rdx = dx * cos_a - dy * sin_a
        rdy = dx * sin_a + dy * cos_a
        dx, dy = rdx, rdy

    if opacity < 0.999:
        r, g, b, a = rgba.split()
        a = a.point(lambda p: int(round(p * opacity)))
        rgba = Image.merge("RGBA", (r, g, b, a))

    center_x = transform.x + dx
    center_y = transform.y + dy
    paste_x = int(round(center_x - rgba.width / 2.0))
    paste_y = int(round(center_y - rgba.height / 2.0))
    return rgba, (paste_x, paste_y)


def align_in_rect(
    rect: Tuple[int, int, int, int],
    *,
    horizontal: str = "center",
    vertical: str = "center",
) -> Tuple[float, float]:
    """Return pixel coordinate inside ``(left, top, right, bottom)`` for alignment."""
    l, t, r, b = rect
    hx = {"left": l, "center": (l + r) / 2.0, "right": r}.get(horizontal.lower(), (l + r) / 2.0)
    vy = {"top": t, "center": (t + b) / 2.0, "bottom": b}.get(vertical.lower(), (t + b) / 2.0)
    return (float(hx), float(vy))


def grid_positions(
    width: int,
    height: int,
    cols: int,
    rows: int,
    *,
    margin_x: float = 0.08,
    margin_y: float = 0.1,
) -> list[Tuple[float, float]]:
    """Compute evenly spaced center coordinates for a ``cols x rows`` grid."""
    c = max(1, int(cols))
    r = max(1, int(rows))
    x0, x1 = width * margin_x, width * (1.0 - margin_x)
    y0, y1 = height * margin_y, height * (1.0 - margin_y)
    cw = (x1 - x0) / c
    rh = (y1 - y0) / r
    return [(x0 + cw * (col + 0.5), y0 + rh * (row + 0.5)) for row in range(r) for col in range(c)]
