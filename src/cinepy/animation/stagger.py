"""Cascade/wave stagger timing helpers for words, characters, and clip lists."""

from __future__ import annotations

import math
from typing import Callable, Iterable, List, TypeVar

T = TypeVar("T")


def stagger_times(
    count: int,
    *,
    start: float = 0.0,
    step: float = 0.08,
    pattern: str = "linear",  # linear, reverse, center, wave
) -> List[float]:
    """Compute staggered start timestamps for ``count`` elements."""
    n = max(0, int(count))
    if n == 0:
        return []
    pat = pattern.strip().lower()
    if pat == "reverse":
        return [start + (n - 1 - i) * step for i in range(n)]
    if pat == "center":
        mid = (n - 1) / 2.0
        return [start + abs(i - mid) * step for i in range(n)]
    if pat == "wave":
        return [start + (0.5 + 0.5 * math.sin(i * 0.9)) * step * n * 0.35 for i in range(n)]
    return [start + i * step for i in range(n)]


def cascade(
    items: Iterable[T],
    fn: Callable[[T, float, int], None],
    *,
    start: float = 0.0,
    step: float = 0.08,
    pattern: str = "linear",
) -> None:
    """Invoke ``fn(item, delay, index)`` for each item using a stagger pattern."""
    seq = list(items)
    delays = stagger_times(len(seq), start=start, step=step, pattern=pattern)
    for idx, (item, delay) in enumerate(zip(seq, delays)):
        fn(item, delay, idx)
