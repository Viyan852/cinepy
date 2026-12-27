"""Directional & temporal shutter-angle motion blur simulation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
from PIL import Image

from cinepy.effects.base import EffectContext
from cinepy.effects.filters import DirectionalBlur


@dataclass(frozen=True)
class MotionBlur:
    """Shutter-angle directional blur effect for high-speed motion graphics."""

    shutter_angle: float = 180.0
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    strength: float = 1.0
    samples: int = 7

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        speed = float(np.hypot(self.velocity_x, self.velocity_y))
        if speed <= 0.5:
            return image
        radius = speed * (self.shutter_angle / 360.0) * 0.04 * self.strength
        if radius <= 0.4:
            return image
        angle = float(np.rad2deg(np.arctan2(self.velocity_y, self.velocity_x)))
        return DirectionalBlur(radius=min(36.0, radius), angle_deg=angle, samples=self.samples).apply(image, ctx)


def temporal_motion_blur(
    render_at: Callable[[float], Image.Image],
    t: float,
    *,
    fps: float = 30.0,
    shutter_angle: float = 180.0,
    samples: int = 5,
) -> Image.Image:
    """Simulate real camera shutter motion blur by averaging sub-frame renders."""
    n = max(1, int(samples))
    if n == 1 or shutter_angle <= 0:
        return render_at(t)
    window = (float(shutter_angle) / 360.0) / max(1.0, float(fps))
    times = np.linspace(t - window * 0.5, t + window * 0.5, n)
    acc: np.ndarray | None = None
    for sub_t in times:
        frame = np.asarray(render_at(max(0.0, float(sub_t))).convert("RGBA"), dtype=np.float32)
        acc = frame if acc is None else acc + frame
    assert acc is not None
    return Image.fromarray(np.clip(acc / float(n), 0.0, 255.0).astype(np.uint8), mode="RGBA")
