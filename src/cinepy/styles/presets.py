"""8 built-in studio-grade scene theme presets."""

from __future__ import annotations

from typing import Dict

from cinepy.plugins import themes_registry
from cinepy.styles.theme import ShadowStyle, Theme

EDITORIAL_WARM = Theme(
    name="editorial_warm",
    background="#181310",
    background_gradient=("#231B16", "#0E0A08"),
    primary="#F7EFE4",
    secondary="#D8C3AB",
    accent="#E07A5F",
    text_primary="#FAF6F0",
    text_muted="#B3A394",
    surface="#2A211C",
    font_heading="Georgia",
    font_body="DejaVuSans",
    radius=12.0,
    shadow=ShadowStyle(color="#00000099", blur=24.0, offset_y=10.0),
    motion_curve="ease_in_out_cubic",
    caption_active_color="#E07A5F",
    caption_inactive_color="#FAF6F0",
    caption_box_color="#181310CC",
)

EDITORIAL = EDITORIAL_WARM

CINEMATIC_DARK = Theme(
    name="cinematic_dark",
    background="#090B10",
    background_gradient=("#0F172A", "#05070B"),
    primary="#F8FAFC",
    secondary="#94A3B8",
    accent="#F59E0B",
    text_primary="#F8FAFC",
    text_muted="#94A3B8",
    surface="#111827",
    radius=20.0,
    shadow=ShadowStyle(color="#000000BB", blur=28.0, offset_y=12.0),
    motion_curve="ease_out_quint",
    caption_active_color="#F59E0B",
    caption_inactive_color="#F8FAFC",
    caption_box_color="#090B10BB",
)

MINIMAL_LIGHT = Theme(
    name="minimal_light",
    background="#F8FAFC",
    background_gradient=("#FFFFFF", "#E2E8F0"),
    primary="#0F172A",
    secondary="#334155",
    accent="#2563EB",
    text_primary="#0F172A",
    text_muted="#64748B",
    surface="#FFFFFF",
    radius=16.0,
    shadow=ShadowStyle(color="#0F172A22", blur=20.0, offset_y=8.0),
    motion_curve="ease_out_cubic",
    caption_active_color="#2563EB",
    caption_inactive_color="#0F172A",
    caption_box_color="#FFFFFFDD",
)

MINIMAL = MINIMAL_LIGHT

KINETIC_BOLD = Theme(
    name="kinetic_bold",
    background="#0B0B0F",
    background_gradient=("#111118", "#050507"),
    primary="#FFE600",
    secondary="#FF3B30",
    accent="#00E5FF",
    text_primary="#FFFFFF",
    text_muted="#BDBDC7",
    surface="#1B1B24",
    radius=22.0,
    stroke_width=4,
    stroke_color="#000000",
    shadow=ShadowStyle(color="#000000CC", blur=14.0, offset_y=6.0),
    motion_curve="ease_out_back",
    caption_active_color="#FFE600",
    caption_inactive_color="#FFFFFF",
    caption_box_color="#000000CC",
)

NEON_CYBER = Theme(
    name="neon_cyber",
    background="#07071A",
    background_gradient=("#090A24", "#1A0B2E"),
    primary="#00F5D4",
    secondary="#7B2CBF",
    accent="#FF2A85",
    text_primary="#F1F5F9",
    text_muted="#94A3B8",
    surface="#121436",
    radius=14.0,
    stroke_width=2,
    stroke_color="#07071A",
    shadow=ShadowStyle(color="#00F5D455", blur=22.0, offset_y=0.0),
    motion_curve="ease_out_expo",
    caption_active_color="#00F5D4",
    caption_inactive_color="#FFFFFF",
    caption_box_color="#090A24CC",
)

LUXURY_GOLD = Theme(
    name="luxury_gold",
    background="#0B0907",
    background_gradient=("#1C150C", "#070504"),
    primary="#E5B94C",
    secondary="#9A6B16",
    accent="#FFF3B0",
    text_primary="#FBF7ED",
    text_muted="#BFA77B",
    surface="#1A140E",
    font_heading="Georgia",
    font_body="DejaVuSans",
    radius=14.0,
    shadow=ShadowStyle(color="#000000CC", blur=28.0, offset_y=12.0),
    motion_curve="ease_out_quart",
    caption_active_color="#E5B94C",
    caption_inactive_color="#FBF7ED",
    caption_box_color="#0B0907CC",
)

RETRO_VHS = Theme(
    name="retro_vhs",
    background="#160B24",
    background_gradient=("#28113E", "#0B0718"),
    primary="#FF6B6B",
    secondary="#4ECDC4",
    accent="#FFE66D",
    text_primary="#FFF8F0",
    text_muted="#C4B5FD",
    surface="#241338",
    font_heading="Consolas",
    font_body="Consolas",
    radius=8.0,
    stroke_width=2,
    stroke_color="#160B24",
    shadow=ShadowStyle(color="#FF6B6B55", blur=18.0, offset_y=4.0),
    motion_curve="ease_out_quad",
    caption_active_color="#FFE66D",
    caption_inactive_color="#FFF8F0",
    caption_box_color="#160B24CC",
)

PASTEL_STUDIO = Theme(
    name="pastel_studio",
    background="#FDF2F8",
    background_gradient=("#FFF1F2", "#E0F2FE"),
    primary="#6366F1",
    secondary="#EC4899",
    accent="#14B8A6",
    text_primary="#1E293B",
    text_muted="#64748B",
    surface="#FFFFFF",
    radius=24.0,
    shadow=ShadowStyle(color="#6366F122", blur=22.0, offset_y=10.0),
    motion_curve="ease_out_back",
    caption_active_color="#EC4899",
    caption_inactive_color="#1E293B",
    caption_box_color="#FFFFFFDD",
)

THEMES: Dict[str, Theme] = {
    "editorial_warm": EDITORIAL_WARM,
    "cinematic_dark": CINEMATIC_DARK,
    "minimal_light": MINIMAL_LIGHT,
    "kinetic_bold": KINETIC_BOLD,
    "neon_cyber": NEON_CYBER,
    "luxury_gold": LUXURY_GOLD,
    "retro_vhs": RETRO_VHS,
    "pastel_studio": PASTEL_STUDIO,
    # Backwards-compatible aliases
    "minimal": MINIMAL_LIGHT,
    "editorial": EDITORIAL_WARM,
}

# PascalCase aliases
EditorialWarm = EDITORIAL_WARM
CinematicDark = CINEMATIC_DARK
MinimalLight = MINIMAL_LIGHT
KineticBold = KINETIC_BOLD
NeonCyber = NEON_CYBER
LuxuryGold = LUXURY_GOLD
RetroVHS = RETRO_VHS
PastelStudio = PASTEL_STUDIO

for _name, _theme in THEMES.items():
    themes_registry.register(_name, _theme, override=True)


def get_theme(name: str) -> Theme:
    key = name.strip().lower()
    if themes_registry.has(key):
        return themes_registry.get(key)
    available = ", ".join(sorted(themes_registry.list_names()))
    raise KeyError(f"Unknown theme {name!r}. Available themes: {available}.")
