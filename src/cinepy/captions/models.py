"""Caption data models and SRT/WebVTT parser & exporter."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Union

from cinepy.core.time import format_srt_time, format_vtt_time, parse_time
from cinepy.exceptions import CaptionError


@dataclass(frozen=True)
class CaptionWord:
    """A single timed word inside a caption segment."""

    text: str
    start: float
    end: float
    emphasis: bool = False

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise CaptionError(
                f"CaptionWord {self.text!r} has end ({self.end}) before start ({self.start})."
            )

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    def is_active(self, t: float) -> bool:
        return self.start - 1e-9 <= t < self.end - 1e-9


@dataclass
class CaptionSegment:
    """A timed caption cue composed of word-level timings."""

    words: List[CaptionWord] = field(default_factory=list)
    start: float = 0.0
    end: float = 0.0

    def __post_init__(self) -> None:
        if self.words and self.start == 0.0 and self.end == 0.0:
            self.start = self.words[0].start
            self.end = self.words[-1].end

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)

    def is_active(self, t: float) -> bool:
        return self.start - 1e-9 <= t < self.end - 1e-9

    @classmethod
    def from_text(cls, text: str, start: float, end: float) -> "CaptionSegment":
        """Create a segment by distributing word durations proportionally by character length."""
        tokens = text.split()
        if not tokens:
            return cls(words=[], start=float(start), end=float(end))
        s = float(start)
        e = max(s, float(end))
        total_dur = e - s
        weights = [max(1, len(tok)) for tok in tokens]
        total_w = float(sum(weights))

        words: List[CaptionWord] = []
        cursor = s
        for i, (tok, w) in enumerate(zip(tokens, weights)):
            w_end = e if i == len(tokens) - 1 else cursor + total_dur * (w / total_w)
            words.append(CaptionWord(text=tok, start=cursor, end=w_end))
            cursor = w_end
        return cls(words=words, start=s, end=e)


_TIME_ARROW_RE = re.compile(
    r"^\s*(?P<start>[\d:,.]+)\s*-->\s*(?P<end>[\d:,.]+)(?:\s.*)?$"
)


def _strip_tags(text: str) -> str:
    return re.sub(r"<[^>]+>", "", text).strip()


def parse_srt(content: str) -> List[CaptionSegment]:
    """Parse an SRT subtitle string into ``CaptionSegment`` objects."""
    blocks = re.split(r"\r?\n\s*\r?\n", content.strip())
    segments: List[CaptionSegment] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue
        idx = 0
        if lines[0].isdigit() and len(lines) >= 2:
            idx = 1
        match = _TIME_ARROW_RE.match(lines[idx])
        if not match:
            continue
        start = parse_time(match.group("start").replace(",", "."))
        end = parse_time(match.group("end").replace(",", "."))
        text = " ".join(_strip_tags(ln) for ln in lines[idx + 1 :])
        if text:
            segments.append(CaptionSegment.from_text(text, start, end))
    return segments


def export_srt(segments: Sequence[CaptionSegment]) -> str:
    """Export caption segments to SRT format."""
    out: List[str] = []
    for idx, seg in enumerate(segments, start=1):
        out.append(str(idx))
        out.append(f"{format_srt_time(seg.start)} --> {format_srt_time(seg.end)}")
        out.append(seg.text)
        out.append("")
    return "\n".join(out).rstrip() + ("\n" if out else "")


def parse_vtt(content: str) -> List[CaptionSegment]:
    """Parse a WebVTT subtitle string into ``CaptionSegment`` objects."""
    cleaned = content.lstrip("\ufeff").strip()
    if cleaned.startswith("WEBVTT"):
        parts = re.split(r"\r?\n\s*\r?\n", cleaned, maxsplit=1)
        cleaned = parts[1] if len(parts) > 1 else ""
    if not cleaned:
        return []
    return parse_srt(cleaned)


def export_vtt(segments: Sequence[CaptionSegment]) -> str:
    """Export caption segments to WebVTT format."""
    lines = ["WEBVTT", ""]
    for seg in segments:
        lines.append(f"{format_vtt_time(seg.start)} --> {format_vtt_time(seg.end)}")
        lines.append(seg.text)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def load_captions(path: Union[str, Path]) -> List[CaptionSegment]:
    """Load captions from an ``.srt`` or ``.vtt`` file."""
    p = Path(path)
    if not p.exists():
        raise CaptionError(
            f"Caption file not found: {p}",
            hint="Verify the SRT or VTT file path.",
        )
    text = p.read_text(encoding="utf-8-sig")
    ext = p.suffix.lower()
    if ext == ".vtt":
        return parse_vtt(text)
    if ext == ".srt":
        return parse_srt(text)
    raise CaptionError(
        f"Unsupported caption format: {p.suffix!r}.",
        hint="Use a .srt or .vtt file.",
    )


def save_captions(segments: Iterable[CaptionSegment], path: Union[str, Path]) -> Path:
    """Save caption segments to an ``.srt`` or ``.vtt`` file."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    seg_list = list(segments)
    ext = p.suffix.lower()
    if ext == ".vtt":
        p.write_text(export_vtt(seg_list), encoding="utf-8")
    elif ext == ".srt":
        p.write_text(export_srt(seg_list), encoding="utf-8")
    else:
        raise CaptionError(
            f"Unsupported caption output extension: {p.suffix!r}.",
            hint="Use .srt or .vtt.",
        )
    return p


def chunk_words_into_segments(
    words: Sequence[CaptionWord],
    *,
    max_words: int = 5,
    max_chars: int = 28,
    max_gap: float = 0.6,
) -> List[CaptionSegment]:
    """Group a flat list of timed words into punchy short-form caption segments."""
    if not words:
        return []
    segments: List[CaptionSegment] = []
    bucket: List[CaptionWord] = []
    chars = 0

    for word in words:
        wlen = len(word.text)
        gap = (word.start - bucket[-1].end) if bucket else 0.0
        exceeds = (
            bucket
            and (
                len(bucket) >= max_words
                or chars + 1 + wlen > max_chars
                or gap > max_gap
            )
        )
        if exceeds:
            segments.append(CaptionSegment(words=bucket, start=bucket[0].start, end=bucket[-1].end))
            bucket = []
            chars = 0
        bucket.append(word)
        chars = chars + wlen if len(bucket) == 1 else chars + 1 + wlen

    if bucket:
        segments.append(CaptionSegment(words=bucket, start=bucket[0].start, end=bucket[-1].end))
    return segments
