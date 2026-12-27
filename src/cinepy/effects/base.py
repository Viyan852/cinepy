"""Effect protocol and composable effect pipeline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, List, Protocol, runtime_checkable

from PIL import Image


@dataclass(frozen=True)
class EffectContext:
    """Frame context passed to every effect for deterministic rendering."""

    time: float
    frame_index: int
    fps: float
    width: int
    height: int
    seed: int = 42


@runtime_checkable
class Effect(Protocol):
    """Protocol implemented by all image/frame effects."""

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        """Transform ``image`` and return an RGBA Pillow image."""
        ...


class EffectPipeline:
    """Ordered sequence of effects applied to a frame."""

    def __init__(self, effects: Iterable[Effect] = ()) -> None:
        self.effects: List[Effect] = list(effects)

    def add(self, effect: Effect) -> "EffectPipeline":
        self.effects.append(effect)
        return self

    def apply(self, image: Image.Image, ctx: EffectContext) -> Image.Image:
        out = image
        for fx in self.effects:
            out = fx.apply(out, ctx)
        return out
