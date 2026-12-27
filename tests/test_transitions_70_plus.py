"""Verifies >= 70 registered transitions render valid RGBA frames with zero NaN/crash."""

import numpy as np
from PIL import Image

import cinepy as cp


def test_at_least_70_transitions_registered():
    count = cp.transition_count()
    assert count >= 70, f"Expected >= 70 transitions, got {count}"
    cats = set(cp.transition_categories())
    assert {"basic", "wipes", "slides", "shapes", "camera_fx", "stylized"}.issubset(cats)


def test_every_transition_renders_valid_frames():
    frame_a = cp.multi_stop_linear_gradient(128, 72, ("#0F172A", "#2563EB", "#00F5D4"), angle_deg=30)
    frame_b = cp.multi_stop_linear_gradient(128, 72, ("#450A0A", "#F59E0B", "#FEF08A"), angle_deg=140)

    specs = cp.list_transitions()
    assert len(specs) >= 70
    for spec in specs:
        tr = cp.resolve_transition(spec.name, duration=0.5)
        for p in (0.0, 0.25, 0.5, 0.75, 1.0):
            out = tr.apply(frame_a, frame_b, p)
            assert isinstance(out, Image.Image), f"{spec.name} did not return PIL Image"
            assert out.size == (128, 72), f"{spec.name} changed frame size"
            assert out.mode == "RGBA", f"{spec.name} mode was {out.mode}"
            arr = np.asarray(out, dtype=np.float32)
            assert np.isfinite(arr).all(), f"{spec.name} produced NaN/Inf at p={p}"
            assert arr.min() >= 0 and arr.max() <= 255


def test_search_transitions():
    whips = cp.search_transitions("whip")
    assert len(whips) >= 4
    assert all("whip" in s.name for s in whips)
