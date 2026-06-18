#!/usr/bin/env python3
"""
Spike: Jina V5 Omni via EIS — validate all modalities with correct base64 input.

Key learning from mns-hack + Elastic docs:
  Passing a URL as a plain string embeds the URL TEXT, not the media content.
  All non-text modalities must be downloaded and sent as base64 data URIs.

  Correct input shapes (from elastic.co/docs/explore-analyze/machine-learning/nlp/ml-nlp-jina):
    Text:  {"input": ["some text"]}
    Image: {"input": [{"content": [{"type": "image", "format": "base64", "value": "data:image/jpeg;base64,..."}]}]}
    Video: {"input": [{"content": [{"type": "video", "format": "base64", "value": "data:video/mp4;base64,..."}]}]}
    Audio: {"input": [{"content": [{"type": "audio", "format": "base64", "value": "data:audio/wav;base64,..."}]}]}
    Combined: {"input": [{"content": [{"type": "text", "value": "..."}, {"type": "image", ...}]}]}

  URL support is planned for the future but not yet available.

Usage:
    cd /path/to/pa-media/backend
    uv run python scripts/spike_omni.py                   # full run
    uv run python scripts/spike_omni.py --stage embed     # embedding tests only
    uv run python scripts/spike_omni.py --stage index     # create index + ingest
    uv run python scripts/spike_omni.py --stage query     # query patterns
    uv run python scripts/spike_omni.py --stage cleanup   # delete spike index
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import ssl
import time
import urllib.request
from pathlib import Path

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

from elasticsearch import Elasticsearch  # noqa: E402

ES_URL = os.environ["ELASTICSEARCH_URL"]
API_KEY = os.environ["ELASTIC_API_KEY"]

OMNI_INFERENCE_ID = ".jina-embeddings-v5-omni-small"
TEXT_INFERENCE_ID = ".jina-embeddings-v5-text-small"
SPIKE_INDEX = "spike-omni-test"
EXPECTED_DIMS = 1024

# ---------------------------------------------------------------------------
# Test assets — small public files suitable for base64 encoding
# ---------------------------------------------------------------------------
ASSETS = {
    "image": {
        "url": "https://images.unsplash.com/photo-1542838132-92c53300491e?w=400",
        "content_type": "image/jpeg",
        "description": "Fruit and vegetables market (Unsplash, ~54KB)",
    },
    "video": {
        "url": "https://www.w3schools.com/html/mov_bbb.mp4",
        "content_type": "video/mp4",
        "description": "Big Buck Bunny short clip (~788KB)",
    },
    "audio": {
        "url": "https://upload.wikimedia.org/wikipedia/commons/c/c8/Example.ogg",
        "content_type": "audio/ogg",
        "description": "Example audio clip (~104KB)",
    },
}

# ---------------------------------------------------------------------------
# Download + base64 helper (ported pattern from mns-hack/scripts/image_cache.py)
# ---------------------------------------------------------------------------

def download_as_data_uri(url: str, content_type: str, *, timeout: int = 120) -> str:
    """Download a URL and return a data:...;base64,... URI."""
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (pa-media-spike)"})
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
        raw = resp.read()
        detected_ct = resp.headers.get_content_type() or content_type
    encoded = base64.b64encode(raw).decode()
    print(f"     downloaded {len(raw):,} bytes → {len(encoded):,} base64 chars")
    return f"data:{detected_ct};base64,{encoded}"

# ---------------------------------------------------------------------------
# EIS inference — correct input shapes per Elastic docs
# ---------------------------------------------------------------------------

def _call_inference(input_payload, inference_id: str = OMNI_INFERENCE_ID) -> list[float] | None:
    """POST to EIS inference endpoint, return first embedding vector."""
    url = f"{ES_URL}/_inference/embedding/{inference_id}"
    body = json.dumps({"input": input_payload}).encode()
    req = urllib.request.Request(
        url, data=body,
        headers={"Authorization": f"ApiKey {API_KEY}", "Content-Type": "application/json"},
        method="POST",
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=180) as resp:
            data = json.loads(resp.read())
    except Exception as exc:
        print(f"     HTTP error: {exc}")
        return None

    items = data.get("embeddings") or data.get("text_embedding") or []
    if not items:
        print(f"     Unexpected response keys: {list(data.keys())}")
        return None
    first = items[0]
    vec = first.get("embedding") if isinstance(first, dict) else first
    return vec if isinstance(vec, list) else None


def embed_text(text: str) -> list[float] | None:
    """Plain string input — the documented text format."""
    return _call_inference([text])


def embed_image(data_uri: str) -> list[float] | None:
    """Base64 image input — type: image, format: base64."""
    return _call_inference([{"content": [{"type": "image", "format": "base64", "value": data_uri}]}])


def embed_video(data_uri: str) -> list[float] | None:
    """Base64 video input — type: video, format: base64."""
    return _call_inference([{"content": [{"type": "video", "format": "base64", "value": data_uri}]}])


def embed_audio(data_uri: str) -> list[float] | None:
    """Base64 audio input — type: audio, format: base64."""
    return _call_inference([{"content": [{"type": "audio", "format": "base64", "value": data_uri}]}])


def embed_combined(text: str, image_data_uri: str) -> list[float] | None:
    """Text + image in one content array → single Omni vector (combined input)."""
    return _call_inference([{"content": [
        {"type": "text", "value": text},
        {"type": "image", "format": "base64", "value": image_data_uri},
    ]}])

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x**2 for x in a))
    nb = math.sqrt(sum(x**2 for x in b))
    return dot / (na * nb) if na and nb else 0.0


def get_es() -> Elasticsearch:
    return Elasticsearch(ES_URL, api_key=API_KEY)


def section(title: str) -> None:
    print(f"\n{'='*62}\n  {title}\n{'='*62}")


def ok(msg: str)   -> None: print(f"  ✅  {msg}")
def warn(msg: str) -> None: print(f"  ⚠️   {msg}")
def fail(msg: str) -> None: print(f"  ❌  {msg}")
def info(msg: str) -> None: print(f"  ℹ️   {msg}")

# ---------------------------------------------------------------------------
# Stage 1: Embedding tests — all modalities
# ---------------------------------------------------------------------------

def stage_embed() -> dict[str, list[float]]:
    section("STAGE 1: Download + embed all modalities (correct base64 input)")
    results: dict[str, list[float] | None] = {}

    # 1a. Text
    print("\n  [text] Plain string")
    t0 = time.time()
    vec = embed_text("King Charles opens Parliament in London")
    elapsed = time.time() - t0
    if vec and len(vec) == EXPECTED_DIMS:
        ok(f"text: {len(vec)} dims ({elapsed:.2f}s)")
        results["text"] = vec
    else:
        fail(f"text: got {len(vec) if vec else 'None'}")
        results["text"] = None

    # 1b. Image, video, audio via base64
    for key, asset in ASSETS.items():
        print(f"\n  [{key}] {asset['description']}")
        print(f"     {asset['url'][:70]}...")
        try:
            t0 = time.time()
            data_uri = download_as_data_uri(asset["url"], asset["content_type"])
            t_download = time.time() - t0

            t0 = time.time()
            if key == "image":
                vec = embed_image(data_uri)
            elif key == "video":
                vec = embed_video(data_uri)
            elif key == "audio":
                vec = embed_audio(data_uri)
            t_embed = time.time() - t0

            if vec and len(vec) == EXPECTED_DIMS:
                ok(f"{key}: {len(vec)} dims (download={t_download:.1f}s, embed={t_embed:.1f}s)")
                results[key] = vec
            else:
                fail(f"{key}: got {len(vec) if vec else 'None'} dims")
                results[key] = None
        except Exception as exc:
            fail(f"{key}: {exc}")
            results[key] = None

    # 1c. Combined text + image
    print(f"\n  [combined] text + image in one vector")
    image_asset = ASSETS["image"]
    try:
        data_uri = download_as_data_uri(image_asset["url"], image_asset["content_type"])
        t0 = time.time()
        vec = embed_combined("fresh fruit vegetables healthy food market", data_uri)
        elapsed = time.time() - t0
        if vec and len(vec) == EXPECTED_DIMS:
            ok(f"combined text+image: {len(vec)} dims ({elapsed:.2f}s)")
            results["combined"] = vec
        else:
            fail(f"combined: got {len(vec) if vec else 'None'} dims")
            results["combined"] = None
    except Exception as exc:
        fail(f"combined: {exc}")
        results["combined"] = None

    # 1d. Cross-modal similarity matrix
    section("STAGE 1b: Cross-modal similarity matrix")
    info("Text queries vs. correctly embedded media vectors")
    info("Expect HIGH scores for matching content, LOW for unrelated\n")

    text_vecs = {
        "food query":   embed_text("healthy food fresh vegetables market"),
        "rabbit query": embed_text("animated rabbit cartoon forest"),
        "speech query": embed_text("spoken voice audio recording"),
    }

    media_vecs = {k: v for k, v in results.items() if k in ("image", "video", "audio", "combined")}

    for t_label, t_vec in text_vecs.items():
        if t_vec is None:
            continue
        print(f"  '{t_label}':")
        for m_label, m_vec in media_vecs.items():
            if m_vec is None:
                continue
            score = cosine(t_vec, m_vec)
            line = f"    vs {m_label:10}: {score:.4f}"
            ok(line) if score > 0.25 else info(line)
        print()

    return {k: v for k, v in results.items() if v is not None}

# ---------------------------------------------------------------------------
# Stage 2: Create index + ingest
# ---------------------------------------------------------------------------

# SERVERLESS GOTCHA: dense_vector NOT returned in _source (synthetic source).
# Workaround for similar search: re-embed from stored embedding_source_url.
# Do NOT pass settings.number_of_shards or number_of_replicas on Serverless.

INDEX_MAPPING = {
    "mappings": {
        "properties": {
            "content_type":            {"type": "keyword"},
            "headline":                {"type": "text"},
            "description_text":        {"type": "text"},
            "body_text":               {"type": "text"},
            "body_transcription_text": {"type": "text"},
            "slug":                    {"type": "keyword"},
            "patopic":                 {"type": "keyword"},
            "issued":                  {"type": "date"},
            "embedding_source_url":    {"type": "keyword"},
            "embedding_modality":      {"type": "keyword"},
            "thumbnail_url":           {"type": "keyword"},
            "semantic_text": {
                "type": "semantic_text",
                "inference_id": TEXT_INFERENCE_ID,
            },
            "media_embedding": {
                "type": "dense_vector",
                "dims": EXPECTED_DIMS,
                "index": True,
                "similarity": "cosine",
            },
        }
    },
}

TEST_DOCS = [
    {
        "_id": "spike-text-001",
        "content_type": "text",
        "headline": "King Charles III opens Parliament",
        "description_text": "His Majesty delivered the King's Speech at the State Opening of Parliament.",
        "body_text": "King Charles III opened the new session of Parliament outlining the government's legislative programme.",
        "slug": "Politics Parliament",
        "patopic": "Politics",
        "issued": "2026-05-13T11:00:00Z",
        "embedding_source_url": None,
        "embedding_modality": "text",
        "thumbnail_url": None,
    },
    {
        "_id": "spike-picture-001",
        "content_type": "picture",
        "headline": "Fresh produce display at food market",
        "description_text": "A vibrant display of fresh fruit and vegetables at a local food market.",
        "body_text": "A vibrant display of fresh fruit and vegetables at a local food market.",
        "slug": "Lifestyle Food",
        "patopic": "Lifestyle",
        "issued": "2026-06-01T09:00:00Z",
        "embedding_source_url": ASSETS["image"]["url"],
        "embedding_modality": "image",
        "thumbnail_url": ASSETS["image"]["url"],
    },
    {
        "_id": "spike-video-001",
        "content_type": "video",
        "headline": "Big Buck Bunny short animated clip",
        "description_text": "Open-source animated film featuring a large gentle rabbit in a forest.",
        "body_text": "Big Buck Bunny is an animated short produced by Blender Foundation.",
        "body_transcription_text": "[00:00:05] A large rabbit wanders through the forest...",
        "slug": "Entertainment Animation",
        "patopic": "Entertainment",
        "issued": "2026-01-01T00:00:00Z",
        "embedding_source_url": ASSETS["video"]["url"],
        "embedding_modality": "video",
        "thumbnail_url": ASSETS["image"]["url"],
    },
    {
        "_id": "spike-audio-001",
        "content_type": "audio",
        "headline": "Example audio recording",
        "description_text": "Short audio clip used for testing media search.",
        "body_text": "A sample audio recording.",
        "body_transcription_text": "[00:00:00] Sample audio content for testing.",
        "slug": "Technology Audio",
        "patopic": "Technology",
        "issued": "2026-06-01T00:00:00Z",
        "embedding_source_url": ASSETS["audio"]["url"],
        "embedding_modality": "audio",
        "thumbnail_url": None,
    },
]


def stage_index(embeddings: dict[str, list[float]]) -> None:
    section("STAGE 2: Index creation + ingest (with real Omni vectors)")
    es = get_es()

    if es.indices.exists(index=SPIKE_INDEX):
        es.indices.delete(index=SPIKE_INDEX)
        ok(f"Deleted existing {SPIKE_INDEX}")

    es.indices.create(index=SPIKE_INDEX, body=INDEX_MAPPING)
    ok(f"Created {SPIKE_INDEX}")

    for doc in TEST_DOCS:
        doc_id = doc["_id"]
        source = {k: v for k, v in doc.items() if k != "_id" and v is not None}

        source["semantic_text"] = " ".join(filter(None, [
            source.get("headline", ""),
            source.get("description_text", ""),
            source.get("body_text", ""),
        ]))

        modality = source.get("embedding_modality", "")
        vec = embeddings.get(modality)
        if vec:
            source["media_embedding"] = vec
            ok(f"  [{doc_id}] {modality} embedding ({len(vec)}d)")
        else:
            warn(f"  [{doc_id}] no embedding for modality={modality} — indexing without")

        es.index(index=SPIKE_INDEX, id=doc_id, document=source)

    es.indices.refresh(index=SPIKE_INDEX)
    count = es.count(index=SPIKE_INDEX)["count"]
    ok(f"Indexed {len(TEST_DOCS)} docs, count={count}")

    # Verify synthetic _source behaviour
    section("STAGE 2b: Serverless synthetic _source check")
    doc = es.get(index=SPIKE_INDEX, id="spike-picture-001")
    src = doc["_source"]
    if "media_embedding" in src:
        ok("media_embedding IS in _source (vectors stored)")
    else:
        warn("media_embedding NOT in _source — Serverless synthetic source excludes dense_vector")
        info("  Workaround: re-embed from embedding_source_url for similar search")
        info(f"  embedding_source_url stored: {src.get('embedding_source_url', 'MISSING')!r}")

# ---------------------------------------------------------------------------
# Stage 3: Query all three PA Media search patterns
# ---------------------------------------------------------------------------

def stage_query() -> None:
    section("STAGE 3: Query patterns — all three PA Media search modes")
    es = get_es()

    try:
        count = es.count(index=SPIKE_INDEX)["count"]
    except Exception as exc:
        fail(f"Index not found — run --stage index first: {exc}")
        return
    info(f"Index {SPIKE_INDEX}: {count} docs")

    # Pattern A: hybrid text
    print("\n  Pattern A: Text hybrid (BM25 + semantic via RRF)")
    resp = es.search(index=SPIKE_INDEX, body={
        "retriever": {"rrf": {
            "retrievers": [
                {"standard": {"query": {"multi_match": {
                    "query": "King Charles Parliament",
                    "fields": ["headline^3", "description_text^2", "body_text"],
                }}}},
                {"standard": {"query": {"semantic": {
                    "field": "semantic_text", "query": "King Charles Parliament",
                }}}},
            ],
            "rank_window_size": 20,
        }},
        "size": 5,
    })
    hits = resp["hits"]["hits"]
    ok(f"Hybrid: {len(hits)} hits") if hits else warn("0 hits")
    for h in hits:
        print(f"       [{h['_source'].get('content_type')}] {h['_source'].get('headline')}")

    # Pattern B: multimedia kNN — text query → embed → kNN
    print("\n  Pattern B: Multimedia kNN (text → Omni embed → kNN)")
    for query in ["healthy food fresh vegetables", "animated rabbit cartoon"]:
        t0 = time.time()
        q_vec = embed_text(query)
        if not q_vec:
            warn(f"  Could not embed query: {query}"); continue
        resp = es.search(index=SPIKE_INDEX, body={
            "knn": {
                "field": "media_embedding",
                "query_vector": q_vec,
                "k": 4,
                "num_candidates": 20,
                "filter": {"terms": {"content_type": ["picture", "video", "audio"]}},
            },
            "size": 4,
        })
        hits = resp["hits"]["hits"]
        elapsed = time.time() - t0
        print(f"\n     '{query}' ({elapsed:.2f}s)")
        if hits:
            ok(f"  {len(hits)} media hits")
            for h in hits:
                print(f"         [{h['_source'].get('content_type')}] {h['_score']:.4f} — {h['_source'].get('headline')}")
        else:
            warn("  0 hits")

    # Pattern C: similar search — re-embed from embedding_source_url (Serverless workaround)
    print("\n  Pattern C: Similar search (re-embed from embedding_source_url)")
    info("  dense_vector not in _source on Serverless — re-embedding from URL")
    try:
        src = es.get(index=SPIKE_INDEX, id="spike-picture-001")["_source"]
        source_url = src.get("embedding_source_url")
        source_ct  = "image/jpeg"
        if source_url:
            info(f"  Re-embedding: {source_url[:60]}...")
            data_uri = download_as_data_uri(source_url, source_ct)
            source_vec = embed_image(data_uri)
            if source_vec:
                resp = es.search(index=SPIKE_INDEX, body={
                    "knn": {
                        "field": "media_embedding",
                        "query_vector": source_vec,
                        "k": 5,
                        "num_candidates": 20,
                    },
                    "size": 5,
                })
                hits = [h for h in resp["hits"]["hits"] if h["_id"] != "spike-picture-001"]
                ok(f"Similar: {len(hits)} results (excluding source)") if hits else info("  0 other docs (expected with 4-doc index)")
                for h in hits:
                    print(f"         [{h['_source'].get('content_type')}] {h['_score']:.4f} — {h['_source'].get('headline')}")
            else:
                fail("  Could not re-embed source")
        else:
            warn("  No embedding_source_url on source doc")
    except Exception as exc:
        fail(f"  {exc}")

# ---------------------------------------------------------------------------
# Stage 4: Cleanup
# ---------------------------------------------------------------------------

def stage_cleanup() -> None:
    section("STAGE 4: Cleanup")
    es = get_es()
    if es.indices.exists(index=SPIKE_INDEX):
        es.indices.delete(index=SPIKE_INDEX)
        ok(f"Deleted {SPIKE_INDEX}")
    else:
        ok("Nothing to clean up")

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=["embed", "index", "query", "cleanup", "all"], default="all")
    args = parser.parse_args()

    print("\n" + "=" * 62)
    print("  PA Media — Jina V5 Omni EIS Spike (base64 input)")
    print(f"  Cluster : {ES_URL}")
    print(f"  Endpoint: {OMNI_INFERENCE_ID}")
    print("=" * 62)

    embeddings: dict[str, list[float]] = {}

    if args.stage in ("embed", "all"):
        embeddings = stage_embed()
        print(f"\n  Modalities embedded: {list(embeddings.keys())}")

    if args.stage in ("index", "all"):
        stage_index(embeddings)

    if args.stage in ("query", "all"):
        stage_query()

    if args.stage == "cleanup":
        stage_cleanup()

    if args.stage == "all":
        section("FINDINGS — copy to OMNI_SPIKE_FINDINGS.md")
        print("""
  Cluster:      9.5.0 Serverless EU (eu-west-1)
  Endpoint:     .jina-embeddings-v5-omni-small
  All dims:     1024 — shared vector space across modalities

  INPUT FORMAT (critical — see docs):
    Text:     {"input": ["some text"]}
    Image:    {"input": [{"content": [{"type":"image","format":"base64","value":"data:image/jpeg;base64,..."}]}]}
    Video:    {"input": [{"content": [{"type":"video","format":"base64","value":"data:video/mp4;base64,..."}]}]}
    Audio:    {"input": [{"content": [{"type":"audio","format":"base64","value":"data:audio/wav;base64,..."}]}]}
    Combined: {"input": [{"content": [{"type":"text","value":"..."},{"type":"image",...}]}]}
    URL-as-string: embeds the URL TEXT, NOT the media content (common mistake)

  SERVERLESS GOTCHAS:
    1. dense_vector NOT in _source (synthetic source) — re-embed from embedding_source_url
    2. No settings.number_of_shards / number_of_replicas in index settings

  INGEST STRATEGY for PA Media:
    text/composite: embed text as plain string (or use semantic_text only)
    picture:        download thumbnail → base64 → type:image
    video:          download short clip → base64 → type:video  (use short clips!)
    audio:          download clip → base64 → type:audio
    Combined caption+image: one vector from both for best retrieval quality

  Run --stage cleanup to remove the spike index.
        """)


if __name__ == "__main__":
    main()
