"""Tests for CLI doctor, init, preview, and plugin registries."""

from pathlib import Path

import cinepy as cp
from cinepy.cli import main


def test_cli_doctor(capsys):
    rc = main(["doctor"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "cinepy doctor" in out
    assert "ffmpeg:" in out
    assert "Built-in profiles:" in out


def test_cli_init_and_preview(tmp_path: Path, capsys):
    proj = tmp_path / "demo"
    assert main(["init", str(proj)]) == 0
    script = proj / "video.py"
    assert script.exists()

    png = proj / "frame.png"
    assert main(["preview", str(script), "-t", "0.5", "-o", str(png)]) == 0
    assert png.exists() and png.stat().st_size > 1000


def test_plugin_registry():
    @cp.register_effect("test_invert_demo", override=True)
    def _dummy(img, ctx):
        return img

    assert cp.effects_registry.has("test_invert_demo")
    assert cp.effects_registry.get("test_invert_demo") is _dummy
    cp.effects_registry.unregister("test_invert_demo")
    assert not cp.effects_registry.has("test_invert_demo")


def test_cli_list_transitions_and_themes(capsys):
    assert main(["list-transitions"]) == 0
    out = capsys.readouterr().out
    assert "whip_left" in out
    assert "rgb_glitch" in out

    assert main(["list-transitions", "--category", "wipes"]) == 0
    out_w = capsys.readouterr().out
    assert "iris_open" in out_w

    assert main(["list-themes"]) == 0
    out_t = capsys.readouterr().out
    assert "luxury_gold" in out_t
    assert "pastel_studio" in out_t
