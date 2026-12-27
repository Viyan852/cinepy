"""Stylized transitions: glitch, pixelize, wind, light leak, burn, film roll, morph (12 transitions)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageFilter

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.transitions.basic import _prep
from cinepy.transitions.registry import register_transition


@register_transition("rgb_glitch", category="stylized", description="Chromatic split & slice glitch cut.")
@dataclass(frozen=True)
class RGBGlitch:
    duration: float = 0.45
    intensity: float = 1.0

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        u = max(0.0, min(1.0, float(progress)))
        peak = 1.0 - abs(2.0 * u - 1.0)
        arr = np.asarray(Image.blend(a_img, b_img, u), dtype=np.uint8).copy()
        h, w = arr.shape[:2]
        shift = int(round(22 * self.intensity * peak))
        if shift > 0:
            arr[..., 0] = np.roll(arr[..., 0], shift, axis=1)
            arr[..., 2] = np.roll(arr[..., 2], -shift, axis=1)
            rng = np.random.default_rng(1337 + int(u * 100))
            for _ in range(int(6 * peak) + 1):
                y0 = int(rng.integers(0, max(1, h - 8)))
                bh = int(rng.integers(4, max(5, h // 12)))
                dx = int(rng.integers(-max(2, shift * 2), max(3, shift * 2)))
                arr[y0 : min(h, y0 + bh)] = np.roll(arr[y0 : min(h, y0 + bh)], dx, axis=1)
        return Image.fromarray(arr, mode="RGBA")


@register_transition("pixelize", category="stylized", description="Retro mosaic pixelate transition.")
@dataclass(frozen=True)
class Pixelize:
    duration: float = 0.55
    max_block: int = 36

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        w, h = a.size
        u = max(0.0, min(1.0, float(progress)))
        peak = 1.0 - abs(2.0 * u - 1.0)
        blk = max(1, int(round(1 + (self.max_block - 1) * peak)))
        mixed = Image.blend(a, b, u)
        if blk <= 1:
            return mixed
        sw, sh = max(1, w // blk), max(1, h // blk)
        return mixed.resize((sw, sh), Image.Resampling.NEAREST).resize((w, h), Image.Resampling.NEAREST)


@dataclass(frozen=True)
class WindTransition:
    duration: float = 0.6
    direction: str = "left"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        a = np.asarray(a_img, dtype=np.float32)
        b = np.asarray(b_img, dtype=np.float32)
        h, w = a.shape[:2]
        u = max(0.0, min(1.0, float(progress)))
        rng = np.random.default_rng(707)
        jitter = rng.uniform(0.0, 0.35, size=(h, 1)).astype(np.float32)
        xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        if self.direction == "right":
            xs = 1.0 - xs
        mask = np.clip((u * 1.45 - xs - jitter + 0.1) * 6.0, 0.0, 1.0)[..., None]
        return Image.fromarray(np.clip(a * (1.0 - mask) + b * mask, 0, 255).astype(np.uint8), mode="RGBA")


@register_transition("wind_left", category="stylized", description="Wind-blown streak wipe moving left.")
def wind_left(duration: float = 0.6) -> WindTransition:
    return WindTransition(duration=duration, direction="left")


@register_transition("wind_right", category="stylized", description="Wind-blown streak wipe moving right.")
def wind_right(duration: float = 0.6) -> WindTransition:
    return WindTransition(duration=duration, direction="right")


@register_transition("light_leak", category="stylized", description="Warm cinema light-leak flash dissolve.")
@dataclass(frozen=True)
class LightLeak:
    duration: float = 0.7

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        w, h = a_img.size
        u = max(0.0, min(1.0, float(progress)))
        peak = float(np.sin(u * np.pi))
        base = np.asarray(Image.blend(a_img, b_img, u), dtype=np.float32)
        xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        cx = 0.15 + 0.7 * u
        glow = np.exp(-((xs - cx) ** 2 + (ys - 0.45) ** 2) * 5.0) * peak
        leak = np.stack([glow * 255.0, glow * 155.0, glow * 55.0, np.zeros_like(glow)], axis=-1)
        out = np.clip(base + leak * 0.85, 0.0, 255.0)
        return Image.fromarray(out.astype(np.uint8), mode="RGBA")


@register_transition("film_burn", category="stylized", description="Organic orange film-burn flash transition.")
@dataclass(frozen=True)
class FilmBurn:
    duration: float = 0.65

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        w, h = a_img.size
        u = max(0.0, min(1.0, float(progress)))
        peak = float(np.sin(u * np.pi)) ** 1.4
        base = np.asarray(Image.blend(a_img, b_img, u), dtype=np.float32)
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        flare = np.clip(1.0 - np.sqrt(xs * xs * 0.6 + ys * ys) * 0.9, 0.0, 1.0) * peak
        burn = np.stack([flare * 255.0, flare * 110.0, flare * 20.0, np.zeros_like(flare)], axis=-1)
        return Image.fromarray(np.clip(base + burn, 0.0, 255.0).astype(np.uint8), mode="RGBA")


@register_transition("film_roll", category="stylized", description="Vertical 35mm film strip roll transition.")
@dataclass(frozen=True)
class FilmRoll:
    duration: float = 0.55
    easing: EasingSpec = "ease_in_out_expo"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        w, h = a.size
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        strip_gap = max(12, h // 18)
        canvas = Image.new("RGBA", (w, h), (10, 10, 12, 255))
        ay = int(round(-u * (h + strip_gap)))
        by = ay + h + strip_gap
        canvas.alpha_composite(a, (0, ay))
        canvas.alpha_composite(b, (0, by))
        return canvas


@register_transition("morph_blur", category="stylized", description="Gaussian defocus morph dissolve.")
@dataclass(frozen=True)
class MorphBlur:
    duration: float = 0.65
    max_blur: float = 16.0

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        u = max(0.0, min(1.0, float(progress)))
        peak = float(np.sin(u * np.pi))
        out = Image.blend(a, b, u)
        r = peak * float(self.max_blur)
        return out.filter(ImageFilter.GaussianBlur(radius=r)) if r > 0.3 else out


@register_transition("flash_zoom", category="stylized", description="Punchy white flash combined with zoom.")
@dataclass(frozen=True)
class FlashZoom:
    duration: float = 0.45

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a, b = _prep(frame_a, frame_b)
        w, h = a.size
        u = max(0.0, min(1.0, float(progress)))
        peak = float(np.exp(-((u - 0.5) * 5.0) ** 2))
        src = a if u < 0.5 else b
        z = 1.0 + 0.25 * peak
        nw, nh = int(round(w * z)), int(round(h * z))
        zoomed = src.resize((nw, nh), Image.Resampling.BILINEAR).crop(((nw - w) // 2, (nh - h) // 2, (nw - w) // 2 + w, (nh - h) // 2 + h))
        white = Image.new("RGBA", (w, h), (255, 255, 255, 255))
        return Image.blend(zoomed, white, max(0.0, min(1.0, peak * 0.9)))


@register_transition("vhs_switch", category="stylized", description="Analog VHS tracking line channel switch.")
@dataclass(frozen=True)
class VHSSwitch:
    duration: float = 0.5

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        u = max(0.0, min(1.0, float(progress)))
        a = np.asarray(a_img, dtype=np.float32)
        b = np.asarray(b_img, dtype=np.float32)
        h, w = a.shape[:2]
        band_y = int(round(u * h))
        out = a.copy()
        out[:band_y] = b[:band_y]
        rng = np.random.default_rng(404 + int(u * 60))
        y0 = max(0, band_y - 12)
        y1 = min(h, band_y + 12)
        if y1 > y0:
            noise = rng.uniform(0, 120, size=(y1 - y0, w, 1)).astype(np.float32)
            out[y0:y1, :, :3] = np.clip(out[y0:y1, :, :3] * 0.5 + noise, 0, 255)
        return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGBA")


@register_transition("ripple_fade", category="stylized", description="Concentric wave ripple crossfade.")
@dataclass(frozen=True)
class RippleFade:
    duration: float = 0.65

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        a = np.asarray(a_img, dtype=np.float32)
        b = np.asarray(b_img, dtype=np.float32)
        h, w = a.shape[:2]
        u = max(0.0, min(1.0, float(progress)))
        xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
        r = np.sqrt(xs * xs + ys * ys)
        wave = 0.5 + 0.5 * np.sin((r * 18.0 - u * 12.0))
        mask = np.clip(u * 1.4 - 0.2 + (wave - 0.5) * 0.35 * (1.0 - abs(2.0 * u - 1.0)), 0.0, 1.0)[..., None]
        return Image.fromarray(np.clip(a * (1.0 - mask) + b * mask, 0, 255).astype(np.uint8), mode="RGBA")


@register_transition("page_curl_sim", category="stylized", description="Simulated curling page turn shadow wipe.")
@dataclass(frozen=True)
class PageCurlSim:
    duration: float = 0.7
    easing: EasingSpec = "ease_in_out_cubic"

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        a_img, b_img = _prep(frame_a, frame_b)
        a = np.asarray(a_img, dtype=np.float32)
        b = np.asarray(b_img, dtype=np.float32)
        h, w = a.shape[:2]
        u = resolve_easing(self.easing)(max(0.0, min(1.0, float(progress))))
        xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
        ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
        fold = (1.0 - u) * 1.25 - 0.1 + (ys - 0.5) * 0.12
        mask = np.clip((xs - fold) * 18.0, 0.0, 1.0)[..., None]
        shadow = np.exp(-((xs - fold) * 16.0) ** 2)[..., None] * 0.45 * (1.0 - abs(2.0 * u - 1.0))
        mixed = a * (1.0 - mask) + b * mask
        mixed[..., :3] *= (1.0 - shadow)
        return Image.fromarray(np.clip(mixed, 0, 255).astype(np.uint8), mode="RGBA")
