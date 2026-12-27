"""Full easing curve suite including cubic-bezier solver."""

from __future__ import annotations

import math
from typing import Callable, Dict, Union

EasingFunc = Callable[[float], float]
EasingSpec = Union[str, EasingFunc]


def _clamp01(t: float) -> float:
    return max(0.0, min(1.0, float(t)))


def linear(t: float) -> float:
    return _clamp01(t)


def ease_in_quad(t: float) -> float:
    t = _clamp01(t)
    return t * t


def ease_out_quad(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) * (1.0 - t)


def ease_in_out_quad(t: float) -> float:
    t = _clamp01(t)
    return 2.0 * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


def ease_in_cubic(t: float) -> float:
    t = _clamp01(t)
    return t * t * t


def ease_out_cubic(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = _clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_in_quart(t: float) -> float:
    t = _clamp01(t)
    return t ** 4


def ease_out_quart(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 4


def ease_in_out_quart(t: float) -> float:
    t = _clamp01(t)
    return 8.0 * (t ** 4) if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 4) / 2.0


def ease_in_quint(t: float) -> float:
    t = _clamp01(t)
    return t ** 5


def ease_out_quint(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - (1.0 - t) ** 5


def ease_in_out_quint(t: float) -> float:
    t = _clamp01(t)
    return 16.0 * (t ** 5) if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 5) / 2.0


def ease_in_sine(t: float) -> float:
    t = _clamp01(t)
    return 1.0 - math.cos((t * math.pi) / 2.0)


def ease_out_sine(t: float) -> float:
    t = _clamp01(t)
    return math.sin((t * math.pi) / 2.0)


def ease_in_out_sine(t: float) -> float:
    t = _clamp01(t)
    return -(math.cos(math.pi * t) - 1.0) / 2.0


def ease_in_expo(t: float) -> float:
    t = _clamp01(t)
    return 0.0 if t == 0.0 else 2.0 ** (10.0 * t - 10.0)


def ease_out_expo(t: float) -> float:
    t = _clamp01(t)
    return 1.0 if t == 1.0 else 1.0 - 2.0 ** (-10.0 * t)


def ease_in_out_expo(t: float) -> float:
    t = _clamp01(t)
    if t in (0.0, 1.0):
        return t
    if t < 0.5:
        return (2.0 ** (20.0 * t - 10.0)) / 2.0
    return (2.0 - 2.0 ** (-20.0 * t + 10.0)) / 2.0


def ease_in_back(t: float, overshoot: float = 1.70158) -> float:
    t = _clamp01(t)
    c3 = overshoot + 1.0
    return c3 * t * t * t - overshoot * t * t


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    t = _clamp01(t)
    c3 = overshoot + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + overshoot * ((t - 1.0) ** 2)


def ease_in_out_back(t: float, overshoot: float = 1.70158) -> float:
    t = _clamp01(t)
    c2 = overshoot * 1.525
    if t < 0.5:
        return (((2.0 * t) ** 2) * ((c2 + 1.0) * 2.0 * t - c2)) / 2.0
    return (((2.0 * t - 2.0) ** 2) * ((c2 + 1.0) * (2.0 * t - 2.0) + c2) + 2.0) / 2.0


def ease_in_elastic(t: float) -> float:
    t = _clamp01(t)
    if t in (0.0, 1.0):
        return t
    c4 = (2.0 * math.pi) / 3.0
    return -(2.0 ** (10.0 * t - 10.0)) * math.sin((t * 10.0 - 10.75) * c4)


def ease_out_elastic(t: float) -> float:
    t = _clamp01(t)
    if t in (0.0, 1.0):
        return t
    c4 = (2.0 * math.pi) / 3.0
    return (2.0 ** (-10.0 * t)) * math.sin((t * 10.0 - 0.75) * c4) + 1.0


def ease_in_out_elastic(t: float) -> float:
    t = _clamp01(t)
    if t in (0.0, 1.0):
        return t
    c5 = (2.0 * math.pi) / 4.5
    if t < 0.5:
        return -(2.0 ** (20.0 * t - 10.0) * math.sin((20.0 * t - 11.125) * c5)) / 2.0
    return (2.0 ** (-20.0 * t + 10.0) * math.sin((20.0 * t - 11.125) * c5)) / 2.0 + 1.0


def ease_out_bounce(t: float) -> float:
    t = _clamp01(t)
    n1, d1 = 7.5625, 2.75
    if t < 1.0 / d1:
        return n1 * t * t
    if t < 2.0 / d1:
        t -= 1.5 / d1
        return n1 * t * t + 0.75
    if t < 2.5 / d1:
        t -= 2.25 / d1
        return n1 * t * t + 0.9375
    t -= 2.625 / d1
    return n1 * t * t + 0.984375


def ease_in_bounce(t: float) -> float:
    return 1.0 - ease_out_bounce(1.0 - _clamp01(t))


def ease_in_out_bounce(t: float) -> float:
    t = _clamp01(t)
    if t < 0.5:
        return (1.0 - ease_out_bounce(1.0 - 2.0 * t)) / 2.0
    return (1.0 + ease_out_bounce(2.0 * t - 1.0)) / 2.0


def cubic_bezier(x1: float, y1: float, x2: float, y2: float) -> EasingFunc:
    """Create a CSS-compatible cubic-bezier easing function."""
    cx = 3.0 * x1
    bx = 3.0 * (x2 - x1) - cx
    ax = 1.0 - cx - bx

    cy = 3.0 * y1
    by = 3.0 * (y2 - y1) - cy
    ay = 1.0 - cy - by

    def _sample_x(u: float) -> float:
        return ((ax * u + bx) * u + cx) * u

    def _sample_dx(u: float) -> float:
        return (3.0 * ax * u + 2.0 * bx) * u + cx

    def _sample_y(u: float) -> float:
        return ((ay * u + by) * u + cy) * u

    def _ease(t: float) -> float:
        x = _clamp01(t)
        if x in (0.0, 1.0):
            return x
        u = x
        # Newton-Raphson refinement
        for _ in range(8):
            err = _sample_x(u) - x
            if abs(err) < 1e-6:
                return _sample_y(u)
            deriv = _sample_dx(u)
            if abs(deriv) < 1e-6:
                break
            u -= err / deriv
        # Fallback bisection for flat derivatives
        lo, hi = 0.0, 1.0
        u = x
        for _ in range(20):
            err = _sample_x(u) - x
            if abs(err) < 1e-6:
                break
            if err < 0:
                lo = u
            else:
                hi = u
            u = (lo + hi) * 0.5
        return _sample_y(u)

    return _ease


EASINGS: Dict[str, EasingFunc] = {
    "linear": linear,
    "ease_in_quad": ease_in_quad,
    "ease_out_quad": ease_out_quad,
    "ease_in_out_quad": ease_in_out_quad,
    "ease_in_cubic": ease_in_cubic,
    "ease_out_cubic": ease_out_cubic,
    "ease_in_out_cubic": ease_in_out_cubic,
    "ease_in_quart": ease_in_quart,
    "ease_out_quart": ease_out_quart,
    "ease_in_out_quart": ease_in_out_quart,
    "ease_in_quint": ease_in_quint,
    "ease_out_quint": ease_out_quint,
    "ease_in_out_quint": ease_in_out_quint,
    "ease_in_sine": ease_in_sine,
    "ease_out_sine": ease_out_sine,
    "ease_in_out_sine": ease_in_out_sine,
    "ease_in_expo": ease_in_expo,
    "ease_out_expo": ease_out_expo,
    "ease_in_out_expo": ease_in_out_expo,
    "ease_in_back": ease_in_back,
    "ease_out_back": ease_out_back,
    "ease_in_out_back": ease_in_out_back,
    "ease_in_elastic": ease_in_elastic,
    "ease_out_elastic": ease_out_elastic,
    "ease_in_out_elastic": ease_in_out_elastic,
    "ease_in_bounce": ease_in_bounce,
    "ease_out_bounce": ease_out_bounce,
    "ease_in_out_bounce": ease_in_out_bounce,
}


def resolve_easing(spec: EasingSpec) -> EasingFunc:
    """Resolve an easing name or callable into an easing function."""
    if callable(spec):
        return spec
    key = spec.strip().lower().replace("-", "_")
    if key not in EASINGS:
        available = ", ".join(sorted(EASINGS))
        raise ValueError(f"Unknown easing {spec!r}. Available: {available}.")
    return EASINGS[key]
