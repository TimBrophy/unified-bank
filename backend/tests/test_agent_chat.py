"""Tests for agent chat payload helpers."""

import pytest

from app.services.agent_chat import build_agent_input, resolve_agent_id


def test_build_agent_input_with_mode_context():
    result = build_agent_input(
        "find a gift",
        mode_context="User is shopping for mum",
    )
    assert "--- CONTEXT ---" in result
    assert "find a gift" in result


def test_resolve_agent_id_prefers_request():
    assert resolve_agent_id("custom-shopping-agent") == "custom-shopping-agent"


def test_build_agent_input_with_assembled_context():
    prompt = "--- CUSTOMER PROFILE ---\nGuest\n--- END PROFILE ---"
    result = build_agent_input(
        "find a gift",
        system_prompt=prompt,
        context_enabled=True,
    )
    assert "--- ASSEMBLED CONTEXT (system) ---" in result
    assert prompt in result
    assert "find a gift" in result
    assert "--- USER PROFILE ---" not in result


def test_resolve_agent_id_requires_config(monkeypatch):
    monkeypatch.setattr("app.services.agent_chat.settings.AGENT_ID", "")
    with pytest.raises(ValueError, match="No agent_id"):
        resolve_agent_id(None)
