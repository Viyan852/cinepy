"""Amplitude envelope and beat/onset detector for audio-reactive animation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Union

import numpy as np

from cinepy.audio.mixer import load_audio_pcm


@dataclass(frozen=True)
class AudioEnvelope:
    """Normalized RMS amplitude envelope and detected beat peak timestamps."""

    values: np.ndarray
    hop_seconds: float
    beat_times: List[float]

    def at(self, t: float) -> float:
        """Sample normalized amplitude in ``[0, 1]`` at timestamp ``t``."""
        if len(self.values) == 0:
            return 0.0
        idx = int(round(max(0.0, float(t)) / max(1e-6, self.hop_seconds)))
        idx = max(0, min(len(self.values) - 1, idx))
        return float(self.values[idx])

    def pulse(self, t: float, *, base: float = 1.0, gain: float = 0.12) -> float:
        """Map amplitude at ``t`` into a scale multiplier."""
        return base + self.at(t) * gain


def analyze_audio(
    source: Union[str, Path, np.ndarray],
    *,
    sample_rate: int = 48000,
    hop_ms: float = 20.0,
    beat_threshold: float = 1.45,
    min_beat_gap: float = 0.25,
) -> AudioEnvelope:
    """Compute a normalized RMS envelope and simple energy-flux beat timestamps."""
    if isinstance(source, np.ndarray):
        samples = source.astype(np.float32)
    else:
        samples = load_audio_pcm(source, sample_rate=sample_rate)

    mono = np.mean(samples, axis=1) if samples.ndim == 2 else samples
    hop = max(1, int(round(sample_rate * hop_ms / 1000.0)))
    hop_s = hop / float(sample_rate)

    n_frames = max(1, len(mono) // hop)
    trimmed = mono[: n_frames * hop].reshape((n_frames, hop))
    rms = np.sqrt(np.mean(trimmed * trimmed, axis=1) + 1e-12)
    peak = float(np.max(rms)) if len(rms) else 1.0
    norm = (rms / max(1e-6, peak)).astype(np.float32)

    # Energy-flux onset / beat detection
    beat_times: List[float] = []
    if len(norm) >= 5:
        local_avg = np.convolve(norm, np.ones(9, dtype=np.float32) / 9.0, mode="same")
        last_beat = -min_beat_gap
        for i in range(1, len(norm) - 1):
            t = i * hop_s
            if (
                norm[i] > local_avg[i] * beat_threshold
                and norm[i] > norm[i - 1]
                and norm[i] >= norm[i + 1]
                and norm[i] > 0.25
                and (t - last_beat) >= min_beat_gap
            ):
                beat_times.append(round(t, 4))
                last_beat = t

    return AudioEnvelope(values=norm, hop_seconds=hop_s, beat_times=beat_times)
