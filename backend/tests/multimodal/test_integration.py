"""Integration tests for OmniEmbedder against a real EIS endpoint.

Skipped automatically when ELASTICSEARCH_URL or ELASTIC_API_KEY are not set.
Run with real credentials against the PA Media Serverless EU cluster.

    cd backend && uv run pytest tests/multimodal/test_integration.py -v
"""

from __future__ import annotations

import math
import os

import pytest

from app.multimodal.embed import OmniEmbedder

# ---------------------------------------------------------------------------
# Test assets
# ---------------------------------------------------------------------------
IMAGE_URL = "https://images.unsplash.com/photo-1542838132-92c53300491e?w=400"
VIDEO_URL = "https://www.w3schools.com/html/mov_bbb.mp4"
AUDIO_URL = "https://upload.wikimedia.org/wikipedia/commons/c/c8/Example.ogg"


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


needs_credentials = pytest.mark.skipif(
    not (os.getenv("ELASTICSEARCH_URL") and os.getenv("ELASTIC_API_KEY")),
    reason="Integration test requires ELASTICSEARCH_URL and ELASTIC_API_KEY",
)


@pytest.fixture(scope="module")
def embedder(tmp_path_factory):
    """Single embedder instance reused across the module — caches hits speed up reruns."""
    cache_dir = str(tmp_path_factory.mktemp("omni_cache"))
    return OmniEmbedder.from_env(cache_dir=cache_dir)


@needs_credentials
class TestAllModalities:
    def test_text_returns_1024d_vector(self, embedder):
        vec = embedder.embed_text("A breaking news story about a football match in London.")
        assert isinstance(vec, list)
        assert len(vec) == 1024
        assert all(isinstance(v, float) for v in vec[:10])

    def test_image_returns_1024d_vector(self, embedder):
        vec = embedder.embed_image_url(IMAGE_URL)
        assert len(vec) == 1024

    def test_combined_returns_1024d_vector(self, embedder):
        vec = embedder.embed_combined("Sports photographer at a major event", IMAGE_URL)
        assert len(vec) == 1024

    def test_video_returns_1024d_vector(self, embedder):
        vec = embedder.embed_video_url(VIDEO_URL)
        assert len(vec) == 1024

    def test_audio_returns_1024d_vector(self, embedder):
        vec = embedder.embed_audio_url(AUDIO_URL)
        assert len(vec) == 1024

    def test_combined_is_closer_to_image_than_unrelated_text(self, embedder):
        """Combined caption+image should be closer to the image than unrelated text is."""
        vec_image = embedder.embed_image_url(IMAGE_URL)
        vec_combined = embedder.embed_combined("Produce market photography", IMAGE_URL)
        vec_unrelated_text = embedder.embed_text("Quarterly financial results for Q3.")

        sim_combined = _cosine(vec_image, vec_combined)
        sim_unrelated = _cosine(vec_image, vec_unrelated_text)
        assert sim_combined > sim_unrelated, (
            f"Expected combined ({sim_combined:.3f}) > unrelated text ({sim_unrelated:.3f})"
        )


@needs_credentials
class TestEmbedFromDoc:
    def test_text_modality(self, embedder):
        doc = {
            "embedding_modality": "text",
            "headline": "Prime Minister announces climate policy",
            "description_text": "A sweeping plan to cut emissions by 2035.",
            "body_text": "",
        }
        vec = embedder.embed_from_doc(doc)
        assert vec is not None
        assert len(vec) == 1024

    def test_image_modality_with_caption(self, embedder):
        doc = {
            "embedding_modality": "image",
            "headline": "Fans at Wembley",
            "description_text": "Supporters gather before kick-off.",
            "embedding_source_url": IMAGE_URL,
        }
        vec = embedder.embed_from_doc(doc)
        assert vec is not None
        assert len(vec) == 1024

    def test_image_modality_without_caption_falls_back_to_image_only(self, embedder):
        doc = {
            "embedding_modality": "image",
            "headline": "",
            "description_text": "",
            "embedding_source_url": IMAGE_URL,
        }
        vec = embedder.embed_from_doc(doc)
        assert vec is not None
        assert len(vec) == 1024

    def test_video_modality(self, embedder):
        doc = {"embedding_modality": "video", "embedding_source_url": VIDEO_URL}
        vec = embedder.embed_from_doc(doc)
        assert vec is not None
        assert len(vec) == 1024

    def test_audio_modality(self, embedder):
        doc = {"embedding_modality": "audio", "embedding_source_url": AUDIO_URL}
        vec = embedder.embed_from_doc(doc)
        assert vec is not None
        assert len(vec) == 1024

    def test_missing_modality_returns_none(self, embedder):
        assert embedder.embed_from_doc({}) is None

    def test_bad_url_returns_none(self, embedder):
        doc = {
            "embedding_modality": "image",
            "embedding_source_url": "https://this-host-does-not-exist-pa-media-test.invalid/img.jpg",
        }
        assert embedder.embed_from_doc(doc) is None


@needs_credentials
class TestVectorCacheHits:
    def test_second_text_call_returns_identical_vector(self, embedder):
        text = "Cache hit verification text — unique enough to not collide."
        vec1 = embedder.embed_text(text)
        vec2 = embedder.embed_text(text)
        assert vec1 == vec2

    def test_second_image_call_returns_identical_vector(self, embedder):
        vec1 = embedder.embed_image_url(IMAGE_URL)
        vec2 = embedder.embed_image_url(IMAGE_URL)
        assert vec1 == vec2

    def test_cache_hit_is_fast(self, embedder):
        import time
        text = "Timing test — this should be in cache already."
        embedder.embed_text(text)  # ensure cached

        t0 = time.time()
        embedder.embed_text(text)
        elapsed_ms = (time.time() - t0) * 1000
        assert elapsed_ms < 50, f"Cache hit took {elapsed_ms:.1f}ms — expected < 50ms"
