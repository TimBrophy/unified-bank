"""Context pack builder — pre-assemble agent context from Elasticsearch before chat."""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from typing import Any

from elasticsearch import Elasticsearch

from app.services.query_policy_compose import (
    build_metadata_search_body,
    compose_recommendations,
    format_metadata_hit,
    hits_from_es,
    wrap_query,
)
from app.services.context_profiles import sources_for_profile
from app.services.context_types import ClientContext
from app.services.token_counter import count_tokens

ES_REQUEST_TIMEOUT_S = 12
ES_EXISTS_TIMEOUT_S = 3

_USER_PROFILE_SOURCE_FIELDS = [
    "userId",
    "displayName",
    "age",
    "gender",
    "personaLabel",
    "preferredDepartments",
    "preferredCategories",
    "preferredBrands",
    "avoidBrands",
    "preferredColours",
    "clothingSize",
    "shoeSize",
    "budgetBand",
    "typicalPriceMin",
    "typicalPriceMax",
    "priceSensitivity",
    "dietaryPreferences",
    "hfssConscious",
    "occasionTags",
    "sparksMember",
    "sparksOfferAffinity",
    "sparksMemberSince",
    "engagementLevel",
    "personalizationStrength",
    "personaSummary",
    "demoScenario",
]

_CARD_ORDER = (
    "customer_profile",
    "search_context",
    "policies",
    "vocabulary",
    "recently_viewed",
    "facets",
)


@dataclass
class ContextCard:
    source: str
    label: str
    elastic_source: str
    items: list[dict]
    token_count: int
    duration_ms: int
    status: str = "ready"


def build_percolate_body(wrapped_query: str, *, size: int = 20) -> dict[str, Any]:
    return {
        "size": size,
        "sort": [{"priority": {"order": "desc"}}],
        "query": {
            "bool": {
                "filter": [
                    {"term": {"enabled": True}},
                    {
                        "percolate": {
                            "field": "query",
                            "document": {"query_text": wrapped_query},
                        }
                    },
                ]
            }
        },
        "highlight": {"fields": {"query_text": {}}},
    }


def _facet_aggs() -> dict[str, Any]:
    return {
        "categories": {"terms": {"field": "category", "size": 5}},
        "brands": {"terms": {"field": "brand", "size": 10}},
    }


def build_facet_search_body(query: str) -> dict[str, Any]:
    return {
        "size": 0,
        "track_total_hits": True,
        "query": {
            "multi_match": {
                "query": query,
                "fields": ["title^2", "description", "brand", "category"],
            }
        },
        "aggs": _facet_aggs(),
    }


def format_user_context(profile: dict[str, Any] | None) -> dict[str, Any] | None:
    if not profile:
        return None
    hints: list[str] = []
    if profile.get("preferredBrands"):
        hints.append(f"Boost brands: {', '.join(profile['preferredBrands'])}")
    if profile.get("avoidBrands"):
        hints.append(f"Avoid brands: {', '.join(profile['avoidBrands'])}")
    if profile.get("preferredCategories"):
        hints.append(
            f"Category affinity: {', '.join(profile['preferredCategories'][:5])}"
        )
    if profile.get("preferredColours"):
        hints.append(f"Colour preference: {', '.join(profile['preferredColours'])}")
    if profile.get("budgetBand"):
        hints.append(f"Budget band: {profile['budgetBand']}")
    if profile.get("dietaryPreferences"):
        hints.append(f"Dietary: {', '.join(profile['dietaryPreferences'])}")
    return {
        "userId": profile.get("userId"),
        "displayName": profile.get("displayName"),
        "personaLabel": profile.get("personaLabel"),
        "personaSummary": profile.get("personaSummary"),
        "personalization_hints": hints,
    }


def _card_token_count(items: list[dict]) -> int:
    return count_tokens(json.dumps(items, default=str))


