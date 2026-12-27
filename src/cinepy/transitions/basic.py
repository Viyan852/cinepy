"""Basic transitions: fades, dissolves, and color flashes (10 transitions)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.styles.color import ColorLike, parse_color
from cinepy.transitions.registry import register_transition


def _prep(frame_a: Image.Image, frame_b: Image.Image) -> tuple[Image.Image, Image.Image]:
    a = frame_a.convert("RGBA")
    b = frame_b.convert("RGBA")
    if b.size != a.size:
        b = b.resize(a.size, Image.Resampling.BILINEAR)
    return a, b


@dataclass(frozen=True)
class BaseBasicTransition:
    duration: float = 0.5
    easing: EasingSpec = "ease_in_out_cubic"

    def _u(self, p: float) -> float:
        return resolve_easing(self.easing)(max(0.0, min(1.0, float(p))))


@register_transition("crossfade", category="basic", description="Smooth opacity crossfade dissolve.")
@dataclass(frozen=True)
class Crossfade(BaseBasicTransition):
    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        return Image.blend(a, b, self._u(progress))


@register_transition("fade", category="basic", description="Linear opacity fade from clip A to B.")
def fade(duration: float = 0.5) -> Crossfade:
    return Crossfade(duration=duration, easing="linear")


@register_transition("dissolve", category="basic", description="Soft cubic dissolve between clips.")
def dissolve(duration: float = 0.6) -> Crossfade:
    return Crossfade(duration=duration, easing="ease_in_out_sine")


@register_transition("soft_dissolve", category="basic", description="Ultra-smooth quintic dissolve.")
def soft_dissolve(duration: float = 0.8) -> Crossfade:
    return Crossfade(duration=duration, easing="ease_in_out_quint")


@register_transition("dip_black", category="basic", description="Fade out to black then fade in clip B.")
@dataclass(frozen=True)
class DipColor(BaseBasicTransition):
    color: ColorLike = "#000000"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        u = max(0.0, min(1.0, float(progress)))
        solid = Image.new("RGBA", a.size, parse_color(self.color))
        if u < 0.5:
            return Image.blend(a, solid, resolve_easing(self.easing)(u * 2.0))
        return Image.blend(solid, b, resolve_easing(self.easing)((u - 0.5) * 2.0))


@register_transition("dip_white", category="basic", description="Fade out to white then fade in clip B.")
def dip_white(duration: float = 0.6) -> DipColor:
    return DipColor(duration=duration, color="#FFFFFF")


@register_transition("color_fade", category="basic", description="Dip through a custom accent color.")
def color_fade(duration: float = 0.6, color: ColorLike = "#1E1B4B") -> DipColor:
    return DipColor(duration=duration, color=color)


@register_transition("flash_white", category="basic", description="Crisp camera flash cut through white.")
@dataclass(frozen=True)
class FlashCut(BaseBasicTransition):
    color: ColorLike = "#FFFFFF"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        u = max(0.0, min(1.0, float(progress)))
        base = a if u < 0.5 else b
        flash_amt = float(np.exp(-((u - 0.5) * 6.0) ** 2))
        solid = Image.new("RGBA", a.size, parse_color(self.color))
        return Image.blend(base, solid, max(0.0, min(1.0, flash_amt)))


@register_transition("flash_black", category="basic", description="Punchy dark strobe cut.")
def flash_black(duration: float = 0.35) -> FlashCut:
    return FlashCut(duration=duration, color="#000000")


@register_transition("luma_fade", category="basic", description="Brightness-driven luminance reveal.")
@dataclass(frozen=True)
class LumaFade(BaseBasicTransition):
    softness: float = 0.25

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        a = np.asarray(a_img, dtype=np.float32)
        b = np.asarray(b_img, dtype=np.float32)
        u = self._u(progress)
        luma = (0.2126 * b[..., 0] + 0.7152 * b[..., 1] + 0.0722 * b[..., 2]) / 255.0
        s = max(0.02, float(self.softness))
        edge = u * (1.0 + s)
        mask = np.clip((edge - (1.0 - luma)) / s, 0.0, 1.0)[..., None]
        return Image.fromarray(np.clip(a * (1.0 - mask) + b * mask, 0, 255).astype(np.uint8), mode="RGBA")
