"""
Shared fixtures for microservice unit tests.

OTel and Elasticsearch are mocked so tests run without any live infrastructure.
Each service app is imported after patching so the module-level setup_otel
call returns a no-op tracer rather than attempting to connect to a collector.
"""
import sys
import types
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

# Absolute paths so tests work regardless of where pytest is invoked from
_SERVICES_ROOT = Path(__file__).resolve().parents[1]
_PROJECT_ROOT  = _SERVICES_ROOT.parent


# ── OTel no-op stub ───────────────────────────────────────────────────────────

class _NoOpSpan:
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def set_attribute(self, *a): pass


class _NoOpTracer:
    def start_as_current_span(self, *a, **kw): return _NoOpSpan()


def _noop_setup_otel(app, service_name, service_version="1.0.0"):
    return _NoOpTracer()


# Patch otel_setup before any service app is imported
@pytest.fixture(autouse=True, scope="session")
def _patch_otel():
    stub = types.ModuleType("otel_setup")
    stub.setup_otel = _noop_setup_otel
    sys.modules["otel_setup"] = stub
    yield
    sys.modules.pop("otel_setup", None)


# ── per-service client fixtures ───────────────────────────────────────────────

@pytest.fixture
def core_banking_client(_patch_otel):
    sys.path.insert(0, str(_SERVICES_ROOT / "core-banking-api"))
    import importlib
    import app as mod
    importlib.reload(mod)
    from fastapi.testclient import TestClient
    client = TestClient(mod.app, raise_server_exceptions=False)
    sys.path.pop(0)
    return client


@pytest.fixture
def payment_processor_client(_patch_otel, monkeypatch):
    monkeypatch.setenv("CORE_BANKING_URL", "http://mock-core-banking:8001")
    sys.path.insert(0, str(_SERVICES_ROOT / "payment-processor"))
    import importlib
    import app as mod
    importlib.reload(mod)
    from fastapi.testclient import TestClient
    client = TestClient(mod.app, raise_server_exceptions=False)
    sys.path.pop(0)
    return client


@pytest.fixture
def card_auth_client(_patch_otel, monkeypatch):
    monkeypatch.setenv("PAYMENT_PROCESSOR_URL", "http://mock-payment:8002")
    sys.path.insert(0, str(_SERVICES_ROOT / "card-auth-service"))
    import importlib
    import app as mod
    importlib.reload(mod)
    from fastapi.testclient import TestClient
    client = TestClient(mod.app, raise_server_exceptions=False)
    sys.path.pop(0)
    return client


@pytest.fixture
def customer_portal_client(_patch_otel, monkeypatch):
    monkeypatch.setenv("CORE_BANKING_URL", "http://mock-core-banking:8001")
    sys.path.insert(0, str(_SERVICES_ROOT / "customer-portal"))
    import importlib
    import app as mod
    importlib.reload(mod)
    from fastapi.testclient import TestClient
    client = TestClient(mod.app, raise_server_exceptions=False)
    sys.path.pop(0)
    return client


@pytest.fixture
def fraud_gateway_client(_patch_otel, monkeypatch):
    monkeypatch.setenv("ELASTICSEARCH_URL", "https://mock.es.cloud")
    monkeypatch.setenv("ELASTIC_API_KEY", "mock-key")
    monkeypatch.setenv("AML_ALERTS_INDEX", "aml-alerts")
    sys.path.insert(0, str(_SERVICES_ROOT / "fraud-detection-gateway"))
    with patch("elasticsearch.AsyncElasticsearch"):
        import importlib
        import app as mod
        importlib.reload(mod)
        from fastapi.testclient import TestClient
        client = TestClient(mod.app, raise_server_exceptions=False)
    sys.path.pop(0)
    return client
