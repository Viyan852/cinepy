"""Transition registry with decorator registration, metadata, categories, and search."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Protocol, Union, runtime_checkable

from PIL import Image

from cinepy.plugins import transitions_registry


@runtime_checkable
class Transition(Protocol):
    """Protocol implemented by all cinepy transitions."""

    duration: float

    def apply(self, frame_a: Image.Image, frame_b: Image.Image, progress: float) -> Image.Image:
        """Blend outgoing ``frame_a`` into incoming ``frame_b`` at ``progress`` in [0, 1]."""
        ...


@dataclass(frozen=True)
class TransitionSpec:
    """Metadata describing a registered transition."""

    name: str
    category: str
    description: str
    factory: Callable[..., Transition]


_TRANSITION_SPECS: Dict[str, TransitionSpec] = {}


def register_transition(
    name: str,
    *,
    category: str = "basic",
    description: str = "",
    override: bool = True,
) -> Callable[[Callable[..., Transition]], Callable[..., Transition]]:
    """Decorator registering a transition factory/class with metadata."""
    key = name.strip().lower()

    def _decorator(obj: Callable[..., Transition]) -> Callable[..., Transition]:
        _TRANSITION_SPECS[key] = TransitionSpec(
            name=key,
            category=category.strip().lower(),
            description=description,
            factory=obj,
        )
        transitions_registry.register(key, obj, override=override)
        return obj

    return _decorator


def resolve_transition(
    spec: Union[str, Transition],
    *,
    duration: float = 0.6,
    **kwargs: object,
) -> Transition:
    """Resolve a transition name string or existing Transition instance."""
    if not isinstance(spec, str):
        return spec
    key = spec.strip().lower()
    if key not in _TRANSITION_SPECS:
        available = ", ".join(sorted(_TRANSITION_SPECS)[:12])
        raise KeyError(
            f"Unknown transition {spec!r}. Examples: {available}... "
            f"(run `cinepy list-transitions` to view all {len(_TRANSITION_SPECS)})."
        )
    factory = _TRANSITION_SPECS[key].factory
    return factory(duration=duration, **kwargs)


def list_transitions(
    *,
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> List[TransitionSpec]:
    """List registered transition specs filtered by category and/or search substring."""
    cat = category.strip().lower() if category else None
    q = search.strip().lower() if search else None
    out: List[TransitionSpec] = []
    for key in sorted(_TRANSITION_SPECS):
        spec = _TRANSITION_SPECS[key]
        if cat and spec.category != cat:
            continue
        if q and q not in spec.name and q not in spec.description.lower() and q not in spec.category:
            continue
        out.append(spec)
    return out


def transition_categories() -> List[str]:
    return sorted({spec.category for spec in _TRANSITION_SPECS.values()})


def transition_count() -> int:
    return len(_TRANSITION_SPECS)


def search_transitions(query: str) -> List[TransitionSpec]:
    return list_transitions(search=query)
