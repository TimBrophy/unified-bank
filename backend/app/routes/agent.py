"""Agent Builder Proxy Route

This route proxies requests to the Elastic Agent Builder API,
keeping API keys secure on the backend while enabling streaming.

CRITICAL PATTERNS (from hive-mind documentation):
- Use iter_content(chunk_size=None) NOT iter_lines() for SSE
- Pass raw bytes to preserve SSE protocol newlines
- Handle errors gracefully within the stream

API ENDPOINTS:
- Streaming: POST /api/agent_builder/converse/async
- Synchronous: POST /api/agent_builder/converse
"""

import json
from typing import Any

import requests
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services.agent_chat import build_agent_input, resolve_agent_id

from ..config import settings

router = APIRouter(prefix="/api/agent", tags=["agent"])


class ChatRequest(BaseModel):
    """Request body for chat endpoint — matches frontend agentApi.ts."""

    input: str = Field(..., min_length=1)
    conversation_id: str | None = None
    agent_id: str | None = None
    profile_context: str | None = None
    mode_context: str | None = None
    system_prompt: str | None = None
    context_enabled: bool = False
    browser_api_tools: list[dict[str, Any]] | None = None


def get_streaming_api_url() -> str:
    """Construct the Agent Builder streaming API URL."""
    return f"{settings.KIBANA_URL}/api/agent_builder/converse/async"


def get_auth_headers() -> dict:
    """Get authentication headers for Kibana API."""
    return {
        "Authorization": f"ApiKey {settings.ELASTIC_API_KEY}",
        "Content-Type": "application/json",
        "kbn-xsrf": "true",
    }


def _build_upstream_payload(request: ChatRequest) -> dict[str, Any]:
    try:
        agent_id = resolve_agent_id(request.agent_id)
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    payload: dict[str, Any] = {
        "input": build_agent_input(
            request.input,
            profile_context=request.profile_context,
            mode_context=request.mode_context,
            system_prompt=request.system_prompt,
            context_enabled=request.context_enabled,
        ),
        "agent_id": agent_id,
    }

    if settings.CONNECTOR_ID:
        payload["connector_id"] = settings.CONNECTOR_ID
    if request.conversation_id:
        payload["conversation_id"] = request.conversation_id
    # browser_api_tools reserved for future Agent Builder browser tool registration
    return payload


@router.post("/chat")
async def chat_agent(request: ChatRequest):
    """Proxy chat requests to the Elastic Agent Builder."""
    payload = _build_upstream_payload(request)

    try:
        upstream_response = requests.post(
            get_streaming_api_url(),
            headers=get_auth_headers(),
            json=payload,
            stream=True,
            timeout=120,
        )

        if not upstream_response.ok:
            error_body = upstream_response.text
            raise HTTPException(
                status_code=upstream_response.status_code,
                detail=f"Agent Builder error: {error_body}",
            )

        def event_generator():
            try:
                for chunk in upstream_response.iter_content(chunk_size=None):
                    if chunk:
                        yield chunk
            except Exception as e:
                error_msg = json.dumps({"event": "error", "data": {"message": str(e)}})
                yield f"data: {error_msg}\n\n".encode()
            finally:
                upstream_response.close()

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    except requests.RequestException as e:
        raise HTTPException(
            status_code=502, detail=f"Failed to connect to Agent Builder: {e!s}"
        ) from e


@router.get("/health")
async def health_check():
    """Health check endpoint for the agent proxy."""
    try:
        settings.validate()
        return {
            "status": "healthy",
            "agent_id": settings.AGENT_ID,
            "kibana_configured": bool(settings.KIBANA_URL),
        }
    except ValueError as e:
        return {
            "status": "unhealthy",
            "error": str(e),
        }
