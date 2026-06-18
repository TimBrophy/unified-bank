"""
Elasticsearch backfill runner for multimodal embeddings.

Scans an index for documents missing the media_embedding field,
calls OmniEmbedder.embed_from_doc(), and bulk-updates with the result.

Uses partial doc updates (not full re-index) to avoid triggering
semantic_text re-inference on the existing ELSER/Jina text embeddings.

No scroll/PIT: re-queries after each batch. Safe across laptop sleep,
long EIS latency, and process restarts — updated docs drop out of the
query naturally.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from elasticsearch.helpers import bulk

from .embed import OmniEmbedder

# Fields always fetched regardless of the caller-supplied `fields` parameter.
_REQUIRED_FIELDS = ("embedding_source_url", "embedding_modality", "thumbnail_url",
                    "headline", "description_text", "body_text")


@dataclass
class BackfillResult:
    processed: int = 0
    updated: int = 0
    failed: int = 0
    skipped: int = 0
    elapsed_sec: float = 0.0


class BackfillRunner:
    """Backfill media_embedding vectors on an Elasticsearch index."""

    def __init__(self, es: Any, index: str, embedder: OmniEmbedder) -> None:
        """
        Args:
            es: Elasticsearch client instance.
            index: Index name to backfill.
            embedder: Configured OmniEmbedder instance.
        """
        self._es = es
        self._index = index
        self._embedder = embedder

    def run(
        self,
        dry_run: bool = False,
        force: bool = False,
        batch_size: int = 10,
        max_docs: int = 0,
        fields: tuple[str, ...] = _REQUIRED_FIELDS,
    ) -> BackfillResult:
        """Run the backfill.

        Args:
            dry_run: If True, count candidates only — no updates.
            force: If True, re-embed docs that already have media_embedding.
            batch_size: Number of documents per bulk update.
            max_docs: Stop after this many processed (0 = no limit).
            fields: Source fields to fetch from ES. All fields required by
                embed_from_doc are always fetched; this parameter can add extras.

        Returns:
            BackfillResult with counters and elapsed time.
            skipped: docs where embed_from_doc returned None (missing modality/url or download failure).
            failed: docs that caused bulk update errors.
        """
        # Merge caller-supplied fields with the required set.
        fetch_fields = list(fields)
        for f in _REQUIRED_FIELDS:
            if f not in fetch_fields:
                fetch_fields.append(f)

        query = self._build_query(force=force)

        count_resp = self._es.count(index=self._index, query=query)
        candidates = count_resp["count"]
        print(f"[backfill] {self._index}: {candidates} docs to process")

        if dry_run:
            return BackfillResult(skipped=candidates)

        result = BackfillResult()
        pending: list[dict] = []
        t0 = time.time()

        def flush() -> None:
            if not pending:
                return
            ok_count, errors = bulk(
                self._es,
                pending,
                chunk_size=batch_size,
                request_timeout=300,
                raise_on_error=False,
            )
            result.updated += ok_count
            pending.clear()
            if errors:
                result.failed += len(errors)
                print(f"  [backfill] bulk errors: {len(errors)}")
                for err in errors[:2]:
                    print(f"    {err}")

        while True:
            if max_docs and result.processed >= max_docs:
                break

            resp = self._es.search(
                index=self._index,
                query=query,
                size=batch_size,
                _source=fetch_fields,
            )
            hits = resp["hits"]["hits"]
            if not hits:
                break

            for hit in hits:
                if max_docs and result.processed >= max_docs:
                    break

                result.processed += 1
                doc_id = hit["_id"]
                source = hit["_source"]

                vec = self._embedder.embed_from_doc(source)
                if vec is None:
                    result.skipped += 1
                    modality = source.get("embedding_modality", "?")
                    url = source.get("embedding_source_url", "?")[:60]
                    print(f"  [backfill] SKIP {doc_id} modality={modality} url={url}")
                    continue

                pending.append({
                    "_op_type": "update",
                    "_index": self._index,
                    "_id": doc_id,
                    "doc": {"media_embedding": vec},
                })
                print(f"  [backfill] [{result.processed}] {doc_id} ok ({len(vec)}d)")

                if len(pending) >= batch_size:
                    flush()
                    print(f"  [backfill] updated so far: {result.updated}")

        flush()
        result.elapsed_sec = time.time() - t0
        print(
            f"[backfill] done in {result.elapsed_sec:.1f}s | "
            f"processed={result.processed} updated={result.updated} "
            f"failed={result.failed} skipped={result.skipped}"
        )
        return result

    def _build_query(self, force: bool) -> dict[str, Any]:
        if force:
            return {"match_all": {}}
        return {
            "bool": {
                "must_not": [{"exists": {"field": "media_embedding"}}]
            }
        }
