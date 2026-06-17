"""Unit tests for composable search strategy resolution and query building."""

import pytest
from unittest.mock import MagicMock, patch

from app.routes.search_simple import (
    AggregationBucket,
    HybridStrategyConfig,
    RerankStrategyConfig,
    RetrieverStrategy,
    SearchRequest,
    _build_retriever_query,
    _coerce_bucket_key,
    _resolve_strategy,
)


class TestCoerceBucketKey:
    def test_integer_key(self):
        assert _coerce_bucket_key(1) == "1"

    def test_boolean_key(self):
        assert _coerce_bucket_key(True) == "true"
        assert _coerce_bucket_key(False) == "false"

    def test_string_key(self):
        assert _coerce_bucket_key("Navy") == "Navy"


class TestAggregationBucket:
    def test_accepts_coerced_integer_key(self):
        bucket = AggregationBucket(key=_coerce_bucket_key(1), doc_count=42)
        assert bucket.key == "1"


class TestResolveStrategy:
    def test_explicit_strategy_takes_precedence(self):
        request = SearchRequest(
            query="test",
            search_type="keyword",
            strategy=RetrieverStrategy(retrieval="semantic"),
        )
        assert _resolve_strategy(request).retrieval == "semantic"

    def test_legacy_keyword(self):
        request = SearchRequest(query="test", search_type="keyword")
        assert _resolve_strategy(request).retrieval == "keyword"

    def test_legacy_semantic(self):
        request = SearchRequest(query="test", search_type="semantic")
        assert _resolve_strategy(request).retrieval == "semantic"

    def test_legacy_hybrid(self):
        request = SearchRequest(query="test", search_type="hybrid")
        resolved = _resolve_strategy(request)
        assert resolved.retrieval == "hybrid"
        assert resolved.hybrid is not None
        assert resolved.hybrid.fusion == "linear"
        assert resolved.hybrid.semantic_weight == 50

    def test_legacy_auto_maps_to_hybrid(self):
        request = SearchRequest(query="test", search_type="auto")
        assert _resolve_strategy(request).retrieval == "hybrid"

    def test_semantic_weight_override_on_legacy_hybrid(self):
        request = SearchRequest(
            query="test", search_type="hybrid", semantic_weight=30
        )
        resolved = _resolve_strategy(request)
        assert resolved.hybrid.semantic_weight == 30


class TestBuildRetrieverQueryStrategy:
    @patch("app.routes.search_simple.settings")
    def test_keyword_rerank_wraps_standard_retriever(self, mock_settings):
        mock_settings.RERANK_INFERENCE_ID = ".jina-reranker-v3"
        mock_es = MagicMock()

        request = SearchRequest(
            query="running shoes",
            strategy=RetrieverStrategy(
                retrieval="keyword",
                rerank=RerankStrategyConfig(field="description"),
            ),
        )

        body, warnings = _build_retriever_query(mock_es, "test-index", request)

        assert warnings == []
        assert "retriever" in body
        rerank = body["retriever"]["text_similarity_reranker"]
        assert rerank["field"] == "description"
        assert rerank["inference_id"] == ".jina-reranker-v3"
        assert rerank["inference_text"] == "running shoes"
        assert "standard" in rerank["retriever"]

    @patch("app.routes.search_simple.settings")
    @patch("app.routes.search_simple._get_semantic_fields")
    def test_semantic_rerank_uses_semantic_inner_query(
        self, mock_semantic_fields, mock_settings
    ):
        mock_settings.RERANK_INFERENCE_ID = ".rerank-1"
        mock_semantic_fields.return_value = ["description_semantic"]
        mock_es = MagicMock()

        request = SearchRequest(
            query="gift ideas",
            strategy=RetrieverStrategy(
                retrieval="semantic",
                rerank=RerankStrategyConfig(field="title"),
            ),
        )

        body, warnings = _build_retriever_query(mock_es, "test-index", request)
        rerank = body["retriever"]["text_similarity_reranker"]
        inner = rerank["retriever"]
        assert "standard" in inner
        assert rerank["field"] == "title"

    @patch("app.routes.search_simple._get_semantic_fields")
    def test_hybrid_linear_default_weights(self, mock_semantic_fields):
        mock_semantic_fields.return_value = ["body_semantic"]
        mock_es = MagicMock()

        request = SearchRequest(
            query="laptop",
            strategy=RetrieverStrategy(
                retrieval="hybrid",
                hybrid=HybridStrategyConfig(fusion="linear", semantic_weight=40),
            ),
        )

        body, _warnings = _build_retriever_query(mock_es, "test-index", request)
        assert "linear" in body["retriever"]
        assert len(body["retriever"]["linear"]["retrievers"]) == 2

    @patch("app.routes.search_simple.settings")
    def test_rerank_skipped_when_no_inference_endpoint(self, mock_settings):
        mock_settings.RERANK_INFERENCE_ID = ""
        mock_es = MagicMock()

        request = SearchRequest(
            query="test",
            strategy=RetrieverStrategy(
                retrieval="keyword",
                rerank=RerankStrategyConfig(field="description"),
            ),
        )

        body, warnings = _build_retriever_query(mock_es, "test-index", request)
        assert "text_similarity_reranker" not in body.get("retriever", {})
        assert any("RERANK_INFERENCE_ID" in w for w in warnings)


class TestResolveStrategyLegacyAliases:
    def test_unknown_search_type_defaults_to_hybrid(self):
        request = SearchRequest(query="test", search_type="keyword-rerank")
        assert _resolve_strategy(request).retrieval == "hybrid"


class TestBuildRetrieverQueryWarnings:
    @patch("app.routes.search_simple._get_semantic_fields")
    def test_semantic_without_field_returns_warning(self, mock_semantic_fields):
        mock_semantic_fields.return_value = []
        mock_es = MagicMock()

        request = SearchRequest(
            query="gift ideas",
            strategy=RetrieverStrategy(retrieval="semantic"),
        )

        body, warnings = _build_retriever_query(mock_es, "test-index", request)

        assert body["query"] == {"match_none": {}}
        assert any("semantic_text" in w for w in warnings)

    @patch("app.routes.search_simple._get_semantic_fields")
    def test_hybrid_without_field_falls_back_with_warning(self, mock_semantic_fields):
        mock_semantic_fields.return_value = []
        mock_es = MagicMock()

        request = SearchRequest(
            query="laptop",
            strategy=RetrieverStrategy(retrieval="hybrid"),
        )

        body, warnings = _build_retriever_query(mock_es, "test-index", request)

        assert "retriever" in body or "query" in body
        assert any("fell back to keyword" in w for w in warnings)
