"""Abstract base Clip with fluent chaining, keyframe binding, effects, and in/out points."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

from PIL import Image

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.animation.keyframe import PropertyTrack
from cinepy.animation.motion import float_offset, pulse_scale, shake_offset
from cinepy.animation.spring import Spring
from cinepy.core.transform import AnchorSpec, TransformState, apply_transform, resolve_anchor
from cinepy.effects.base import Effect, EffectContext, EffectPipeline
from cinepy.effects.composite import DropShadow, RoundedMask
from cinepy.effects.filters import GaussianBlur
from cinepy.styles.color import ColorLike


@dataclass(frozen=True)
class RenderContext:
    """Context passed to a clip when rendering a single frame."""

    global_time: float
    local_time: float
    clip_duration: float
    frame_index: int
    fps: float
    scene_width: int
    scene_height: int
    seed: int = 42


class Clip(ABC):
    """Base class for all visual clips in cinepy.

    Supports both fluent chaining (``clip.move(100, 200).scale(1.2).fade_in(0.5)``)
    and declarative placement via ``scene.add(clip, start=0, end=5, layer=2)``.
    """

    def __init__(
        self,
        *,
        duration: Optional[float] = None,
        x: Optional[float] = None,
        y: Optional[float] = None,
        anchor: AnchorSpec = "center",
        scale: float = 1.0,
        rotation: float = 0.0,
        opacity: float = 1.0,
        blend_mode: str = "normal",
        name: str = "",
    ) -> None:
        self.name = name or self.__class__.__name__
        self.duration: Optional[float] = duration
        self.in_point: float = 0.0
        self.out_point: Optional[float] = None
        self.blend_mode: str = blend_mode
        self._anchor: Tuple[float, float] = resolve_anchor(anchor)
        self._explicit_x: bool = x is not None
        self._explicit_y: bool = y is not None
        self._flip_x: bool = False
        self._flip_y: bool = False
        self.parallax_depth: float = 1.0

        self.tracks: Dict[str, PropertyTrack[Any]] = {
            "x": PropertyTrack(0.0 if x is None else float(x)),
            "y": PropertyTrack(0.0 if y is None else float(y)),
            "scale_x": PropertyTrack(float(scale)),
            "scale_y": PropertyTrack(float(scale)),
            "rotation": PropertyTrack(float(rotation)),
            "opacity": PropertyTrack(float(opacity)),
        }
        self._offsets: List[Callable[[float, RenderContext], Tuple[float, float]]] = []
        self._scale_multipliers: List[Callable[[float, RenderContext], float]] = []
        self._opacity_multipliers: List[Callable[[float, RenderContext], float]] = []
        self.effects = EffectPipeline()

    # ------------------------------------------------------------------
    # Fluent positioning & transforms
    # ------------------------------------------------------------------
    def at(self, x: float, y: float) -> "Clip":
        """Set static anchor position in pixels."""
        self._explicit_x = True
        self._explicit_y = True
        self.tracks["x"].set_constant(float(x))
        self.tracks["y"].set_constant(float(y))
        return self

    def move_to(
        self,
        x: float,
        y: float,
        *,
        from_x: Optional[float] = None,
        from_y: Optional[float] = None,
        start: float = 0.0,
        duration: Optional[float] = None,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "Clip":
        """Fluent alias for ``move(x, y, ...)``."""
        return self.move(x, y, from_x=from_x, from_y=from_y, start=start, duration=duration, easing=easing)

    def depth(self, parallax: float) -> "Clip":
        """Set virtual camera parallax depth (1.0 = focal plane, <1 = background, >1 = foreground)."""
        self.parallax_depth = max(0.0, float(parallax))
        return self

    def move(
        self,
        x: float,
        y: float,
        *,
        from_x: Optional[float] = None,
        from_y: Optional[float] = None,
        start: float = 0.0,
        duration: Optional[float] = None,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "Clip":
        """Move clip to ``(x, y)`` immediately or animate over ``duration``."""
        self._explicit_x = True
        self._explicit_y = True
        if duration is None:
            self.tracks["x"].set_constant(float(x))
            self.tracks["y"].set_constant(float(y))
        else:
            sx = self.tracks["x"].value_at(start) if from_x is None else float(from_x)
            sy = self.tracks["y"].value_at(start) if from_y is None else float(from_y)
            self.tracks["x"].animate(start, start + duration, sx, float(x), easing=easing)
            self.tracks["y"].animate(start, start + duration, sy, float(y), easing=easing)
        return self

    def anchor(self, anchor: AnchorSpec) -> "Clip":
        """Set anchor point (e.g. ``'center'``, ``'top-left'``, or ``(0.5, 0.5)``)."""
        self._anchor = resolve_anchor(anchor)
        return self

    def scale(
        self,
        factor: float,
        *,
        scale_y: Optional[float] = None,
        from_scale: Optional[float] = None,
        start: float = 0.0,
        duration: Optional[float] = None,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "Clip":
        """Set or animate uniform (or non-uniform) scale."""
        sy = float(factor) if scale_y is None else float(scale_y)
        sx = float(factor)
        if duration is None:
            self.tracks["scale_x"].set_constant(sx)
            self.tracks["scale_y"].set_constant(sy)
        else:
            s0 = self.tracks["scale_x"].value_at(start) if from_scale is None else float(from_scale)
            self.tracks["scale_x"].animate(start, start + duration, s0, sx, easing=easing)
            self.tracks["scale_y"].animate(start, start + duration, s0, sy, easing=easing)
        return self

    def rotate(
        self,
        degrees: float,
        *,
        from_degrees: Optional[float] = None,
        start: float = 0.0,
        duration: Optional[float] = None,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "Clip":
        """Set or animate clockwise rotation in degrees."""
        if duration is None:
            self.tracks["rotation"].set_constant(float(degrees))
        else:
            r0 = self.tracks["rotation"].value_at(start) if from_degrees is None else float(from_degrees)
            self.tracks["rotation"].animate(start, start + duration, r0, float(degrees), easing=easing)
        return self

    def flip(self, *, horizontal: bool = False, vertical: bool = False) -> "Clip":
        """Flip clip horizontally and/or vertically."""
        self._flip_x = horizontal
        self._flip_y = vertical
        return self

    def opacity(self, value: float) -> "Clip":
        """Set base opacity in ``[0.0, 1.0]``."""
        self.tracks["opacity"].set_constant(max(0.0, min(1.0, float(value))))
        return self

    def blend(self, mode: str) -> "Clip":
        """Set composite blend mode (normal, multiply, screen, overlay, add)."""
        self.blend_mode = mode
        return self

    # ------------------------------------------------------------------
    # Timing & keyframes
    # ------------------------------------------------------------------
    def with_duration(self, duration: float) -> "Clip":
        self.duration = max(0.0, float(duration))
        return self

    def trim(self, in_point: float = 0.0, out_point: Optional[float] = None) -> "Clip":
        """Set clip in/out trim points in seconds."""
        self.in_point = max(0.0, float(in_point))
        self.out_point = None if out_point is None else max(self.in_point, float(out_point))
        if self.out_point is not None:
            self.duration = self.out_point - self.in_point
        return self

    def keyframe(
        self,
        prop: str,
        t: float,
        value: Any,
        *,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "Clip":
        """Add a keyframe to any property track (creates track if needed)."""
        if prop not in self.tracks:
            self.tracks[prop] = PropertyTrack(value)
        self.tracks[prop].add_keyframe(t, value, easing=easing)
        return self

    def bind(self, prop: str, fn: Callable[[float], Any]) -> "Clip":
        """Bind a deterministic time function ``f(local_t) -> value`` to a property."""
        if prop not in self.tracks:
            self.tracks[prop] = PropertyTrack(fn(0.0))
        self.tracks[prop].bind(fn)
        return self

    # ------------------------------------------------------------------
    # High-level motion presets
    # ------------------------------------------------------------------
    def fade_in(
        self,
        duration: float = 0.5,
        *,
        start: float = 0.0,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "Clip":
        """Smoothly fade opacity from 0 to 1."""
        dur = max(1e-4, float(duration))
        st = float(start)
        ease_fn = resolve_easing(easing)

        def _mult(t: float, ctx: RenderContext) -> float:
            if t < st:
                return 0.0
            if t >= st + dur:
                return 1.0
            return max(0.0, min(1.0, ease_fn((t - st) / dur)))

        self._opacity_multipliers.append(_mult)
        return self

    def fade_out(
        self,
        duration: float = 0.5,
        *,
        end: Optional[float] = None,
        easing: EasingSpec = "ease_in_cubic",
    ) -> "Clip":
        """Smoothly fade opacity from 1 to 0 at the end of the clip."""
        dur = max(1e-4, float(duration))
        ease_fn = resolve_easing(easing)

        def _mult(t: float, ctx: RenderContext) -> float:
            target_end = ctx.clip_duration if end is None else float(end)
            st = target_end - dur
            if t <= st:
                return 1.0
            if t >= target_end:
                return 0.0
            return max(0.0, min(1.0, 1.0 - ease_fn((t - st) / dur)))

        self._opacity_multipliers.append(_mult)
        return self

    def slide_in(
        self,
        direction: str = "bottom",
        distance: float = 80.0,
        duration: float = 0.5,
        *,
        start: float = 0.0,
        easing: EasingSpec = "ease_out_cubic",
    ) -> "Clip":
        """Slide clip into its target position from ``direction``."""
        dur = max(1e-4, float(duration))
        st = float(start)
        d = direction.strip().lower()
        ease_fn = resolve_easing(easing)
        vec = {
            "left": (-distance, 0.0),
            "right": (distance, 0.0),
            "top": (0.0, -distance),
            "up": (0.0, -distance),
            "bottom": (0.0, distance),
            "down": (0.0, distance),
        }.get(d, (0.0, distance))

        def _offset(t: float, ctx: RenderContext) -> Tuple[float, float]:
            if t >= st + dur:
                return (0.0, 0.0)
            if t <= st:
                return vec
            u = ease_fn((t - st) / dur)
            rem = 1.0 - u
            return (vec[0] * rem, vec[1] * rem)

        self._offsets.append(_offset)
        return self

    def pop_in(
        self,
        duration: float = 0.5,
        *,
        start: float = 0.0,
        from_scale: float = 0.25,
        spring: Optional[Spring] = None,
    ) -> "Clip":
        """Springy scale-in entrance animation."""
        dur = max(1e-4, float(duration))
        st = float(start)
        sp = spring or Spring.bouncy()

        def _scale(t: float, ctx: RenderContext) -> float:
            if t <= st:
                return from_scale
            if t >= st + dur * 2.5:
                return 1.0
            val = sp.evaluate(t - st)
            return max(0.01, from_scale + (1.0 - from_scale) * val)

        self._scale_multipliers.append(_scale)
        return self

    def float(self, amplitude: float = 10.0, frequency: float = 0.5, phase: float = 0.0) -> "Clip":
        """Apply continuous sinusoidal vertical float."""
        self._offsets.append(
            lambda t, ctx: (0.0, float_offset(t, amplitude=amplitude, frequency=frequency, phase=phase))
        )
        return self

    def pulse(self, min_scale: float = 0.98, max_scale: float = 1.06, frequency: float = 1.2) -> "Clip":
        """Apply continuous smooth scale pulse."""
        self._scale_multipliers.append(
            lambda t, ctx: pulse_scale(t, min_scale=min_scale, max_scale=max_scale, frequency=frequency)
        )
        return self

    def shake(
        self,
        amplitude: float = 8.0,
        frequency: float = 28.0,
        decay: float = 0.0,
        seed: int = 7,
    ) -> "Clip":
        """Apply deterministic pseudo-random shake offset."""
        self._offsets.append(
            lambda t, ctx: shake_offset(t, amplitude=amplitude, frequency=frequency, decay=decay, seed=seed)
        )
        return self

    # ------------------------------------------------------------------
    # Effects chaining
    # ------------------------------------------------------------------
    def add_effect(self, effect: Effect) -> "Clip":
        self.effects.add(effect)
        return self

    def shadow(
        self,
        blur: float = 16.0,
        color: ColorLike = "#00000088",
        offset_x: float = 0.0,
        offset_y: float = 8.0,
    ) -> "Clip":
        self.effects.add(DropShadow(color=color, blur=blur, offset_x=offset_x, offset_y=offset_y))
        return self

    def round_corners(self, radius: float = 18.0) -> "Clip":
        self.effects.add(RoundedMask(radius=radius))
        return self

    def blur(self, radius: float = 4.0) -> "Clip":
        self.effects.add(GaussianBlur(radius=radius))
        return self

    def glow(
        self,
        color: ColorLike = "#00F5D4",
        *,
        radius: float = 18.0,
        intensity: float = 1.0,
        passes: int = 3,
    ) -> "Clip":
        """Add a multi-pass neon glow / bloom halo around this clip."""
        from cinepy.effects.glow import Glow

        self.effects.add(Glow(color=color, radius=radius, intensity=intensity, passes=passes))
        return self

    def motion_blur(
        self,
        *,
        radius: float = 10.0,
        angle_deg: float = 0.0,
        samples: int = 7,
    ) -> "Clip":
        """Add directional motion blur to this clip."""
        from cinepy.effects.filters import DirectionalBlur

        self.effects.add(DirectionalBlur(radius=radius, angle_deg=angle_deg, samples=samples))
        return self

    def apply_preset(self, name: str, *, duration: float = 0.55) -> "Clip":
        """Apply a named studio motion preset from ``animation.presets``."""
        from cinepy.animation.presets import apply_motion_preset

        return apply_motion_preset(self, name, duration=duration)

    # ------------------------------------------------------------------
    # Rendering pipeline
    # ------------------------------------------------------------------
    def evaluate_transform(self, ctx: RenderContext) -> TransformState:
        t = ctx.local_time + self.in_point
        x = float(self.tracks["x"].value_at(t)) if self._explicit_x else ctx.scene_width / 2.0
        y = float(self.tracks["y"].value_at(t)) if self._explicit_y else ctx.scene_height / 2.0

        for off_fn in self._offsets:
            dx, dy = off_fn(ctx.local_time, ctx)
            x += dx
            y += dy

        sx = float(self.tracks["scale_x"].value_at(t))
        sy = float(self.tracks["scale_y"].value_at(t))
        for sc_fn in self._scale_multipliers:
            m = sc_fn(ctx.local_time, ctx)
            sx *= m
            sy *= m

        op = float(self.tracks["opacity"].value_at(t))
        for op_fn in self._opacity_multipliers:
            op *= op_fn(ctx.local_time, ctx)

        rot = float(self.tracks["rotation"].value_at(t))
        return TransformState(
            x=x,
            y=y,
            scale_x=sx,
            scale_y=sy,
            rotation=rot,
            opacity=max(0.0, min(1.0, op)),
            anchor=self._anchor,
            flip_x=self._flip_x,
            flip_y=self._flip_y,
        )

    @abstractmethod
    def render_source(self, ctx: RenderContext) -> Image.Image:
        """Render the raw RGBA content of this clip before effects and transforms."""

    def render_frame(self, ctx: RenderContext) -> tuple[Image.Image, Tuple[int, int]]:
        """Render source image, apply effects, and apply 2D transform."""
        transform = self.evaluate_transform(ctx)
        if transform.opacity <= 1e-4 or transform.scale_x <= 1e-4 or transform.scale_y <= 1e-4:
            return Image.new("RGBA", (1, 1), (0, 0, 0, 0)), (0, 0)

        img = self.render_source(ctx).convert("RGBA")
        if self.effects.effects:
            fx_ctx = EffectContext(
                time=ctx.local_time,
                frame_index=ctx.frame_index,
                fps=ctx.fps,
                width=img.width,
                height=img.height,
                seed=ctx.seed,
            )
            img = self.effects.apply(img, fx_ctx)
        return apply_transform(img, transform)