def _make_card(
    *,
    source: str,
    label: str,
    elastic_source: str,
    items: list[dict],
    duration_ms: int,
    status: str = "ready",
) -> ContextCard:
    return ContextCard(
        source=source,
        label=label,
        elastic_source=elastic_source,
        items=items,
        token_count=_card_token_count(items),
        duration_ms=duration_ms,
        status=status,
    )


def _index_available(es: Elasticsearch, index: str) -> bool:
    if not index:
        return False
    try:
        return bool(es.indices.exists(index=index, request_timeout=ES_EXISTS_TIMEOUT_S))
    except Exception:
        return False


def _fetch_customer_profile(
    profile_id: str | None,
    profile_context: str | None,
    es: Elasticsearch,
    settings: Any,
) -> ContextCard:
    t0 = time.perf_counter()

    if profile_context and profile_context.strip():
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="customer_profile",
            label="Customer profile",
            elastic_source="frontend",
            items=[{"profile_context": profile_context.strip()}],
            duration_ms=duration,
        )

    pid = (profile_id or "").strip()
    index = getattr(settings, "DEMO_USER_PROFILES_INDEX", "") or ""

    if not pid or pid.lower() == "guest":
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="customer_profile",
            label="Customer profile",
            elastic_source="local",
            items=[{"guest": True}],
            duration_ms=duration,
        )

    if not _index_available(es, index):
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="customer_profile",
            label="Customer profile",
            elastic_source="local",
            items=[{"profile_id": pid, "note": "Profile index not configured"}],
            duration_ms=duration,
            status="empty",
        )

    try:
        resp = es.search(
            index=index,
            body={
                "size": 1,
                "query": {"term": {"userId": pid}},
                "_source": _USER_PROFILE_SOURCE_FIELDS,
            },
            request_timeout=ES_REQUEST_TIMEOUT_S,
        )
        hits = resp["hits"]["hits"]
        profile = hits[0]["_source"] if hits else None
        user_ctx = format_user_context(profile)
        items = [user_ctx] if user_ctx else []
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="customer_profile",
            label="Customer profile",
            elastic_source=index,
            items=items,
            duration_ms=duration,
            status="ready" if items else "empty",
        )
    except Exception as exc:
        logger.warning("Profile fetch failed: %s", exc)
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="customer_profile",
            label="Customer profile",
            elastic_source=index,
            items=[{"error": str(exc)}],
            duration_ms=duration,
            status="error",
        )


def _build_search_context(
    query: str,
    recently_viewed: list[str],
    active_filters: dict[str, str] | None = None,
) -> ContextCard:
    t0 = time.perf_counter()
    items = [{
        "query": query,
        "recently_viewed": recently_viewed,
        "active_filters": active_filters or {},
    }]
    duration = int((time.perf_counter() - t0) * 1000)
    return _make_card(
        source="search_context",
        label="Search context",
        elastic_source="local",
        items=items,
        duration_ms=duration,
    )


def _build_recently_viewed(recently_viewed: list[str]) -> ContextCard:
    t0 = time.perf_counter()
    items = [{"title": t} for t in recently_viewed]
    duration = int((time.perf_counter() - t0) * 1000)
    return _make_card(
        source="recently_viewed",
        label="Recently viewed",
        elastic_source="local",
        items=items,
        duration_ms=duration,
    )


def _fetch_policies(query: str, es: Elasticsearch, settings: Any) -> ContextCard:
    t0 = time.perf_counter()
    index = getattr(settings, "SEARCH_POLICIES_INDEX", "") or ""
    if not _index_available(es, index):
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="policies",
            label="Search policies",
            elastic_source="skipped",
            items=[],
            duration_ms=duration,
            status="empty",
        )
    try:
        wrapped = wrap_query(query)
        resp = es.search(
            index=index,
            body=build_percolate_body(wrapped),
            request_timeout=ES_REQUEST_TIMEOUT_S,
        )
        policies = hits_from_es(resp)
        recommendations = compose_recommendations(query, policies)
        items = recommendations.to_dict()["matched_policies"]
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="policies",
            label="Search policies",
            elastic_source=index,
            items=items,
            duration_ms=duration,
        )
    except Exception as exc:
        logger.warning("Policy fetch failed: %s", exc)
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="policies",
            label="Search policies",
            elastic_source=index,
            items=[{"error": str(exc)}],
            duration_ms=duration,
            status="error",
        )


