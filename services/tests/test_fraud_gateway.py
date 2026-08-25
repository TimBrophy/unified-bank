"""Unit tests for fraud-detection-gateway."""
import sys
import types
from pathlib import Path
from unittest.mock import patch

import pytest

_SERVICES_ROOT = Path(__file__).resolve().parents[1]


def test_health(fraud_gateway_client):
    r = fraud_gateway_client.get("/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "ok"
    assert "spike_active" in data
    assert data["spike_active"] is False


def test_fraud_scenario_activates_spike(fraud_gateway_client):
    r = fraud_gateway_client.post("/scenario/fraud")
    assert r.status_code == 200
    assert r.json()["status"] == "fraud_spike_active"

    health = fraud_gateway_client.get("/health").json()
    assert health["spike_active"] is True


def test_reset_scenario_clears_spike(fraud_gateway_client):
    fraud_gateway_client.post("/scenario/fraud")
    r = fraud_gateway_client.post("/scenario/reset")
    assert r.status_code == 200
    assert r.json()["status"] == "baseline"

    health = fraud_gateway_client.get("/health").json()
    assert health["spike_active"] is False


def test_make_alert_structure():
    """_make_alert produces a document with all required AML fields."""
    sys.path.insert(0, str(_SERVICES_ROOT / "fraud-detection-gateway"))
    otel_stub = types.ModuleType("otel_setup")
    otel_stub.setup_otel = lambda *a, **kw: None
    sys.modules["otel_setup"] = otel_stub

    import importlib
    import app as mod
    importlib.reload(mod)

    alert = mod._make_alert(spike=False)
    required = {
        "@timestamp", "alert_id", "alert_type", "risk_score", "risk_tier",
        "entity_id", "account_id", "flagging_rule", "detection_source",
        "jurisdiction", "transaction_amount", "currency", "status",
    }
    assert required.issubset(alert.keys()), f"Missing fields: {required - alert.keys()}"
    assert alert["alert_id"].startswith("AML-")
    assert alert["risk_tier"] in ("low", "medium", "high")
    assert alert["status"] == "unassigned"
    assert isinstance(alert["transaction_amount"], float)

    sys.path.pop(0)


def test_make_alert_spike_has_higher_scores():
    """Spike alerts should have risk_score >= 72."""
    sys.path.insert(0, str(_SERVICES_ROOT / "fraud-detection-gateway"))
    import importlib
    import app as mod
    importlib.reload(mod)

    for _ in range(20):
        alert = mod._make_alert(spike=True)
        assert alert["risk_score"] >= 72

    sys.path.pop(0)


def test_openapi_schema(fraud_gateway_client):
    r = fraud_gateway_client.get("/openapi.json")
    assert r.status_code == 200
    paths = r.json()["paths"]
    assert "/scenario/fraud" in paths
    assert "/scenario/reset" in paths
