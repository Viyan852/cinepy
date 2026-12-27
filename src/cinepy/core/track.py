"""Z-index layer management and track blend composition."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List

from PIL import Image

from cinepy.effects.composite import blend_images

if TYPE_CHECKING:
    from cinepy.clips.base import Clip


@dataclass
class TrackItem:
    """A clip placement on a timeline track."""

    clip: "Clip"
    start: float
    end: float
    layer: int = 0
    order: int = 0
    blend_mode: str = "normal"

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    def is_active(self, t: float) -> bool:
        """Return True when the item is visible at global time ``t``."""
        return self.start - 1e-9 <= t < self.end - 1e-9


@dataclass
class Track:
    """Represents a z-ordered layer containing one or more timeline items."""

    layer: int
    name: str = ""
    visible: bool = True
    opacity: float = 1.0
    blend_mode: str = "normal"
    items: List[TrackItem] = field(default_factory=list)

    def add(self, item: TrackItem) -> None:
        self.items.append(item)
        self.items.sort(key=lambda i: (i.start, i.order))

    def active_items(self, t: float) -> List[TrackItem]:
        if not self.visible or self.opacity <= 1e-4:
            return []
        return [item for item in self.items if item.is_active(t)]


def composite_onto(
    canvas: Image.Image,
    layer_img: Image.Image,
    position: tuple[int, int],
    *,
    blend_mode: str = "normal",
    opacity: float = 1.0,
) -> Image.Image:
    """Composite ``layer_img`` onto ``canvas`` at ``position`` using ``blend_mode``."""
    x, y = position
    cw, ch = canvas.size
    lw, lh = layer_img.size

    # Fast-reject completely off-screen images
    if x >= cw or y >= ch or x + lw <= 0 or y + lh <= 0 or opacity <= 1e-4:
        return canvas

    mode = blend_mode.lower()
    if mode == "normal" and opacity >= 0.999:
        canvas.alpha_composite(layer_img, dest=(x, y))
        return canvas

    # Clip to overlapping region for efficient blending
    src_x0 = max(0, -x)
    src_y0 = max(0, -y)
    dst_x0 = max(0, x)
    dst_y0 = max(0, y)
    overlap_w = min(lw - src_x0, cw - dst_x0)
    overlap_h = min(lh - src_y0, ch - dst_y0)
    if overlap_w <= 0 or overlap_h <= 0:
        return canvas

    src_crop = layer_img.crop((src_x0, src_y0, src_x0 + overlap_w, src_y0 + overlap_h))
    dst_crop = canvas.crop((dst_x0, dst_y0, dst_x0 + overlap_w, dst_y0 + overlap_h))
    blended = blend_images(dst_crop, src_crop, mode=mode, opacity=opacity)
    canvas.paste(blended, (dst_x0, dst_y0))
    return canvas
