"""Camera FX transitions: whip pan, spin zoom, zoom blur, dolly crash, shake cut (8 transitions)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.effects.base import EffectContext
from cinepy.effects.filters import DirectionalBlur
from cinepy.transitions.basic import _prep
from cinepy.transitions.registry import register_transition


def _zoom_crop(img: Image.Image, factor: float) -> Image.Image:
    w, h = img.size
    if factor <= 1.002:
        return img
    nw = max(1, int(round(w * factor)))
    nh = max(1, int(round(h * factor)))
    scaled = img.resize((nw, nh), Image.Resampling.BILINEAR)
    return scaled.crop(((nw - w) // 2, (nh - h) // 2, (nw - w) // 2 + w, (nh - h) // 2 + h))


@dataclass(frozen=True)
class WhipPan:
    duration: float = 0.45
    direction: str = "left"
    blur_radius: float = 28.0
    easing: EasingSpec = "ease_in_out_expo"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        w, h = a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        peak = 1.0 - abs(2.0 * u - 1.0)
        d = self.direction.lower()
        dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(d, (-1, 0))
        angle = 0.0 if dx != 0 else 90.0

        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        ax, ay = int(round(dx * u * w)), int(round(dy * u * h))
        bx, by = ax - dx * w, ay - dy * h
        canvas.alpha_composite(a, (ax, ay))
        canvas.alpha_composite(b, (bx, by))

        r = peak * float(self.blur_radius)
        if r > 0.6:
            ctx = EffectContext(time=u, frame_index=0, fps=30.0, width=w, height=h)
            canvas = DirectionalBlur(radius=r, angle_deg=angle, samples=17).apply(canvas, ctx)
        return canvas


@register_transition("whip_left", category="camera_fx", description="High-energy whip pan left with motion blur.")
def whip_left(duration: float = 0.45) -> WhipPan:
    return WhipPan(duration=duration, direction="left")


@register_transition("whip_right", category="camera_fx", description="High-energy whip pan right with motion blur.")
def whip_right(duration: float = 0.45) -> WhipPan:
    return WhipPan(duration=duration, direction="right")


@register_transition("whip_up", category="camera_fx", description="Vertical whip tilt upward with motion blur.")
def whip_up(duration: float = 0.45) -> WhipPan:
    return WhipPan(duration=duration, direction="up")


@register_transition("whip_down", category="camera_fx", description="Vertical whip tilt downward with motion blur.")
def whip_down(duration: float = 0.45) -> WhipPan:
    return WhipPan(duration=duration, direction="down")


@register_transition("zoom_blur", category="camera_fx", description="Dynamic zoom-in blur dissolve.")
@dataclass(frozen=True)
class ZoomBlur:
    duration: float = 0.5
    max_zoom: float = 1.35
    max_blur: float = 10.0
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        peak = 1.0 - abs(2.0 * u - 1.0)
        blur_r = peak * float(self.max_blur)
        za = _zoom_crop(a, 1.0 + (self.max_zoom - 1.0) * u)
        zb = _zoom_crop(b, 1.0 + (self.max_zoom - 1.0) * (1.0 - u))
        if blur_r > 0.25:
            za = za.filter(ImageFilter.GaussianBlur(radius=blur_r))
            zb = zb.filter(ImageFilter.GaussianBlur(radius=blur_r))
        return Image.blend(za, zb, u)


@register_transition("spin_zoom", category="camera_fx", description="Rotating camera spin-zoom transition.")
@dataclass(frozen=True)
class SpinZoom:
    duration: float = 0.55
    degrees: float = 90.0
    max_zoom: float = 1.4
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        peak = 1.0 - abs(2.0 * u - 1.0)
        a_rot = _zoom_crop(a, 1.0 + (self.max_zoom - 1.0) * u).rotate(-self.degrees * u, resample=Image.Resampling.BILINEAR)
        b_rot = _zoom_crop(b, 1.0 + (self.max_zoom - 1.0) * (1.0 - u)).rotate(
            self.degrees * (1.0 - u), resample=Image.Resampling.BILINEAR
        )
        out = Image.blend(a_rot, b_rot, u)
        if peak > 0.1:
            out = out.filter(ImageFilter.GaussianBlur(radius=peak * 5.0))
        return out


@register_transition("dolly_crash", category="camera_fx", description="Aggressive crash-zoom punch cut.")
@dataclass(frozen=True)
class DollyCrash:
    duration: float = 0.4
    max_zoom: float = 2.0

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        u = max(0.0, min(1.0, float(progress)))
        if u < 0.5:
            z = 1.0 + (self.max_zoom - 1.0) * ((u * 2.0) ** 3)
            out = _zoom_crop(a, z)
            return out.filter(ImageFilter.GaussianBlur(radius=(u * 2.0) * 8.0))
        v = (u - 0.5) * 2.0
        z = 1.0 + (self.max_zoom - 1.0) * ((1.0 - v) ** 3)
        out = _zoom_crop(b, z)
        return out.filter(ImageFilter.GaussianBlur(radius=(1.0 - v) * 8.0))


@register_transition("shake_cut", category="camera_fx", description="Impact camera shake cut.")
@dataclass(frozen=True)
class ShakeCut:
    duration: float = 0.4
    amplitude: float = 28.0

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        u = max(0.0, min(1.0, float(progress)))
        peak = 1.0 - abs(2.0 * u - 1.0)
        dx = int(round(math.sin(u * 42.0) * self.amplitude * peak))
        dy = int(round(math.cos(u * 31.0) * self.amplitude * 0.6 * peak))
        src = Image.blend(a, b, u)
        arr = np.asarray(src, dtype=np.uint8)
        shifted = np.roll(np.roll(arr, dy, axis=0), dx, axis=1)
        return Image.fromarray(shifted, mode="RGBA")
