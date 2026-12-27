"""76 studio-grade video transitions across 6 categories."""

# Import all category modules so every transition self-registers
from cinepy.transitions import basic as _basic  # noqa: F401
from cinepy.transitions import camera_fx as _camera_fx  # noqa: F401
from cinepy.transitions import shapes as _shapes  # noqa: F401
from cinepy.transitions import slides as _slides  # noqa: F401
from cinepy.transitions import stylized as _stylized  # noqa: F401
from cinepy.transitions import wipes as _wipes  # noqa: F401

from cinepy.transitions.basic import Crossfade, DipColor, FlashCut, LumaFade
from cinepy.transitions.camera_fx import DollyCrash, ShakeCut, SpinZoom, WhipPan, ZoomBlur
from cinepy.transitions.registry import (
    Transition,
    TransitionSpec,
    list_transitions,
    register_transition,
    resolve_transition,
    search_transitions,
    transition_categories,
    transition_count,
)
from cinepy.transitions.shapes import BlindsTransition, ShapeMaskTransition, ShutterTransition, SliceTransition
from cinepy.transitions.slides import SlidePush, SqueezeTransition
from cinepy.transitions.stylized import (
    FilmBurn,
    FilmRoll,
    FlashZoom,
    LightLeak,
    MorphBlur,
    PageCurlSim,
    Pixelize,
    RGBGlitch,
    RippleFade,
    VHSSwitch,
    WindTransition,
)
from cinepy.transitions.wipes import IrisWipe, RadialWipe, WedgeWipe, Wipe

__all__ = [
    "BlindsTransition",
    "Crossfade",
    "DipColor",
    "DollyCrash",
    "FilmBurn",
    "FilmRoll",
    "FlashCut",
    "FlashZoom",
    "IrisWipe",
    "LightLeak",
    "LumaFade",
    "MorphBlur",
    "PageCurlSim",
    "Pixelize",
    "RGBGlitch",
    "RadialWipe",
    "RippleFade",
    "ShakeCut",
    "ShapeMaskTransition",
    "ShutterTransition",
    "SliceTransition",
    "SlidePush",
    "SpinZoom",
    "SqueezeTransition",
    "Transition",
    "TransitionSpec",
    "VHSSwitch",
    "WedgeWipe",
    "WhipPan",
    "WindTransition",
    "Wipe",
    "ZoomBlur",
    "list_transitions",
    "register_transition",
    "resolve_transition",
    "search_transitions",
    "transition_categories",
    "transition_count",
]
