"""Geometric shape, blind, slice, and shutter transitions (12 transitions)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.transitions.basic import _prep
from cinepy.transitions.registry import register_transition
from cinepy.transitions.wipes import _blend_mask


@dataclass(frozen=True)
class ShapeMaskTransition:
    duration: float = 0.6
    shape: str = "circle"  # circle, rect, diamond
    opening: bool = True
    softness: float = 0.04
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        w, h = frame_a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        if self.shape == "circle":
            norm = np.sqrt(xs * xs + ys * ys) / 1.42
        elif self.shape == "rect":
            norm = np.maximum(np.abs(xs), np.abs(ys))
        else:
            norm = (np.abs(xs) + np.abs(ys)) * 0.5
        s = max(0.005, float(self.softness))
        if self.opening:
            edge = u * (1.0 + s) - s * 0.5
            mask = np.clip((edge - norm) / s, 0.0, 1.0)
        else:
            edge = (1.0 - u) * (1.0 + s) - s * 0.5
            mask = np.clip((norm - edge) / s, 0.0, 1.0)
        return _blend_mask(frame_a, frame_b, mask)


@register_transition("circle_open", category="shapes", description="Expanding circle mask reveal.")
def circle_open(duration: float = 0.6) -> ShapeMaskTransition:
    return ShapeMaskTransition(duration=duration, shape="circle", opening=True)


@register_transition("circle_close", category="shapes", description="Collapsing circle mask reveal.")
def circle_close(duration: float = 0.6) -> ShapeMaskTransition:
    return ShapeMaskTransition(duration=duration, shape="circle", opening=False)


@register_transition("rect_open", category="shapes", description="Expanding rectangle frame reveal.")
def rect_open(duration: float = 0.6) -> ShapeMaskTransition:
    return ShapeMaskTransition(duration=duration, shape="rect", opening=True)


@register_transition("rect_close", category="shapes", description="Shrinking rectangle frame reveal.")
def rect_close(duration: float = 0.6) -> ShapeMaskTransition:
    return ShapeMaskTransition(duration=duration, shape="rect", opening=False)


@register_transition("diamond_open", category="shapes", description="Expanding diamond matte reveal.")
def diamond_open(duration: float = 0.6) -> ShapeMaskTransition:
    return ShapeMaskTransition(duration=duration, shape="diamond", opening=True)


@register_transition("diamond_close", category="shapes", description="Closing diamond matte reveal.")
def diamond_close(duration: float = 0.6) -> ShapeMaskTransition:
    return ShapeMaskTransition(duration=duration, shape="diamond", opening=False)


@dataclass(frozen=True)
class BlindsTransition:
    duration: float = 0.65
    axis: str = "horizontal"
    count: int = 8
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        w, h = frame_a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        n = max(2, int(self.count))
        if self.axis == "horizontal":
            pos = (np.linspace(0.0, n, h, endpoint=False, dtype=np.float32) % 1.0)[:, None]
            mask = np.broadcast_to((pos < u).astype(np.float32), (h, w))
        else:
            pos = (np.linspace(0.0, n, w, endpoint=False, dtype=np.float32) % 1.0)[None, :]
            mask = np.broadcast_to((pos < u).astype(np.float32), (h, w))
        return _blend_mask(frame_a, frame_b, mask)


@register_transition("blinds_h", category="shapes", description="Horizontal venetian blinds transition.")
def blinds_h(duration: float = 0.65, count: int = 8) -> BlindsTransition:
    return BlindsTransition(duration=duration, axis="horizontal", count=count)


@register_transition("blinds_v", category="shapes", description="Vertical venetian blinds transition.")
def blinds_v(duration: float = 0.65, count: int = 10) -> BlindsTransition:
    return BlindsTransition(duration=duration, axis="vertical", count=count)


@dataclass(frozen=True)
class SliceTransition:
    duration: float = 0.6
    axis: str = "horizontal"
    slices: int = 6
    easing: EasingSpec = "ease_in_out_expo"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        w, h = a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        canvas.alpha_composite(a)
        n = max(2, int(self.slices))
        if self.axis == "horizontal":
            sh = max(1, h // n)
            for i in range(n):
                y0 = i * sh
                y1 = h if i == n - 1 else (i + 1) * sh
                strip = b.crop((0, y0, w, y1))
                direction = -1 if i % 2 == 0 else 1
                dx = int(round(direction * (1.0 - u) * w))
                canvas.alpha_composite(strip, (dx, y0))
        else:
            sw = max(1, w // n)
            for i in range(n):
                x0 = i * sw
                x1 = w if i == n - 1 else (i + 1) * sw
                strip = b.crop((x0, 0, x1, h))
                direction = -1 if i % 2 == 0 else 1
                dy = int(round(direction * (1.0 - u) * h))
                canvas.alpha_composite(strip, (x0, dy))
        return canvas


@register_transition("slice_h", category="shapes", description="Alternating horizontal slice slide-in.")
def slice_h(duration: float = 0.6, slices: int = 6) -> SliceTransition:
    return SliceTransition(duration=duration, axis="horizontal", slices=slices)


@register_transition("slice_v", category="shapes", description="Alternating vertical slice slide-in.")
def slice_v(duration: float = 0.6, slices: int = 6) -> SliceTransition:
    return SliceTransition(duration=duration, axis="vertical", slices=slices)


@dataclass(frozen=True)
class ShutterTransition:
    duration: float = 0.55
    axis: str = "horizontal"
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        w, h = frame_a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        if self.axis == "horizontal":
            dist = np.abs(np.linspace(-1.0, 1.0, h, dtype=np.float32))[:, None]
        else:
            dist = np.abs(np.linspace(-1.0, 1.0, w, dtype=np.float32))[None, :]
        mask = np.broadcast_to((dist <= u).astype(np.float32), (h, w))
        return _blend_mask(frame_a, frame_b, mask)


@register_transition("shutter_h", category="shapes", description="Center-out horizontal cinema shutter.")
def shutter_h(duration: float = 0.55) -> ShutterTransition:
    return ShutterTransition(duration=duration, axis="horizontal")


@register_transition("shutter_v", category="shapes", description="Center-out vertical barn-door shutter.")
def shutter_v(duration: float = 0.55) -> ShutterTransition:
    return ShutterTransition(duration=duration, axis="vertical")
