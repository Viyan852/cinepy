"""FFmpeg/OpenCV-backed VideoClip supporting trim, speed ramp, reverse, and loop."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple, Union

import numpy as np
from PIL import Image

from cinepy.clips.base import Clip, RenderContext
from cinepy.clips.image import _fit_image
from cinepy.exceptions import AssetNotFoundError, MediaDecodeError
from cinepy.render.ffmpeg import find_ffmpeg, find_ffprobe


@dataclass(frozen=True)
class VideoMetadata:
    """Probed metadata for a video file."""

    width: int
    height: int
    fps: float
    duration: float
    has_audio: bool
    codec: str = ""


def probe_video(path: Union[str, Path]) -> VideoMetadata:
    """Inspect a video file using ``ffprobe``."""
    p = Path(path)
    if not p.exists():
        raise AssetNotFoundError(
            f"Video file not found: {p}",
            hint="Verify the path exists and is readable.",
        )
    ffprobe = find_ffprobe()
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        str(p),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise MediaDecodeError(
            f"Failed to probe video {p.name}.",
            hint=f"Ensure the file is a valid video container. Detail: {proc.stderr.strip()[:240]}",
        )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise MediaDecodeError(f"Invalid ffprobe output for {p.name}: {exc}") from exc

    video_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if video_stream is None:
        raise MediaDecodeError(
            f"No video stream found in {p.name}.",
            hint="Confirm the file contains a valid video track.",
        )
    has_audio = any(s.get("codec_type") == "audio" for s in data.get("streams", []))

    width = int(video_stream.get("width", 0))
    height = int(video_stream.get("height", 0))
    fps_raw = str(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate") or "30/1")
    if "/" in fps_raw:
        num, den = fps_raw.split("/", 1)
        fps = float(num) / max(1.0, float(den))
    else:
        fps = float(fps_raw)
    if fps <= 0:
        fps = 30.0

    dur_raw = video_stream.get("duration") or data.get("format", {}).get("duration") or 0.0
    duration = max(0.0, float(dur_raw))
    return VideoMetadata(
        width=width,
        height=height,
        fps=fps,
        duration=duration,
        has_audio=has_audio,
        codec=str(video_stream.get("codec_name", "")),
    )


class VideoClip(Clip):
    """Real video clip decoded via OpenCV (when installed) or FFmpeg frame seeking.

    Supports trim points, playback speed changes, reverse playback, looping, and fitting.
    """

    def __init__(
        self,
        path: Union[str, Path],
        *,
        size: Optional[Tuple[int, int]] = None,
        fit: str = "cover",
        speed: float = 1.0,
        reverse: bool = False,
        loop: bool = False,
        in_point: float = 0.0,
        out_point: Optional[float] = None,
        **kwargs: object,
    ) -> None:
        self.path = Path(path)
        self.meta = probe_video(self.path)
        src_in = max(0.0, float(in_point))
        src_out = self.meta.duration if out_point is None else min(self.meta.duration, float(out_point))
        effective_dur = max(0.0, (src_out - src_in) / max(0.01, float(speed)))

        super().__init__(duration=effective_dur, **kwargs)  # type: ignore[arg-type]
        self.in_point = src_in
        self.out_point = src_out
        self.target_size = size
        self.fit = fit
        self.speed = max(0.01, float(speed))
        self.reverse = bool(reverse)
        self.loop = bool(loop)
        self._freeze_time: Optional[float] = None
        self._speed_ramp = None

        self._cv_cap = None
        self._use_cv2 = False
        try:
            import cv2  # noqa: F401

            self._use_cv2 = True
        except ImportError:
            self._use_cv2 = False

        self._last_frame_idx: int = -1
        self._last_frame_img: Optional[Image.Image] = None

    def set_speed(self, factor: float) -> "VideoClip":
        self.speed = max(0.01, float(factor))
        span = (self.out_point if self.out_point is not None else self.meta.duration) - self.in_point
        self.duration = max(0.0, span / self.speed)
        return self

    def set_reverse(self, enabled: bool = True) -> "VideoClip":
        self.reverse = enabled
        return self

    def set_loop(self, enabled: bool = True) -> "VideoClip":
        self.loop = enabled
        return self

    def freeze_frame(self, source_time: float) -> "VideoClip":
        """Hold a single frame at ``source_time`` seconds for the clip duration."""
        self._freeze_time = max(0.0, float(source_time))
        return self

    def speed_ramp(self, curve) -> "VideoClip":
        """Supply a callable ``curve(local_t) -> speed_multiplier`` for dynamic speed ramps."""
        self._speed_ramp = curve
        return self

    def _source_time(self, local_t: float) -> float:
        if self._freeze_time is not None:
            return min(self.meta.duration, self._freeze_time)
        span_end = self.out_point if self.out_point is not None else self.meta.duration
        span = max(1e-4, span_end - self.in_point)
        if self._speed_ramp is not None:
            # Deterministic trapezoidal integration for speed ramps
            steps = max(4, min(64, int(local_t * 24) + 4))
            ts = np.linspace(0.0, max(0.0, local_t), steps)
            speeds = np.array([max(0.05, float(self._speed_ramp(float(u)))) for u in ts], dtype=np.float64)
            offset = float(np.trapezoid(speeds, ts)) if hasattr(np, "trapezoid") else float(np.trapz(speeds, ts))
        else:
            offset = max(0.0, local_t) * self.speed
        if self.loop:
            offset = offset % span
        else:
            offset = min(offset, max(0.0, span - 1e-4))
        if self.reverse:
            return max(self.in_point, span_end - offset)
        return min(span_end, self.in_point + offset)

    def _read_cv2(self, frame_idx: int) -> Optional[Image.Image]:
        import cv2

        if self._cv_cap is None:
            self._cv_cap = cv2.VideoCapture(str(self.path))
        if not self._cv_cap.isOpened():
            return None
        if frame_idx != self._last_frame_idx + 1:
            self._cv_cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ok, frame = self._cv_cap.read()
        if not ok or frame is None:
            return None
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return Image.fromarray(rgb, mode="RGB").convert("RGBA")

    def _read_ffmpeg(self, timestamp: float) -> Image.Image:
        ffmpeg = find_ffmpeg()
        w, h = self.meta.width, self.meta.height
        cmd = [
            ffmpeg,
            "-hide_banner",
            "-loglevel",
            "error",
            "-ss",
            f"{timestamp:.4f}",
            "-i",
            str(self.path),
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "pipe:1",
        ]
        proc = subprocess.run(cmd, capture_output=True, check=False)
        expected = w * h * 3
        if proc.returncode != 0 or len(proc.stdout) < expected:
            return Image.new("RGBA", (w, h), (0, 0, 0, 255))
        arr = np.frombuffer(proc.stdout[:expected], dtype=np.uint8).reshape((h, w, 3))
        return Image.fromarray(arr, mode="RGB").convert("RGBA")

    def render_source(self, ctx: RenderContext) -> Image.Image:
        src_t = self._source_time(ctx.local_time)
        frame_idx = max(0, int(round(src_t * self.meta.fps)))

        if frame_idx == self._last_frame_idx and self._last_frame_img is not None:
            img = self._last_frame_img
        else:
            decoded: Optional[Image.Image] = None
            if self._use_cv2:
                decoded = self._read_cv2(frame_idx)
            if decoded is None:
                decoded = self._read_ffmpeg(src_t)
            self._last_frame_idx = frame_idx
            self._last_frame_img = decoded
            img = decoded

        if self.target_size is not None and img.size != self.target_size:
            return _fit_image(img, self.target_size[0], self.target_size[1], self.fit)
        return img

    def close(self) -> None:
        if self._cv_cap is not None:
            self._cv_cap.release()
            self._cv_cap = None

    def __del__(self) -> None:
        self.close()
