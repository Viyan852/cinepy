"""Compound/nested GroupClip to animate multiple clips together."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

from PIL import Image

from cinepy.clips.base import Clip, RenderContext
from cinepy.core.track import composite_onto


@dataclass
class _GroupChild:
    clip: Clip
    start: float
    end: Optional[float]
    layer: int
    order: int


class GroupClip(Clip):
    """Container clip that composites and transforms child clips as one unit."""

    def __init__(
        self,
        *,
        size: Tuple[int, int] = (1080, 1080),
        background: Optional[Tuple[int, int, int, int]] = None,
        duration: Optional[float] = None,
        **kwargs: object,
    ) -> None:
        super().__init__(duration=duration, **kwargs)  # type: ignore[arg-type]
        self.size = (max(1, int(size[0])), max(1, int(size[1])))
        self.background = background or (0, 0, 0, 0)
        self._children: List[_GroupChild] = []

    def add(
        self,
        clip: Clip,
        *,
        start: float = 0.0,
        end: Optional[float] = None,
        layer: int = 0,
    ) -> "GroupClip":
        """Add a child clip inside this group's local coordinate space."""
        self._children.append(
            _GroupChild(
                clip=clip,
                start=float(start),
                end=None if end is None else float(end),
                layer=int(layer),
                order=len(self._children),
            )
        )
        self._children.sort(key=lambda c: (c.layer, c.order))
        return self

    def render_source(self, ctx: RenderContext) -> Image.Image:
        gw, gh = self.size
        canvas = Image.new("RGBA", (gw, gh), self.background)
        for child in self._children:
            child_end = ctx.clip_duration if child.end is None else child.end
            if not (child.start - 1e-9 <= ctx.local_time < child_end - 1e-9):
                continue
            local_t = ctx.local_time - child.start
            child_ctx = RenderContext(
                global_time=ctx.global_time,
                local_time=local_t,
                clip_duration=max(0.0, child_end - child.start),
                frame_index=ctx.frame_index,
                fps=ctx.fps,
                scene_width=gw,
                scene_height=gh,
                seed=ctx.seed,
            )
            layer_img, pos = child.clip.render_frame(child_ctx)
            composite_onto(canvas, layer_img, pos, blend_mode=child.clip.blend_mode)
        return canvas
