"""Tests for caption models, SRT/VTT roundtrip, layout balancing, and rendering."""

import cinepy as cp
from cinepy.clips.base import RenderContext


def test_srt_roundtrip():
    segs = [
        cp.CaptionSegment.from_text("Hello world from cinepy", 0.0, 2.0),
        cp.CaptionSegment.from_text("Render fast locally", 2.2, 4.0),
    ]
    srt = cp.export_srt(segs)
    parsed = cp.parse_srt(srt)
    assert len(parsed) == 2
    assert parsed[0].text == "Hello world from cinepy"
    assert abs(parsed[0].end - 2.0) < 1e-2
    assert abs(parsed[1].start - 2.2) < 1e-2


def test_vtt_roundtrip():
    segs = [cp.CaptionSegment.from_text("Testing WebVTT cues", 1.0, 3.5)]
    vtt = cp.export_vtt(segs)
    assert vtt.startswith("WEBVTT")
    parsed = cp.parse_vtt(vtt)
    assert len(parsed) == 1
    assert parsed[0].text == "Testing WebVTT cues"


def test_balance_lines_and_chunking():
    seg = cp.CaptionSegment.from_text("one two three four five six", 0.0, 3.0)
    lines = cp.balance_lines(seg.words, max_chars_per_line=15, max_lines=2)
    assert len(lines) == 2
    assert abs(len(lines[0]) - len(lines[1])) <= 1

    chunks = cp.chunk_words_into_segments(seg.words, max_words=3, max_chars=40)
    assert len(chunks) == 2


def test_kinetic_caption_renders_rgba():
    segs = [cp.CaptionSegment.from_text("Code first video engine", 0.0, 2.0)]
    assert len(cp.CAPTION_STYLES) >= 10
    for style in cp.CAPTION_STYLES:
        clip = cp.KineticCaptionClip(segs, style=style, font_size=40)
        ctx = RenderContext(
            global_time=0.5,
            local_time=0.5,
            clip_duration=2.0,
            frame_index=15,
            fps=30.0,
            scene_width=720,
            scene_height=1280,
        )
        img = clip.render_source(ctx)
        assert img.mode == "RGBA"
        assert img.width > 10 and img.height > 10
