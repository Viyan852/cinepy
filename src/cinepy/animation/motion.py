"""High-level motion helpers: stagger, typewriter, shake, float, pulse."""

from __future__ import annotations

import math
from typing import Callable, Iterable, List, TypeVar

T = TypeVar("T")


def typewriter_text(text: str, progress: float) -> str:
    """Return the visible prefix of ``text`` for normalized ``progress`` in [0, 1]."""
    p = max(0.0, min(1.0, float(progress)))
    if not text:
        return ""
    count = int(round(len(text) * p))
    return text[:count]


def float_offset(t: float, *, amplitude: float = 10.0, frequency: float = 0.6, phase: float = 0.0) -> float:
    """Smooth sinusoidal vertical bob offset."""
    return math.sin(2.0 * math.pi * frequency * t + phase) * amplitude


def pulse_scale(t: float, *, min_scale: float = 1.0, max_scale: float = 1.08, frequency: float = 1.2) -> float:
    """Smooth periodic scale pulse."""
    wave = (math.sin(2.0 * math.pi * frequency * t) + 1.0) * 0.5
    return min_scale + (max_scale - min_scale) * wave


def shake_offset(
    t: float,
    *,
    amplitude: float = 8.0,
    frequency: float = 28.0,
    decay: float = 0.0,
    seed: int = 7,
) -> tuple[float, float]:
    """Deterministic pseudo-random camera/clip shake offset ``(dx, dy)``."""
    env = math.exp(-decay * max(0.0, t)) if decay > 0 else 1.0
    dx = math.sin(t * frequency + seed * 1.7) * math.cos(t * frequency * 0.43 + seed) * amplitude * env
    dy = math.cos(t * frequency * 1.13 + seed * 2.3) * math.sin(t * frequency * 0.61) * amplitude * env
    return (dx, dy)


def stagger_times(count: int, *, start: float = 0.0, step: float = 0.12) -> List[float]:
    """Compute staggered start timestamps for ``count`` elements."""
    return [start + i * step for i in range(max(0, int(count)))]


def apply_stagger(items: Iterable[T], fn: Callable[[T, float, int], None], *, start: float = 0.0, step: float = 0.12) -> None:
    """Invoke ``fn(item, start_time, index)`` for each item with staggered delays."""
    for idx, item in enumerate(items):
        fn(item, start + idx * step, idx)
