"""Typed exception hierarchy with actionable remediation hints."""

from __future__ import annotations

from typing import Optional


class CinepyError(Exception):
    """Base exception for all cinepy errors.

    Carries an optional ``hint`` field describing how the user can resolve
    the problem without digging through low-level subprocess traces.
    """

    def __init__(self, message: str, *, hint: Optional[str] = None) -> None:
        self.message = message
        self.hint = hint
        full = f"{message}\nHint: {hint}" if hint else message
        super().__init__(full)


class DependencyError(CinepyError):
    """Raised when an optional or required dependency is missing."""


class FFmpegNotFoundError(DependencyError):
    """Raised when the ffmpeg or ffprobe executable cannot be located."""


class AssetNotFoundError(CinepyError):
    """Raised when an input video, image, audio, or font file does not exist."""


class MediaDecodeError(CinepyError):
    """Raised when an input media file cannot be probed or decoded."""


class FontError(CinepyError):
    """Raised when a requested font cannot be loaded and no fallback is available."""


class TimecodeError(CinepyError):
    """Raised when a timecode string or value cannot be parsed."""


class RenderError(CinepyError):
    """Raised when encoding or frame rendering fails."""


class CaptionError(CinepyError):
    """Raised when parsing, validating, or exporting captions fails."""


class AudioError(CinepyError):
    """Raised when mixing, loading, or processing audio fails."""


class PluginError(CinepyError):
    """Raised when registering or looking up a plugin fails."""


class ConfigError(CinepyError):
    """Raised when configuration values or render profiles are invalid."""
