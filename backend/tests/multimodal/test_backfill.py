"""Unit tests for BackfillRunner.

Query builder logic and BackfillResult defaults are tested without
any Elasticsearch connection.
"""

import pytest

from app.multimodal.backfill import BackfillResult, BackfillRunner


class TestBackfillResult:
    def test_defaults(self):
        r = BackfillResult()
        assert r.processed == 0
        assert r.updated == 0
        assert r.failed == 0
        assert r.skipped == 0
        assert r.elapsed_sec == 0.0


class TestBuildQuery:
    """_build_query is pure logic — no ES connection needed."""

    def _runner(self):
        return BackfillRunner(es=None, index="test-index", embedder=None)

    def test_default_query_excludes_docs_with_embedding(self):
        q = self._runner()._build_query(force=False)
        assert "bool" in q
        must_not = q["bool"]["must_not"]
        assert any(
            clause.get("exists", {}).get("field") == "media_embedding"
            for clause in must_not
        )

    def test_force_query_is_match_all(self):
        q = self._runner()._build_query(force=True)
        assert q == {"match_all": {}}

    def test_default_query_does_not_use_match_all(self):
        q = self._runner()._build_query(force=False)
        assert "match_all" not in q
