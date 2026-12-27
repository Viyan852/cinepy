"""Pluggable TTS voice provider protocol and offline/optional adapters."""

from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path
from typing import List, Protocol, Tuple, Union, runtime_checkable

import numpy as np

from cinepy.captions.models import CaptionSegment
from cinepy.exceptions import DependencyError


@dataclass(frozen=True)
class VoiceResult:
    """Generated voiceover audio path and exact duration in seconds."""

    audio_path: Path
    duration: float
    text: str


@runtime_checkable
class VoiceProvider(Protocol):
    """Protocol implemented by text-to-speech backends."""

    def synthesize(self, text: str, output_path: Union[str, Path]) -> VoiceResult:
        """Synthesize ``text`` to ``output_path`` and return its metadata."""
        ...


class OfflineTimingProvider:
    """Deterministic offline provider generating silence WAV paced by speaking rate.

    Ideal for automated tests, CI pipelines, and storyboarding before swapping in
    a real TTS engine.
    """

    def __init__(self, *, words_per_minute: float = 155.0, sample_rate: int = 24000) -> None:
        self.wpm = max(40.0, float(words_per_minute))
        self.sample_rate = int(sample_rate)

    def synthesize(self, text: str, output_path: Union[str, Path]) -> VoiceResult:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        words = text.split()
        duration = max(0.4, (len(words) / self.wpm) * 60.0)
        n_samples = int(round(duration * self.sample_rate))
        silence = np.zeros(n_samples, dtype=np.int16)
        with wave.open(str(out), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(silence.tobytes())
        return VoiceResult(audio_path=out, duration=duration, text=text)


class Pyttsx3Provider:
    """Optional offline OS TTS adapter powered by ``pyttsx3``."""

    def __init__(self, *, rate: int = 175, voice_id: str | None = None) -> None:
        try:
            import pyttsx3  # type: ignore[import-not-found]
        except ImportError as exc:
            raise DependencyError(
                "pyttsx3 is not installed.",
                hint="Install optional TTS support via: pip install 'cinepy[tts]'",
            ) from exc
        self._engine = pyttsx3.init()
        self._engine.setProperty("rate", rate)
        if voice_id:
            self._engine.setProperty("voice", voice_id)

    def synthesize(self, text: str, output_path: Union[str, Path]) -> VoiceResult:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        self._engine.save_to_file(text, str(out))
        self._engine.runAndWait()
        with wave.open(str(out), "rb") as wf:
            duration = wf.getnframes() / float(max(1, wf.getframerate()))
        return VoiceResult(audio_path=out, duration=duration, text=text)


def auto_sync_captions(
    lines: List[str],
    provider: VoiceProvider,
    output_dir: Union[str, Path],
    *,
    gap: float = 0.15,
) -> Tuple[List[VoiceResult], List[CaptionSegment]]:
    """Synthesize each script line and return exact duration-synced caption segments."""
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    results: List[VoiceResult] = []
    segments: List[CaptionSegment] = []
    cursor = 0.0
    for idx, line in enumerate(lines, start=1):
        wav_path = out_dir / f"line_{idx:03d}.wav"
        res = provider.synthesize(line, wav_path)
        results.append(res)
        segments.append(CaptionSegment.from_text(line, cursor, cursor + res.duration))
        cursor += res.duration + gap
    return results, segments
