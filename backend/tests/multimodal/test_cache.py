"""Unit tests for MediaBytesCache and VectorCache.

No external services required — all tests use the local filesystem only.
"""

import json

import pytest

from app.multimodal.cache import MediaBytesCache, VectorCache


class TestMediaBytesCache:
    def test_get_miss_returns_none(self, tmp_cache_dir):
        cache = MediaBytesCache(tmp_cache_dir)
        assert cache.get("https://example.com/image.jpg") is None

    def test_set_and_get_roundtrip(self, tmp_cache_dir, sample_bytes):
        cache = MediaBytesCache(tmp_cache_dir)
        url = "https://example.com/photo.jpg"
        cache.set(url, sample_bytes, "image/jpeg")

        result = cache.get(url)
        assert result is not None
        raw, ct = result
        assert raw == sample_bytes
        assert ct == "image/jpeg"

    def test_different_urls_have_different_keys(self, tmp_cache_dir, sample_bytes):
        cache = MediaBytesCache(tmp_cache_dir)
        cache.set("https://example.com/a.jpg", sample_bytes, "image/jpeg")
        cache.set("https://example.com/b.jpg", b"other", "image/png")

        ra, _ = cache.get("https://example.com/a.jpg")
        rb, _ = cache.get("https://example.com/b.jpg")
        assert ra == sample_bytes
        assert rb == b"other"

    def test_overwrite_updates_value(self, tmp_cache_dir, sample_bytes):
        cache = MediaBytesCache(tmp_cache_dir)
        url = "https://example.com/img.jpg"
        cache.set(url, sample_bytes, "image/jpeg")
        cache.set(url, b"updated", "image/png")

        raw, ct = cache.get(url)
        assert raw == b"updated"
        assert ct == "image/png"

    def test_meta_file_written(self, tmp_cache_dir, sample_bytes):
        cache = MediaBytesCache(tmp_cache_dir)
        url = "https://example.com/check.jpg"
        cache.set(url, sample_bytes, "image/jpeg")

        meta_files = list(tmp_cache_dir.glob("*.json"))
        assert len(meta_files) == 1
        meta = json.loads(meta_files[0].read_text())
        assert meta["content_type"] == "image/jpeg"
        assert meta["bytes"] == len(sample_bytes)

    def test_stats_empty_dir(self, tmp_cache_dir):
        cache = MediaBytesCache(tmp_cache_dir)
        stats = cache.stats()
        assert stats["entries"] == 0
        assert stats["bytes"] == 0

    def test_stats_after_writes(self, tmp_cache_dir, sample_bytes):
        cache = MediaBytesCache(tmp_cache_dir)
        cache.set("https://example.com/a.jpg", sample_bytes, "image/jpeg")
        cache.set("https://example.com/b.jpg", b"xyz", "image/png")

        stats = cache.stats()
        assert stats["entries"] == 2
        assert stats["bytes"] > 0

    def test_clear_removes_all_entries(self, tmp_cache_dir, sample_bytes):
        cache = MediaBytesCache(tmp_cache_dir)
        cache.set("https://example.com/a.jpg", sample_bytes, "image/jpeg")
        cache.set("https://example.com/b.jpg", b"xyz", "image/png")

        removed = cache.clear()
        assert removed == 2
        assert cache.get("https://example.com/a.jpg") is None

    def test_clear_on_nonexistent_dir_returns_zero(self, tmp_cache_dir):
        cache = MediaBytesCache(tmp_cache_dir / "nonexistent")
        assert cache.clear() == 0


class TestVectorCache:
    INFERENCE_ID = ".jina-embeddings-v5-omni-small"
    VECTOR = [0.1, -0.2, 0.3] * 341 + [0.1]  # 1024 floats

    def test_get_miss_returns_none(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        assert cache.get("https://example.com/img.jpg", "image", self.INFERENCE_ID) is None

    def test_set_and_get_roundtrip(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        url = "https://example.com/img.jpg"
        cache.set(url, "image", self.INFERENCE_ID, self.VECTOR)

        result = cache.get(url, "image", self.INFERENCE_ID)
        assert result == self.VECTOR

    def test_different_modalities_are_independent(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        url = "https://example.com/asset"
        vec_image = [1.0] * 1024
        vec_video = [2.0] * 1024

        cache.set(url, "image", self.INFERENCE_ID, vec_image)
        cache.set(url, "video", self.INFERENCE_ID, vec_video)

        assert cache.get(url, "image", self.INFERENCE_ID) == vec_image
        assert cache.get(url, "video", self.INFERENCE_ID) == vec_video

    def test_different_inference_ids_are_independent(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        url = "https://example.com/img.jpg"
        vec_a = [1.0] * 1024
        vec_b = [2.0] * 1024

        cache.set(url, "image", ".model-a", vec_a)
        cache.set(url, "image", ".model-b", vec_b)

        assert cache.get(url, "image", ".model-a") == vec_a
        assert cache.get(url, "image", ".model-b") == vec_b

    def test_stats_empty(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        stats = cache.stats()
        assert stats["entries"] == 0
        assert stats["bytes"] == 0

    def test_stats_after_writes(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        cache.set("https://a.com/x", "text", self.INFERENCE_ID, self.VECTOR)
        cache.set("https://a.com/y", "image", self.INFERENCE_ID, self.VECTOR)

        stats = cache.stats()
        assert stats["entries"] == 2
        assert stats["bytes"] > 0

    def test_clear_removes_all(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        cache.set("https://a.com/x", "text", self.INFERENCE_ID, self.VECTOR)
        cache.set("https://a.com/y", "image", self.INFERENCE_ID, self.VECTOR)

        removed = cache.clear()
        assert removed == 2
        assert cache.get("https://a.com/x", "text", self.INFERENCE_ID) is None

    def test_path_structure_organises_by_modality(self, tmp_cache_dir):
        """Vector files should be nested under endpoint/modality/ for easy inspection."""
        cache = VectorCache(tmp_cache_dir)
        cache.set("https://example.com/img.jpg", "image", self.INFERENCE_ID, self.VECTOR)

        image_dirs = list(tmp_cache_dir.rglob("image"))
        assert any(d.is_dir() for d in image_dirs), "Expected an 'image' subdirectory"

    def test_json_file_contains_metadata(self, tmp_cache_dir):
        cache = VectorCache(tmp_cache_dir)
        url = "https://example.com/img.jpg"
        cache.set(url, "image", self.INFERENCE_ID, self.VECTOR)

        json_files = list(tmp_cache_dir.rglob("*.json"))
        assert len(json_files) == 1
        data = json.loads(json_files[0].read_text())
        assert data["modality"] == "image"
        assert data["dims"] == 1024
        assert data["inference_id"] == self.INFERENCE_ID
