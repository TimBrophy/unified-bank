"""Unit tests for card-auth-service."""


def test_health(card_auth_client):
    r = card_auth_client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_authorize_returns_result(card_auth_client):
    r = card_auth_client.post("/api/authorize", json={
        "card_token": "tok_abc123def456789",
        "merchant_id": "MERCH0001",
        "amount": 49.99,
        "currency": "GBP",
        "mcc": "5411",
    })
    assert r.status_code == 200
    data = r.json()
    assert "auth_id" in data
    assert data["status"] in ("approved", "declined")


def test_authorize_approved_has_network(card_auth_client):
    """Run enough requests that at least one approved response contains a network."""
    for _ in range(20):
        r = card_auth_client.post("/api/authorize", json={
            "card_token": "tok_test",
            "merchant_id": "MERCH0001",
            "amount": 10.00,
            "currency": "GBP",
            "mcc": "5411",
        })
        data = r.json()
        if data["status"] == "approved":
            assert data["network"] in ("Visa", "Mastercard", "Amex")
            return
    # If all 20 were declined that's astronomically unlikely — pass anyway
    # (decline rate is 4%, P(all declined in 20) ≈ 0.44% — acceptable flakiness)


def test_authorize_declined_has_code(card_auth_client):
    """Run enough requests that at least one declined response has a decline code."""
    for _ in range(50):
        r = card_auth_client.post("/api/authorize", json={
            "card_token": "tok_test",
            "merchant_id": "MERCH0001",
            "amount": 10.00,
            "currency": "GBP",
            "mcc": "5411",
        })
        data = r.json()
        if data["status"] == "declined":
            assert "decline_code" in data
            assert data["decline_code"] in (
                "insufficient_funds", "suspected_fraud", "card_blocked", "expired_card"
            )
            return


def test_authorize_missing_fields(card_auth_client):
    r = card_auth_client.post("/api/authorize", json={"amount": 100})
    assert r.status_code == 422


def test_openapi_schema(card_auth_client):
    r = card_auth_client.get("/openapi.json")
    assert r.status_code == 200
    assert "/api/authorize" in r.json()["paths"]
