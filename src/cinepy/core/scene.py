"""Scene / Timeline orchestrator with layer composition, transitions, audio, and streaming render."""

from __future__ import annotations

import hashlib
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Union

from PIL import Image

from cinepy.audio.mixer import AudioClip, AudioMixer
from cinepy.clips.base import Clip, RenderContext
from cinepy.config import get_config
from cinepy.core.cache import FrameCache
from cinepy.core.camera import Camera
from cinepy.core.time import TimeLike, frame_count, frame_to_seconds, parse_time
from cinepy.core.track import Track, TrackItem, composite_onto
from cinepy.effects.base import Effect, EffectContext, EffectPipeline
from cinepy.render.ffmpeg import FFmpegWriter
from cinepy.render.profiles import RenderProfile, get_profile
from cinepy.render.progress import RenderProgress
from cinepy.styles.color import ColorLike, linear_gradient_image, parse_color
from cinepy.styles.theme import Theme
from cinepy.transitions.registry import Transition, resolve_transition

ASPECT_PRESETS: Dict[str, Tuple[int, int]] = {
    "16:9": (1920, 1080),
    "1080p": (1920, 1080),
    "4k": (3840, 2160),
    "9:16": (1080, 1920),
    "vertical": (1080, 1920),
    "reels": (1080, 1920),
    "shorts": (1080, 1920),
    "1:1": (1080, 1080),
    "square": (1080, 1080),
    "4:5": (1080, 1350),
    "720p": (1280, 720),
}


@dataclass
class _TransitionPlacement:
    from_item: TrackItem
    to_item: TrackItem
    transition: Transition
    start: float
    end: float


