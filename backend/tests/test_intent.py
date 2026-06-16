"""Tests for intent detection API."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_intent_detect_keyword_query_heuristics():
    response = client.post(
        "/api/intent/detect",
        json={"query": "navy dress", "mode": "heuristics"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["intent"] == "search"
    assert data["mode_used"] == "heuristics"


def test_intent_detect_auto_defaults_to_heuristics():
    response = client.post(
        "/api/intent/detect",
        json={"query": "navy dress"},
    )
    assert response.status_code == 200
    assert response.json()["mode_used"] == "heuristics"


def test_intent_detect_agent_gift_query():
    response = client.post(
        "/api/intent/detect",
        json={"query": "present for my mum, she likes gardening", "mode": "heuristics"},
    )
    assert response.status_code == 200
    assert response.json()["intent"] == "agent"


def test_intent_detect_agent_budget_query():
    response = client.post(
        "/api/intent/detect",
        json={"query": "Show me navy dresses under £50", "mode": "heuristics"},
    )
    assert response.status_code == 200
    assert response.json()["intent"] == "agent"


def test_intent_detect_gluten_free_alone_is_search():
    """Facet-style dietary filter should not open the copilot."""
    response = client.post(
        "/api/intent/detect",
        json={"query": "gluten free", "mode": "heuristics"},
    )
    assert response.status_code == 200
    assert response.json()["intent"] == "search"


def test_intent_detect_gluten_free_gift_is_agent():
    response = client.post(
        "/api/intent/detect",
        json={"query": "gluten free gift for my mum", "mode": "heuristics"},
    )
    assert response.status_code == 200
    assert response.json()["intent"] == "agent"


def test_intent_detect_classifier_not_configured():
    response = client.post(
        "/api/intent/detect",
        json={"query": "navy dress", "mode": "classifier"},
    )
    assert response.status_code == 503
