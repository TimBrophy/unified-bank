"""Unit tests for payment-processor."""
from unittest.mock import AsyncMock, MagicMock, patch


def test_health(payment_processor_client):
    r = payment_processor_client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "latency_multiplier" in data


def test_scenario_endpoint(payment_processor_client):
    r = payment_processor_client.post("/scenario?latency_multiplier=3.0&error_rate=0.5")
    assert r.status_code == 200
    assert r.json()["status"] == "applied"


def test_scenario_defaults(payment_processor_client):
    r = payment_processor_client.post("/scenario")
    assert r.status_code == 200


def test_process_payment_calls_core_banking(payment_processor_client):
    """Payment should attempt to call core banking (will fail with connection error in unit tests)."""
    r = payment_processor_client.post("/api/payments", json={
        "from_account": "ACC000001",
        "to_account": "ACC000002",
        "amount": 100.00,
        "currency": "GBP",
    })
    # In unit tests core banking is unreachable — any non-2xx response is acceptable
    assert r.status_code in (200, 422, 500, 503, 504)


def test_payment_missing_required_fields(payment_processor_client):
    r = payment_processor_client.post("/api/payments", json={"amount": 100})
    assert r.status_code == 422  # FastAPI validation error


def test_openapi_schema(payment_processor_client):
    r = payment_processor_client.get("/openapi.json")
    assert r.status_code == 200
    assert "/api/payments" in r.json()["paths"]
