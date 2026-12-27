"""Command-line interface for cinepy: doctor, init, render, preview."""

from __future__ import annotations

import argparse
import importlib.util
import platform
import sys
from pathlib import Path
from typing import List, Optional

from cinepy.core.scene import Scene
from cinepy.exceptions import CinepyError
from cinepy.render.ffmpeg import (
    detect_hardware_encoders,
    find_ffmpeg,
    find_ffprobe,
    get_ffmpeg_version,
)
from cinepy.render.profiles import PROFILES
from cinepy.styles.presets import THEMES
from cinepy.transitions import list_transitions, transition_categories, transition_count

_STARTER_TEMPLATE = '''"""Starter cinepy composition. Render with: cinepy render video.py -o out.mp4"""

import cinepy as cp

theme = cp.THEMES["cinematic_dark"]
scene = cp.Scene(1920, 1080, fps=30, duration=4.0, theme=theme)

badge = (
    cp.ShapeClip.pill(280, 56, fill=theme.accent)
    .at(960, 410)
    .pop_in(0.45)
)
title = (
    cp.TextClip("Built with cinepy", font_size=92, gradient=("#FFFFFF", theme.accent))
    .at(960, 540)
    .slide_in("bottom", distance=60, duration=0.6)
    .fade_in(0.5)
    .fade_out(0.5)
)
subtitle = (
    cp.TextClip("Code-first video & motion graphics engine", font_size=34, color=theme.text_muted)
    .at(960, 645)
    .fade_in(0.6, start=0.35)
)
bar = cp.ShapeClip.progress_bar(720, 10, fill=theme.accent).at(960, 740)

scene.add(badge, start=0.0, end=4.0, layer=1)
scene.add(title, start=0.0, end=4.0, layer=2)
scene.add(subtitle, start=0.2, end=4.0, layer=2)
scene.add(bar, start=0.0, end=4.0, layer=3)

if __name__ == "__main__":
    scene.render("out.mp4")
'''


def _load_scene_from_script(script_path: Path) -> Scene:
    if not script_path.exists():
        raise CinepyError(
            f"Script not found: {script_path}",
            hint="Pass the path to a Python script defining `scene` or `build_scene()`.",
        )
    spec = importlib.util.spec_from_file_location("cinepy_user_scene", str(script_path))
    if spec is None or spec.loader is None:
        raise CinepyError(f"Could not import script: {script_path}")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(script_path.parent.resolve()))
    try:
        spec.loader.exec_module(module)
    finally:
        if sys.path and sys.path[0] == str(script_path.parent.resolve()):
            sys.path.pop(0)

    if hasattr(module, "build_scene") and callable(module.build_scene):
        built = module.build_scene()
        if isinstance(built, Scene):
            return built
    if hasattr(module, "scene") and isinstance(module.scene, Scene):
        return module.scene
    raise CinepyError(
        f"No Scene found in {script_path.name}.",
        hint="Define a module-level `scene = cp.Scene(...)` or a `build_scene() -> Scene` function.",
    )


def _check_optional(module_name: str) -> str:
    return "installed" if importlib.util.find_spec(module_name) is not None else "not installed"


def cmd_doctor(_args: argparse.Namespace) -> int:
    """Run environment diagnostics for cinepy."""
    print("cinepy doctor")
    print("=" * 40)
    print(f"Python:   {platform.python_version()} ({platform.system()} {platform.machine()})")
    print(f"numpy:    {_check_optional('numpy')}")
    print(f"pillow:   {_check_optional('PIL')}")

    ok = True
    try:
        ffmpeg_path = find_ffmpeg()
        print(f"ffmpeg:   OK ({ffmpeg_path})")
        print(f"version:  {get_ffmpeg_version()}")
    except CinepyError as exc:
        ok = False
        print(f"ffmpeg:   MISSING - {exc.hint}")

    try:
        ffprobe_path = find_ffprobe()
        print(f"ffprobe:  OK ({ffprobe_path})")
    except CinepyError:
        ok = False
        print("ffprobe:  MISSING")

    if ok:
        hw = detect_hardware_encoders(verify=True)
        print(f"HW enc:   {', '.join(hw) if hw else 'none detected (will use libx264 CPU)'}")

    print("\nOptional extras:")
    for label, mod in (
        ("opencv", "cv2"),
        ("soundfile", "soundfile"),
        ("scipy", "scipy"),
        ("rich", "rich"),
        ("tts (pyttsx3)", "pyttsx3"),
        ("whisper", "faster_whisper"),
    ):
        print(f"  {label:<16} {_check_optional(mod)}")

    print("\nBuilt-in profiles:")
    print(f"  {', '.join(sorted(PROFILES))}")
    return 0 if ok else 1


