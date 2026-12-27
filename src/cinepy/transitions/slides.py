"""Slide, push, cover, reveal, and squeeze transitions (16 transitions)."""

from __future__ import annotations

from dataclasses import dataclass

from PIL import Image

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.transitions.basic import _prep
from cinepy.transitions.registry import register_transition


@dataclass(frozen=True)
class SlidePush:
    duration: float = 0.6
    direction: str = "left"
    mode: str = "push"  # push, slide, cover, reveal
    easing: EasingSpec = "ease_in_out_expo"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        w, h = a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        d = self.direction.lower()
        dx, dy = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}.get(d, (-1, 0))

        if self.mode in ("push", "slide"):
            ax, ay = int(round(dx * u * w)), int(round(dy * u * h))
            bx, by = ax - dx * w, ay - dy * h
            canvas.alpha_composite(a, (ax, ay))
            canvas.alpha_composite(b, (bx, by))
        elif self.mode == "cover":
            bx, by = int(round(-dx * (1.0 - u) * w)), int(round(-dy * (1.0 - u) * h))
            canvas.alpha_composite(a, (0, 0))
            canvas.alpha_composite(b, (bx, by))
        else:  # reveal
            ax, ay = int(round(dx * u * w)), int(round(dy * u * h))
            canvas.alpha_composite(b, (0, 0))
            canvas.alpha_composite(a, (ax, ay))
        return canvas


@register_transition("slide_left", category="slides", description="Incoming clip slides in from right.")
def slide_left(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="left", mode="slide", easing="ease_out_cubic")


@register_transition("slide_right", category="slides", description="Incoming clip slides in from left.")
def slide_right(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="right", mode="slide", easing="ease_out_cubic")


@register_transition("slide_up", category="slides", description="Incoming clip slides upward.")
def slide_up(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="up", mode="slide", easing="ease_out_cubic")


@register_transition("slide_down", category="slides", description="Incoming clip slides downward.")
def slide_down(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="down", mode="slide", easing="ease_out_cubic")


@register_transition("push_left", category="slides", description="Expo push left transition.")
def push_left(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="left", mode="push")


@register_transition("push_right", category="slides", description="Expo push right transition.")
def push_right(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="right", mode="push")


@register_transition("push_up", category="slides", description="Expo push up transition.")
def push_up(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="up", mode="push")


@register_transition("push_down", category="slides", description="Expo push down transition.")
def push_down(duration: float = 0.6) -> SlidePush:
    return SlidePush(duration=duration, direction="down", mode="push")


@register_transition("cover_left", category="slides", description="Clip B glides over stationary A (left).")
def cover_left(duration: float = 0.55) -> SlidePush:
    return SlidePush(duration=duration, direction="left", mode="cover", easing="ease_in_out_cubic")


@register_transition("cover_right", category="slides", description="Clip B glides over stationary A (right).")
def cover_right(duration: float = 0.55) -> SlidePush:
    return SlidePush(duration=duration, direction="right", mode="cover", easing="ease_in_out_cubic")


@register_transition("cover_up", category="slides", description="Clip B glides over stationary A (up).")
def cover_up(duration: float = 0.55) -> SlidePush:
    return SlidePush(duration=duration, direction="up", mode="cover", easing="ease_in_out_cubic")


@register_transition("cover_down", category="slides", description="Clip B glides over stationary A (down).")
def cover_down(duration: float = 0.55) -> SlidePush:
    return SlidePush(duration=duration, direction="down", mode="cover", easing="ease_in_out_cubic")


@register_transition("reveal_left", category="slides", description="Clip A slides off left revealing B.")
def reveal_left(duration: float = 0.55) -> SlidePush:
    return SlidePush(duration=duration, direction="left", mode="reveal", easing="ease_in_out_cubic")


@register_transition("reveal_right", category="slides", description="Clip A slides off right revealing B.")
def reveal_right(duration: float = 0.55) -> SlidePush:
    return SlidePush(duration=duration, direction="right", mode="reveal", easing="ease_in_out_cubic")


@dataclass(frozen=True)
class SqueezeTransition:
    duration: float = 0.6
    axis: str = "horizontal"
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        w, h = a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        if self.axis == "horizontal":
            aw = max(0, int(round(w * (1.0 - u))))
            bw = w - aw
            if aw > 0:
                canvas.alpha_composite(a.resize((aw, h), Image.Resampling.BILINEAR), (0, 0))
            if bw > 0:
                canvas.alpha_composite(b.resize((bw, h), Image.Resampling.BILINEAR), (aw, 0))
        else:
            ah = max(0, int(round(h * (1.0 - u))))
            bh = h - ah
            if ah > 0:
                canvas.alpha_composite(a.resize((w, ah), Image.Resampling.BILINEAR), (0, 0))
            if bh > 0:
                canvas.alpha_composite(b.resize((w, bh), Image.Resampling.BILINEAR), (0, ah))
        return canvas


@register_transition("squeeze_h", category="slides", description="Horizontal accordion squeeze transition.")
def squeeze_h(duration: float = 0.6) -> SqueezeTransition:
    return SqueezeTransition(duration=duration, axis="horizontal")


@register_transition("squeeze_v", category="slides", description="Vertical accordion squeeze transition.")
def squeeze_v(duration: float = 0.6) -> SqueezeTransition:
    return SqueezeTransition(duration=duration, axis="vertical")
