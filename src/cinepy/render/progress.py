"""Render progress indicator with optional Rich UI and zero-dep ANSI fallback."""

from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Optional


def _format_bytes(size: int) -> str:
    if size < 1024:
        return f"{size}B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f}KB"
    return f"{size / (1024 * 1024):.1f}MB"


class RenderProgress:
    """Tracks FPS, ETA, frame count, and output file size during rendering."""

    def __init__(
        self,
        total_frames: int,
        *,
        output_path: Optional[Path] = None,
        enabled: bool = True,
    ) -> None:
        self.total_frames = max(1, int(total_frames))
        self.output_path = Path(output_path) if output_path is not None else None
        self.enabled = enabled
        self.completed = 0
        self._start = 0.0
        self._last_draw = 0.0
        self._rich_progress = None
        self._rich_task = None

    def __enter__(self) -> "RenderProgress":
        self._start = time.perf_counter()
        self._last_draw = self._start
        if not self.enabled:
            return self
        try:
            from rich.progress import (
                BarColumn,
                Progress,
                SpinnerColumn,
                TextColumn,
                TimeRemainingColumn,
            )

            self._rich_progress = Progress(
                SpinnerColumn(),
                TextColumn("[bold cyan]Rendering[/]"),
                BarColumn(),
                TextColumn("{task.completed}/{task.total}"),
                TextColumn("{task.fields[stats]}"),
                TimeRemainingColumn(),
            )
            self._rich_progress.__enter__()
            self._rich_task = self._rich_progress.add_task("render", total=self.total_frames, stats="")
        except ImportError:
            self._rich_progress = None
        return self

    def advance(self, steps: int = 1) -> None:
        self.completed = min(self.total_frames, self.completed + steps)
        if not self.enabled:
            return
        now = time.perf_counter()
        elapsed = max(1e-4, now - self._start)
        fps = self.completed / elapsed
        size_bytes = self.output_path.stat().st_size if (self.output_path and self.output_path.exists()) else 0
        stats = f"{fps:.1f} fps | {_format_bytes(size_bytes)}"

        if self._rich_progress is not None and self._rich_task is not None:
            self._rich_progress.update(self._rich_task, advance=steps, stats=stats)
            return

        if now - self._last_draw < 0.08 and self.completed < self.total_frames:
            return
        self._last_draw = now
        ratio = self.completed / self.total_frames
        bar_w = 24
        filled = int(round(bar_w * ratio))
        bar = "#" * filled + "-" * (bar_w - filled)
        eta = (self.total_frames - self.completed) / max(1e-4, fps)
        line = f"\r[{bar}] {ratio * 100:5.1f}% {self.completed}/{self.total_frames} | {stats} | ETA {eta:4.1f}s"
        sys.stderr.write(line)
        sys.stderr.flush()

    def __exit__(self, exc_type, exc, tb) -> None:  # type: ignore[no-untyped-def]
        if not self.enabled:
            return
        if self._rich_progress is not None:
            self._rich_progress.__exit__(exc_type, exc, tb)
        else:
            sys.stderr.write("\n")
            sys.stderr.flush()
