"""Tests for keyframes, property tracks, and spring physics."""

import math

from cinepy.animation import PropertyTrack, Spring, interpolate_value


def test_property_track_numeric_and_tuple():
    track = PropertyTrack(0.0)
    track.animate(0.0, 2.0, 10.0, 50.0, easing="linear")
    assert math.isclose(track.value_at(-1.0), 10.0)
    assert math.isclose(track.value_at(0.0), 10.0)
    assert math.isclose(track.value_at(1.0), 30.0)
    assert math.isclose(track.value_at(2.0), 50.0)
    assert math.isclose(track.value_at(5.0), 50.0)

    vec = interpolate_value((0.0, 100.0), (100.0, 200.0), 0.25)
    assert vec == (25.0, 125.0)


def test_property_track_color_interpolation():
    track = PropertyTrack("#000000")
    track.animate(0.0, 1.0, "#000000", "#FFFFFF", easing="linear")
    mid = track.value_at(0.5)
    assert mid[0] in (127, 128)
    assert mid[1] in (127, 128)
    assert mid[2] in (127, 128)
    assert mid[3] == 255


def test_property_track_expression_binding():
    track = PropertyTrack(0.0).bind(lambda t: t * 10.0)
    assert math.isclose(track.value_at(2.5), 25.0)


def test_spring_regimes():
    bouncy = Spring.bouncy()
    assert bouncy.evaluate(0.0) == 0.0
    peak = max(bouncy.evaluate(i * 0.02) for i in range(60))
    assert peak > 1.05  # underdamped overshoots
    assert math.isclose(bouncy.evaluate(4.0), 1.0, abs_tol=1e-2)

    crit = Spring(stiffness=100.0, damping=20.0, mass=1.0)  # zeta = 1.0
    vals = [crit.evaluate(i * 0.05) for i in range(40)]
    assert max(vals) <= 1.0 + 1e-4
    assert math.isclose(crit.evaluate(3.0), 1.0, abs_tol=1e-2)

    over = Spring(stiffness=100.0, damping=40.0, mass=1.0)  # zeta = 2.0
    assert math.isclose(over.evaluate(5.0), 1.0, abs_tol=1e-2)
