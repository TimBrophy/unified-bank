"""Unit tests for core-banking-api."""


def test_health(core_banking_client):
    r = core_banking_client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_get_account_valid(core_banking_client):
    r = core_banking_client.get("/api/accounts/ACC000001")
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == "ACC000001"
    assert "balance" in data
    assert data["currency"] == "GBP"


def test_get_account_not_found(core_banking_client):
    r = core_banking_client.get("/api/accounts/ACC999999")
    assert r.status_code == 404


def test_get_balance(core_banking_client):
    r = core_banking_client.get("/api/accounts/ACC000050/balance")
    assert r.status_code == 200
    data = r.json()
    assert data["account_id"] == "ACC000050"
    assert isinstance(data["balance"], float)
    assert data["currency"] == "GBP"


def test_debit_reduces_balance(core_banking_client):
    balance_before = core_banking_client.get("/api/accounts/ACC000010/balance").json()["balance"]
    small_amount = round(balance_before * 0.01, 2)  # 1% — always affordable
    r = core_banking_client.post(f"/api/accounts/ACC000010/debit?amount={small_amount}")
    assert r.status_code == 200
    assert r.json()["status"] == "success"
    balance_after = r.json()["new_balance"]
    assert balance_after < balance_before


def test_debit_insufficient_funds(core_banking_client):
    r = core_banking_client.post("/api/accounts/ACC000001/debit?amount=999999999")
    assert r.status_code == 422


def test_debit_unknown_account(core_banking_client):
    r = core_banking_client.post("/api/accounts/ACC999999/debit?amount=10")
    assert r.status_code == 404


def test_openapi_schema(core_banking_client):
    r = core_banking_client.get("/openapi.json")
    assert r.status_code == 200
    assert "paths" in r.json()
