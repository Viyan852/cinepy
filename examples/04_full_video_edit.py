"""Example 04: Full video edit with color grade, transitions, callout lower-third, and outro."""

from pathlib import Path

import cinepy as cp


def build_scene() -> cp.Scene:
    theme = cp.THEMES["luxury_gold"]
    scene = cp.Scene(1280, 720, fps=30, duration=6.0, theme=theme)

    # Replace ImageClip with VideoClip("footage.mp4", in_point=1.0, out_point=4.0).speed_ramp(...) for real footage
    shot_a = (
        cp.ImageClip(cp.multi_stop_linear_gradient(1280, 720, ("#0B0907", "#1F2937", "#0E7490"), angle_deg=115), size=(1280, 720))
        .ken_burns(zoom_start=1.0, zoom_end=1.18, pan_start=(0.45, 0.5), pan_end=(0.55, 0.45))
        .add_effect(cp.ColorGrade.teal_orange(0.5))
    )
    shot_b = (
        cp.ImageClip(cp.multi_stop_linear_gradient(1280, 720, ("#1C150C", "#78350F", "#B45309"), angle_deg=135), size=(1280, 720))
        .ken_burns(zoom_start=1.15, zoom_end=1.0)
        .add_effect(cp.ColorGrade.warm_vintage(0.45))
    )
    outro_bg = cp.ImageClip(cp.multi_stop_radial_gradient(1280, 720, ("#2C2214", "#070504")), size=(1280, 720))

    item_a = scene.add(shot_a, start=0.0, end=2.6, layer=0)
    item_b = scene.add(shot_b, start=2.0, end=4.6, layer=0)
    item_c = scene.add(outro_bg, start=4.0, end=6.0, layer=0)

    scene.add_transition(item_a, item_b, "light_leak", start=2.0, duration=0.6)
    scene.add_transition(item_b, item_c, "zoom_blur", start=4.0, duration=0.6)

    # Lower-third callout card
    lt = cp.GroupClip(size=(520, 120), duration=2.4)
    lt.add(cp.ShapeClip.callout(480, 110, fill="#0B0907DD", radius=18, stroke=theme.primary, stroke_width=2).move_to(260, 60), start=0.0, end=2.4, layer=0)
    lt.add(cp.TextClip("CHAPTER 01  •  GOLDEN HOUR", font_size=26, color=theme.primary).move_to(255, 50), start=0.0, end=2.4, layer=1)
    lt.apply_preset("lower_third_left", duration=0.5).move_to(320, 600)
    scene.add(lt, start=0.3, end=2.7, layer=3)

    # Outro hero card
    outro_title = cp.TextClip("THANKS FOR WATCHING", style=cp.GoldLuxury, font_size=70).move_to(640, 350).apply_preset("hero_reveal", duration=0.6)
    arrow = cp.ShapeClip.arrow(120, 44, fill=theme.primary).move_to(640, 465).pulse(0.95, 1.08, 1.6)
    scene.add(outro_title, start=4.2, end=6.0, layer=3)
    scene.add(arrow, start=4.4, end=6.0, layer=3)

    scene.add_effect(cp.Vignette(strength=0.35))
    return scene


scene = build_scene()

if __name__ == "__main__":
    out = Path(__file__).with_name("full_video_edit.mp4")
    scene.render(out)
    print(f"Saved {out}")
