"""Context pack API — streaming NDJSON build + portable JSON pack."""

from __future__ import annotations

import json
import time

from fastapi import APIRouter, HTTPException, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import settings
from app.elasticsearch.client import get_es_client
from app.services.context_builder import (
    ContextCard,
    assemble_system_prompt,
    build_context_pack,
    stream_context_pack,
)
from app.services.context_profiles import resolve_context_profile
from app.services.context_types import ClientContext
from app.services.token_counter import count_tokens

router = APIRouter(prefix="/api/context", tags=["context"])

NAIVE_TOKEN_ESTIMATE = 200


class ClientContextIn(BaseModel):
    """Browser-collected context — what the user is doing right now."""

    query: str = Field(..., min_length=1)
    profile_id: str | None = None
    profile_context: str | None = None
    recently_viewed: list[str] = []
    active_filters: dict[str, str] = {}
    selected_result_id: str | None = None
    ui_state: dict = Field(default_factory=dict)


class ContextPackRequest(BaseModel):
    """
    Build a context pack before calling the agent.

    Prefer `client_context` + `context_profile`. Flat legacy fields are
    accepted for backwards compatibility.
    """

    client_context: ClientContextIn | None = None
    context_profile: str = "default"
    context_enabled: bool = True
    # Legacy flat fields (deprecated — use client_context)
    query: str | None = None
    profile_id: str | None = None
    profile_context: str | None = None
    recently_viewed: list[str] = []


class ContextCardOut(BaseModel):
    source: str
    label: str
    elastic_source: str
    items: list[dict]
    token_count: int
    duration_ms: int
    status: str


class ContextPackResponse(BaseModel):
    system_prompt: str | None
    sources: list[ContextCardOut]
    total_tokens: int
    build_duration_ms: int
    estimated: bool = True
    naive_token_estimate: int = NAIVE_TOKEN_ESTIMATE
    context_profile: str


def _card_to_out(card: ContextCard) -> ContextCardOut:
    return ContextCardOut(
        source=card.source,
        label=card.label,
        elastic_source=card.elastic_source,
        items=card.items,
        token_count=card.token_count,
        duration_ms=card.duration_ms,
        status=card.status,
    )


def _resolve_client_context(body: ContextPackRequest) -> ClientContext:
    if body.client_context:
        cc = body.client_context
        return ClientContext(
            query=cc.query.strip(),
            profile_id=cc.profile_id,
            profile_context=cc.profile_context,
            recently_viewed=cc.recently_viewed,
            active_filters=cc.active_filters,
            selected_result_id=cc.selected_result_id,
            ui_state=cc.ui_state,
        )
    query = (body.query or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query must not be empty")
    return ClientContext(
        query=query,
        profile_id=body.profile_id,
        profile_context=body.profile_context,
        recently_viewed=body.recently_viewed,
    )


def _set_context_headers(
    response: Response,
    *,
    total_tokens: int,
    build_duration_ms: int,
) -> None:
    response.headers["X-Context-Tokens"] = str(total_tokens)
    response.headers["X-Context-Build-Ms"] = str(build_duration_ms)


@router.post("/pack", response_model=ContextPackResponse)
async def context_pack(
    body: ContextPackRequest, response: Response
) -> ContextPackResponse:
    client = _resolve_client_context(body)
    profile = resolve_context_profile(body.context_profile)

    if not body.context_enabled:
        pack = ContextPackResponse(
            system_prompt=None,
            sources=[],
            total_tokens=0,
            build_duration_ms=0,
            naive_token_estimate=NAIVE_TOKEN_ESTIMATE,
            context_profile=profile,
        )
        _set_context_headers(response, total_tokens=0, build_duration_ms=0)
        return pack

    t0 = time.monotonic()
    es = get_es_client()
    cards, system_prompt = build_context_pack(
        client=client,
        context_profile=profile,
        es=es,
        settings=settings,
    )
    build_duration_ms = int((time.monotonic() - t0) * 1000)

    sources = [_card_to_out(c) for c in cards]
    card_tokens = sum(c.token_count for c in cards)
    prompt_tokens = count_tokens(system_prompt)
    total_tokens = card_tokens + prompt_tokens

    pack = ContextPackResponse(
        system_prompt=system_prompt,
        sources=sources,
        total_tokens=total_tokens,
        build_duration_ms=build_duration_ms,
        naive_token_estimate=NAIVE_TOKEN_ESTIMATE,
        context_profile=profile,
    )
    _set_context_headers(
        response,
        total_tokens=total_tokens,
        build_duration_ms=build_duration_ms,
    )
    return pack


@router.post("/build")
async def build_context_streaming(body: ContextPackRequest) -> StreamingResponse:
    client = _resolve_client_context(body)
    profile = resolve_context_profile(body.context_profile)

    def generate():
        if not body.context_enabled:
            yield json.dumps(
                {"source": "skipped", "status": "disabled", "total_tokens": 0}
            ) + "\n"
            return

        start = time.monotonic()
        cards: list[ContextCard] = []
        es = get_es_client()

        try:
            for card in stream_context_pack(
                client=client,
                context_profile=profile,
                es=es,
                settings=settings,
            ):
                cards.append(card)
                yield json.dumps(
                    {
                        "source": card.source,
                        "label": card.label,
                        "elastic_source": card.elastic_source,
                        "items": card.items,
                        "token_count": card.token_count,
                        "duration_ms": card.duration_ms,
                        "status": card.status,
                    }
                ) + "\n"

            system_prompt = assemble_system_prompt(
                cards, client.query, client.recently_viewed
            )
            total_tokens = sum(c.token_count for c in cards) + count_tokens(
                system_prompt
            )
            yield json.dumps(
                {
                    "source": "assembled",
                    "status": "complete",
                    "system_prompt": system_prompt,
                    "total_tokens": total_tokens,
                    "build_duration_ms": int((time.monotonic() - start) * 1000),
                    "estimated": True,
                    "context_profile": profile,
                }
            ) + "\n"
        except Exception as exc:
            yield json.dumps(
                {
                    "source": "error",
                    "status": "error",
                    "message": str(exc),
                    "total_tokens": 0,
                }
            ) + "\n"

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={"X-Accel-Buffering": "no"},
    )
