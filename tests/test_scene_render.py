"""End-to-end tests for deterministic Scene rendering, audio ducking, and FFmpeg output."""

from pathlib import Path

import numpy as np

import cinepy as cp


def _build_test_scene() -> cp.Scene:
    scene = cp.Scene(320, 180, fps=10, duration=1.0, theme=cp.THEMES["minimal"])
    box = (
        cp.ShapeClip.rounded(120, 60, radius=12, fill="#2563EB")
        .at(160, 90)
        .pop_in(0.4)
        .shadow(blur=8, color="#00000044", offset_y=4)
    )
    txt = cp.TextClip("Hi", font_size=28, color="#FFFFFF").at(160, 90).fade_in(0.3)
    scene.add(box, start=0.0, end=1.0, layer=1)
    scene.add(txt, start=0.0, end=1.0, layer=2)
    scene.add_effect(cp.FilmGrain(amount=0.03, seed=7))
    return scene


def test_deterministic_frames():
    s1 = _build_test_scene()
    s2 = _build_test_scene()
    f1 = np.asarray(s1.render_frame(0.3, frame_index=3))
    f2 = np.asarray(s2.render_frame(0.3, frame_index=3))
    assert np.array_equal(f1, f2)


def test_render_mp4_and_gif(tmp_path: Path):
    scene = _build_test_scene()
    mp4 = tmp_path / "out.mp4"
    scene.render(mp4, progress=False, use_hardware=False)
    assert mp4.exists() and mp4.stat().st_size > 1000
    meta = cp.probe_video(mp4)
    assert meta.width == 320 and meta.height == 180

    gif = tmp_path / "out.gif"
    scene.render(gif, profile="gif", fps=8, progress=False)
    assert gif.exists() and gif.stat().st_size > 500


def test_audio_ducking_and_beat_sync():
    sr = 48000
    t = np.linspace(0.0, 2.0, sr * 2, endpoint=False, dtype=np.float32)
    music = 0.5 * np.sin(2.0 * np.pi * 220.0 * t)
    voice = np.zeros_like(t)
    voice[sr // 2 : sr] = 0.6 * np.sin(2.0 * np.pi * 440.0 * t[sr // 2 : sr])

    mixer = cp.AudioMixer(sample_rate=sr)
    mixer.add(cp.AudioClip(music, start=0.0, end=2.0, role="music"))
    unducked = mixer.mix(duration=2.0, auto_duck=False)

    mixer.add(cp.AudioClip(voice, start=0.0, end=2.0, role="voice"))
    ducked_with_voice = mixer.mix(duration=2.0, auto_duck=True)
    assert ducked_with_voice.shape == (sr * 2, 2)
    assert np.max(np.abs(ducked_with_voice)) <= 1.0

    # Verify duck envelope actually reduces music region under voice
    env_duck = mixer._compute_duck_envelope(np.stack([voice, voice], axis=1))
    assert float(np.mean(env_duck[int(0.6 * sr) : int(0.9 * sr)])) < 0.5
    assert float(np.mean(env_duck[int(1.4 * sr) : int(1.9 * sr)])) > 0.9

    # Beat envelope analysis
    pulse_wave = np.zeros(sr * 2, dtype=np.float32)
    for sec in (0.4, 1.0, 1.6):
        idx = int(sec * sr)
        pulse_wave[idx : idx + int(0.06 * sr)] = 0.9
    env = cp.analyze_audio(pulse_wave, sample_rate=sr)
    assert len(env.beat_times) >= 2
    assert unducked.shape[0] == sr * 2


def test_offline_voice_auto_sync(tmp_path: Path):
    provider = cp.OfflineTimingProvider(words_per_minute=180)
    results, segments = cp.auto_sync_captions(
        ["Welcome to cinepy", "Build videos with code"],
        provider,
        tmp_path / "voice",
    )
    assert len(results) == 2
    assert len(segments) == 2
    assert results[0].audio_path.exists()
    assert segments[1].start > segments[0].end
