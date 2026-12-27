"""Analytic damped harmonic oscillator spring physics."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class Spring:
    """Analytical damped harmonic oscillator returning progress from 0 -> 1.

    Supports underdamped (bouncy), critically damped (snappy, zero overshoot),
    and overdamped motion as a pure deterministic function of time ``t`` (seconds).
    """

    stiffness: float = 220.0
    damping: float = 20.0
    mass: float = 1.0
    initial_velocity: float = 0.0

    @classmethod
    def snappy(cls) -> "Spring":
        return cls(stiffness=380.0, damping=32.0, mass=1.0)

    @classmethod
    def bouncy(cls) -> "Spring":
        return cls(stiffness=260.0, damping=14.0, mass=1.0)

    @classmethod
    def gentle(cls) -> "Spring":
        return cls(stiffness=120.0, damping=18.0, mass=1.0)

    @classmethod
    def wobbly(cls) -> "Spring":
        return cls(stiffness=180.0, damping=10.0, mass=1.0)

    def evaluate(self, t: float) -> float:
        """Evaluate spring displacement at time ``t >= 0`` (starts at 0, settles at 1)."""
        if t <= 0.0:
            return 0.0

        m = max(1e-6, float(self.mass))
        k = max(1e-6, float(self.stiffness))
        c = max(0.0, float(self.damping))
        omega0 = math.sqrt(k / m)
        zeta = c / (2.0 * math.sqrt(k * m))

        x0 = -1.0  # displacement relative to target (target = 1.0)
        v0 = float(self.initial_velocity)

        if zeta < 1.0 - 1e-6:
            # Underdamped
            omega_d = omega0 * math.sqrt(1.0 - zeta * zeta)
            decay = math.exp(-zeta * omega0 * t)
            a = x0
            b = (v0 + zeta * omega0 * x0) / omega_d
            disp = decay * (a * math.cos(omega_d * t) + b * math.sin(omega_d * t))
        elif abs(zeta - 1.0) <= 1e-6:
            # Critically damped
            decay = math.exp(-omega0 * t)
            disp = decay * (x0 + (v0 + omega0 * x0) * t)
        else:
            # Overdamped
            root = math.sqrt(zeta * zeta - 1.0)
            r1 = -omega0 * (zeta - root)
            r2 = -omega0 * (zeta + root)
            c2 = (v0 - r1 * x0) / (r2 - r1)
            c1 = x0 - c2
            disp = c1 * math.exp(r1 * t) + c2 * math.exp(r2 * t)

        return 1.0 + disp

    def __call__(self, t: float) -> float:
        return self.evaluate(t)

    def as_easing(self, duration: float = 0.8) -> Callable[[float], float]:
        """Adapt this spring to a normalized ``[0, 1] -> float`` easing function."""
        dur = max(1e-4, float(duration))

        def _ease(u: float) -> float:
            if u <= 0.0:
                return 0.0
            if u >= 1.0:
                return 1.0
            return self.evaluate(u * dur)

        return _ease
