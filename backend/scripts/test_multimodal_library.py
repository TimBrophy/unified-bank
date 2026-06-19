"""
Smoke test for the backend/app/multimodal library.

Exercises OmniEmbedder.from_env() across all 4 modalities via embed_from_doc()
and the direct methods. Validates vectors are the right shape and cross-modal
similarity scores look sensible.

Run from backend/:
    uv run python scripts/test_multimodal_library.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

# Make sure backend/app is importable
backend_dir = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(backend_dir))

# Load .env before importing anything that reads env vars
from dotenv import load_dotenv
load_dotenv(backend_dir / ".env")

from app.multimodal import MediaBytesCache, OmniEmbedder, VectorCache

# ---------------------------------------------------------------------------
# Test assets — publicly accessible, stable URLs
# ---------------------------------------------------------------------------
IMAGE_URL = "https://images.unsplash.com/photo-1542838132-92c53300491e?w=400"
VIDEO_URL = "https://www.w3schools.com/html/mov_bbb.mp4"
AUDIO_URL = "https://upload.wikimedia.org/wikipedia/commons/c/c8/Example.ogg"


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


def check_vec(name: str, vec: list[float], expected_dims: int = 1024) -> None:
    assert isinstance(vec, list), f"{name}: expected list, got {type(vec)}"
    assert len(vec) == expected_dims, f"{name}: expected {expected_dims}d, got {len(vec)}d"
    assert all(isinstance(v, float) for v in vec[:5]), f"{name}: non-float values"
    print(f"  ✓ {name}: {len(vec)}d  (first values: {[round(v,4) for v in vec[:4]]})")


def main() -> None:
    print("=== Multimodal Library Smoke Test ===\n")

    embedder = OmniEmbedder.from_env()
    print(f"Embedder: {embedder._es_url}  inference_id={embedder._inference_id}\n")

    # ------------------------------------------------------------------
    print("1. Text embedding")
    text = "A breaking news story about a football match in London."
    vec_text = embedder.embed_text(text)
    check_vec("text", vec_text)

    # ------------------------------------------------------------------
    print("\n2. Image embedding (URL → base64)")
    vec_image = embedder.embed_image_url(IMAGE_URL)
    check_vec("image", vec_image)

    # ------------------------------------------------------------------
    print("\n3. Combined text+image embedding")
    caption = "Press photographer covering a sporting event"
    vec_combined = embedder.embed_combined(caption, IMAGE_URL)
    check_vec("combined", vec_combined)

    sim_img_vs_combined = cosine(vec_image, vec_combined)
    print(f"  cosine(image, combined) = {sim_img_vs_combined:.4f} (expect > 0.5)")

    # ------------------------------------------------------------------
    print("\n4. Video embedding (URL → base64)")
    vec_video = embedder.embed_video_url(VIDEO_URL)
    check_vec("video", vec_video)

    # ------------------------------------------------------------------
    print("\n5. Audio embedding (URL → base64)")
    vec_audio = embedder.embed_audio_url(AUDIO_URL)
    check_vec("audio", vec_audio)

    # ------------------------------------------------------------------
    print("\n6. Cross-modal similarity sanity checks")
    sim_text_img = cosine(vec_text, vec_image)
    sim_img_vid = cosine(vec_image, vec_video)
    sim_text_audio = cosine(vec_text, vec_audio)
    print(f"  cosine(text, image)  = {sim_text_img:.4f}  (expect low-moderate ~ 0.1-0.5)")
    print(f"  cosine(image, video) = {sim_img_vid:.4f}  (expect low ~ 0.0-0.3)")
    print(f"  cosine(text, audio)  = {sim_text_audio:.4f}  (expect low ~ 0.0-0.3)")

    # ------------------------------------------------------------------
    print("\n7. embed_from_doc dispatch")
    docs = [
        {
            "embedding_modality": "text",
            "headline": "PM announces new climate policy",
            "description_text": "The Prime Minister unveiled a sweeping plan to cut emissions.",
            "body_text": "",
            "embedding_source_url": "",
        },
        {
            "embedding_modality": "image",
            "headline": "Sports day at Wembley",
            "description_text": "Fans gather at the stadium before the match.",
            "embedding_source_url": IMAGE_URL,
        },
        {
            "embedding_modality": "video",
            "headline": "",
            "description_text": "",
            "embedding_source_url": VIDEO_URL,
        },
        {
            "embedding_modality": "audio",
            "headline": "",
            "description_text": "",
            "embedding_source_url": AUDIO_URL,
        },
    ]

    for doc in docs:
        modality = doc["embedding_modality"]
        vec = embedder.embed_from_doc(doc)
        assert vec is not None, f"embed_from_doc returned None for {modality}"
        check_vec(f"embed_from_doc({modality})", vec)

    # ------------------------------------------------------------------
    print("\n8. Cache stats")
    bytes_cache = MediaBytesCache()
    vec_cache = VectorCache()
    print(f"  bytes cache: {bytes_cache.stats()}")
    print(f"  vector cache: {vec_cache.stats()}")

    # ------------------------------------------------------------------
    print("\n9. Cache hit verification (second call should be instant)")
    import time
    t0 = time.time()
    vec_text2 = embedder.embed_text(text)
    elapsed = time.time() - t0
    assert vec_text2 == vec_text, "Cache hit returned different vector!"
    print(f"  text cache hit in {elapsed*1000:.1f}ms  ✓")

    t0 = time.time()
    vec_image2 = embedder.embed_image_url(IMAGE_URL)
    elapsed = time.time() - t0
    assert vec_image2 == vec_image, "Cache hit returned different vector!"
    print(f"  image cache hit in {elapsed*1000:.1f}ms  ✓")

    print("\n=== All checks passed ✓ ===")


if __name__ == "__main__":
    main()
