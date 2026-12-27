"""Example 01: Virtual camera + multi-stop gradient hero text + particles + spring stagger."""

from pathlib import Path

import cinepy as cp


def build_scene() -> cp.Scene:
    theme = cp.THEMES["neon_cyber"]
    scene = cp.Scene(1280, 720, fps=30, duration=4.5, theme=theme)

    # Virtual studio camera with smooth dolly-in & subtle pan
    cam = cp.Camera(zoom=1.0).dolly(1.08, start=0.0, duration=4.5, easing="ease_in_out_sine").pan(18, -8, start=0.0, duration=4.5)
    scene.set_camera(cam)

    # Parallax background bokeh + foreground sparks
    scene.add(cp.ParticleEmitter("bokeh", count=28, seed=11).depth(0.4), start=0.0, end=4.5, layer=0)
    scene.add(cp.ParticleEmitter("sparks", count=35, seed=21).depth(1.25), start=0.3, end=4.5, layer=1)

    # Ambient glowing accent orbs
    orb_a = cp.ShapeClip.circle(260, fill="#7B2CBF66").move_to(250, 210).blur(44).depth(0.55).float(16, 0.45)
    orb_b = cp.ShapeClip.circle(230, fill="#00F5D455").move_to(1040, 510).blur(42).depth(0.6).float(20, 0.4, phase=1.3)
    scene.add(orb_a, start=0.0, end=4.5, layer=0)
    scene.add(orb_b, start=0.0, end=4.5, layer=0)

    # Hero card & typography
    badge = cp.ShapeClip.pill(250, 48, gradient=(theme.primary, theme.accent)).move_to(640, 240).apply_preset("pop_in", duration=0.45)
    badge_txt = cp.TextClip("CINEPY STUDIO v2", font_size=22, color="#090A24").move_to(640, 240).fade_in(0.35, start=0.1)

    hero = (
        cp.TextClip(
            "Cinema-Grade Motion",
            style=cp.CyberPulse,
            font_size=82,
        )
        .move_to(640, 350)
        .apply_preset("hero_reveal", duration=0.7)
    )
    subtitle = (
        cp.TextClip(
            "76 Transitions • Studio Camera • Per-Char Springs",
            font_size=30,
            color=theme.text_muted,
            highlight_words={"76": theme.primary, "Studio": "#FACC15", "Springs": theme.accent},
        )
        .move_to(640, 455)
        .per_char_animate(start=0.45, stagger=0.025, rise_distance=24)
    )
    bar = cp.ShapeClip.progress_bar(660, 10, fill=theme.primary, track_color="#FFFFFF26").move_to(640, 545)

    scene.add(badge, start=0.0, end=4.5, layer=2)
    scene.add(badge_txt, start=0.0, end=4.5, layer=3)
    scene.add(hero, start=0.0, end=4.5, layer=3)
    scene.add(subtitle, start=0.0, end=4.5, layer=3)
    scene.add(bar, start=0.0, end=4.5, layer=4)

    scene.add_effect(cp.Vignette(strength=0.35))
    scene.add_effect(cp.FilmGrain(amount=0.02))
    return scene


scene = build_scene()

if __name__ == "__main__":
    out = Path(__file__).with_name("studio_intro.mp4")
    scene.render(out)
    print(f"Saved {out}")
