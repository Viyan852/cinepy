"""Streaming FFmpeg stdin frame pipe, hardware encoder detection, and audio muxing."""

from __future__ import annotations

import platform
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Union

from PIL import Image

from cinepy.config import ENCODER_PRESETS, EncoderPreset, get_config
from cinepy.exceptions import FFmpegNotFoundError, RenderError
from cinepy.render.profiles import RenderProfile

HW_ENCODER_CANDIDATES: Sequence[str] = (
    "h264_nvenc",
    "h264_qsv",
    "h264_amf",
    "h264_videotoolbox",
)


def _install_hint() -> str:
    system = platform.system()
    if system == "Windows":
        return "Install FFmpeg via: winget install Gyan.FFmpeg  (then restart your terminal)."
    if system == "Darwin":
        return "Install FFmpeg via: brew install ffmpeg"
    return "Install FFmpeg via: sudo apt install ffmpeg  (or your distro package manager)."


def find_ffmpeg() -> str:
    """Locate the ``ffmpeg`` executable or raise FFmpegNotFoundError with install hint."""
    cfg_path = get_config().ffmpeg_path
    if cfg_path and Path(cfg_path).exists():
        return str(cfg_path)
    found = shutil.which("ffmpeg")
    if found:
        return found
    raise FFmpegNotFoundError(
        "FFmpeg executable not found on PATH.",
        hint=_install_hint(),
    )


def find_ffprobe() -> str:
    """Locate the ``ffprobe`` executable or raise FFmpegNotFoundError."""
    cfg_path = get_config().ffprobe_path
    if cfg_path and Path(cfg_path).exists():
        return str(cfg_path)
    found = shutil.which("ffprobe")
    if found:
        return found
    # Check sibling of configured ffmpeg path
    ffmpeg = find_ffmpeg()
    sibling = Path(ffmpeg).with_name("ffprobe.exe" if platform.system() == "Windows" else "ffprobe")
    if sibling.exists():
        return str(sibling)
    raise FFmpegNotFoundError(
        "ffprobe executable not found on PATH.",
        hint=_install_hint(),
    )


def get_ffmpeg_version() -> str:
    """Return the first line of ``ffmpeg -version``."""
    ffmpeg = find_ffmpeg()
    proc = subprocess.run([ffmpeg, "-version"], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return "unknown"
    return (proc.stdout.splitlines() or ["unknown"])[0].strip()


def _probe_encoder_usable(ffmpeg: str, codec: str) -> bool:
    """Test whether an encoder actually initializes on this hardware/driver."""
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=256x256:d=0.1",
        "-frames:v",
        "1",
        "-c:v",
        codec,
        "-f",
        "null",
        "-",
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=6, check=False)
        return proc.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


