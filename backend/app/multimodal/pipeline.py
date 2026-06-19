"""Generic video ingestion pipeline for Elasticsearch.

Orchestrates: download → split (fixed or scene-detect) → embed per clip →
extract keyframe → VLM caption → index parent doc + clip docs.

The two-document pattern:
  parent doc  — lives in your main index; carries a lightweight ``clips[]``
                array (id, start_sec, end_sec, label, thumbnail_data_uri) for
                fast timeline display without an extra round-trip.
  clip docs   — live in a separate clips index; carry the per-clip dense
                vector embedding for clip-level kNN search.

Usage::

    from app.multimodal.pipeline import VideoIngestionPipeline, PipelineConfig
    from app.multimodal.embed import OmniEmbedder
    from app.multimodal.caption import caption_keyframe

    config = PipelineConfig(video_index="my-videos", clip_index="my-clips")
    embedder = OmniEmbedder.from_env()
    caption_fn = lambda jpeg: caption_keyframe(es_url, api_key, jpeg)

    pipeline = VideoIngestionPipeline(es, config, embedder=embedder, caption_fn=caption_fn)
    pipeline.ensure_clip_index()

    result = pipeline.ingest(
        video_url="https://example.com/video.mp4",
        parent_id="my-video-001",
        parent_fields={
            "content_type": "video",
            "headline": "My Video",
            "preview_url": "https://example.com/video.mp4",
        },
        mode="scenes",          # "fixed" | "scenes"
        clip_duration_sec=30,   # only used when mode="fixed"
        on_progress=print,
    )
    print(result.clip_count, "clips indexed")
"""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Any, Callable

from .caption import ClipCaption
from .video import VideoSplitter


@dataclass
class PipelineConfig:
    """Index and field names for the two-document pattern."""

    video_index: str
    clip_index: str
    embedding_field: str = "media_embedding"
    embedding_dims: int = 1024
    # Field on clip docs that references the parent document ID
    parent_id_field: str = "parent_video_uri"
    # Field on the parent doc that holds the clips[] metadata array
    clips_field: str = "clips"


@dataclass
class ClipResult:
    clip_id: str
    start_sec: float
    end_sec: float
    label: str
    description: str | None
    thumbnail_data_uri: str | None
    embedded: bool


@dataclass
class IngestionResult:
    parent_id: str
    clip_count: int
    embedded_count: int
    captioned_count: int
    total_duration_sec: float
    clips: list[ClipResult] = field(default_factory=list)