def _fetch_vocabulary(query: str, es: Elasticsearch, settings: Any) -> ContextCard:
    t0 = time.perf_counter()
    index = getattr(settings, "ES_CATALOG_INDEX", "") or ""
    if not _index_available(es, index):
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="vocabulary",
            label="Catalog vocabulary",
            elastic_source="skipped",
            items=[],
            duration_ms=duration,
            status="empty",
        )
    try:
        resp = es.search(
            index=index,
            body=build_metadata_search_body(query, size=5),
            request_timeout=ES_REQUEST_TIMEOUT_S,
        )
        hits = resp["hits"]["hits"]
        items = [format_metadata_hit(h) for h in hits]
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="vocabulary",
            label="Catalog vocabulary",
            elastic_source=index,
            items=items,
            duration_ms=duration,
        )
    except Exception as exc:
        logger.warning("Vocabulary fetch failed: %s", exc)
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="vocabulary",
            label="Catalog vocabulary",
            elastic_source=index,
            items=[{"error": str(exc)}],
            duration_ms=duration,
            status="error",
        )


def _fetch_facets(query: str, es: Elasticsearch, settings: Any) -> ContextCard:
    t0 = time.perf_counter()
    index = settings.SEARCH_INDEX or ""
    if not index:
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="facets",
            label="Category facets",
            elastic_source="skipped",
            items=[],
            duration_ms=duration,
            status="empty",
        )
    try:
        resp = es.search(
            index=index,
            body=build_facet_search_body(query),
            request_timeout=ES_REQUEST_TIMEOUT_S,
        )
        aggs = resp.get("aggregations") or {}
        items = [
            {
                "categories": aggs.get("categories", {}).get("buckets", []),
                "brands": aggs.get("brands", {}).get("buckets", []),
                "total_hits": resp.get("hits", {}).get("total", {}).get("value"),
            }
        ]
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="facets",
            label="Category facets",
            elastic_source=index,
            items=items,
            duration_ms=duration,
        )
    except Exception as exc:
        logger.warning("Facet fetch failed: %s", exc)
        duration = int((time.perf_counter() - t0) * 1000)
        return _make_card(
            source="facets",
            label="Category facets",
            elastic_source=index,
            items=[{"error": str(exc)}],
            duration_ms=duration,
            status="error",
        )


def _format_profile_section(items: list[dict]) -> str:
    if not items:
        return "(no profile)"
    ctx = items[0]
    if ctx.get("guest"):
        return "Guest shopper — no personalisation profile."
    if ctx.get("profile_context"):
        return ctx["profile_context"]
    lines = [
        f"Name: {ctx.get('displayName', 'Unknown')}",
        f"Persona: {ctx.get('personaLabel', '')}",
    ]
    if ctx.get("personaSummary"):
        lines.append(f"Summary: {ctx['personaSummary']}")
    for hint in ctx.get("personalization_hints") or []:
        lines.append(f"- {hint}")
    return "\n".join(lines)


def _format_policies_section(items: list[dict]) -> str:
    if not items:
        return "(no matching policies)"
    lines = []
    for p in items:
        hint = p.get("agent_hint") or p.get("description") or ""
        lines.append(f"[{p.get('priority')}] {p.get('policy_id')}: {hint}")
    return "\n".join(lines)


def _format_vocabulary_section(items: list[dict]) -> str:
    if not items:
        return "(no vocabulary matches)"
    lines = []
    for m in items:
        lines.append(
            f"{m.get('field')}={m.get('value')} — {(m.get('description') or '')[:80]}"
        )
    return "\n".join(lines)


