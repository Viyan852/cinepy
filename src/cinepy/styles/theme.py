"""StylePreset / Theme dataclasses defining visual identity for scenes and captions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Tuple


@dataclass(frozen=True)
class ShadowStyle:
    """Drop shadow parameters for text, cards, and UI shapes."""

    color: str = "#00000088"
    blur: float = 16.0
    offset_x: float = 0.0
    offset_y: float = 8.0


@dataclass(frozen=True)
class Theme:
    """Comprehensive visual theme preset for cinepy scenes."""

    name: str
    background: str
    background_gradient: Tuple[str, str] | None
    primary: str
    secondary: str
    accent: str
    text_primary: str
    text_muted: str
    surface: str
    font_heading: str = "DejaVuSans-Bold"
    font_body: str = "DejaVuSans"
    radius: float = 18.0
    stroke_width: int = 0
    stroke_color: str = "#000000"
    shadow: ShadowStyle = field(default_factory=ShadowStyle)
    motion_curve: str = "ease_out_cubic"
    caption_active_color: str = "#FACC15"
    caption_inactive_color: str = "#FFFFFF"
    caption_box_color: str = "#000000AA"


StylePreset = Theme
