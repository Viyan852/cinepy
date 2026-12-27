"""Example 02: Showcases transitions across all 6 studio categories."""

from pathlib import Path

import cinepy as cp


def _make_card(label: str, c0: str, c1: str, accent: str) -> cp.GroupClip:
    g = cp.GroupClip(size=(1280, 720), duration=1.6)
    bg = cp.ImageClip(cp.multi_stop_linear_gradient(1280, 720, (c0, c1), angle_deg=130))
    star = cp.ShapeClip.star(110, points=5, fill=accent).move_to(640, 250).pop_in(0.4)
    title = cp.TextClip(label, style=cp.HeroGradient, font_size=68).move_to(640, 410)
    g.add(bg, start=0.0, end=1.6, layer=0)
    g.add(star, start=0.0, end=1.6, layer=1)
    g.add(title, start=0.0, end=1.6, layer=2)
    return g


def build_scene() -> cp.Scene:
    shots = [
        ("BASIC: DIP COLOR", "#0F172A", "#1E3A8A", "#38BDF8", "dip_black"),
        ("WIPES: IRIS OPEN", "#1E1B4B", "#7E22CE", "#E879F9", "iris_open"),
        ("SLIDES: PUSH LEFT", "#064E3B", "#0D9488", "#2DD4BF", "push_left"),
        ("SHAPES: DIAMOND", "#451A03", "#B45309", "#FBBF24", "diamond_open"),
        ("CAMERA: WHIP LEFT", "#31102F", "#BE123C", "#FB7185", "whip_left"),
        ("STYLIZED: RGB GLITCH", "#090A24", "#1D4ED8", "#00F5D4", "rgb_glitch"),
    ]
    seg_dur = 1.2
    scene = cp.Scene(1280, 720, fps=30, duration=len(shots) * seg_dur)
    prev = None
    for i, (label, c0, c1, acc, tr_name) in enumerate(shots):
        start = i * seg_dur
        card = _make_card(label, c0, c1, acc)
        item = scene.add(card, start=start, end=start + seg_dur + 0.45, layer=0)
        if prev is not None:
            scene.add_transition(prev, item, tr_name, start=start, duration=0.45)
        prev = item
    return scene


scene = build_scene()

if __name__ == "__main__":
    out = Path(__file__).with_name("transition_showcase.mp4")
    scene.render(out, preview=True)
    print(f"Saved {out}")