class VideoIngestionPipeline:
    """Segment, optionally embed + caption, and index a video into Elasticsearch.

    Args:
        es: Elasticsearch client instance.
        config: Index/field configuration.
        embedder: OmniEmbedder instance for per-clip dense vector embeddings.
                  Pass None to skip embedding (useful for rapid prototyping).
        caption_fn: Callable that takes raw JPEG bytes and returns a ClipCaption.
                    Pass None to skip VLM captioning.
    """

    def __init__(
        self,
        es: Any,
        config: PipelineConfig,
        embedder: Any | None = None,
        caption_fn: Callable[[bytes], ClipCaption] | None = None,
    ) -> None:
        self._es = es
        self._config = config
        self._embedder = embedder
        self._caption_fn = caption_fn
        self._splitter = VideoSplitter()

    # ------------------------------------------------------------------
    # Index management
    # ------------------------------------------------------------------

    def ensure_clip_index(self) -> None:
        """Create the clip index with standard mapping if it doesn't exist."""
        cfg = self._config
        if self._es.indices.exists(index=cfg.clip_index):
            return
        mapping: dict[str, Any] = {
            "mappings": {
                "properties": {
                    cfg.parent_id_field: {"type": "keyword"},
                    "clip_index": {"type": "integer"},
                    "start_sec": {"type": "float"},
                    "end_sec": {"type": "float"},
                    "label": {"type": "text"},
                    "description": {"type": "text"},
                    "content_type": {"type": "keyword"},
                    "thumbnail_data_uri": {"type": "keyword", "index": False},
                    cfg.embedding_field: {
                        "type": "dense_vector",
                        "dims": cfg.embedding_dims,
                        "index": True,
                        "similarity": "dot_product",
                    },
                }
            }
        }
        self._es.indices.create(index=cfg.clip_index, **mapping)

    # ------------------------------------------------------------------
    # Core pipeline
    # ------------------------------------------------------------------

    def ingest(
        self,
        video_url: str,
        parent_id: str,
        parent_fields: dict[str, Any],
        mode: str = "fixed",
        clip_duration_sec: int = 30,
        custom_labels: dict[int, str] | None = None,
        on_progress: Callable[[str], None] | None = None,
    ) -> IngestionResult:
        """Run the full pipeline for one video.

        Args:
            video_url: URL or local path to the video file.
            parent_id: Document ID for the parent video doc.
            parent_fields: Dict of fields merged into the parent doc. The pipeline
                adds ``clips`` (metadata array) and the embedding field on top.
                Must include at minimum ``content_type`` and ``headline``.
            mode: ``"fixed"`` for equal-length clips, ``"scenes"`` for scene detection.
            clip_duration_sec: Clip length in seconds (fixed mode only).
            custom_labels: Override labels by clip index: ``{0: "Intro", 2: "Chase scene"}``.
            on_progress: Optional callback for progress messages.

        Returns:
            IngestionResult with counts and per-clip details.
        """
        cfg = self._config
        log = on_progress or (lambda _: None)
        labels = custom_labels or {}

        log(f"Segmenting ({mode})…")
        if mode == "fixed":
            raw_clips = self._splitter.split_fixed(video_url, clip_duration_sec=clip_duration_sec)
        else:
            raw_clips = self._splitter.split_scenes(video_url)
        log(f"Got {len(raw_clips)} clip{'s' if len(raw_clips) != 1 else ''}")

        clip_results: list[ClipResult] = []
        clip_docs: list[tuple[str, dict]] = []  # (doc_id, source)

        for idx, raw in enumerate(raw_clips):
            end = raw.end_sec if raw.end_sec is not None else raw.start_sec + clip_duration_sec
            default_label = f"Clip {idx + 1}: {_fmt(raw.start_sec)}–{_fmt(end)}"
            label = labels.get(idx, default_label)

            embedding: list[float] | None = None
            thumbnail_data_uri: str | None = None
            description: str | None = None

            # Embed clip
            if self._embedder:
                try:
                    raw_bytes = raw.path.read_bytes()
                    embedding = self._embedder.embed_video_bytes(raw_bytes, raw.content_type)
                except Exception as e:
                    log(f"  [{idx + 1}] embedding failed: {e}")

            # Extract keyframe + VLM caption
            if self._caption_fn:
                try:
                    clip_len = end - raw.start_sec
                    frame_offset = max(0.5, clip_len / 3)
                    jpeg = self._splitter.extract_frame(raw.path, timestamp_sec=frame_offset)
                    thumbnail_data_uri = (
                        f"data:image/jpeg;base64,{base64.b64encode(jpeg).decode()}"
                    )
                    if idx not in labels:
                        cap = self._caption_fn(jpeg)
                        label = cap.title or label
                        description = cap.description or None
                except Exception as e:
                    log(f"  [{idx + 1}] caption failed: {e}")

            log(f"  [{idx + 1}/{len(raw_clips)}] {label}")

            clip_id = f"{parent_id}/clip/{idx}"
            clip_doc: dict[str, Any] = {
                cfg.parent_id_field: parent_id,
                "clip_index": idx,
                "start_sec": raw.start_sec,
                "end_sec": end,
                "label": label,
                "content_type": "video-clip",
            }
            if description:
                clip_doc["description"] = description
            if thumbnail_data_uri:
                clip_doc["thumbnail_data_uri"] = thumbnail_data_uri
            if embedding:
                clip_doc[cfg.embedding_field] = embedding

            clip_docs.append((clip_id, clip_doc))
            clip_results.append(ClipResult(
                clip_id=str(idx),
                start_sec=raw.start_sec,
                end_sec=end,
                label=label,
                description=description,
                thumbnail_data_uri=thumbnail_data_uri,
                embedded=embedding is not None,
            ))

        # Build clips[] metadata array for the parent doc
        clips_meta = [
            {
                "clip_id": r.clip_id,
                "start_sec": r.start_sec,
                "end_sec": r.end_sec,
                "label": r.label,
                **({"thumbnail_data_uri": r.thumbnail_data_uri} if r.thumbnail_data_uri else {}),
            }
            for r in clip_results
        ]

        # Parent embedding: use first clip's embedding as a proxy
        parent_embedding = next(
            (doc.get(cfg.embedding_field) for _, doc in clip_docs if cfg.embedding_field in doc),
            None,
        )

        total_sec = sum(r.end_sec - r.start_sec for r in clip_results)

        parent_doc = {
            **parent_fields,
            cfg.clips_field: clips_meta,
            "duration_seconds": total_sec,
        }
        if parent_embedding:
            parent_doc[cfg.embedding_field] = parent_embedding

        log(f"Indexing parent doc into '{cfg.video_index}'…")
        self._es.index(index=cfg.video_index, id=parent_id, document=parent_doc)

        log(f"Indexing {len(clip_docs)} clip docs into '{cfg.clip_index}'…")
        for clip_id, clip_source in clip_docs:
            self._es.index(index=cfg.clip_index, id=clip_id, document=clip_source)

        self._es.indices.refresh(index=cfg.video_index)
        self._es.indices.refresh(index=cfg.clip_index)

        return IngestionResult(
            parent_id=parent_id,
            clip_count=len(clip_results),
            embedded_count=sum(1 for r in clip_results if r.embedded),
            captioned_count=sum(1 for r in clip_results if r.description),
            total_duration_sec=total_sec,
            clips=clip_results,
        )

    def delete(self, parent_id: str) -> None:
        """Remove parent doc and all clip docs for this video."""
        cfg = self._config
        try:
            self._es.delete(index=cfg.video_index, id=parent_id)
        except Exception:
            pass
        try:
            self._es.delete_by_query(
                index=cfg.clip_index,
                query={"term": {cfg.parent_id_field: parent_id}},
                ignore_unavailable=True,
            )
        except Exception:
            pass


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _fmt(sec: float) -> str:
    return f"{int(sec) // 60}:{int(sec) % 60:02d}"
