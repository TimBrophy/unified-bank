"""
Filesystem caches for media bytes and embedding vectors.

MediaBytesCache  — stores raw downloaded bytes + content-type metadata.
                   Key = SHA-256(url). Written as .bin + .json pairs.

VectorCache      — stores embedding vectors as JSON.
                   Key = SHA-256("url::modality::inference_id").

Cache root is controlled by the MULTIMODAL_CACHE_DIR env var
(default: .cache/multimodal/ relative to the project root).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any


def _cache_root() -> Path:
    raw = os.getenv("MULTIMODAL_CACHE_DIR", "").strip()
    if raw:
        return Path(raw)
    # Walk up from this file to find the project root (contains pyproject.toml).
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "pyproject.toml").exists():
            return parent / ".cache" / "multimodal"
    return Path.home() / ".cache" / "multimodal"


def _safe_key(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", value)[:80]


def _url_hash(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:40]


class MediaBytesCache:
    """Download-once byte cache. Thread-safe for reads; last-write-wins for writes."""

    def __init__(self, cache_dir: str | Path | None = None) -> None:
        if cache_dir is not None:
            self._root = Path(cache_dir)
        else:
            self._root = _cache_root() / "bytes"

    def _paths(self, url: str) -> tuple[Path, Path]:
        key = _url_hash(url)
        return self._root / f"{key}.bin", self._root / f"{key}.json"

    def get(self, url: str) -> tuple[bytes, str] | None:
        """Return (raw_bytes, content_type) if cached, else None."""
        bin_path, meta_path = self._paths(url)
        if not bin_path.is_file() or not meta_path.is_file():
            return None
        meta = json.loads(meta_path.read_text())
        return bin_path.read_bytes(), meta.get("content_type", "application/octet-stream")

    def set(self, url: str, raw: bytes, content_type: str) -> None:
        bin_path, meta_path = self._paths(url)
        bin_path.parent.mkdir(parents=True, exist_ok=True)
        bin_path.write_bytes(raw)
        meta_path.write_text(
            json.dumps(
                {
                    "url": url[:300],
                    "content_type": content_type,
                    "bytes": len(raw),
                },
                indent=2,
            )
        )

    def stats(self) -> dict[str, Any]:
        if not self._root.is_dir():
            return {"dir": str(self._root), "entries": 0, "bytes": 0}
        bins = list(self._root.glob("*.bin"))
        total = sum(p.stat().st_size for p in bins)
        return {"dir": str(self._root), "entries": len(bins), "bytes": total}

    def clear(self) -> int:
        if not self._root.is_dir():
            return 0
        count = sum(1 for p in self._root.iterdir() if p.suffix == ".bin")
        for path in self._root.iterdir():
            path.unlink(missing_ok=True)
        return count


class VectorCache:
    """Embedding-vector cache keyed by (url, modality, inference_id)."""

    def __init__(self, cache_dir: str | Path | None = None) -> None:
        if cache_dir is not None:
            self._root = Path(cache_dir)
        else:
            self._root = _cache_root() / "vectors"

    def _path(self, url: str, modality: str, inference_id: str) -> Path:
        composite = f"{url}::{modality}::{inference_id}"
        key = hashlib.sha256(composite.encode()).hexdigest()[:40]
        endpoint = _safe_key(inference_id.lstrip("."))
        return self._root / endpoint / modality / f"{key}.json"

    def get(self, url: str, modality: str, inference_id: str) -> list[float] | None:
        path = self._path(url, modality, inference_id)
        if not path.is_file():
            return None
        data = json.loads(path.read_text())
        vec = data.get("embedding")
        return vec if isinstance(vec, list) else None

    def set(self, url: str, modality: str, inference_id: str, vector: list[float]) -> None:
        path = self._path(url, modality, inference_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "inference_id": inference_id,
                    "modality": modality,
                    "url": url[:300],
                    "dims": len(vector),
                    "embedding": vector,
                },
                indent=2,
            )
        )

    def stats(self) -> dict[str, Any]:
        if not self._root.is_dir():
            return {"dir": str(self._root), "entries": 0, "bytes": 0}
        files = list(self._root.rglob("*.json"))
        total = sum(f.stat().st_size for f in files)
        return {"dir": str(self._root), "entries": len(files), "bytes": total}

    def clear(self) -> int:
        if not self._root.is_dir():
            return 0
        removed = 0
        for path in self._root.rglob("*.json"):
            path.unlink(missing_ok=True)
            removed += 1
        return removed
