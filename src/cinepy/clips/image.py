"""ImageClip supporting cover/contain/stretch fitting and Ken Burns pan-and-zoom."""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple, Union

from PIL import Image

from cinepy.animation.easing import EasingSpec, resolve_easing
from cinepy.clips.base import Clip, RenderContext
from cinepy.exceptions import AssetNotFoundError


def _fit_image(img: Image.Image, target_w: int, target_h: int, fit: str) -> Image.Image:
    mode = fit.strip().lower()
    src_w, src_h = img.size
    if mode == "stretch" or (src_w == target_w and src_h == target_h):
        return img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if mode == "contain":
        ratio = min(target_w / max(1, src_w), target_h / max(1, src_h))
        nw = max(1, int(round(src_w * ratio)))
        nh = max(1, int(round(src_h * ratio)))
        resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
        canvas.alpha_composite(resized, ((target_w - nw) // 2, (target_h - nh) // 2))
        return canvas
    # Default: cover
    ratio = max(target_w / max(1, src_w), target_h / max(1, src_h))
    nw = max(1, int(round(src_w * ratio)))
    nh = max(1, int(round(src_h * ratio)))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    left = max(0, (nw - target_w) // 2)
    top = max(0, (nh - target_h) // 2)
    return resized.crop((left, top, left + target_w, top + target_h))


class ImageClip(Clip):
    """Static or animated image clip with optional Ken Burns pan-and-zoom."""

    def __init__(
        self,
        source: Union[str, Path, Image.Image],
        *,
        size: Optional[Tuple[int, int]] = None,
        fit: str = "cover",
        duration: Optional[float] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(duration=duration, **kwargs)  # type: ignore[arg-type]
        if isinstance(source, Image.Image):
            self._image = source.convert("RGBA")
            self.path: Optional[Path] = None
        else:
            p = Path(source)
            if not p.exists():
                raise AssetNotFoundError(
                    f"Image file not found: {p}",
                    hint="Check the file path or pass a PIL.Image instance directly.",
                )
            with Image.open(p) as loaded:
                self._image = loaded.convert("RGBA")
            self.path = p

        self.fit = fit
        self.target_size = size
        self._ken_burns: Optional[dict] = None
        self._fitted_cache: Optional[Tuple[Tuple[int, int], Image.Image]] = None

    def ken_burns(
        self,
        *,
        zoom_start: float = 1.0,
        zoom_end: float = 1.15,
        pan_start: Tuple[float, float] = (0.5, 0.5),
        pan_end: Tuple[float, float] = (0.5, 0.5),
        easing: EasingSpec = "ease_in_out_sine",
    ) -> "ImageClip":
        """Apply smooth Ken Burns pan-and-zoom motion across the clip duration."""
        self._ken_burns = {
            "zoom_start": float(zoom_start),
            "zoom_end": float(zoom_end),
            "pan_start": (float(pan_start[0]), float(pan_start[1])),
            "pan_end": (float(pan_end[0]), float(pan_end[1])),
            "easing": easing,
        }
        return self

    def render_source(self, ctx: RenderContext) -> Image.Image:
        out_size = self.target_size or (
            (ctx.scene_width, ctx.scene_height) if self._ken_burns else self._image.size
        )
        if self._ken_burns is not None:
            kb = self._ken_burns
            dur = max(1e-4, ctx.clip_duration)
            u = resolve_easing(kb["easing"])(max(0.0, min(1.0, ctx.local_time / dur)))
            zoom = kb["zoom_start"] + (kb["zoom_end"] - kb["zoom_start"]) * u
            px = kb["pan_start"][0] + (kb["pan_end"][0] - kb["pan_start"][0]) * u
            py = kb["pan_start"][1] + (kb["pan_end"][1] - kb["pan_start"][1]) * u

            tw, th = out_size
            sw, sh = self._image.size
            base_ratio = max(tw / max(1, sw), th / max(1, sh))
            crop_w = max(1.0, tw / (base_ratio * max(1.0, zoom)))
            crop_h = max(1.0, th / (base_ratio * max(1.0, zoom)))
            cx = px * sw
            cy = py * sh
            x0 = max(0.0, min(sw - crop_w, cx - crop_w / 2.0))
            y0 = max(0.0, min(sh - crop_h, cy - crop_h / 2.0))
            cropped = self._image.crop((x0, y0, x0 + crop_w, y0 + crop_h))
            return cropped.resize((tw, th), Image.Resampling.LANCZOS)

        if self._fitted_cache is None or self._fitted_cache[0] != out_size:
            fitted = _fit_image(self._image, out_size[0], out_size[1], self.fit)
            self._fitted_cache = (out_size, fitted)
        return self._fitted_cache[1]
