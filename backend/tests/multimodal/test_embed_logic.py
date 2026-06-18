"""Unit tests for OmniEmbedder logic paths.

These tests exercise embed_from_doc dispatch and error handling without making
any real EIS calls. The embedder is constructed with a fake URL/key; tests that
would actually call EIS are in test_integration.py.
"""

import pytest

from app.multimodal.embed import OmniEmbedder


@pytest.fixture
def embedder(tmp_path):
    """Embedder with cache but no real EIS credentials."""
    return OmniEmbedder(
        es_url="https://fake.es.cloud.com",
        api_key="fake-key",
        cache_dir=str(tmp_path / "cache"),
        use_cache=True,
    )


class TestEmbedFromDocDispatch:
    def test_returns_none_for_missing_modality(self, embedder):
        assert embedder.embed_from_doc({}) is None

    def test_returns_none_for_unknown_modality(self, embedder):
        assert embedder.embed_from_doc({"embedding_modality": "hologram"}) is None

    def test_returns_none_for_empty_string_modality(self, embedder):
        assert embedder.embed_from_doc({"embedding_modality": ""}) is None

    def test_text_modality_returns_none_for_empty_text(self, embedder):
        doc = {
            "embedding_modality": "text",
            "headline": "",
            "description_text": "   ",
            "body_text": "",
        }
        assert embedder.embed_from_doc(doc) is None

    def test_text_modality_returns_none_when_all_fields_missing(self, embedder):
        assert embedder.embed_from_doc({"embedding_modality": "text"}) is None

    def test_image_modality_returns_none_for_missing_url(self, embedder):
        doc = {"embedding_modality": "image", "embedding_source_url": ""}
        assert embedder.embed_from_doc(doc) is None

    def test_image_modality_returns_none_when_url_field_absent(self, embedder):
        assert embedder.embed_from_doc({"embedding_modality": "image"}) is None

    def test_video_modality_returns_none_for_missing_url(self, embedder):
        doc = {"embedding_modality": "video", "embedding_source_url": ""}
        assert embedder.embed_from_doc(doc) is None

    def test_audio_modality_returns_none_for_missing_url(self, embedder):
        doc = {"embedding_modality": "audio", "embedding_source_url": ""}
        assert embedder.embed_from_doc(doc) is None

    def test_image_modality_returns_none_on_download_failure(self, embedder):
        doc = {
            "embedding_modality": "image",
            "embedding_source_url": "https://this-host-does-not-exist-pa-media-test.invalid/img.jpg",
        }
        assert embedder.embed_from_doc(doc) is None

    def test_video_modality_returns_none_on_download_failure(self, embedder):
        doc = {
            "embedding_modality": "video",
            "embedding_source_url": "https://this-host-does-not-exist-pa-media-test.invalid/clip.mp4",
        }
        assert embedder.embed_from_doc(doc) is None


class TestCacheKeyIsolation:
    def test_different_texts_produce_different_cache_entries(self, tmp_path, monkeypatch):
        """Combined embedding must use different cache keys for different texts with the same URL."""
        call_count = [0]

        def fake_call_eis(self, payload):
            call_count[0] += 1
            return [0.1 * call_count[0]] * 1024

        monkeypatch.setattr(OmniEmbedder, "_call_eis", fake_call_eis)
        monkeypatch.setattr(OmniEmbedder, "_fetch_data_uri", lambda self, url: "data:image/jpeg;base64,ZA==")

        embedder = OmniEmbedder(
            es_url="https://fake.es.cloud.com",
            api_key="k",
            cache_dir=str(tmp_path / "cache"),
        )
        url = "https://example.com/img.jpg"

        vec_a = embedder.embed_combined("A football match", url)
        vec_b = embedder.embed_combined("A political speech", url)

        assert vec_a != vec_b, "Different texts should produce different vectors"
        assert call_count[0] == 2, "EIS must be called twice — no false cache hit"


class TestFromEnvMissingVars:
    def test_from_env_raises_on_missing_es_url(self, monkeypatch):
        monkeypatch.delenv("ELASTICSEARCH_URL", raising=False)
        monkeypatch.delenv("ELASTIC_API_KEY", raising=False)
        with pytest.raises(KeyError):
            OmniEmbedder.from_env()