def cmd_init(args: argparse.Namespace) -> int:
    """Scaffold a starter cinepy project."""
    target = Path(args.directory)
    target.mkdir(parents=True, exist_ok=True)
    script = target / "video.py"
    if script.exists() and not args.force:
        raise CinepyError(
            f"{script} already exists.",
            hint="Pass --force to overwrite the existing starter script.",
        )
    script.write_text(_STARTER_TEMPLATE, encoding="utf-8")
    print(f"Created {script}")
    print(f"Preview: cinepy preview {script} -o preview.png")
    print(f"Render:  cinepy render {script} -o out.mp4")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    """Render a Scene script to video or GIF."""
    scene = _load_scene_from_script(Path(args.script))
    output = Path(args.output) if args.output else Path(args.script).with_suffix(".mp4")
    scene.render(
        output,
        profile=args.profile,
        fps=args.fps,
        preview=args.preview,
        progress=not args.quiet,
        use_hardware=False if args.cpu else None,
        disk_cache=args.cache,
    )
    print(f"Rendered {output}")
    return 0


def cmd_preview(args: argparse.Namespace) -> int:
    """Render a single frame preview image from a Scene script."""
    scene = _load_scene_from_script(Path(args.script))
    output = Path(args.output) if args.output else Path(args.script).with_suffix(".png")
    scene.save_frame(output, t=args.time)
    print(f"Saved preview frame to {output} (t={args.time}s)")
    return 0


def cmd_list_transitions(args: argparse.Namespace) -> int:
    """List registered transitions with optional category/search filter."""
    specs = list_transitions(category=args.category, search=args.search)
    print(f"cinepy transitions ({len(specs)}/{transition_count()} total)")
    print(f"Categories: {', '.join(transition_categories())}")
    print("-" * 64)
    for sp in specs:
        print(f"  {sp.name:<18} [{sp.category:<9}] {sp.description}")
    return 0


def cmd_list_themes(_args: argparse.Namespace) -> int:
    """List built-in studio themes."""
    print("cinepy themes")
    print("-" * 64)
    for name, th in sorted(THEMES.items()):
        if name != th.name:
            continue
        print(f"  {th.name:<18} bg={th.background}  primary={th.primary}  accent={th.accent}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cinepy",
        description="Local-first, code-first video editing and motion graphics engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check FFmpeg, encoders, and Python environment.")
    p_doc.set_defaults(func=cmd_doctor)

    p_init = sub.add_parser("init", help="Create a starter cinepy video script.")
    p_init.add_argument("directory", nargs="?", default=".", help="Target directory.")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing video.py.")
    p_init.set_defaults(func=cmd_init)

    p_ren = sub.add_parser("render", help="Render a cinepy script to MP4/WebM/MOV/GIF.")
    p_ren.add_argument("script", help="Path to Python script defining `scene` or `build_scene()`.")
    p_ren.add_argument("-o", "--output", help="Output file path.")
    p_ren.add_argument("--profile", choices=sorted(PROFILES), help="Named export profile.")
    p_ren.add_argument("--fps", type=float, help="Override frame rate.")
    p_ren.add_argument("--preview", action="store_true", help="Render half-res fast preview.")
    p_ren.add_argument("--cpu", action="store_true", help="Disable hardware encoder detection.")
    p_ren.add_argument("--cache", action="store_true", help="Enable disk frame cache.")
    p_ren.add_argument("--quiet", action="store_true", help="Hide progress bar.")
    p_ren.set_defaults(func=cmd_render)

    p_prev = sub.add_parser("preview", help="Render a single PNG frame from a cinepy script.")
    p_prev.add_argument("script", help="Path to Python script.")
    p_prev.add_argument("-t", "--time", default="0.0", help="Timestamp in seconds or timecode.")
    p_prev.add_argument("-o", "--output", help="Output image path.")
    p_prev.set_defaults(func=cmd_preview)

    p_tr = sub.add_parser("list-transitions", help="List all registered transitions.")
    p_tr.add_argument("--category", choices=transition_categories(), help="Filter by category.")
    p_tr.add_argument("--search", help="Filter by name or description substring.")
    p_tr.set_defaults(func=cmd_list_transitions)

    p_th = sub.add_parser("list-themes", help="List built-in studio themes.")
    p_th.set_defaults(func=cmd_list_themes)

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except CinepyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