def _format_facets_section(items: list[dict]) -> str:
    if not items:
        return "(no facets)"
    facet = items[0]
    depts = [
        f"{b.get('key')} ({b.get('doc_count')})"
        for b in facet.get("departments", [])
    ]
    colours = [
        f"{b.get('key')} ({b.get('doc_count')})" for b in facet.get("colours", [])
    ]
    lines = [f"Departments: {', '.join(depts) or '(none)'}"]
    lines.append(f"Colours: {', '.join(colours) or '(none)'}")
    if facet.get("total_hits") is not None:
        lines.append(f"Semantic candidate pool: {facet['total_hits']} products")
    return "\n".join(lines)


def assemble_system_prompt(
    cards: list[ContextCard],
    query: str,
    recently_viewed: list[str],
) -> str:
    by_source = {c.source: c for c in cards}
    profile_card = by_source.get("customer_profile")
    policies_card = by_source.get("policies")
    vocab_card = by_source.get("vocabulary")
    facets_card = by_source.get("facets")

    rv = ", ".join(recently_viewed) if recently_viewed else "(none)"
    search_card = by_source.get("search_context")
    filters = {}
    if search_card and search_card.items:
        filters = search_card.items[0].get("active_filters") or {}
    filter_line = (
        ", ".join(f"{k}={v}" for k, v in filters.items()) if filters else "(none)"
    )

    sections = [
        "--- CUSTOMER PROFILE ---",
        _format_profile_section(profile_card.items if profile_card else []),
        "--- END PROFILE ---",
        "",
        "--- SEARCH CONTEXT ---",
        f"Query: {query}",
        f"Recently viewed: {rv}",
        f"Active filters: {filter_line}",
        "--- END SEARCH CONTEXT ---",
        "",
        "--- POLICIES ---",
        _format_policies_section(policies_card.items if policies_card else []),
        "--- END POLICIES ---",
        "",
        "--- VOCABULARY ---",
        _format_vocabulary_section(vocab_card.items if vocab_card else []),
        "--- END VOCABULARY ---",
        "",
        "--- CATEGORY FACETS ---",
        _format_facets_section(facets_card.items if facets_card else []),
        "--- END FACETS ---",
    ]
    return "\n".join(sections)


def stream_context_pack(
    client: ClientContext,
    context_profile: str,
    es: Elasticsearch,
    settings: Any,
) -> Generator[ContextCard, None, None]:
    """Yield context cards for the requested profile (see context_profiles.py)."""
    enabled = set(sources_for_profile(context_profile))

    if "customer_profile" in enabled:
        yield _fetch_customer_profile(
            client.profile_id, client.profile_context, es, settings
        )
    if "search_context" in enabled:
        yield _build_search_context(
            client.query, client.recently_viewed, client.active_filters
        )

    parallel_fetchers: list[tuple[str, Any]] = []
    if "policies" in enabled:
        parallel_fetchers.append(
            ("policies", lambda: _fetch_policies(client.query, es, settings))
        )
    if "vocabulary" in enabled:
        parallel_fetchers.append(
            ("vocabulary", lambda: _fetch_vocabulary(client.query, es, settings))
        )
    if "facets" in enabled:
        parallel_fetchers.append(
            ("facets", lambda: _fetch_facets(client.query, es, settings))
        )

    if parallel_fetchers:
        with ThreadPoolExecutor(max_workers=len(parallel_fetchers)) as pool:
            futures = {
                pool.submit(fn): name for name, fn in parallel_fetchers
            }
            for future in as_completed(futures):
                yield future.result()

    if "recently_viewed" in enabled:
        yield _build_recently_viewed(client.recently_viewed)


def build_context_pack(
    client: ClientContext,
    context_profile: str,
    es: Elasticsearch,
    settings: Any,
) -> tuple[list[ContextCard], str]:
    cards = list(stream_context_pack(client, context_profile, es, settings))
    by_source = {c.source: c for c in cards}
    ordered = [by_source[s] for s in _CARD_ORDER if s in by_source]
    prompt = assemble_system_prompt(ordered, client.query, client.recently_viewed)
    return ordered, prompt
