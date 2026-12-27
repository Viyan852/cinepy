"""Wipe transitions: directional, diagonal, radial, clock & iris wipes (18 transitions)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.transitions.basic import _prep
from cinepy.transitions.registry import register_transition


def _blend_mask(frame_a: Image.Image, frame_b: Image.Image, mask: np.ndarray) -> Image.Image:
    a_img, b_img = _prep(frame_a, frame_b)
    a = np.asarray(a_img, dtype=np.float32)
    b = np.asarray(b_img, dtype=np.float32)
    m = np.clip(mask, 0.0, 1.0)[..., None]
    return Image.fromarray(np.clip(a * (1.0 - m) + b * m, 0.0, 255.0).astype(np.uint8), mode="RGBA")


@register_transition("wipe_left", category="wipes", description="Soft directional wipe moving left-to-right.")
@dataclass(frozen=True)
class Wipe:
    duration: float = 0.6
    direction: str = "left"
    softness: float = 0.06
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        w, h = frame_a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        d = self.direction.lower()
        if d == "left":
            field = xs
        elif d == "right":
            field = 1.0 - xs
        elif d == "up":
            field = ys
        elif d == "down":
            field = 1.0 - ys
        elif d == "diag_tl":
            field = (xs + ys) * 0.5
        elif d == "diag_tr":
            field = ((1.0 - xs) + ys) * 0.5
        elif d == "diag_bl":
            field = (xs + (1.0 - ys)) * 0.5
        else:
            field = ((1.0 - xs) + (1.0 - ys)) * 0.5
        s = max(0.002, float(self.softness))
        edge = u * (1.0 + s) - s * 0.5
        mask = np.clip((edge - field) / s, 0.0, 1.0)
        mask = np.broadcast_to(mask, (h, w))
        return _blend_mask(frame_a, frame_b, mask)


@register_transition("wipe_right", category="wipes", description="Soft wipe right-to-left.")
def wipe_right(duration: float = 0.6, softness: float = 0.06) -> Wipe:
    return Wipe(duration=duration, direction="right", softness=softness)


@register_transition("wipe_up", category="wipes", description="Soft wipe bottom-to-top.")
def wipe_up(duration: float = 0.6, softness: float = 0.06) -> Wipe:
    return Wipe(duration=duration, direction="up", softness=softness)


@register_transition("wipe_down", category="wipes", description="Soft wipe top-to-bottom.")
def wipe_down(duration: float = 0.6, softness: float = 0.06) -> Wipe:
    return Wipe(duration=duration, direction="down", softness=softness)


@register_transition("wipe_diag_tl", category="wipes", description="Diagonal wipe from top-left.")
def wipe_diag_tl(duration: float = 0.6, softness: float = 0.08) -> Wipe:
    return Wipe(duration=duration, direction="diag_tl", softness=softness)


@register_transition("wipe_diag_tr", category="wipes", description="Diagonal wipe from top-right.")
def wipe_diag_tr(duration: float = 0.6, softness: float = 0.08) -> Wipe:
    return Wipe(duration=duration, direction="diag_tr", softness=softness)


@register_transition("wipe_diag_bl", category="wipes", description="Diagonal wipe from bottom-left.")
def wipe_diag_bl(duration: float = 0.6, softness: float = 0.08) -> Wipe:
    return Wipe(duration=duration, direction="diag_bl", softness=softness)


@register_transition("wipe_diag_br", category="wipes", description="Diagonal wipe from bottom-right.")
def wipe_diag_br(duration: float = 0.6, softness: float = 0.08) -> Wipe:
    return Wipe(duration=duration, direction="diag_br", softness=softness)


@register_transition("wipe_hard_left", category="wipes", description="Razor-sharp left wipe.")
def wipe_hard_left(duration: float = 0.5) -> Wipe:
    return Wipe(duration=duration, direction="left", softness=0.004)


@register_transition("wipe_hard_right", category="wipes", description="Razor-sharp right wipe.")
def wipe_hard_right(duration: float = 0.5) -> Wipe:
    return Wipe(duration=duration, direction="right", softness=0.004)


@register_transition("wipe_hard_up", category="wipes", description="Razor-sharp upward wipe.")
def wipe_hard_up(duration: float = 0.5) -> Wipe:
    return Wipe(duration=duration, direction="up", softness=0.004)


@register_transition("wipe_hard_down", category="wipes", description="Razor-sharp downward wipe.")
def wipe_hard_down(duration: float = 0.5) -> Wipe:
    return Wipe(duration=duration, direction="down", softness=0.004)


@dataclass(frozen=True)
class RadialWipe:
    duration: float = 0.65
    clockwise: bool = True
    blades: int = 1
    softness: float = 0.03
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        w, h = frame_a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        ang = np.arctan2(xs, -ys)  # 0 at 12 o'clock
        norm = ((ang + 2.0 * np.pi) % (2.0 * np.pi)) / (2.0 * np.pi)
        if not self.clockwise:
            norm = 1.0 - norm
        if self.blades > 1:
            norm = (norm * self.blades) % 1.0
        s = max(0.003, float(self.softness))
        edge = u * (1.0 + s) - s * 0.5
        mask = np.clip((edge - norm) / s, 0.0, 1.0)
        return _blend_mask(frame_a, frame_b, mask)


@register_transition("radial_cw", category="wipes", description="Clockwise radial sweep wipe.")
def radial_cw(duration: float = 0.65) -> RadialWipe:
    return RadialWipe(duration=duration, clockwise=True)


@register_transition("radial_ccw", category="wipes", description="Counter-clockwise radial sweep wipe.")
def radial_ccw(duration: float = 0.65) -> RadialWipe:
    return RadialWipe(duration=duration, clockwise=False)


@register_transition("clock_wipe", category="wipes", description="Classic crisp clock hand wipe.")
def clock_wipe(duration: float = 0.65) -> RadialWipe:
    return RadialWipe(duration=duration, clockwise=True, softness=0.01)


@register_transition("fan_wipe", category="wipes", description="Four-blade rotating fan wipe.")
def fan_wipe(duration: float = 0.7) -> RadialWipe:
    return RadialWipe(duration=duration, clockwise=True, blades=4, softness=0.04)


@dataclass(frozen=True)
class IrisWipe:
    duration: float = 0.65
    opening: bool = True
    softness: float = 0.05
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        w, h = frame_a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        aspect = w / max(1.0, float(h))
        xs = np.linspace(-aspect, aspect, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        dist = np.sqrt(xs * xs + ys * ys)
        max_r = float(np.sqrt(aspect * aspect + 1.0))
        norm = dist / max(1e-5, max_r)
        s = max(0.005, float(self.softness))
        if self.opening:
            edge = u * (1.0 + s) - s * 0.5
            mask = np.clip((edge - norm) / s, 0.0, 1.0)
        else:
            edge = (1.0 - u) * (1.0 + s) - s * 0.5
            mask = np.clip((norm - edge) / s, 0.0, 1.0)
        return _blend_mask(frame_a, frame_b, mask)


@register_transition("iris_open", category="wipes", description="Cinema iris opening reveal.")
def iris_open(duration: float = 0.65) -> IrisWipe:
    return IrisWipe(duration=duration, opening=True)


@register_transition("iris_close", category="wipes", description="Cinema iris closing reveal.")
def iris_close(duration: float = 0.65) -> IrisWipe:
    return IrisWipe(duration=duration, opening=False)


@register_transition("wedge_wipe", category="wipes", description="Symmetric dual-wedge center wipe.")
@dataclass(frozen=True)
class WedgeWipe:
    duration: float = 0.6
    softness: float = 0.03
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        w, h = frame_a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        ang = np.abs(np.arctan2(xs, -ys)) / np.pi  # 0 top -> 1 bottom
        s = max(0.005, float(self.softness))
        edge = u * (1.0 + s) - s * 0.5
        mask = np.clip((edge - ang) / s, 0.0, 1.0)
        return _blend_mask(frame_a, frame_b, mask)
