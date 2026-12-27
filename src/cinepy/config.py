"""Global configuration, encoder presets, and render settings."""

from __future__ import annotations

import os
import platform
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Optional

from cinepy.exceptions import ConfigError


def default_cache_dir() -> Path:
    """Return the platform-appropriate cache directory for cinepy."""
    env = os.environ.get("CINEPY_CACHE_DIR")
    if env:
        return Path(env)
    system = platform.system()
    if system == "Windows":
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        return base / "cinepy" / "cache"
    if system == "Darwin":
        return Path.home() / "Library" / "Caches" / "cinepy"
    xdg = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return xdg / "cinepy"


@dataclass(frozen=True)
class EncoderPreset:
    """FFmpeg video encoder settings."""

    name: str
    codec: str
    pixel_format: str = "yuv420p"
    quality_args: tuple[str, ...] = ()
    extra_args: tuple[str, ...] = ()
    supports_alpha: bool = False


ENCODER_PRESETS: Dict[str, EncoderPreset] = {
    "libx264_draft": EncoderPreset(
        name="libx264_draft",
        codec="libx264",
        quality_args=("-preset", "ultrafast", "-crf", "28"),
    ),
    "libx264_standard": EncoderPreset(
        name="libx264_standard",
        codec="libx264",
        quality_args=("-preset", "medium", "-crf", "18"),
        extra_args=("-movflags", "+faststart"),
    ),
    "libx264_high": EncoderPreset(
        name="libx264_high",
        codec="libx264",
        quality_args=("-preset", "slow", "-crf", "14"),
        extra_args=("-movflags", "+faststart"),
    ),
    "libx265_standard": EncoderPreset(
        name="libx265_standard",
        codec="libx265",
        quality_args=("-preset", "medium", "-crf", "20"),
        extra_args=("-tag:v", "hvc1", "-movflags", "+faststart"),
    ),
    "vp9_alpha": EncoderPreset(
        name="vp9_alpha",
        codec="libvpx-vp9",
        pixel_format="yuva420p",
        quality_args=("-crf", "28", "-b:v", "0"),
        supports_alpha=True,
    ),
    "prores_422hq": EncoderPreset(
        name="prores_422hq",
        codec="prores_ks",
        pixel_format="yuv422p10le",
        quality_args=("-profile:v", "3"),
    ),
    "prores_4444": EncoderPreset(
        name="prores_4444",
        codec="prores_ks",
        pixel_format="yuva444p10le",
        quality_args=("-profile:v", "4"),
        supports_alpha=True,
    ),
    "h264_nvenc": EncoderPreset(
        name="h264_nvenc",
        codec="h264_nvenc",
        quality_args=("-preset", "p5", "-cq", "19"),
        extra_args=("-movflags", "+faststart"),
    ),
    "h264_qsv": EncoderPreset(
        name="h264_qsv",
        codec="h264_qsv",
        quality_args=("-preset", "medium", "-global_quality", "20"),
        extra_args=("-movflags", "+faststart"),
    ),
    "h264_amf": EncoderPreset(
        name="h264_amf",
        codec="h264_amf",
        quality_args=("-quality", "balanced", "-qp_i", "20", "-qp_p", "20"),
        extra_args=("-movflags", "+faststart"),
    ),
    "h264_videotoolbox": EncoderPreset(
        name="h264_videotoolbox",
        codec="h264_videotoolbox",
        quality_args=("-q:v", "65"),
        extra_args=("-movflags", "+faststart"),
    ),
}


@dataclass
class CinepyConfig:
    """Mutable global configuration for cinepy."""

    ffmpeg_path: Optional[str] = field(default_factory=lambda: os.environ.get("CINEPY_FFMPEG"))
    ffprobe_path: Optional[str] = field(default_factory=lambda: os.environ.get("CINEPY_FFPROBE"))
    cache_dir: Path = field(default_factory=default_cache_dir)
    prefer_hardware_encoder: bool = True
    default_fps: float = 30.0
    default_sample_rate: int = 48000
    default_audio_bitrate: str = "192k"
    memory_cache_frames: int = 64
    disk_cache_enabled: bool = False
    deterministic_seed: int = 42

    def get_encoder_preset(self, name: str) -> EncoderPreset:
        """Look up a named encoder preset or raise ConfigError."""
        if name not in ENCODER_PRESETS:
            available = ", ".join(sorted(ENCODER_PRESETS))
            raise ConfigError(
                f"Unknown encoder preset: {name!r}.",
                hint=f"Choose one of: {available}.",
            )
        return ENCODER_PRESETS[name]


_GLOBAL_CONFIG = CinepyConfig()


def get_config() -> CinepyConfig:
    """Return the global cinepy configuration instance."""
    return _GLOBAL_CONFIG


def configure(**kwargs: object) -> CinepyConfig:
    """Update global cinepy configuration options in place."""
    cfg = get_config()
    for key, value in kwargs.items():
        if not hasattr(cfg, key):
            valid = ", ".join(sorted(cfg.__dataclass_fields__))
            raise ConfigError(
                f"Unknown configuration option: {key!r}.",
                hint=f"Valid options: {valid}.",
            )
        setattr(cfg, key, value)
    return cfg
