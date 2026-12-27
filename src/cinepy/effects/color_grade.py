"""Cinematic color grading, LUT-style presets, tinting, and chromatic aberration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import numpy as np
from PIL import Image

from cinepy.effects.base import EffectContext
from cinepy.styles.color import ColorLike, parse_color


@dataclass(frozen=True)
class ColorTint:
    """Mix a solid color tint over an image."""

    color: ColorLike = "#38BDF8"
    strength: float = 0.2

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        s = max(0.0, min(1.0, float(self.strength)))
        if s <= 1e-4:
            return image
        arr = np.asarray(image.convert("RGBA"), dtype=np.float32)
        r, g, b, _ = parse_color(self.color)
        tint = np.array([r, g, b], dtype=np.float32)
        arr[..., :3] = np.clip(arr[..., :3] * (1.0 - s) + tint * s, 0.0, 255.0)
        return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


@dataclass(frozen=True)
class ColorGrade:
    """Lift/Gamma/Gain & Temperature/Tint cinematic color grading.

    Preserves alpha channel and stays fast via vectorized NumPy operations.
    """

    temperature: float = 0.0  # -1 (cool) to +1 (warm)
    contrast: float = 1.0
    saturation: float = 1.0
    shadows_tint: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    highlights_tint: Tuple[float, float, float] = (0.0, 0.0, 0.0)
    exposure: float = 0.0  # EV stops (-2 to +2)

    @classmethod
    def teal_orange(cls, intensity: float = 0.6) -> "ColorGrade":
        k = max(0.0, min(1.5, intensity))
        return cls(
            temperature=0.14 * k,
            contrast=1.0 + 0.14 * k,
            saturation=1.0 + 0.10 * k,
            shadows_tint=(-0.05 * k, 0.03 * k, 0.09 * k),
            highlights_tint=(0.09 * k, 0.03 * k, -0.05 * k),
        )

    @classmethod
    def moody_dark(cls, intensity: float = 0.7) -> "ColorGrade":
        k = max(0.0, min(1.5, intensity))
        return cls(
            temperature=-0.10 * k,
            contrast=1.0 + 0.22 * k,
            saturation=max(0.2, 1.0 - 0.22 * k),
            exposure=-0.18 * k,
            shadows_tint=(-0.02 * k, 0.01 * k, 0.06 * k),
        )

    @classmethod
    def golden_hour(cls, intensity: float = 0.7) -> "ColorGrade":
        k = max(0.0, min(1.5, intensity))
        return cls(
            temperature=0.28 * k,
            contrast=1.0 + 0.08 * k,
            saturation=1.0 + 0.15 * k,
            exposure=0.12 * k,
            highlights_tint=(0.08 * k, 0.04 * k, -0.04 * k),
        )

    @classmethod
    def warm_vintage(cls, intensity: float = 0.65) -> "ColorGrade":
        k = max(0.0, min(1.5, intensity))
        return cls(
            temperature=0.22 * k,
            contrast=1.0 + 0.06 * k,
            saturation=max(0.3, 1.0 - 0.18 * k),
            shadows_tint=(0.06 * k, 0.03 * k, -0.02 * k),
            highlights_tint=(0.08 * k, 0.05 * k, -0.06 * k),
        )

    @classmethod
    def split_tone(
        cls,
        shadows: Tuple[float, float, float] = (-0.04, 0.02, 0.08),
        highlights: Tuple[float, float, float] = (0.08, 0.04, -0.04),
        *,
        contrast: float = 1.08,
    ) -> "ColorGrade":
        return cls(contrast=contrast, shadows_tint=shadows, highlights_tint=highlights)

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        arr = np.asarray(image.convert("RGBA"), dtype=np.float32)
        rgb = arr[..., :3] / 255.0

        if abs(self.exposure) > 1e-4:
            rgb = rgb * (2.0 ** float(self.exposure))

        if abs(self.temperature) > 1e-4:
            temp = float(self.temperature) * 0.18
            rgb[..., 0] += temp
            rgb[..., 2] -= temp

        luma = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2])[..., None]
        shadow_w = np.clip(1.0 - luma * 1.6, 0.0, 1.0)
        highlight_w = np.clip((luma - 0.35) * 1.5, 0.0, 1.0)
        rgb = rgb + shadow_w * np.array(self.shadows_tint, dtype=np.float32)
        rgb = rgb + highlight_w * np.array(self.highlights_tint, dtype=np.float32)

        if abs(self.contrast - 1.0) > 1e-4:
            rgb = (rgb - 0.5) * float(self.contrast) + 0.5

        if abs(self.saturation - 1.0) > 1e-4:
            luma2 = (0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2])[..., None]
            rgb = luma2 + (rgb - luma2) * float(self.saturation)

        arr[..., :3] = np.clip(rgb, 0.0, 1.0) * 255.0
        return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


@dataclass(frozen=True)
class ChromaticAberration:
    """Horizontal RGB channel shift for stylized glitch/lens fringe effects."""

    offset: int = 3

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        shift = int(self.offset)
        if shift == 0:
            return image
        arr = np.asarray(image.convert("RGBA"), dtype=np.uint8).copy()
        out = arr.copy()
        out[..., 0] = np.roll(arr[..., 0], shift, axis=1)
        out[..., 2] = np.roll(arr[..., 2], -shift, axis=1)
        return Image.fromarray(out, mode="RGBA")
