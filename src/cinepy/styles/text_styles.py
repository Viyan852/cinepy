"""Reusable studio TextStyle dataclasses and built-in typography presets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from cinepy.styles.color import ColorLike


@dataclass(frozen=True)
class TextStyle:
    """Complete visual styling preset for studio TextClip instances."""

    name: str
    font: str = "DejaVuSans-Bold"
    font_size: int = 72
    color: ColorLike = "#FFFFFF"
    gradient: Optional[Tuple[ColorLike, ...]] = None
    gradient_angle: float = 15.0
    stroke_width: int = 0
    stroke_color: ColorLike = "#000000"
    glow_color: Optional[ColorLike] = None
    glow_radius: float = 0.0
    glow_intensity: float = 0.0
    extrude_depth: int = 0
    extrude_color: ColorLike = "#000000"
    shadow_color: Optional[ColorLike] = None
    shadow_blur: float = 0.0
    shadow_offset: Tuple[float, float] = (0.0, 6.0)
    bg_color: Optional[ColorLike] = None
    bg_padding: Tuple[int, int] = (28, 14)
    bg_radius: float = 16.0
    letter_spacing: float = 0.0


HERO_GRADIENT = TextStyle(
    name="hero_gradient",
    font="DejaVuSans-Bold",
    font_size=86,
    gradient=("#FFFFFF", "#7DD3FC", "#818CF8"),
    gradient_angle=12.0,
    shadow_color="#000000AA",
    shadow_blur=18.0,
    shadow_offset=(0.0, 8.0),
)

NEON_GLOW = TextStyle(
    name="neon_glow",
    font="DejaVuSans-Bold",
    font_size=82,
    color="#E0F2FE",
    glow_color="#00F5D4",
    glow_radius=20.0,
    glow_intensity=1.25,
    stroke_width=2,
    stroke_color="#00F5D4",
)

BOLD_CREATOR = TextStyle(
    name="bold_creator",
    font="DejaVuSans-Bold",
    font_size=78,
    color="#FFE600",
    stroke_width=6,
    stroke_color="#000000",
    extrude_depth=6,
    extrude_color="#0A0A0A",
    shadow_color="#000000CC",
    shadow_blur=12.0,
    shadow_offset=(0.0, 8.0),
)

EDITORIAL_SERIF = TextStyle(
    name="editorial_serif",
    font="Georgia",
    font_size=70,
    color="#FAF6F0",
    shadow_color="#00000099",
    shadow_blur=16.0,
    shadow_offset=(0.0, 6.0),
)

GOLD_LUXURY = TextStyle(
    name="gold_luxury",
    font="Georgia",
    font_size=80,
    gradient=("#FFF3B0", "#E5B94C", "#9A6B16"),
    gradient_angle=90.0,
    extrude_depth=4,
    extrude_color="#3B2504",
    glow_color="#F59E0B",
    glow_radius=14.0,
    glow_intensity=0.55,
)

CYBER_PULSE = TextStyle(
    name="cyber_pulse",
    font="DejaVuSans-Bold",
    font_size=80,
    gradient=("#00F5D4", "#A855F7", "#FF2A85"),
    gradient_angle=8.0,
    glow_color="#FF2A85",
    glow_radius=18.0,
    glow_intensity=0.85,
)

MINIMAL_DARK = TextStyle(
    name="minimal_dark",
    font="DejaVuSans-Bold",
    font_size=68,
    color="#0F172A",
    shadow_color="#0F172A22",
    shadow_blur=12.0,
    shadow_offset=(0.0, 4.0),
)

RETRO_VHS = TextStyle(
    name="retro_vhs",
    font="Consolas",
    font_size=66,
    gradient=("#FF6B6B", "#FFE66D", "#4ECDC4"),
    gradient_angle=0.0,
    stroke_width=3,
    stroke_color="#1A1025",
    glow_color="#FF6B6B",
    glow_radius=12.0,
    glow_intensity=0.65,
)

GLASS_BADGE = TextStyle(
    name="glass_badge",
    font="DejaVuSans-Bold",
    font_size=34,
    color="#FFFFFF",
    bg_color="#FFFFFF22",
    bg_padding=(28, 12),
    bg_radius=999.0,
)

OUTLINE_IMPACT = TextStyle(
    name="outline_impact",
    font="DejaVuSans-Bold",
    font_size=88,
    color="#FFFFFF",
    stroke_width=8,
    stroke_color="#111827",
    extrude_depth=8,
    extrude_color="#000000",
)

TEXT_STYLES: Dict[str, TextStyle] = {
    "hero_gradient": HERO_GRADIENT,
    "neon_glow": NEON_GLOW,
    "bold_creator": BOLD_CREATOR,
    "editorial_serif": EDITORIAL_SERIF,
    "gold_luxury": GOLD_LUXURY,
    "cyber_pulse": CYBER_PULSE,
    "minimal_dark": MINIMAL_DARK,
    "retro_vhs": RETRO_VHS,
    "glass_badge": GLASS_BADGE,
    "outline_impact": OUTLINE_IMPACT,
}

# PascalCase aliases matching prompt naming
HeroGradient = HERO_GRADIENT
NeonGlow = NEON_GLOW
BoldCreator = BOLD_CREATOR
EditorialSerif = EDITORIAL_SERIF
GoldLuxury = GOLD_LUXURY
CyberPulse = CYBER_PULSE
MinimalDark = MINIMAL_DARK
RetroVHS = RETRO_VHS
GlassBadge = GLASS_BADGE
OutlineImpact = OUTLINE_IMPACT


def get_text_style(name: str) -> TextStyle:
    key = name.strip().lower()
    if key in TEXT_STYLES:
        return TEXT_STYLES[key]
    available = ", ".join(sorted(TEXT_STYLES))
    raise KeyError(f"Unknown text style {name!r}. Available: {available}.")