class Scene:
    """Top-level composition timeline combining visual tracks, transitions, effects, and audio."""

    def __init__(
        self,
        width: int = 1920,
        height: int = 1080,
        *,
        fps: float = 30.0,
        duration: Optional[TimeLike] = None,
        background: ColorLike = "#090B10",
        background_gradient: Optional[Tuple[ColorLike, ColorLike]] = None,
        gradient_angle: float = 135.0,
        transparent: bool = False,
        theme: Optional[Theme] = None,
        seed: Optional[int] = None,
    ) -> None:
        self.width = max(2, int(width))
        self.height = max(2, int(height))
        self.fps = max(1.0, float(fps))
        self.theme = theme
        self.transparent = bool(transparent)
        self.seed = get_config().deterministic_seed if seed is None else int(seed)

        if theme is not None and background == "#090B10" and background_gradient is None:
            self.background: ColorLike = theme.background
            self.background_gradient: Optional[Tuple[ColorLike, ColorLike]] = theme.background_gradient
        else:
            self.background = background
            self.background_gradient = background_gradient
        self.gradient_angle = float(gradient_angle)

        self._explicit_duration: Optional[float] = (
            None if duration is None else parse_time(duration, fps=self.fps)
        )
        self.tracks: Dict[int, Track] = {}
        self.transitions: List[_TransitionPlacement] = []
        self.effects = EffectPipeline()
        self.camera: Optional[Camera] = None
        self.audio = AudioMixer(sample_rate=get_config().default_sample_rate)
        self._item_counter = 0
        self._bg_cache: Optional[Image.Image] = None
        self.cache = FrameCache(namespace=f"{self.width}x{self.height}@{self.fps}:{self.seed}")

    def set_camera(self, camera: Camera) -> "Scene":
        """Attach a virtual 2D/2.5D studio camera rig to this scene."""
        self.camera = camera
        return self

    @classmethod
    def from_aspect(cls, preset: str, *, fps: float = 30.0, **kwargs: object) -> "Scene":
        """Create a Scene using a named aspect ratio preset (e.g. ``'9:16'``, ``'16:9'``, ``'1:1'``)."""
        key = preset.strip().lower()
        if key not in ASPECT_PRESETS:
            available = ", ".join(sorted(ASPECT_PRESETS))
            raise ValueError(f"Unknown aspect preset {preset!r}. Available: {available}.")
        w, h = ASPECT_PRESETS[key]
        return cls(w, h, fps=fps, **kwargs)  # type: ignore[arg-type]

    # ------------------------------------------------------------------
    # Timeline & Audio API
    # ------------------------------------------------------------------
    @property
    def duration(self) -> float:
        if self._explicit_duration is not None:
            return self._explicit_duration
        visual_end = max(
            (item.end for tr in self.tracks.values() for item in tr.items),
            default=0.0,
        )
        audio_end = self.audio.duration
        return max(visual_end, audio_end, 1.0 / self.fps)

    def set_duration(self, duration: TimeLike) -> "Scene":
        self._explicit_duration = parse_time(duration, fps=self.fps)
        return self

    def add(
        self,
        clip: Clip,
        *,
        start: TimeLike = 0.0,
        end: Optional[TimeLike] = None,
        duration: Optional[TimeLike] = None,
        layer: int = 0,
        blend_mode: Optional[str] = None,
        transition_in: Optional[Union[str, Transition]] = None,
        transition_out: Optional[Union[str, Transition]] = None,
        transition_duration: float = 0.55,
    ) -> TrackItem:
        """Place ``clip`` on the timeline at ``[start, end)`` on z-index ``layer``."""
        s = parse_time(start, fps=self.fps)
        if end is not None:
            e = parse_time(end, fps=self.fps)
        elif duration is not None:
            e = s + parse_time(duration, fps=self.fps)
        elif clip.duration is not None:
            e = s + clip.duration
        elif self._explicit_duration is not None:
            e = self._explicit_duration
        else:
            raise ValueError(
                f"Cannot infer end time for {clip.name}. Pass end=..., duration=..., or set Scene(duration=...)."
            )
        if e < s:
            raise ValueError(f"Clip end ({e}) cannot be earlier than start ({s}).")

        track = self.tracks.setdefault(int(layer), Track(layer=int(layer), name=f"Layer {layer}"))
        item = TrackItem(
            clip=clip,
            start=s,
            end=e,
            layer=int(layer),
            order=self._item_counter,
            blend_mode=blend_mode or clip.blend_mode,
        )
        self._item_counter += 1
        track.add(item)

        if transition_in is not None:
            tr = resolve_transition(transition_in, duration=transition_duration)
            prev_items = [it for it in track.items if it is not item and it.end >= s - 1e-3 and it.start < s]
            if prev_items:
                prev = prev_items[-1]
                self.add_transition(prev, item, tr, start=s)
            else:
                # Transition from transparent empty frame
                from cinepy.clips.shape import ShapeClip

                blank = ShapeClip.rect(2, 2, fill=(0, 0, 0, 0))
                blank_item = TrackItem(clip=blank, start=s, end=s + tr.duration, layer=int(layer), order=-1)
                self.add_transition(blank_item, item, tr, start=s)

        if transition_out is not None:
            tr_out = resolve_transition(transition_out, duration=transition_duration)
            from cinepy.clips.shape import ShapeClip

            blank = ShapeClip.rect(2, 2, fill=(0, 0, 0, 0))
            t_start = max(s, e - tr_out.duration)
            blank_item = TrackItem(clip=blank, start=t_start, end=e, layer=int(layer), order=-1)
            self.add_transition(item, blank_item, tr_out, start=t_start)

        return item

    def add_transition(
        self,
        from_item: TrackItem,
        to_item: TrackItem,
        transition: Union[str, Transition],
        *,
        start: Optional[TimeLike] = None,
        duration: float = 0.55,
    ) -> "Scene":
        """Register a transition (object or registry name) blending ``from_item`` into ``to_item``."""
        tr = resolve_transition(transition, duration=duration)
        dur = max(1e-4, float(tr.duration))
        t_start = parse_time(start, fps=self.fps) if start is not None else max(0.0, to_item.start)
        t_end = t_start + dur
        self.transitions.append(
            _TransitionPlacement(
                from_item=from_item,
                to_item=to_item,
                transition=tr,
                start=t_start,
                end=t_end,
            )
        )
        return self

    def add_audio(self, clip: AudioClip) -> "Scene":
        """Add an audio clip (music, voiceover, or SFX) to the scene mixer."""
        self.audio.add(clip)
        return self

    def add_effect(self, effect: Effect) -> "Scene":
        """Add a global post-processing effect to the composed scene frame."""
        self.effects.add(effect)
        return self

    def _signature(self) -> str:
        raw = f"{self.width}x{self.height}@{self.fps}:{self.duration}:{self.seed}:{len(self.tracks)}:{self._item_counter}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    # ------------------------------------------------------------------
    # Frame rendering
    # ------------------------------------------------------------------
    def _base_canvas(self) -> Image.Image:
        if self._bg_cache is None:
            if self.transparent:
                self._bg_cache = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
            elif self.background_gradient is not None:
                c0, c1 = self.background_gradient
                self._bg_cache = linear_gradient_image(
                    self.width,
                    self.height,
                    c0,
                    c1,
                    angle_deg=self.gradient_angle,
                )
            else:
                self._bg_cache = Image.new("RGBA", (self.width, self.height), parse_color(self.background))
        return self._bg_cache.copy()

    def _render_item_fullscreen(self, item: TrackItem, t: float, frame_index: int) -> Image.Image:
        canvas = Image.new("RGBA", (self.width, self.height), (0, 0, 0, 0))
        clamped_t = max(0.0, min(item.duration, t - item.start))
        ctx = RenderContext(
            global_time=t,
            local_time=clamped_t,
            clip_duration=item.duration,
            frame_index=frame_index,
            fps=self.fps,
            scene_width=self.width,
            scene_height=self.height,
            seed=self.seed,
        )
        img, pos = item.clip.render_frame(ctx)
        composite_onto(canvas, img, pos, blend_mode="normal")
        return canvas

    def render_frame(self, t: float, *, frame_index: Optional[int] = None) -> Image.Image:
        """Deterministically render a single RGBA frame at global timestamp ``t``."""
        f_idx = int(round(t * self.fps)) if frame_index is None else int(frame_index)
        canvas = self._base_canvas()

        # Check active transitions so participating items are composited via the transition
        active_transitions = [tr for tr in self.transitions if tr.start - 1e-9 <= t < tr.end - 1e-9]
        transition_items = set()
        for tr in active_transitions:
            transition_items.add(id(tr.from_item))
            transition_items.add(id(tr.to_item))

        cam_state = self.camera.state_at(t) if self.camera is not None else None
        for layer_idx in sorted(self.tracks):
            track = self.tracks[layer_idx]
            for item in track.active_items(t):
                if id(item) in transition_items:
                    continue
                ctx = RenderContext(
                    global_time=t,
                    local_time=max(0.0, t - item.start),
                    clip_duration=item.duration,
                    frame_index=f_idx,
                    fps=self.fps,
                    scene_width=self.width,
                    scene_height=self.height,
                    seed=self.seed,
                )
                layer_img, pos = item.clip.render_frame(ctx)
                if self.camera is not None and cam_state is not None and abs(item.clip.parallax_depth - 1.0) > 1e-3:
                    d = item.clip.parallax_depth
                    shift_x = int(round(-cam_state.x * (d - 1.0)))
                    shift_y = int(round(-cam_state.y * (d - 1.0)))
                    pos = (pos[0] + shift_x, pos[1] + shift_y)
                    layer_img = self.camera.apply_dof(layer_img, depth=d, state=cam_state)
                composite_onto(
                    canvas,
                    layer_img,
                    pos,
                    blend_mode=item.blend_mode or track.blend_mode,
                    opacity=track.opacity,
                )

            # Render transitions whose target layer matches current layer
            for tr in active_transitions:
                if tr.from_item.layer == layer_idx:
                    progress = (t - tr.start) / max(1e-4, tr.end - tr.start)
                    fa = self._render_item_fullscreen(tr.from_item, t, f_idx)
                    fb = self._render_item_fullscreen(tr.to_item, t, f_idx)
                    blended = tr.transition.apply(fa, fb, progress)
                    composite_onto(canvas, blended, (0, 0))

        if self.camera is not None:
            canvas = self.camera.apply_to_frame(canvas, t)

        if self.effects.effects:
            fx_ctx = EffectContext(
                time=t,
                frame_index=f_idx,
                fps=self.fps,
                width=self.width,
                height=self.height,
                seed=self.seed,
            )
            canvas = self.effects.apply(canvas, fx_ctx)

        return canvas

    def save_frame(self, path: Union[str, Path], *, t: TimeLike = 0.0) -> Path:
        """Render and save a single frame as an image (PNG/JPG/WebP)."""
        ts = parse_time(t, fps=self.fps)
        img = self.render_frame(ts)
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.suffix.lower() in (".jpg", ".jpeg"):
            img.convert("RGB").save(out, quality=95)
        else:
            img.save(out)
        return out

    def render(
        self,
        output_path: Union[str, Path],
        *,
        profile: Optional[Union[str, RenderProfile]] = None,
        fps: Optional[float] = None,
        preview: bool = False,
        progress: bool = True,
        use_hardware: Optional[bool] = None,
        auto_duck: bool = True,
        disk_cache: bool = False,
    ) -> Path:
        """Stream-render this scene directly into FFmpeg with flat memory usage."""
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)

        prof = get_profile(profile) if isinstance(profile, str) else profile
        render_fps = float(fps if fps is not None else (prof.fps if prof and prof.fps else self.fps))
        out_w = prof.width if (prof and prof.width) else self.width
        out_h = prof.height if (prof and prof.height) else self.height
        if preview:
            out_w = max(2, int(round(out_w * 0.5)) // 2 * 2)
            out_h = max(2, int(round(out_h * 0.5)) // 2 * 2)
            render_fps = min(render_fps, 24.0)

        # Ensure even dimensions for yuv420p compatibility
        if (prof is None or not prof.supports_alpha) and out.suffix.lower() != ".gif":
            out_w = out_w if out_w % 2 == 0 else out_w + 1
            out_h = out_h if out_h % 2 == 0 else out_h + 1

        total = frame_count(self.duration, render_fps)
        cache_enabled = disk_cache or get_config().disk_cache_enabled
        if cache_enabled:
            self.cache.disk_enabled = True
            self.cache.disk_dir.mkdir(parents=True, exist_ok=True)
        sig = self._signature()

        temp_audio: Optional[Path] = None
        if self.audio.clips and out.suffix.lower() != ".gif":
            tmp_fd, tmp_name = tempfile.mkstemp(prefix="cinepy_audio_", suffix=".wav")
            import os

            os.close(tmp_fd)
            temp_audio = Path(tmp_name)
            self.audio.export_wav(temp_audio, duration=self.duration, auto_duck=auto_duck)

        try:
            writer = FFmpegWriter(
                out,
                width=out_w,
                height=out_h,
                fps=render_fps,
                profile=prof,
                audio_path=temp_audio,
                use_hardware=use_hardware,
                transparent=(self.transparent or (prof.supports_alpha if prof else False)),
            )
            tracker = RenderProgress(total, output_path=out, enabled=progress)
            with writer, tracker:
                for idx in range(total):
                    t = frame_to_seconds(idx, render_fps)
                    key = FrameCache.make_key(sig, idx)
                    cached = self.cache.get(key) if cache_enabled else None
                    if cached is not None:
                        frame = cached
                    else:
                        frame = self.render_frame(t, frame_index=idx)
                        if cache_enabled:
                            self.cache.put(key, frame)
                            self.cache.save_checkpoint(idx, total, str(out))
                    if frame.size != (out_w, out_h):
                        frame = frame.resize((out_w, out_h), Image.Resampling.LANCZOS)
                    writer.write_frame(frame)
                    tracker.advance()
        finally:
            if temp_audio is not None and temp_audio.exists():
                temp_audio.unlink(missing_ok=True)

        return out
