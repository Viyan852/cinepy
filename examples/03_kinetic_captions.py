"""Example 03: Styled 9:16 Reel with kinetic multi-color captions + auto-ducking audio."""

from pathlib import Path

import numpy as np

import cinepy as cp


def _synth_tone(freq: float, duration: float, amp: float = 0.2, sr: int = 48000) -> np.ndarray:
    t = np.linspace(0.0, duration, int(sr * duration), endpoint=False, dtype=np.float32)
    return (np.sin(2.0 * np.pi * freq * t) * amp).astype(np.float32)


def build_scene() -> cp.Scene:
    theme = cp.THEMES["kinetic_bold"]
    scene = cp.Scene.from_aspect("9:16", fps=30, duration=5.0, theme=theme)

    scene.add(cp.ParticleEmitter("dust", count=40, seed=5), start=0.0, end=5.0, layer=0)
    scene.add(cp.ShapeClip.progress_bar(920, 14, fill=theme.primary).move_to(540, 130), start=0.0, end=5.0, layer=4)

    header = cp.TextClip("STUDIO REELS", style=cp.BoldCreator, font_size=84).move_to(540, 440).apply_preset("title_slam", duration=0.55)
    sub = cp.TextClip("12 Kinetic Caption Styles", style=cp.GlassBadge, font_size=34).move_to(540, 560).fade_in(0.4, start=0.25)
    scene.add(header, start=0.0, end=5.0, layer=2)
    scene.add(sub, start=0.2, end=5.0, layer=2)

    segments = [
        cp.CaptionSegment.from_text("Write clean Python scripts", 0.0, 1.7),
        cp.CaptionSegment.from_text("Add neon glow captions", 1.7, 3.4),
        cp.CaptionSegment.from_text("Render 4K locally free", 3.4, 5.0),
    ]
    captions = cp.KineticCaptionClip(
        segments,
        style="highlight_swipe",
        font_size=64,
        theme=theme,
        uppercase=True,
        position="bottom",
        mobile_safe=True,
    )
    scene.add(captions, start=0.0, end=5.0, layer=5)

    # Music bed + voiceover track demonstrating automatic music ducking
    scene.add_audio(cp.AudioClip(_synth_tone(196.0, 5.0, 0.16), start=0.0, end=5.0, fade_in=0.3, fade_out=0.5, role="music"))
    scene.add_audio(cp.AudioClip(_synth_tone(392.0, 1.6, 0.30), start=1.4, end=3.0, fade_in=0.1, fade_out=0.1, role="voice"))
    scene.add_effect(cp.Vignette(strength=0.4))
    return scene


scene = build_scene()

if __name__ == "__main__":
    out = Path(__file__).with_name("kinetic_captions_v2.mp4")
    scene.render(out, preview=True)
    print(f"Saved {out}")
