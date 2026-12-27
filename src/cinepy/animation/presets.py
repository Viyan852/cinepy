"""30+ studio motion presets for kinetic entrances, exits, loops, and lower-thirds."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Dict, List

from cinepy.animation.spring import Spring

if TYPE_CHECKING:
    from cinepy.clips.base import Clip

PresetFunc = Callable[["Clip", float], "Clip"]


def _register_presets() -> Dict[str, PresetFunc]:
    return {
        # Entrances (14)
        "fade_in": lambda c, d: c.fade_in(d),
        "fade_up": lambda c, d: c.slide_in("bottom", 70, d).fade_in(d * 0.9),
        "fade_down": lambda c, d: c.slide_in("top", 70, d).fade_in(d * 0.9),
        "fade_left": lambda c, d: c.slide_in("right", 90, d).fade_in(d * 0.9),
        "fade_right": lambda c, d: c.slide_in("left", 90, d).fade_in(d * 0.9),
        "pop_in": lambda c, d: c.pop_in(d, from_scale=0.2, spring=Spring.bouncy()),
        "pop_snappy": lambda c, d: c.pop_in(d, from_scale=0.4, spring=Spring.snappy()),
        "pop_gentle": lambda c, d: c.pop_in(d, from_scale=0.85, spring=Spring.gentle()),
        "zoom_in": lambda c, d: c.scale(1.0, from_scale=0.5, duration=d, easing="ease_out_expo").fade_in(d * 0.7),
        "zoom_out_in": lambda c, d: c.scale(1.0, from_scale=1.6, duration=d, easing="ease_out_quint").fade_in(d * 0.7),
        "slide_left_snappy": lambda c, d: c.slide_in("left", 180, d, easing="ease_out_expo"),
        "slide_right_snappy": lambda c, d: c.slide_in("right", 180, d, easing="ease_out_expo"),
        "spin_in": lambda c, d: c.rotate(0.0, from_degrees=-18.0, duration=d, easing="ease_out_back").pop_in(d),
        "drop_bounce": lambda c, d: c.slide_in("top", 220, d, easing="ease_out_bounce").fade_in(d * 0.4),
        # Exits (6)
        "fade_out": lambda c, d: c.fade_out(d),
        "fade_out_fast": lambda c, d: c.fade_out(max(0.15, d * 0.6)),
        "zoom_exit": lambda c, d: c.fade_out(d),
        "soft_exit": lambda c, d: c.fade_out(d, easing="ease_in_out_sine"),
        "snap_exit": lambda c, d: c.fade_out(d, easing="ease_in_expo"),
        "dramatic_exit": lambda c, d: c.fade_out(d * 1.4, easing="ease_in_quint"),
        # Ambient Loops (6)
        "float_gentle": lambda c, d: c.float(amplitude=10.0, frequency=0.45),
        "float_active": lambda c, d: c.float(amplitude=18.0, frequency=0.85),
        "pulse_subtle": lambda c, d: c.pulse(min_scale=0.98, max_scale=1.04, frequency=0.9),
        "pulse_beat": lambda c, d: c.pulse(min_scale=0.96, max_scale=1.09, frequency=1.8),
        "shake_subtle": lambda c, d: c.shake(amplitude=3.5, frequency=18.0),
        "shake_impact": lambda c, d: c.shake(amplitude=14.0, frequency=36.0, decay=4.5),
        # Broadcast Lower-Third & Hero Combos (6)
        "lower_third_left": lambda c, d: c.slide_in("left", 140, d, easing="ease_out_expo").fade_in(d * 0.5).fade_out(0.4),
        "lower_third_right": lambda c, d: c.slide_in("right", 140, d, easing="ease_out_expo").fade_in(d * 0.5).fade_out(0.4),
        "hero_reveal": lambda c, d: c.slide_in("bottom", 60, d, easing="ease_out_quint").scale(1.0, from_scale=0.92, duration=d).fade_in(d * 0.8),
        "title_slam": lambda c, d: c.scale(1.0, from_scale=1.85, duration=max(0.25, d * 0.7), easing="ease_out_expo").fade_in(0.2).shake(amplitude=10.0, frequency=40.0, decay=8.0),
        "card_rise": lambda c, d: c.slide_in("bottom", 90, d, easing="ease_out_back").fade_in(d * 0.65).float(amplitude=5.0, frequency=0.35),
        "neon_flicker_in": lambda c, d: c.fade_in(d * 0.5, easing="ease_out_expo").pulse(0.99, 1.02, 2.2),
    }


MOTION_PRESETS: Dict[str, PresetFunc] = _register_presets()


def apply_motion_preset(clip: "Clip", preset: str, *, duration: float = 0.55) -> "Clip":
    """Apply a named studio motion preset to ``clip``."""
    key = preset.strip().lower()
    if key not in MOTION_PRESETS:
        available = ", ".join(sorted(MOTION_PRESETS))
        raise KeyError(f"Unknown motion preset {preset!r}. Available: {available}.")
    return MOTION_PRESETS[key](clip, float(duration))


def list_motion_presets() -> List[str]:
    return sorted(MOTION_PRESETS)
