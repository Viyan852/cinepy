"""Virtual 2D/2.5D studio camera with pan, zoom, shake, dolly, parallax, and rack focus."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Tuple

from PIL import Image, ImageFilter

from cinepy.animation.easing import EasingSpec
from cinepy.animation.keyframe import PropertyTrack
from cinepy.animation.motion import shake_offset


@dataclass(frozen=True)
class CameraState:
    """Evaluated camera state at time ``t``."""

    x: float
    y: float
    zoom: float
    rotation: float
    focus_depth: float
    dof_blur: float


class Camera:
    """Virtual 2D/2.5D studio camera rig attached to a Scene."""

    def __init__(
        self,
        *,
        x: float = 0.0,
        y: float = 0.0,
        zoom: float = 1.0,
        rotation: float = 0.0,
        focus_depth: float = 1.0,
        dof_blur: float = 0.0,
    ) -> None:
        self.x_track: PropertyTrack[float] = PropertyTrack(float(x))
        self.y_track: PropertyTrack[float] = PropertyTrack(float(y))
        self.zoom_track: PropertyTrack[float] = PropertyTrack(float(zoom))
        self.rot_track: PropertyTrack[float] = PropertyTrack(float(rotation))
        self.focus_track: PropertyTrack[float] = PropertyTrack(float(focus_depth))
        self.dof_track: PropertyTrack[float] = PropertyTrack(float(dof_blur))
        self._shakes: list[tuple[float, float, float, float, int]] = []

    def pan(
        self,
        dx: float,
        dy: float,
        *,
        start: float = 0.0,
        duration: float = 1.0,
        easing: EasingSpec = "ease_in_out_cubic",
    ) -> "Camera":
        x0 = self.x_track.value_at(start)
        y0 = self.y_track.value_at(start)
        self.x_track.animate(start, start + duration, x0, float(dx), easing=easing)
        self.y_track.animate(start, start + duration, y0, float(dy), easing=easing)
        return self

    def dolly(
        self,
        zoom_to: float,
        *,
        from_zoom: Optional[float] = None,
        start: float = 0.0,
        duration: float = 1.5,
        easing: EasingSpec = "ease_in_out_cubic",
    ) -> "Camera":
        z0 = self.zoom_track.value_at(start) if from_zoom is None else float(from_zoom)
        self.zoom_track.animate(start, start + duration, z0, max(0.1, float(zoom_to)), easing=easing)
        return self

    def roll(
        self,
        degrees: float,
        *,
        start: float = 0.0,
        duration: float = 1.0,
        easing: EasingSpec = "ease_in_out_cubic",
    ) -> "Camera":
        r0 = self.rot_track.value_at(start)
        self.rot_track.animate(start, start + duration, r0, float(degrees), easing=easing)
        return self

    def rack_focus(
        self,
        depth_to: float,
        *,
        blur: float = 6.0,
        start: float = 0.0,
        duration: float = 0.8,
        easing: EasingSpec = "ease_in_out_sine",
    ) -> "Camera":
        d0 = self.focus_track.value_at(start)
        self.focus_track.animate(start, start + duration, d0, float(depth_to), easing=easing)
        self.dof_track.set_constant(max(0.0, float(blur)))
        return self

    def shake(
        self,
        amplitude: float = 10.0,
        *,
        frequency: float = 22.0,
        decay: float = 0.0,
        start: float = 0.0,
        duration: Optional[float] = None,
        seed: int = 19,
    ) -> "Camera":
        end = float("inf") if duration is None else start + max(0.0, duration)
        self._shakes.append((float(start), float(end), float(amplitude), float(frequency), int(seed)))
        return self

    def state_at(self, t: float) -> CameraState:
        x = float(self.x_track.value_at(t))
        y = float(self.y_track.value_at(t))
        for st, en, amp, freq, seed in self._shakes:
            if st <= t <= en:
                sx, sy = shake_offset(t - st, amplitude=amp, frequency=freq, seed=seed)
                x += sx
                y += sy
        return CameraState(
            x=x,
            y=y,
            zoom=max(0.1, float(self.zoom_track.value_at(t))),
            rotation=float(self.rot_track.value_at(t)),
            focus_depth=float(self.focus_track.value_at(t)),
            dof_blur=max(0.0, float(self.dof_track.value_at(t))),
        )

    def parallax_position(
        self,
        wx: float,
        wy: float,
        *,
        depth: float,
        state: CameraState,
        viewport_size: Tuple[int, int],
    ) -> Tuple[float, float, float]:
        """Project a point ``(wx, wy)`` with parallax ``depth`` (1.0 = focal plane)."""
        vw, vh = viewport_size
        cx, cy = vw / 2.0, vh / 2.0
        eff_zoom = 1.0 + (state.zoom - 1.0) * depth
        rx = (wx - cx - state.x * depth) * eff_zoom
        ry = (wy - cy - state.y * depth) * eff_zoom
        if abs(state.rotation) > 1e-4:
            rad = math.radians(-state.rotation)
            cos_a, sin_a = math.cos(rad), math.sin(rad)
            rx, ry = rx * cos_a - ry * sin_a, rx * sin_a + ry * cos_a
        return (cx + rx, cy + ry, eff_zoom)

    def apply_dof(self, image: Image.Image, *, depth: float, state: CameraState) -> Image.Image:
        """Apply shallow depth-of-field blur proportional to distance from ``focus_depth``."""
        if state.dof_blur <= 0.15:
            return image
        dist = abs(depth - state.focus_depth)
        radius = min(18.0, dist * state.dof_blur)
        if radius <= 0.35:
            return image
        return image.filter(ImageFilter.GaussianBlur(radius=radius))

    def apply_to_frame(self, frame: Image.Image, t: float) -> Image.Image:
        """Apply final camera pan/zoom/rotation onto a full-frame RGBA image."""
        st = self.state_at(t)
        if abs(st.x) < 0.25 and abs(st.y) < 0.25 and abs(st.zoom - 1.0) < 1e-3 and abs(st.rotation) < 0.05:
            return frame
        w, h = frame.size
        src = frame.convert("RGBA")
        if abs(st.zoom - 1.0) >= 1e-3:
            zw = max(2, int(round(w * st.zoom)))
            zh = max(2, int(round(h * st.zoom)))
            src = src.resize((zw, zh), Image.Resampling.BILINEAR)
        if abs(st.rotation) >= 0.05:
            src = src.rotate(-st.rotation, resample=Image.Resampling.BICUBIC, expand=True)
        left = int(round((src.width - w) / 2.0 + st.x))
        top = int(round((src.height - h) / 2.0 + st.y))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.paste(src, (-left, -top))
        return canvas
