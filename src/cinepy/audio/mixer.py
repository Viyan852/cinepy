"""Multi-track audio mixer with volume curves, fades, looping, and voice auto-ducking."""

from __future__ import annotations

import subprocess
import wave
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional, Union

import numpy as np

from cinepy.exceptions import AssetNotFoundError, AudioError
from cinepy.render.ffmpeg import find_ffmpeg


def load_audio_pcm(path: Union[str, Path], *, sample_rate: int = 48000) -> np.ndarray:
    """Load an audio file into a stereo float32 array of shape ``(samples, 2)`` in ``[-1, 1]``.

    Uses ``soundfile`` when available, falling back to an FFmpeg PCM pipe so any
    format (MP3, WAV, M4A, OGG, MP4 audio track) works with zero extra packages.
    """
    p = Path(path)
    if not p.exists():
        raise AssetNotFoundError(
            f"Audio file not found: {p}",
            hint="Verify the audio path exists and is readable.",
        )

    try:
        import soundfile as sf  # type: ignore[import-not-found]

        data, sr = sf.read(str(p), dtype="float32", always_2d=True)
        if data.shape[1] == 1:
            data = np.repeat(data, 2, axis=1)
        elif data.shape[1] > 2:
            data = data[:, :2]
        if int(sr) == int(sample_rate):
            return np.clip(data, -1.0, 1.0)
    except Exception:
        pass

    ffmpeg = find_ffmpeg()
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(p),
        "-f",
        "f32le",
        "-acodec",
        "pcm_f32le",
        "-ac",
        "2",
        "-ar",
        str(int(sample_rate)),
        "pipe:1",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=False)
    if proc.returncode != 0 or not proc.stdout:
        raise AudioError(
            f"Failed to decode audio from {p.name}.",
            hint=f"Ensure the file contains a valid audio stream. Detail: {proc.stderr.decode('utf-8', 'replace').strip()[:200]}",
        )
    arr = np.frombuffer(proc.stdout, dtype=np.float32)
    usable = (len(arr) // 2) * 2
    return np.clip(arr[:usable].reshape((-1, 2)).copy(), -1.0, 1.0)


@dataclass
class AudioClip:
    """Represents a single audio clip placed on the scene timeline."""

    source: Union[str, Path, np.ndarray]
    start: float = 0.0
    end: Optional[float] = None
    trim_start: float = 0.0
    volume: float = 1.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    loop: bool = False
    role: str = "music"  # "music", "voice", "sfx"
    sample_rate: int = 48000
    volume_curve: Optional[Callable[[float], float]] = None
    _samples: Optional[np.ndarray] = field(default=None, init=False, repr=False)

    def load(self, target_sr: int) -> np.ndarray:
        if self._samples is not None and self.sample_rate == target_sr:
            return self._samples
        if isinstance(self.source, np.ndarray):
            arr = self.source.astype(np.float32)
            if arr.ndim == 1:
                arr = np.stack([arr, arr], axis=1)
            elif arr.shape[1] == 1:
                arr = np.repeat(arr, 2, axis=1)
            self._samples = np.clip(arr[:, :2], -1.0, 1.0)
            self.sample_rate = target_sr
            return self._samples
        self._samples = load_audio_pcm(self.source, sample_rate=target_sr)
        self.sample_rate = target_sr
        return self._samples

    def estimated_duration(self, target_sr: int) -> float:
        if self.end is not None:
            return max(0.0, self.end - self.start)
        samples = self.load(target_sr)
        avail = max(0.0, len(samples) / float(target_sr) - self.trim_start)
        return avail


class AudioMixer:
    """Mixes multiple AudioClips with fades, volume curves, and smooth voice auto-ducking."""

    def __init__(self, *, sample_rate: int = 48000) -> None:
        self.sample_rate = int(sample_rate)
        self.clips: List[AudioClip] = []

    def add(self, clip: AudioClip) -> "AudioMixer":
        self.clips.append(clip)
        return self

    @property
    def duration(self) -> float:
        end_t = 0.0
        for clip in self.clips:
            end_t = max(end_t, clip.start + clip.estimated_duration(self.sample_rate))
        return end_t

    def _render_clip_buffer(self, clip: AudioClip, total_samples: int) -> np.ndarray:
        sr = self.sample_rate
        buf = np.zeros((total_samples, 2), dtype=np.float32)
        src = clip.load(sr)
        if len(src) == 0:
            return buf

        trim_idx = max(0, min(len(src), int(round(clip.trim_start * sr))))
        usable = src[trim_idx:]
        if len(usable) == 0:
            return buf

        start_idx = max(0, int(round(clip.start * sr)))
        if start_idx >= total_samples:
            return buf

        max_len = total_samples - start_idx
        if clip.end is not None:
            max_len = min(max_len, max(0, int(round((clip.end - clip.start) * sr))))
        if max_len <= 0:
            return buf

        if clip.loop and len(usable) < max_len:
            reps = (max_len + len(usable) - 1) // len(usable)
            seg = np.tile(usable, (reps, 1))[:max_len].copy()
        else:
            seg = usable[:max_len].copy()

        n = len(seg)
        gain = np.full(n, float(clip.volume), dtype=np.float32)
        if clip.volume_curve is not None:
            times = np.arange(n, dtype=np.float32) / float(sr)
            curve_vals = np.array([float(clip.volume_curve(float(t))) for t in times], dtype=np.float32)
            gain *= curve_vals

        if clip.fade_in > 0:
            fi = min(n, max(1, int(round(clip.fade_in * sr))))
            gain[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
        if clip.fade_out > 0:
            fo = min(n, max(1, int(round(clip.fade_out * sr))))
            gain[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

        buf[start_idx : start_idx + n] = seg * gain[:, None]
        return buf

    def _compute_duck_envelope(
        self,
        voice_bus: np.ndarray,
        *,
        threshold: float = 0.025,
        duck_level: float = 0.28,
        window_ms: float = 40.0,
    ) -> np.ndarray:
        """Compute a smooth gain envelope that ducks music when voice is active."""
        n = len(voice_bus)
        if n == 0:
            return np.ones(0, dtype=np.float32)
        mono = np.mean(np.abs(voice_bus), axis=1)
        win = max(1, int(self.sample_rate * window_ms / 1000.0))
        kernel = np.ones(win, dtype=np.float32) / float(win)
        env = np.convolve(mono, kernel, mode="same")
        target = np.where(env > threshold, float(duck_level), 1.0).astype(np.float32)
        # Smooth transitions to avoid pumping/clicks
        smooth_win = max(1, int(self.sample_rate * 0.12))
        smooth_kernel = np.ones(smooth_win, dtype=np.float32) / float(smooth_win)
        return np.clip(np.convolve(target, smooth_kernel, mode="same"), duck_level, 1.0)

    def mix(
        self,
        *,
        duration: Optional[float] = None,
        auto_duck: bool = True,
        duck_level: float = 0.28,
    ) -> np.ndarray:
        """Mix all clips into a stereo float32 buffer of shape ``(samples, 2)``."""
        dur = self.duration if duration is None else max(0.0, float(duration))
        total_samples = max(1, int(round(dur * self.sample_rate)))

        voice_bus = np.zeros((total_samples, 2), dtype=np.float32)
        music_bus = np.zeros((total_samples, 2), dtype=np.float32)
        sfx_bus = np.zeros((total_samples, 2), dtype=np.float32)

        has_voice = False
        for clip in self.clips:
            rendered = self._render_clip_buffer(clip, total_samples)
            role = clip.role.strip().lower()
            if role == "voice":
                voice_bus += rendered
                has_voice = True
            elif role == "sfx":
                sfx_bus += rendered
            else:
                music_bus += rendered

        if auto_duck and has_voice and np.any(music_bus):
            duck = self._compute_duck_envelope(voice_bus, duck_level=duck_level)
            music_bus *= duck[:, None]

        mixed = voice_bus + music_bus + sfx_bus
        peak = float(np.max(np.abs(mixed))) if mixed.size else 0.0
        if peak > 0.99:
            mixed *= 0.99 / peak
        return np.clip(mixed, -1.0, 1.0)

    def export_wav(
        self,
        output_path: Union[str, Path],
        *,
        duration: Optional[float] = None,
        auto_duck: bool = True,
    ) -> Path:
        """Mix and write a 16-bit PCM stereo WAV file."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        mixed = self.mix(duration=duration, auto_duck=auto_duck)
        pcm16 = (np.clip(mixed, -1.0, 1.0) * 32767.0).astype(np.int16)
        with wave.open(str(out), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(pcm16.tobytes())
        return out
