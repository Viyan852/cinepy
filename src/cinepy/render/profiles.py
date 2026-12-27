"""Export presets and render profiles for common delivery targets."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

from cinepy.exceptions import ConfigError


@dataclass(frozen=True)
class RenderProfile:
    """Output encoding profile targeting a platform or mastering format."""

    name: str
    container: str
    encoder_preset: str
    width: Optional[int] = None
    height: Optional[int] = None
    fps: Optional[float] = None
    audio_codec: str = "aac"
    audio_bitrate: str = "192k"
    supports_alpha: bool = False
    description: str = ""


PROFILES: Dict[str, RenderProfile] = {
    "youtube_1080p": RenderProfile(
        name="youtube_1080p",
        container="mp4",
        encoder_preset="libx264_standard",
        width=1920,
        height=1080,
        fps=30.0,
        audio_codec="aac",
        audio_bitrate="192k",
        description="YouTube/Web 1080p H.264 MP4",
    ),
    "youtube_4k": RenderProfile(
        name="youtube_4k",
        container="mp4",
        encoder_preset="libx264_high",
        width=3840,
        height=2160,
        fps=30.0,
        audio_codec="aac",
        audio_bitrate="256k",
        description="YouTube 4K UHD H.264 MP4",
    ),
    "reels": RenderProfile(
        name="reels",
        container="mp4",
        encoder_preset="libx264_standard",
        width=1080,
        height=1920,
        fps=30.0,
        audio_codec="aac",
        audio_bitrate="192k",
        description="Instagram Reels / YouTube Shorts / TikTok 9:16",
    ),
    "shorts": RenderProfile(
        name="shorts",
        container="mp4",
        encoder_preset="libx264_standard",
        width=1080,
        height=1920,
        fps=30.0,
        audio_codec="aac",
        audio_bitrate="192k",
        description="YouTube Shorts 9:16 vertical MP4",
    ),
    "square": RenderProfile(
        name="square",
        container="mp4",
        encoder_preset="libx264_standard",
        width=1080,
        height=1080,
        fps=30.0,
        audio_codec="aac",
        audio_bitrate="192k",
        description="Social Square 1:1 MP4",
    ),
    "webm_alpha": RenderProfile(
        name="webm_alpha",
        container="webm",
        encoder_preset="vp9_alpha",
        audio_codec="libopus",
        audio_bitrate="160k",
        supports_alpha=True,
        description="Transparent WebM (VP9 with alpha channel)",
    ),
    "prores": RenderProfile(
        name="prores",
        container="mov",
        encoder_preset="prores_422hq",
        audio_codec="pcm_s16le",
        audio_bitrate="1536k",
        description="Apple ProRes 422 HQ mastering MOV",
    ),
    "prores_alpha": RenderProfile(
        name="prores_alpha",
        container="mov",
        encoder_preset="prores_4444",
        audio_codec="pcm_s16le",
        audio_bitrate="1536k",
        supports_alpha=True,
        description="Apple ProRes 4444 with alpha channel",
    ),
    "gif": RenderProfile(
        name="gif",
        container="gif",
        encoder_preset="libx264_draft",
        fps=15.0,
        audio_codec="none",
        description="High-quality GIF via two-pass palettegen/paletteuse",
    ),
    "draft": RenderProfile(
        name="draft",
        container="mp4",
        encoder_preset="libx264_draft",
        fps=24.0,
        audio_codec="aac",
        audio_bitrate="128k",
        description="Fast low-latency preview draft",
    ),
}


def get_profile(name: str) -> RenderProfile:
    """Look up a built-in render profile by name."""
    key = name.strip().lower()
    if key not in PROFILES:
        available = ", ".join(sorted(PROFILES))
        raise ConfigError(
            f"Unknown render profile: {name!r}.",
            hint=f"Available profiles: {available}.",
        )
    return PROFILES[key]
