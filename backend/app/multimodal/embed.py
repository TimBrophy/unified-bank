"""
OmniEmbedder — Jina V5 Omni via Elastic Inference Service (EIS).

Critical: non-text modalities must be base64-encoded, NOT passed as plain URL strings.
Passing a URL string embeds the URL *text*, not the media content.

Correct input shapes (from Elastic docs):
  Text:     {"input": ["some text"]}
  Image:    {"input": [{"content": [{"type": "image", "format": "base64", "value": "data:..."}]}]}
  Video:    {"input": [{"content": [{"type": "video", "format": "base64", "value": "data:..."}]}]}
  Audio:    {"input": [{"content": [{"type": "audio", "format": "base64", "value": "data:..."}]}]}
  Combined: {"input": [{"content": [{"type":"text","value":"..."},{"type":"image",...}]}]}
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import ssl
import urllib.error
import urllib.request
from typing import Any

from .cache import MediaBytesCache, VectorCache
from .download import MediaDownloadError, download_url

_DEFAULT_INFERENCE_ID = ".jina-embeddings-v5-omni-small"
_DEFAULT_TIMEOUT = int(os.getenv("OMNI_EIS_TIMEOUT_SECONDS", "120"))


def _bytes_to_data_uri(raw: bytes, content_type: str) -> str:
    encoded = base64.b64encode(raw).decode()
    return f"data:{content_type};base64,{encoded}"


class OmniEmbedder:
    """Embed text, images, video, and audio via Jina V5 Omni on EIS.

    All media modalities are downloaded → base64 encoded before sending to EIS.
    Results are cached on disk when use_cache=True (default).
    """

    def __init__(
        self,
        es_url: str,
        api_key: str,
        inference_id: str = _DEFAULT_INFERENCE_ID,
        cache_dir: str | None = None,
        use_cache: bool = True,
    ) -> None:
        self._es_url = es_url.rstrip("/")
        self._api_key = api_key
        self._inference_id = inference_id
        self._use_cache = use_cache
        self._bytes_cache = MediaBytesCache(cache_dir) if cache_dir else MediaBytesCache()
        self._vec_cache = VectorCache(cache_dir) if cache_dir else VectorCache()

    @classmethod
    def from_env(cls, cache_dir: str | None = None) -> "OmniEmbedder":
        """Construct from ELASTICSEARCH_URL, ELASTIC_API_KEY, OMNI_INFERENCE_ID env vars."""
        es_url = os.environ["ELASTICSEARCH_URL"]
        api_key = os.environ["ELASTIC_API_KEY"]
        inference_id = os.getenv("OMNI_INFERENCE_ID", _DEFAULT_INFERENCE_ID)
        return cls(es_url=es_url, api_key=api_key, inference_id=inference_id, cache_dir=cache_dir)

    # ------------------------------------------------------------------
    # Core EIS call
    # ------------------------------------------------------------------

    def _call_eis(self, input_payload: Any) -> list[float]:
        url = f"{self._es_url}/_inference/embedding/{self._inference_id}"
        body = json.dumps({"input": input_payload}).encode()
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"ApiKey {self._api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        ctx = ssl.create_default_context()
        with urllib.request.urlopen(req, context=ctx, timeout=_DEFAULT_TIMEOUT) as resp:
            data = json.loads(resp.read().decode())

        # EIS response uses "embeddings" or "text_embedding" depending on version.
        items = data.get("embeddings") or data.get("text_embedding") or []
        if not items:
            raise RuntimeError(f"No embeddings in EIS response. Keys: {list(data.keys())}")
        first = items[0]
        vec = first.get("embedding") if isinstance(first, dict) else first
        if not isinstance(vec, list):
            raise RuntimeError(f"Unexpected embedding shape: {type(vec)}")
        return vec

    # ------------------------------------------------------------------
    # Download helpers
    # ------------------------------------------------------------------

    def _fetch_bytes(self, url: str) -> tuple[bytes, str]:
        if self._use_cache:
            cached = self._bytes_cache.get(url)
            if cached:
                return cached
        raw, content_type = download_url(url)
        if self._use_cache:
            self._bytes_cache.set(url, raw, content_type)
        return raw, content_type

    def _fetch_data_uri(self, url: str) -> str:
        raw, content_type = self._fetch_bytes(url)
        return _bytes_to_data_uri(raw, content_type)

    # ------------------------------------------------------------------
    # Public embed methods
    # ------------------------------------------------------------------

    def embed_text(self, text: str) -> list[float]:
        if self._use_cache:
            hit = self._vec_cache.get(text, "text", self._inference_id)
            if hit is not None:
                return hit
        vec = self._call_eis([text])
        if self._use_cache:
            self._vec_cache.set(text, "text", self._inference_id, vec)
        return vec

    def embed_image_url(self, url: str) -> list[float]:
        """Download image URL → base64 → embed.

        Prefer this over embed_image_bytes when you have the URL — results are cached.
        """
        if self._use_cache:
            hit = self._vec_cache.get(url, "image", self._inference_id)
            if hit is not None:
                return hit
        data_uri = self._fetch_data_uri(url)
        vec = self._call_eis([{"content": [{"type": "image", "format": "base64", "value": data_uri}]}])
        if self._use_cache:
            self._vec_cache.set(url, "image", self._inference_id, vec)
        return vec

    def embed_image_bytes(self, raw: bytes, content_type: str) -> list[float]:
        """Embed pre-fetched image bytes. No caching — caller owns the bytes lifecycle.

        If you have the source URL, prefer embed_image_url for caching.
        """
        data_uri = _bytes_to_data_uri(raw, content_type)
        return self._call_eis([{"content": [{"type": "image", "format": "base64", "value": data_uri}]}])

    def embed_video_bytes(self, raw: bytes, content_type: str) -> list[float]:
        """Embed pre-read video bytes. No caching — caller owns the bytes lifecycle.

        If you have the source URL, prefer embed_video_url for caching.
        """
        data_uri = _bytes_to_data_uri(raw, content_type)
        return self._call_eis([{"content": [{"type": "video", "format": "base64", "value": data_uri}]}])

    def embed_video_url(self, url: str) -> list[float]:
        """Download video URL → base64 → embed.

        Use short clips (< 30s) for best quality. Omni samples up to 32 frames.
        """
        if self._use_cache:
            hit = self._vec_cache.get(url, "video", self._inference_id)
            if hit is not None:
                return hit
        data_uri = self._fetch_data_uri(url)
        vec = self._call_eis([{"content": [{"type": "video", "format": "base64", "value": data_uri}]}])
        if self._use_cache:
            self._vec_cache.set(url, "video", self._inference_id, vec)
        return vec

    def embed_audio_url(self, url: str) -> list[float]:
        """Download audio URL → base64 → embed.

        Tested with OGG, WAV. MP3/AAC compatibility not yet confirmed.
        """
        if self._use_cache:
            hit = self._vec_cache.get(url, "audio", self._inference_id)
            if hit is not None:
                return hit
        data_uri = self._fetch_data_uri(url)
        vec = self._call_eis([{"content": [{"type": "audio", "format": "base64", "value": data_uri}]}])
        if self._use_cache:
            self._vec_cache.set(url, "audio", self._inference_id, vec)
        return vec

    def embed_combined(self, text: str, image_url: str) -> list[float]:
        """Embed text + image in one combined vector.

        Combined caption + image consistently outperforms image-only retrieval.
        Uses image_url + hash(text) as the cache key to prevent collisions.
        """
        combined_key = f"{image_url}::{hashlib.sha256(text.encode()).hexdigest()[:16]}"
        if self._use_cache:
            hit = self._vec_cache.get(combined_key, "combined", self._inference_id)
            if hit is not None:
                return hit
        data_uri = self._fetch_data_uri(image_url)
        vec = self._call_eis([{
            "content": [
                {"type": "text", "value": text},
                {"type": "image", "format": "base64", "value": data_uri},
            ]
        }])
        if self._use_cache:
            self._vec_cache.set(combined_key, "combined", self._inference_id, vec)
        return vec

    def embed_from_doc(self, doc: dict) -> list[float] | None:
        """Embed a document by reading its embedding_modality and embedding_source_url fields.

        Used for backfill — reads the canonical fields stored on every PA Media doc.
        Returns None if modality/url is missing or a recoverable external error occurs.
        Disk errors and permission errors propagate to the caller.
        """
        modality = doc.get("embedding_modality", "")
        source_url = doc.get("embedding_source_url", "")

        try:
            if modality == "text":
                text = " ".join(
                    filter(
                        None,
                        [doc.get("headline", ""), doc.get("description_text", ""), doc.get("body_text", "")],
                    )
                )
                return self.embed_text(text) if text.strip() else None

            if modality == "image":
                if not source_url:
                    return None
                caption = " ".join(
                    filter(None, [doc.get("headline", ""), doc.get("description_text", "")])
                )
                if caption.strip():
                    return self.embed_combined(caption, source_url)
                return self.embed_image_url(source_url)

            if modality == "video":
                return self.embed_video_url(source_url) if source_url else None

            if modality == "audio":
                return self.embed_audio_url(source_url) if source_url else None

        except (MediaDownloadError, RuntimeError, urllib.error.URLError):
            return None

        return None


# ------------------------------------------------------------------
# Module-level convenience functions — singleton embedder, cached
# ------------------------------------------------------------------

_singleton: OmniEmbedder | None = None


def _throwaway() -> OmniEmbedder:
    global _singleton
    if _singleton is None:
        _singleton = OmniEmbedder.from_env()
    return _singleton


def embed_text_eis(text: str) -> list[float]:
    return _throwaway().embed_text(text)


def embed_image_url_eis(url: str) -> list[float]:
    return _throwaway().embed_image_url(url)


def embed_video_url_eis(url: str) -> list[float]:
    return _throwaway().embed_video_url(url)


def embed_audio_url_eis(url: str) -> list[float]:
    return _throwaway().embed_audio_url(url)


def embed_combined_eis(text: str, image_url: str) -> list[float]:
    return _throwaway().embed_combined(text, image_url)
