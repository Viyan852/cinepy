"""Tests for virtual Studio Camera, parallax, motion blur, stagger, and 30+ presets."""

import numpy as np

import cinepy as cp
from cinepy.animation import Spring


def test_camera_pan_dolly_shake_and_parallax():
    cam = cp.Camera().pan(120, -40, start=0.0, duration=2.0).dolly(1.25, start=0.0, duration=2.0).shake(8.0, start=0.5, duration=0.5)
    st0 = cam.state_at(0.0)
    st1 = cam.state_at(2.0)
    assert st0.zoom == 1.0
    assert abs(st1.zoom - 1.25) < 1e-3
    assert abs(st1.x - 120.0) < 1e-2

    bg = cam.parallax_position(320, 180, depth=0.4, state=st1, viewport_size=(640, 360))
    fg = cam.parallax_position(320, 180, depth=1.4, state=st1, viewport_size=(640, 360))
    assert bg[0] != fg[0]

    scene = cp.Scene(320, 180, fps=10, duration=1.0).set_camera(cam)
    scene.add(cp.ShapeClip.circle(60, fill="#00F5D4").move_to(160, 90).depth(0.5), start=0.0, end=1.0, layer=1)
    frame = scene.render_frame(0.5, frame_index=5)
    assert frame.size == (320, 180) and frame.mode == "RGBA"


def test_motion_presets_count_and_stagger():
    presets = cp.list_motion_presets()
    assert len(presets) >= 30
    clip = cp.ShapeClip.rect(60, 60).apply_preset("title_slam", duration=0.5)
    assert clip is not None

    lin = cp.stagger_times(4, start=0.1, step=0.1, pattern="linear")
    rev = cp.stagger_times(4, start=0.1, step=0.1, pattern="reverse")
    cen = cp.stagger_times(5, start=0.0, step=0.1, pattern="center")
    assert lin[0] < lin[-1]
    assert rev[0] > rev[-1]
    assert cen[2] == 0.0


def test_temporal_motion_blur():
    scene = cp.Scene(160, 90, fps=30, duration=1.0)
    scene.add(cp.ShapeClip.circle(32, fill="#FF2A85").move_to(140, 45, from_x=20, from_y=45, duration=0.5), start=0.0, end=1.0)
    blurred = cp.temporal_motion_blur(scene.render_frame, 0.25, fps=30, shutter_angle=180, samples=3)
    assert blurred.size == (160, 90) and blurred.mode == "RGBA"
    assert np.isfinite(np.asarray(blurred, dtype=np.float32)).all()


def test_spring_and_xfade_builder():
    sp = Spring.snappy()
    assert abs(sp.evaluate(2.0) - 1.0) < 0.01
    xf = cp.build_xfade_filter("wipe_left", duration=0.6, offset=3.0)
    assert xf == "xfade=transition=wipeleft:duration=0.600:offset=3.000"
