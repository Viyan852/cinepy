"""Tests for timecode parsing/formatting and easing curves."""

import math
import pytest

import cinepy as cp
from cinepy.animation import EASINGS, cubic_bezier, resolve_easing
from cinepy.core.time import format_srt_time, format_vtt_time


def test_parse_time_formats():
    assert cp.parse_time(0) == 0.0
    assert cp.parse_time(2.5) == 2.5
    assert math.isclose(cp.parse_time("00:01:23.5"), 83.5)
    assert math.isclose(cp.parse_time("01:23,500"), 83.5)
    assert math.isclose(cp.parse_time("1:05"), 65.0)
    assert math.isclose(cp.parse_time("500ms"), 0.5)
    assert math.isclose(cp.parse_time("2.5s"), 2.5)
    assert math.isclose(cp.parse_time("1.5m"), 90.0)
    assert math.isclose(cp.parse_time("45f", fps=30.0), 1.5)


def test_parse_time_errors():
    with pytest.raises(cp.TimecodeError):
        cp.parse_time(-1.0)
    with pytest.raises(cp.TimecodeError):
        cp.parse_time("bad:time")
    with pytest.raises(cp.TimecodeError):
        cp.parse_time("00:00:75")


def test_format_and_frame_conversion():
    assert cp.format_timecode(83.5) == "00:01:23.500"
    assert format_srt_time(83.5) == "00:01:23,500"
    assert format_vtt_time(83.5) == "00:01:23.500"
    assert cp.seconds_to_frame(1.5, 30.0) == 45
    assert math.isclose(cp.frame_to_seconds(45, 30.0), 1.5)


def test_all_easings_endpoints():
    for name, fn in EASINGS.items():
        assert math.isclose(fn(0.0), 0.0, abs_tol=1e-5), f"{name}(0) != 0"
        assert math.isclose(fn(1.0), 1.0, abs_tol=1e-5), f"{name}(1) != 1"
        mid = fn(0.5)
        assert math.isfinite(mid)
        assert resolve_easing(name) is fn


def test_cubic_bezier():
    ease = cubic_bezier(0.25, 0.1, 0.25, 1.0)
    assert math.isclose(ease(0.0), 0.0, abs_tol=1e-5)
    assert math.isclose(ease(1.0), 1.0, abs_tol=1e-5)
    assert 0.5 < ease(0.5) < 1.0
