"""Search vs agent intent detection strategies.

All copilot routing logic lives here so demos can swap heuristics, LLM,
or future classifier models without frontend changes.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Literal

import httpx
from fastapi import HTTPException
from pydantic import BaseModel, Field

from app.config import settings

logger = logging.getLogger(__name__)

IntentValue = Literal["search", "agent"]
DetectMode = Literal["auto", "heuristics", "llm", "classifier"]
ModeUsed = Literal["heuristics", "llm", "classifier"]

AGENT_PATTERNS: list[tuple[str, str]] = [
    (r"\?", "question mark"),
    (
        r"(?i)^(what|which|can|help|find me|show me|suggest|recommend)",
        "question-style opener",
    ),
    (
        r"(?i)\b(for my|for a|anniversary|birthday|wedding|gift|occasion|present)\b",
        "gift or occasion language",
    ),
    (
        r"(?i)\b(under|around|budget|less than)\b.{0,20}\b(£|\$|\d+)\b",
        "budget constraint",
    ),
    # Dietary keywords alone (e.g. "gluten free") are facet-style search — require
    # conversational context such as gift, recommend, or multi-constraint phrasing.
    (
        r"(?i)\b(gluten[- ]?free|dairy[- ]?free|vegan|vegetarian)\b.{0,50}\b("
        r"for|gift|present|party|options|recommend|suitable|help|find|need|under|budget)\b",
        "dietary with conversational context",
    ),
    (
        r"(?i)\b(for|gift|present|recommend|help|find|suggest|show me)\b.{0,50}\b("
        r"gluten|dairy|vegan|vegetarian|dietary)\b",
        "conversational query with dietary constraint",
    ),
]

SYSTEM_PROMPT = (
    "Classify intent as 'search' or 'agent'. "
    "search=browsing/filtering. "
    "agent=conversational/gift/occasion/multi-constraint. "
    'Reply JSON only: {"intent":"search"|"agent","confidence":0.0-1.0,"reasoning":"..."}'
)


class IntentDetectResponse(BaseModel):
    intent: IntentValue
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasoning: str
    mode_used: ModeUsed


def _detect_heuristics(query: str) -> IntentDetectResponse:
    matched_labels: list[str] = []
    for pattern, label in AGENT_PATTERNS:
        if re.search(pattern, query):
            matched_labels.append(label)

    if matched_labels:
        return IntentDetectResponse(
            intent="agent",
            confidence=0.95,
            reasoning=f"Matched agent signals: {', '.join(matched_labels)}",
            mode_used="heuristics",
        )

    return IntentDetectResponse(
        intent="search",
        confidence=0.9,
        reasoning="No conversational, gift, budget, or dietary signals detected",
        mode_used="heuristics",
    )


def _parse_llm_json(content: str) -> dict[str, Any]:
    text = content.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    return json.loads(text)


def _detect_llm(query: str) -> IntentDetectResponse:
    if not settings.LLM_PROXY_URL or not settings.LLM_PROXY_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="LLM proxy not configured (LLM_PROXY_URL / LLM_PROXY_API_KEY)",
        )

    url = f"{settings.LLM_PROXY_URL.rstrip('/')}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.LLM_PROXY_API_KEY}",
    }
    payload = {
        "model": settings.LLM_PROXY_MODEL or "gpt-4",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": query},
        ],
        "temperature": 0,
        "response_format": {"type": "json_object"},
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPError as exc:
        logger.exception("LLM intent classification failed")
        raise HTTPException(
            status_code=502,
            detail=f"LLM request failed: {exc}",
        ) from exc

    try:
        content = data["choices"][0]["message"]["content"]
        parsed = _parse_llm_json(content)
    except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=502,
            detail="Unexpected LLM response shape",
        ) from exc

    intent = parsed.get("intent", "search")
    if intent not in ("search", "agent"):
        intent = "search"

    confidence = float(parsed.get("confidence", 0.8))
    confidence = max(0.0, min(1.0, confidence))
    reasoning = str(parsed.get("reasoning", "LLM classification"))

    return IntentDetectResponse(
        intent=intent,
        confidence=confidence,
        reasoning=reasoning,
        mode_used="llm",
    )


def _detect_classifier(query: str) -> IntentDetectResponse:
    """Placeholder for Elasticsearch inference / dedicated classification models."""
    endpoint = settings.INTENT_CLASSIFIER_ENDPOINT
    if not endpoint:
        raise HTTPException(
            status_code=503,
            detail=(
                "Intent classifier not configured. "
                "Set INTENT_CLASSIFIER_ENDPOINT to an inference endpoint ID."
            ),
        )

    # Future: call ES _infer API and map labels to search/agent
    raise HTTPException(
        status_code=501,
        detail=f"Classifier routing not implemented for endpoint: {endpoint}",
    )


def _resolve_mode(mode: DetectMode) -> DetectMode:
    if mode != "auto":
        return mode
    configured = (settings.INTENT_DETECT_MODE or "heuristics").lower()
    if configured in ("heuristics", "llm", "classifier"):
        return configured  # type: ignore[return-value]
    logger.warning("Unknown INTENT_DETECT_MODE=%s, using heuristics", configured)
    return "heuristics"


def _run_strategy(mode: DetectMode, query: str) -> IntentDetectResponse:
    if mode == "heuristics":
        return _detect_heuristics(query)
    if mode == "llm":
        return _detect_llm(query)
    if mode == "classifier":
        return _detect_classifier(query)
    raise HTTPException(status_code=400, detail=f"Unsupported detect mode: {mode}")


def detect_intent(query: str, mode: DetectMode = "auto") -> IntentDetectResponse:
    """Run intent detection for a query using the requested or configured strategy."""
    trimmed = query.strip()
    if not trimmed:
        raise HTTPException(status_code=400, detail="Query must not be empty")

    resolved = _resolve_mode(mode)
    allow_fallback = mode == "auto"

    try:
        return _run_strategy(resolved, trimmed)
    except HTTPException as exc:
        if (
            not allow_fallback
            or resolved == "heuristics"
            or exc.status_code not in (501, 502, 503)
        ):
            raise
        logger.warning(
            "Intent mode %s failed (%s), falling back to heuristics",
            resolved,
            exc.detail,
        )
        fallback = _detect_heuristics(trimmed)
        return IntentDetectResponse(
            intent=fallback.intent,
            confidence=fallback.confidence,
            reasoning=f"{fallback.reasoning} (fallback after {resolved} failure)",
            mode_used="heuristics",
        )