@lru_cache(maxsize=1)
def detect_hardware_encoders(*, verify: bool = True) -> List[str]:
    """Return available H.264 hardware encoders on this machine."""
    try:
        ffmpeg = find_ffmpeg()
    except FFmpegNotFoundError:
        return []
    proc = subprocess.run([ffmpeg, "-hide_banner", "-encoders"], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        return []
    listing = proc.stdout
    found: List[str] = []
    for enc in HW_ENCODER_CANDIDATES:
        if enc in listing:
            if not verify or _probe_encoder_usable(ffmpeg, enc):
                found.append(enc)
    return found


def select_encoder_preset(
    requested: Optional[EncoderPreset] = None,
    *,
    use_hardware: Optional[bool] = None,
    supports_alpha: bool = False,
) -> EncoderPreset:
    """Choose the best encoder preset, preferring verified hardware H.264 when appropriate."""
    cfg = get_config()
    want_hw = cfg.prefer_hardware_encoder if use_hardware is None else bool(use_hardware)

    if requested is not None and (requested.supports_alpha or supports_alpha or requested.codec != "libx264"):
        return requested

    if want_hw and not supports_alpha:
        hw = detect_hardware_encoders(verify=True)
        if hw:
            return ENCODER_PRESETS[hw[0]]

    if requested is not None:
        return requested
    return ENCODER_PRESETS["libx264_standard"]


def _summarize_stderr(stderr: str) -> str:
    lines = [ln.strip() for ln in stderr.splitlines() if ln.strip()]
    if not lines:
        return "No error details reported by FFmpeg."
    return " | ".join(lines[-3:])


def build_xfade_filter(
    transition: str = "fade",
    *,
    duration: float = 0.5,
    offset: float = 2.0,
) -> str:
    """Build an FFmpeg ``xfade`` filter expression for native video-to-video transitions."""
    name_map = {
        "crossfade": "fade",
        "dissolve": "fade",
        "dip_black": "fadeblack",
        "dip_white": "fadewhite",
        "wipe_left": "wipeleft",
        "wipe_right": "wiperight",
        "wipe_up": "wipeup",
        "wipe_down": "wipedown",
        "slide_left": "slideleft",
        "slide_right": "slideright",
        "slide_up": "slideup",
        "slide_down": "slidedown",
        "circle_open": "circleopen",
        "circle_close": "circleclose",
        "radial_cw": "radial",
        "pixelize": "pixelize",
    }
    xf = name_map.get(transition.strip().lower(), transition.strip().lower())
    return f"xfade=transition={xf}:duration={max(0.05, float(duration)):.3f}:offset={max(0.0, float(offset)):.3f}"


def render_gif_palettegen(
    input_video: Path,
    output_gif: Path,
    *,
    fps: float = 15.0,
    width: int = 0,
) -> None:
    """Convert an intermediate video into a crisp GIF using two-pass palettegen/paletteuse."""
    ffmpeg = find_ffmpeg()
    scale_filter = f",scale={width}:-1:flags=lanczos" if width > 0 else ""
    vf = (
        f"fps={fps:g}{scale_filter},split[s0][s1];"
        "[s0]palettegen=stats_mode=diff[p];"
        "[s1][p]paletteuse=dither=bayer:bayer_scale=3"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(input_video),
        "-vf",
        vf,
        str(output_gif),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RenderError(
            f"GIF palette encoding failed for {output_gif.name}: {_summarize_stderr(proc.stderr)}",
            hint="Verify output path permissions and try a smaller resolution or lower FPS.",
        )


class FFmpegWriter:
    """Streams raw video frames directly into FFmpeg stdin to keep RAM flat."""

    def __init__(
        self,
        output_path: Union[str, Path],
        *,
        width: int,
        height: int,
        fps: float = 30.0,
        profile: Optional[RenderProfile] = None,
        audio_path: Optional[Union[str, Path]] = None,
        use_hardware: Optional[bool] = None,
        transparent: bool = False,
    ) -> None:
        self.output_path = Path(output_path)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.width = int(width)
        self.height = int(height)
        self.fps = float(fps)
        self.profile = profile
        self.audio_path = Path(audio_path) if audio_path is not None else None
        self.transparent = bool(transparent)
        self.is_gif = self.output_path.suffix.lower() == ".gif" or (profile is not None and profile.container == "gif")
        self._temp_gif_src: Optional[Path] = None
        self._target_path = self.output_path

        if self.is_gif:
            fd_tmp = tempfile.NamedTemporaryFile(prefix="cinepy_gif_", suffix=".mp4", delete=False)
            fd_tmp.close()
            self._temp_gif_src = Path(fd_tmp.name)
            self._target_path = self._temp_gif_src
            self.preset = ENCODER_PRESETS["libx264_draft"]
            self.input_pix_fmt = "rgb24"
        else:
            req = ENCODER_PRESETS.get(profile.encoder_preset) if profile else None
            if self.output_path.suffix.lower() == ".webm" and req is None:
                req = ENCODER_PRESETS["vp9_alpha"]
            elif self.output_path.suffix.lower() == ".mov" and req is None:
                req = ENCODER_PRESETS["prores_4444" if self.transparent else "prores_422hq"]

            need_alpha = self.transparent and not (req is not None and not req.supports_alpha and self.output_path.suffix.lower() == ".mp4")
            self.preset = select_encoder_preset(req, use_hardware=use_hardware, supports_alpha=need_alpha)
            self.input_pix_fmt = "rgba" if self.preset.supports_alpha else "rgb24"

        self._proc: Optional[subprocess.Popen[bytes]] = None
        self._stderr_chunks: List[str] = []
        self._closed = False
        self._open()

    def _build_command(self) -> List[str]:
        ffmpeg = find_ffmpeg()
        cmd: List[str] = [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-s",
            f"{self.width}x{self.height}",
            "-pix_fmt",
            self.input_pix_fmt,
            "-r",
            f"{self.fps:g}",
            "-i",
            "pipe:0",
        ]
        if self.audio_path is not None and self.audio_path.exists() and not self.is_gif:
            cmd.extend(["-i", str(self.audio_path)])

        cmd.extend(["-c:v", self.preset.codec])
        cmd.extend(self.preset.quality_args)
        cmd.extend(["-pix_fmt", self.preset.pixel_format])
        cmd.extend(self.preset.extra_args)

        if self.audio_path is not None and self.audio_path.exists() and not self.is_gif:
            acodec = self.profile.audio_codec if self.profile else "aac"
            abitrate = self.profile.audio_bitrate if self.profile else get_config().default_audio_bitrate
            if acodec != "none":
                cmd.extend(["-c:a", acodec])
                if acodec not in ("pcm_s16le",):
                    cmd.extend(["-b:a", abitrate])
                cmd.extend(["-shortest"])

        cmd.append(str(self._target_path))
        return cmd

    def _open(self) -> None:
        cmd = self._build_command()
        try:
            self._proc = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
        except OSError as exc:
            raise RenderError(
                f"Could not launch FFmpeg process: {exc}",
                hint=_install_hint(),
            ) from exc

    def write_frame(self, image: Image.Image) -> None:
        """Write a single Pillow frame into FFmpeg's stdin pipe."""
        if self._proc is None or self._proc.stdin is None:
            raise RenderError("FFmpeg writer is not open.")
        if image.size != (self.width, self.height):
            image = image.resize((self.width, self.height), Image.Resampling.LANCZOS)
        converted = image.convert("RGBA" if self.input_pix_fmt == "rgba" else "RGB")
        try:
            self._proc.stdin.write(converted.tobytes())
        except BrokenPipeError as exc:
            stderr_text = self._proc.stderr.read().decode("utf-8", errors="replace") if self._proc.stderr else ""
            raise RenderError(
                f"FFmpeg closed the pipe early: {_summarize_stderr(stderr_text)}",
                hint="Try disabling hardware encoding with use_hardware=False or verify output format.",
            ) from exc

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._proc is not None:
            if self._proc.stdin:
                try:
                    self._proc.stdin.close()
                except OSError:
                    pass
            stderr_text = self._proc.stderr.read().decode("utf-8", errors="replace") if self._proc.stderr else ""
            rc = self._proc.wait()
            if rc != 0:
                if self._temp_gif_src and self._temp_gif_src.exists():
                    self._temp_gif_src.unlink(missing_ok=True)
                raise RenderError(
                    f"FFmpeg exited with code {rc}: {_summarize_stderr(stderr_text)}",
                    hint="Ensure the output extension matches the encoder preset and FFmpeg supports this codec.",
                )

        if self.is_gif and self._temp_gif_src is not None:
            try:
                render_gif_palettegen(self._temp_gif_src, self.output_path, fps=self.fps)
            finally:
                self._temp_gif_src.unlink(missing_ok=True)

    def __enter__(self) -> "FFmpegWriter":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:  # type: ignore[no-untyped-def]
        if exc_type is not None:
            self._closed = True
            if self._proc is not None:
                try:
                    self._proc.kill()
                except OSError:
                    pass
                self._proc.wait()
            if self._temp_gif_src and self._temp_gif_src.exists():
                self._temp_gif_src.unlink(missing_ok=True)
            return
        self.close()
