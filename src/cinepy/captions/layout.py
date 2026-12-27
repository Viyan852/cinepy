"""Caption line balancing, max-character wrapping, and mobile-safe placement."""

from __future__ import annotations

from typing import List, Sequence, Tuple

from cinepy.captions.models import CaptionWord
from cinepy.core.transform import SafeZone


def balance_lines(
    words: Sequence[CaptionWord],
    *,
    max_chars_per_line: int = 24,
    max_lines: int = 2,
) -> List[List[CaptionWord]]:
    """Split words into visually balanced lines respecting ``max_chars_per_line``."""
    if not words:
        return []
    total_chars = sum(len(w.text) for w in words) + max(0, len(words) - 1)
    if total_chars <= max_chars_per_line or len(words) == 1 or max_lines <= 1:
        return [list(words)]

    # Optimal 2-line split minimizing length imbalance
    if max_lines == 2:
        best_idx = max(1, len(words) // 2)
        best_score = float("inf")
        for i in range(1, len(words)):
            left_len = sum(len(w.text) for w in words[:i]) + (i - 1)
            right_len = sum(len(w.text) for w in words[i:]) + (len(words) - i - 1)
            penalty = 0.0
            if left_len > max_chars_per_line:
                penalty += (left_len - max_chars_per_line) * 4.0
            if right_len > max_chars_per_line:
                penalty += (right_len - max_chars_per_line) * 4.0
            score = abs(left_len - right_len) + penalty
            if score < best_score:
                best_score = score
                best_idx = i
        return [list(words[:best_idx]), list(words[best_idx:])]

    # Greedy fill for 3+ lines
    lines: List[List[CaptionWord]] = []
    current: List[CaptionWord] = []
    length = 0
    for w in words:
        wlen = len(w.text)
        added = wlen if not current else wlen + 1
        if current and length + added > max_chars_per_line and len(lines) < max_lines - 1:
            lines.append(current)
            current = [w]
            length = wlen
        else:
            current.append(w)
            length += added
    if current:
        lines.append(current)
    return lines


def caption_position(
    width: int,
    height: int,
    *,
    position: str = "bottom",
    mobile_safe: bool = True,
) -> Tuple[float, float]:
    """Compute safe anchor ``(cx, cy)`` for caption placement."""
    zone = SafeZone.social_vertical(width, height) if mobile_safe else SafeZone.from_ratio(width, height)
    left, top, right, bottom = zone.bounds(width, height)
    cx = (left + right) / 2.0
    pos = position.strip().lower()
    if pos == "top":
        return (cx, top + (bottom - top) * 0.14)
    if pos == "center":
        return (cx, (top + bottom) / 2.0)
    return (cx, bottom - (bottom - top) * 0.12)
