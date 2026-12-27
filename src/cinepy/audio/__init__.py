"""Multi-track audio mixing, voice auto-ducking, beat sync, and TTS adapters."""

from cinepy.audio.mixer import AudioClip, AudioMixer, load_audio_pcm
from cinepy.audio.sync import AudioEnvelope, analyze_audio
from cinepy.audio.voice import (
    OfflineTimingProvider,
    Pyttsx3Provider,
    VoiceProvider,
    VoiceResult,
    auto_sync_captions,
)

__all__ = [
    "AudioClip",
    "AudioEnvelope",
    "AudioMixer",
    "OfflineTimingProvider",
    "Pyttsx3Provider",
    "VoiceProvider",
    "VoiceResult",
    "analyze_audio",
    "auto_sync_captions",
    "load_audio_pcm",
]
