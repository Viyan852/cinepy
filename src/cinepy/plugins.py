"""Plugin registry for custom effects, transitions, and themes."""

from __future__ import annotations

from typing import Any, Callable, Dict, Generic, List, TypeVar

from cinepy.exceptions import PluginError

T = TypeVar("T")


class Registry(Generic[T]):
    """Simple named registry supporting decorator-based registration."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self._items: Dict[str, T] = {}

    def register(self, name: str, item: T | None = None, *, override: bool = False) -> Any:
        """Register an item directly or return a decorator."""
        key = name.strip().lower()
        if not key:
            raise PluginError(
                f"{self.kind} plugin name cannot be empty.",
                hint="Provide a non-empty identifier like 'neon_glow'.",
            )

        def _attach(obj: T) -> T:
            if key in self._items and not override:
                raise PluginError(
                    f"{self.kind} plugin {key!r} is already registered.",
                    hint="Pass override=True or choose a unique plugin name.",
                )
            self._items[key] = obj
            return obj

        if item is not None:
            return _attach(item)
        return _attach

    def get(self, name: str) -> T:
        """Retrieve a registered item by name."""
        key = name.strip().lower()
        if key not in self._items:
            available = ", ".join(self.list_names()) or "(none)"
            raise PluginError(
                f"Unknown {self.kind} plugin: {name!r}.",
                hint=f"Registered {self.kind} plugins: {available}.",
            )
        return self._items[key]

    def has(self, name: str) -> bool:
        """Return True if a plugin with ``name`` is registered."""
        return name.strip().lower() in self._items

    def unregister(self, name: str) -> None:
        """Remove a registered plugin if present."""
        self._items.pop(name.strip().lower(), None)

    def list_names(self) -> List[str]:
        """Return sorted names of all registered plugins."""
        return sorted(self._items)

    def all(self) -> Dict[str, T]:
        """Return a shallow copy of the registry dictionary."""
        return dict(self._items)


effects_registry: Registry[Callable[..., Any]] = Registry("effect")
transitions_registry: Registry[Callable[..., Any]] = Registry("transition")
themes_registry: Registry[Any] = Registry("theme")
text_styles_registry: Registry[Any] = Registry("text_style")


def register_effect(name: str, effect: Callable[..., Any] | None = None, *, override: bool = False) -> Any:
    """Register a custom effect factory or class."""
    return effects_registry.register(name, effect, override=override)


def register_transition(
    name: str, transition: Callable[..., Any] | None = None, *, override: bool = False
) -> Any:
    """Register a custom transition factory or class."""
    return transitions_registry.register(name, transition, override=override)


def register_theme(name: str, theme: Any = None, *, override: bool = False) -> Any:
    """Register a custom theme preset."""
    return themes_registry.register(name, theme, override=override)


def register_text_style(name: str, style: Any = None, *, override: bool = False) -> Any:
    """Register a custom reusable TextStyle preset."""
    return text_styles_registry.register(name, style, override=override)
