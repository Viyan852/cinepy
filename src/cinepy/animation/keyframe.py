"""Keyframes and property tracks supporting numbers, tuples, and hex colors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Generic, List, TypeVar

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.styles.color import lerp_color, parse_color

T = TypeVar("T")


def _is_color_string(value: Any) -> bool:
    return isinstance(value, str) and value.strip().startswith("#")


def interpolate_value(a: Any, b: Any, u: float) -> Any:
    """Interpolate between two numbers, numeric tuples/lists, or hex colors."""
    if _is_color_string(a) or _is_color_string(b):
        return lerp_color(a, b, u)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return float(a) + (float(b) - float(a)) * u
    if isinstance(a, (tuple, list)) and isinstance(b, (tuple, list)) and len(a) == len(b):
        interp = [float(x) + (float(y) - float(x)) * u for x, y in zip(a, b)]
        return tuple(interp) if isinstance(a, tuple) else interp
    # Step interpolation fallback for discrete values (strings, bools, objects)
    return a if u < 1.0 else b


@dataclass(frozen=True)
class Keyframe(Generic[T]):
    """A single keyframe at time ``t`` (seconds) with transition easing into this keyframe."""

    t: float
    value: T
    easing: EasingSpec = "linear"


class PropertyTrack(Generic[T]):
    """Sorted list of keyframes evaluated deterministically at any time ``t``."""

    def __init__(self, default: T) -> None:
        self.default: T = default
        self.keyframes: List[Keyframe[T]] = []
        self._expression: Callable[[float], T] | None = None

    def set_constant(self, value: T) -> "PropertyTrack[T]":
        self.default = value
        self.keyframes.clear()
        self._expression = None
        return self

    def bind(self, fn: Callable[[float], T]) -> "PropertyTrack[T]":
        """Bind a pure time function ``f(t) -> value`` to drive this property."""
        self._expression = fn
        return self

    def add_keyframe(self, t: float, value: T, *, easing: EasingSpec = "ease_out_cubic") -> "PropertyTrack[T]":
        """Insert or replace a keyframe at timestamp ``t``."""
        t_val = float(t)
        self.keyframes = [kf for kf in self.keyframes if abs(kf.t - t_val) > 1e-6]
        self.keyframes.append(Keyframe(t=t_val, value=value, easing=easing))
        self.keyframes.sort(key=lambda kf: kf.t)
        return self

    def animate(
        self,
        start_t: float,
        end_t: float,
        from_value: T,
        to_value: T,
        *,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "PropertyTrack[T]":
        """Convenience helper to add start and end keyframes."""
        self.add_keyframe(start_t, from_value, easing="linear")
        self.add_keyframe(end_t, to_value, easing=easing)
        return self

    def value_at(self, t: float) -> T:
        """Evaluate the property value at local time ``t``."""
        if self._expression is not None:
            return self._expression(float(t))
        if not self.keyframes:
            return self.default
        if t <= self.keyframes[0].t:
            return self.keyframes[0].value
        if t >= self.keyframes[-1].t:
            return self.keyframes[-1].value

        for i in range(len(self.keyframes) - 1):
            k0 = self.keyframes[i]
            k1 = self.keyframes[i + 1]
            if k0.t <= t <= k1.t:
                span = k1.t - k0.t
                if span <= 1e-9:
                    return k1.value
                raw_u = (t - k0.t) / span
                ease_fn = resolve_easing(k1.easing)
                u = ease_fn(raw_u)
                return interpolate_value(k0.value, k1.value, u)

        return self.keyframes[-1].value

    def is_animated(self) -> bool:
        return self._expression is not None or len(self.keyframes) > 0


def parse_color_track_value(value: Any) -> tuple[int, int, int, int]:
    """Normalize a color track evaluation result to RGBA."""
    if isinstance(value, tuple) and len(value) == 4:
        return tuple(int(max(0, min(255, round(c)))) for c in value)  # type: ignore[return-value]
    return parse_color(value)
