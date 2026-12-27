"""Frame-accurate timecode parsing, formatting, and frame conversion."""

from __future__ import annotations

import math
import re
from typing import Union

from cinepy.exceptions import TimecodeError

TimeLike = Union[int, float, str]

_TIMECODE_RE = re.compile(
    r"^(?:(?P<hours>\d+):)?(?P<minutes>\d{1,2}):(?P<seconds>\d{1,2})(?:[.,](?P<frac>\d+))?$"
)
_SUFFIX_RE = re.compile(r"^(?P<value>\d+(?:\.\d+)?)(?P<unit>ms|s|m|h|f)$", re.IGNORECASE)
_PLAIN_NUM_RE = re.compile(r"^(?P<value>\d+(?:\.\d+)?)$")


def parse_time(value: TimeLike, fps: float = 30.0) -> float:
    """Parse a float/int seconds value or timecode string into seconds.

    Supported string formats:
    - ``"00:01:23.5"`` / ``"01:23,500"`` / ``"1:05"`` (HH:MM:SS.fff or MM:SS.fff)
    - ``"2.5s"``, ``"500ms"``, ``"1.5m"``, ``"1h"``, ``"45f"`` (frame count using ``fps``)
    - ``"3.25"`` (plain numeric seconds)
    """
    if isinstance(value, bool):
        raise TimecodeError(f"Boolean is not a valid time value: {value!r}.")
    if isinstance(value, (int, float)):
        result = float(value)
        if not math.isfinite(result):
            raise TimecodeError(f"Time value must be finite, got {value!r}.")
        if result < 0:
            raise TimecodeError(
                f"Time value cannot be negative, got {value!r}.",
                hint="Use a non-negative duration or timestamp.",
            )
        return result
    if not isinstance(value, str):
        raise TimecodeError(
            f"Unsupported time value type: {type(value).__name__}.",
            hint="Pass seconds (float/int) or a timecode string like '00:01:23.5'.",
        )

    raw = value.strip()
    if not raw:
        raise TimecodeError("Timecode string cannot be empty.")

    match = _TIMECODE_RE.match(raw)
    if match:
        hours = int(match.group("hours") or 0)
        minutes = int(match.group("minutes"))
        seconds = int(match.group("seconds"))
        frac_str = match.group("frac") or "0"
        frac = float(f"0.{frac_str}")
        if minutes >= 60 and match.group("hours") is not None:
            raise TimecodeError(
                f"Invalid minutes value in timecode {raw!r}.",
                hint="Minutes must be between 00 and 59 when hours are specified.",
            )
        if seconds >= 60:
            raise TimecodeError(
                f"Invalid seconds value in timecode {raw!r}.",
                hint="Seconds must be between 00 and 59.",
            )
        return hours * 3600.0 + minutes * 60.0 + seconds + frac

    suffix = _SUFFIX_RE.match(raw)
    if suffix:
        num = float(suffix.group("value"))
        unit = suffix.group("unit").lower()
        if unit == "ms":
            return num / 1000.0
        if unit == "s":
            return num
        if unit == "m":
            return num * 60.0
        if unit == "h":
            return num * 3600.0
        if unit == "f":
            if fps <= 0:
                raise TimecodeError("fps must be positive to parse frame timecodes.")
            return num / fps

    plain = _PLAIN_NUM_RE.match(raw)
    if plain:
        return float(plain.group("value"))

    raise TimecodeError(
        f"Could not parse timecode: {value!r}.",
        hint="Use formats like '00:01:23.5', '1:30', '2.5s', '500ms', '45f', or numeric seconds.",
    )


def format_timecode(seconds: float, *, include_hours: bool = True, sep: str = ".") -> str:
    """Format seconds into ``HH:MM:SS.mmm`` (or ``MM:SS.mmm``)."""
    clamped = max(0.0, float(seconds))
    total_ms = int(round(clamped * 1000.0))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    if include_hours or h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"
    return f"{m:02d}:{s:02d}{sep}{ms:03d}"


def format_srt_time(seconds: float) -> str:
    """Format seconds for SRT subtitles (``HH:MM:SS,mmm``)."""
    return format_timecode(seconds, include_hours=True, sep=",")


def format_vtt_time(seconds: float) -> str:
    """Format seconds for WebVTT subtitles (``HH:MM:SS.mmm``)."""
    return format_timecode(seconds, include_hours=True, sep=".")


def seconds_to_frame(seconds: float, fps: float, *, rounding: str = "nearest") -> int:
    """Convert a timestamp in seconds to a zero-based integer frame index."""
    if fps <= 0:
        raise TimecodeError(f"fps must be positive, got {fps!r}.")
    raw = max(0.0, float(seconds)) * fps
    if rounding == "floor":
        return int(math.floor(raw + 1e-9))
    if rounding == "ceil":
        return int(math.ceil(raw - 1e-9))
    return int(round(raw))


def frame_to_seconds(frame: int, fps: float) -> float:
    """Convert a zero-based integer frame index to seconds."""
    if fps <= 0:
        raise TimecodeError(f"fps must be positive, got {fps!r}.")
    return max(0, int(frame)) / float(fps)


def frame_count(duration: float, fps: float) -> int:
    """Return total frame count for a duration at ``fps``."""
    if fps <= 0:
        raise TimecodeError(f"fps must be positive, got {fps!r}.")
    if duration <= 0:
        return 0
    return max(1, int(round(duration * fps)))
