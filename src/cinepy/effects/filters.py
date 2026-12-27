"""Raster image filters: blur, vignette, film grain, color adjustments, grayscale, sepia."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

from cinepy.effects.base import EffectContext


@dataclass(frozen=True)
class GaussianBlur:
    """Apply a Gaussian blur to an image.

    When ``pad`` is True (default), expands transparent edges so blurred shapes
    and glowing orbs never clip into hard rectangular borders.
    """

    radius: float = 4.0
    pad: bool = True

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        r = float(self.radius)
        if r <= 0:
            return image
        rgba = image.convert("RGBA")
        if self.pad:
            # Skip padding for full opaque frames so scene-wide blurs preserve dimensions
            alpha_extrema = rgba.getextrema()[3]
            if alpha_extrema[0] < 255:
                margin = max(2, int(round(r * 2.5)))
                padded = Image.new("RGBA", (rgba.width + margin * 2, rgba.height + margin * 2), (0, 0, 0, 0))
                padded.paste(rgba, (margin, margin))
                return padded.filter(ImageFilter.GaussianBlur(radius=r))
        return rgba.filter(ImageFilter.GaussianBlur(radius=r))


@dataclass(frozen=True)
class Vignette:
    """Apply a soft cinematic edge vignette."""

    strength: float = 0.45
    radius: float = 0.85

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        s = max(0.0, min(1.0, float(self.strength)))
        if s <= 1e-4:
            return image
        arr = np.asarray(image.convert("RGBA"), dtype=np.float32)
        h, w = arr.shape[:2]
        xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        dist = np.sqrt(xs * xs + ys * ys)
        mask = np.clip((dist - self.radius * 0.45) / max(1e-4, self.radius), 0.0, 1.0)
        factor = (1.0 - s * (mask ** 1.8))[..., None]
        arr[..., :3] = np.clip(arr[..., :3] * factor, 0.0, 255.0)
        return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


@dataclass(frozen=True)
class FilmGrain:
    """Apply deterministic monochrome film grain keyed by frame index."""

    amount: float = 0.08
    seed: int = 101

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        amt = max(0.0, min(1.0, float(self.amount)))
        if amt <= 1e-4:
            return image
        arr = np.asarray(image.convert("RGBA"), dtype=np.float32)
        h, w = arr.shape[:2]
        rng = np.random.default_rng(int(ctx.seed) + int(self.seed) * 1009 + int(ctx.frame_index))
        noise = rng.normal(0.0, amt * 127.0, size=(h, w, 1)).astype(np.float32)
        arr[..., :3] = np.clip(arr[..., :3] + noise, 0.0, 255.0)
        return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


@dataclass(frozen=True)
class Brightness:
    """Adjust brightness (1.0 = unchanged)."""

    factor: float = 1.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        rgba = image.convert("RGBA")
        rgb = ImageEnhance.Brightness(rgba.convert("RGB")).enhance(max(0.0, float(self.factor)))
        rgb.putalpha(rgba.split()[3])
        return rgb.convert("RGBA")


@dataclass(frozen=True)
class Contrast:
    """Adjust contrast (1.0 = unchanged)."""

    factor: float = 1.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        rgba = image.convert("RGBA")
        rgb = ImageEnhance.Contrast(rgba.convert("RGB")).enhance(max(0.0, float(self.factor)))
        rgb.putalpha(rgba.split()[3])
        return rgb.convert("RGBA")


@dataclass(frozen=True)
class Saturation:
    """Adjust color saturation (1.0 = unchanged, 0.0 = grayscale)."""

    factor: float = 1.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        rgba = image.convert("RGBA")
        rgb = ImageEnhance.Color(rgba.convert("RGB")).enhance(max(0.0, float(self.factor)))
        rgb.putalpha(rgba.split()[3])
        return rgb.convert("RGBA")


@dataclass(frozen=True)
class Grayscale:
    """Convert RGB channels to grayscale while preserving alpha."""

    amount: float = 1.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        return Saturation(factor=max(0.0, 1.0 - float(self.amount))).apply(image, ctx)


@dataclass(frozen=True)
class Sepia:
    """Apply a warm sepia tone."""

    amount: float = 1.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        amt = max(0.0, min(1.0, float(self.amount)))
        if amt <= 1e-4:
            return image
        arr = np.asarray(image.convert("RGBA"), dtype=np.float32)
        rgb = arr[..., :3]
        sepia_matrix = np.array(
            [
                [0.393, 0.769, 0.189],
                [0.349, 0.686, 0.168],
                [0.272, 0.534, 0.131],
            ],
            dtype=np.float32,
        )
        toned = np.clip(rgb @ sepia_matrix.T, 0.0, 255.0)
        arr[..., :3] = rgb * (1.0 - amt) + toned * amt
        return Image.fromarray(arr.astype(np.uint8), mode="RGBA")


@dataclass(frozen=True)
class DirectionalBlur:
    """Fast box-averaged directional motion blur at any angle (degrees)."""

    radius: float = 10.0
    angle_deg: float = 0.0
    samples: int = 9

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        r = max(0.0, float(self.radius))
        if r <= 0.3:
            return image
        arr = np.asarray(image.convert("RGBA"), dtype=np.float32)
        rad = np.deg2rad(self.angle_deg)
        dx, dy = float(np.cos(rad)), float(np.sin(rad))
        n = max(3, int(self.samples))
        offsets = np.linspace(-r, r, n)
        h, w = arr.shape[:2]
        acc = np.zeros_like(arr)
        for off in offsets:
            sx = int(round(off * dx))
            sy = int(round(off * dy))
            shifted = np.roll(np.roll(arr, sy, axis=0), sx, axis=1)
            # Zero-out wrapped edges to avoid tiling artifacts
            if sx > 0:
                shifted[:, : min(sx, w)] = 0
            elif sx < 0:
                shifted[:, max(0, w + sx) :] = 0
            if sy > 0:
                shifted[: min(sy, h), :] = 0
            elif sy < 0:
                shifted[max(0, h + sy) :, :] = 0
            acc += shifted
        acc /= float(n)
        return Image.fromarray(np.clip(acc, 0.0, 255.0).astype(np.uint8), mode="RGBA")


@dataclass(frozen=True)
class Sharpen:
    """Crisp unsharp-mask sharpening filter."""

    amount: float = 1.2
    radius: float = 1.5

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        rgba = image.convert("RGBA")
        pct = int(max(0, round(self.amount * 100)))
        rgb = rgba.convert("RGB").filter(ImageFilter.UnsharpMask(radius=self.radius, percent=pct, threshold=2))
        rgb.putalpha(rgba.split()[3])
        return rgb.convert("RGBA")


@dataclass(frozen=True)
class Exposure:
    """Adjust exposure in EV stops (0.0 = unchanged)."""

    ev: float = 0.0

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        if abs(self.ev) <= 1e-4:
            return image
        arr = np.asarray(image.convert("RGBA"), dtype=np.float32)
        gain = 2.0 ** float(self.ev)
        arr[..., :3] = np.clip(arr[..., :3] * gain, 0.0, 255.0)
        return Image.fromarray(arr.astype(np.uint8), mode="RGBA")
