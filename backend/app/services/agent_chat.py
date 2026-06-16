"""Helpers for Agent Builder chat proxy payloads."""

from __future__ import annotations

from app.config import settings


def build_agent_input(
    user_input: str,
    *,
    profile_context: str | None = None,
    mode_context: str | None = None,
    system_prompt: str | None = None,
    context_enabled: bool = False,
) -> str:
    """Prefix optional context blocks before the user message."""
    text = user_input.strip()
    if not text:
        return text

    if context_enabled and system_prompt and system_prompt.strip():
        return "\n\n".join(
            [
                "--- ASSEMBLED CONTEXT (system) ---",
                system_prompt.strip(),
                "--- END CONTEXT ---",
                "",
                text,
            ]
        )

    parts: list[str] = []
    if profile_context and profile_context.strip():
        parts.append(
            f"--- USER PROFILE ---\n{profile_context.strip()}\n--- END PROFILE ---"
        )
    if mode_context and mode_context.strip():
        parts.append(f"--- CONTEXT ---\n{mode_context.strip()}\n--- END CONTEXT ---")

    if parts:
        parts.append(text)
        return "\n\n".join(parts)
    return text


def resolve_agent_id(request_agent_id: str | None) -> str:
    agent_id = (request_agent_id or "").strip() or (settings.AGENT_ID or "").strip()
    if not agent_id:
        raise ValueError(
            "No agent_id configured. Set AGENT_ID in backend/.env or pass agent_id in the request."
        )
    return agent_id
