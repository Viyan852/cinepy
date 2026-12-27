"""Deterministic in-memory LRU and disk frame caching with checkpoint metadata."""

from __future__ import annotations

import hashlib
import json
from collections import OrderedDict
from pathlib import Path
from typing import Optional

from PIL import Image

from cinepy.config import get_config


class FrameCache:
    """Bounded LRU frame cache with optional disk persistence for resume support."""

    def __init__(
        self,
        *,
        memory_limit: Optional[int] = None,
        disk_enabled: Optional[bool] = None,
        cache_dir: Optional[Path] = None,
        namespace: str = "default",
    ) -> None:
        cfg = get_config()
        self.memory_limit = cfg.memory_cache_frames if memory_limit is None else max(0, memory_limit)
        self.disk_enabled = cfg.disk_cache_enabled if disk_enabled is None else disk_enabled
        base_dir = Path(cache_dir) if cache_dir is not None else cfg.cache_dir
        self.namespace = hashlib.sha256(namespace.encode("utf-8")).hexdigest()[:16]
        self.disk_dir = base_dir / self.namespace
        self._lru: OrderedDict[str, Image.Image] = OrderedDict()

        if self.disk_enabled:
            self.disk_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def make_key(scene_signature: str, frame_index: int) -> str:
        """Build a deterministic cache key for a scene frame."""
        raw = f"{scene_signature}:{frame_index}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def _disk_path(self, key: str) -> Path:
        return self.disk_dir / f"{key}.png"

    def get(self, key: str) -> Optional[Image.Image]:
        """Fetch a cached frame if present in memory or on disk."""
        if key in self._lru:
            self._lru.move_to_end(key)
            return self._lru[key].copy()

        if self.disk_enabled:
            path = self._disk_path(key)
            if path.exists():
                with Image.open(path) as img:
                    loaded = img.convert("RGBA")
                self._put_memory(key, loaded)
                return loaded.copy()
        return None

    def put(self, key: str, image: Image.Image) -> None:
        """Store a frame in memory LRU and optionally persist to disk."""
        if self.memory_limit > 0:
            self._put_memory(key, image.copy())
        if self.disk_enabled:
            self.disk_dir.mkdir(parents=True, exist_ok=True)
            path = self._disk_path(key)
            tmp = path.with_suffix(".tmp")
            image.save(tmp, format="PNG")
            tmp.replace(path)

    def _put_memory(self, key: str, image: Image.Image) -> None:
        if self.memory_limit <= 0:
            return
        if key in self._lru:
            self._lru.move_to_end(key)
        self._lru[key] = image
        while len(self._lru) > self.memory_limit:
            self._lru.popitem(last=False)

    def save_checkpoint(self, last_frame: int, total_frames: int, output_path: str) -> None:
        """Write checkpoint progress metadata to disk."""
        if not self.disk_enabled:
            return
        self.disk_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "last_frame": int(last_frame),
            "total_frames": int(total_frames),
            "output_path": str(output_path),
        }
        (self.disk_dir / "checkpoint.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def load_checkpoint(self) -> Optional[dict]:
        """Read checkpoint metadata if available."""
        ckpt = self.disk_dir / "checkpoint.json"
        if not ckpt.exists():
            return None
        try:
            return json.loads(ckpt.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def clear(self) -> None:
        """Clear in-memory cache and disk entries for this namespace."""
        self._lru.clear()
        if self.disk_dir.exists():
            for child in self.disk_dir.iterdir():
                if child.is_file():
                    child.unlink(missing_ok=True)
