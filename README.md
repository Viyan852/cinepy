# `cinepy` v2 — Studio-Grade Local Video Editing, Motion Graphics & Animation Engine

`cinepy` is a deterministic, local-first Python engine for programmatic video editing, broadcast motion graphics, kinetic captions, and multi-track audio mixing. Frames stream directly into FFmpeg `stdin`, keeping RAM flat even on long 1080p/4K renders.

## Highlights in v2
- **76 Registered Cinema Transitions** across 6 categories (`basic`, `wipes`, `slides`, `shapes`, `camera_fx`, `stylized`) with string lookup (`transition_in="whip_left"`), metadata, and search (`cinepy list-transitions`).
- **Virtual 2D/2.5D Studio Camera:** Pan, dolly zoom, roll, deterministic shake, rack-focus DOF blur, and per-layer parallax depth.
- **Studio Typography:** `TextStyle` presets (`HeroGradient`, `NeonGlow`, `BoldCreator`, `EditorialSerif`, `GoldLuxury`, `CyberPulse`, `MinimalDark`, `RetroVHS`, `GlassBadge`, `OutlineImpact`), multi-stop gradients, multi-pass neon glow bloom, 3D extrude, per-character colors, word highlighting, and spring-animated per-character entrances.
- **Procedural Particles & Vector Shapes:** `ParticleEmitter` (`confetti`, `sparks`, `snow`, `dust`, `bokeh`, `rain`) plus 2x supersampled `rect`, `rounded`, `pill`, `circle`, `star`, `polygon`, `arrow`, `callout`, and auto `progress_bar`.
- **12 Kinetic Caption Styles:** `karaoke`, `word_pop`, `bounce`, `box_pill` / `pill_box`, `subtitle`, `neon_pulse`, `highlight_swipe`, `typewriter_glow`, `scale_focus`, `underline_sweep`, `dual_tone`.
- **8 Studio Themes:** `editorial_warm`, `cinematic_dark`, `minimal_light`, `kinetic_bold`, `neon_cyber`, `luxury_gold`, `retro_vhs`, `pastel_studio`.
- **30+ Motion Presets & Motion Blur:** Directional & temporal shutter-angle motion blur, cascade/wave stagger helpers, and analytic damped harmonic oscillator springs.
- **Multi-Track Audio:** Auto-ducking music under voice, RMS/beat analyzer, pluggable TTS protocol, and FFmpeg/soundfile decoding.

## Install & Verify

```bash
pip install -e .
pip install -e ".[opencv,audio,rich,dev]"
cinepy doctor
cinepy list-transitions
cinepy list-themes
```

## Quickstart

```python
import cinepy as cp

scene = cp.Scene(1280, 720, fps=30, duration=4.5, theme=cp.THEMES["neon_cyber"])
scene.set_camera(cp.Camera().dolly(1.08, duration=4.5))
scene.add(cp.ParticleEmitter("bokeh", count=24).depth(0.4), start=0, end=4.5, layer=0)
scene.add(
    cp.TextClip("Cinema-Grade Motion", style=cp.CyberPulse)
    .move_to(640, 360)
    .apply_preset("hero_reveal", duration=0.7),
    start=0,
    end=4.5,
    layer=2,
)
scene.render("intro.mp4")
```

## Examples & Tests

```bash
python examples/01_studio_intro.py
python examples/02_transition_showcase.py
python examples/03_kinetic_captions.py
python examples/04_full_video_edit.py
pytest
```
