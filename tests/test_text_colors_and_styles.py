"""Tests for multi-stop gradients, HSV, palettes, TextStyle presets, glow, 3D extrude, and per-char colors."""

import numpy as np

import cinepy as cp
from cinepy.clips.base import RenderContext


def _ctx(t: float = 0.5) -> RenderContext:
    return RenderContext(
        global_time=t, local_time=t, clip_duration=2.0, frame_index=int(t * 30), fps=30.0, scene_width=640, scene_height=360
    )


def test_color_hsv_and_palette():
    hsv = cp.rgba_to_hsv("#FF0000")
    assert abs(hsv[0]) < 1.0 and abs(hsv[1] - 1.0) < 0.01 and abs(hsv[2] - 1.0) < 0.01
    rgba = cp.hsv_to_rgba(*hsv)
    assert rgba[0] == 255 and rgba[1] == 0 and rgba[2] == 0

    pal = cp.generate_palette("#2563EB", scheme="triadic", count=3)
    assert len(pal) == 3 and all(c.startswith("#") for c in pal)


def test_multi_stop_gradients():
    lin = cp.multi_stop_linear_gradient(100, 40, ("#FF0000", "#00FF00", "#0000FF"))
    assert lin.size == (100, 40) and lin.mode == "RGBA"
    rad = cp.multi_stop_radial_gradient(80, 80, ("#FFFFFF", "#00F5D4", "#000000"))
    assert rad.size == (80, 80) and rad.mode == "RGBA"


def test_text_styles_and_themes_count():
    assert len(cp.THEMES) >= 8
    assert len(cp.TEXT_STYLES) >= 8
    for name in ("editorial_warm", "cinematic_dark", "minimal_light", "kinetic_bold", "neon_cyber", "luxury_gold", "retro_vhs", "pastel_studio"):
        assert name in cp.THEMES


def test_text_clip_glow_extrude_per_char_colors():
    clip = (
        cp.TextClip(
            "Cinepy Studio",
            style=cp.GoldLuxury,
            font_size=48,
            char_colors=["#FF2A85", "#00F5D4", "#FFE600"],
            highlight_words={"Studio": "#FFFFFF"},
        )
        .per_char_animate(start=0.0, stagger=0.03)
    )
    img0 = clip.render_source(_ctx(0.0))
    img1 = clip.render_source(_ctx(1.0))
    assert img0.mode == "RGBA" and img1.mode == "RGBA"
    assert int(np.asarray(img1)[..., 3].sum()) > int(np.asarray(img0)[..., 3].sum())


def test_shapes_and_particles():
    for shp in (
        cp.ShapeClip.star(80, points=5),
        cp.ShapeClip.polygon(80, sides=6),
        cp.ShapeClip.arrow(120, 44),
        cp.ShapeClip.callout(160, 70),
    ):
        im = shp.render_source(_ctx(0.5))
        assert im.mode == "RGBA" and int(np.asarray(im)[..., 3].sum()) > 0

    for preset in cp.ParticleEmitter.PRESETS:
        em = cp.ParticleEmitter(preset, size=(200, 120), count=20, seed=9)
        f1 = np.asarray(em.render_source(_ctx(0.4)))
        f2 = np.asarray(em.render_source(_ctx(0.4)))
        assert np.array_equal(f1, f2)
