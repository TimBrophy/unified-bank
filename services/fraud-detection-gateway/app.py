"""Fraud Detection Gateway — simulates upstream AML detection system.

Generates a realistic baseline alert feed and responds to scenario triggers.
"""
import asyncio
import logging
import os
import random
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from elasticsearch import AsyncElasticsearch
from fastapi import FastAPI

SERVICE_NAME = os.getenv("SERVICE_NAME", "fraud-detection-gateway")
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "1.0.0")
ES_URL = os.getenv("ELASTICSEARCH_URL", "")
ES_API_KEY = os.getenv("ELASTIC_API_KEY", "")
ALERTS_INDEX = os.getenv("AML_ALERTS_INDEX", "aml-alerts")

ALERT_TYPES = [
    "structuring", "rapid_movement", "high_risk_jurisdiction",
    "shell_company_pattern", "round_number_transactions", "layering",
    "unusual_cash_activity", "pep_exposure",
]
FLAGGING_RULES = [
    "RULE-AML-001: Transaction velocity > 5 in 1h",
    "RULE-AML-002: Cross-border > £10,000",
    "RULE-AML-003: Cash deposit pattern",
    "RULE-AML-004: PEP counterparty detected",
    "RULE-AML-005: Structuring threshold",
    "RULE-AML-006: High-risk jurisdiction transfer",
    "RULE-AML-007: Circular fund flow",
]
JURISDICTIONS = ["UK", "Cayman Islands", "UAE", "Singapore", "British Virgin Islands", "Panama", "UK", "UK", "UK"]
ENTITY_TYPES = ["individual", "corporate", "trust"]

_spike_active = False
_es: AsyncElasticsearch | None = None

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(SERVICE_NAME)


def _make_alert(spike: bool = False) -> dict:
    risk_score = random.randint(72, 99) if spike else random.randint(30, 95)
    return {
        "@timestamp": datetime.now(timezone.utc).isoformat(),
        "alert_id": f"AML-{uuid.uuid4().hex[:8].upper()}",
        "alert_type": random.choice(ALERT_TYPES),
        "risk_score": risk_score,
        "risk_tier": "high" if risk_score >= 75 else ("medium" if risk_score >= 50 else "low"),
        "entity_id": f"ENT-{random.randint(1000, 9999)}",
        "entity_type": random.choice(ENTITY_TYPES),
        "account_id": f"ACC{random.randint(1, 200):06d}",
        "flagging_rule": random.choice(FLAGGING_RULES),
        "detection_source": "fraud-detection-gateway",
        "jurisdiction": random.choice(JURISDICTIONS),
        "transaction_amount": round(random.uniform(1000 if spike else 100, 95000), 2),
        "currency": "GBP",
        "status": "unassigned",
        "assigned_to": None,
        "notes": "",
    }


async def _baseline_feed():
    """Generate 1-3 alerts every 30-60s under normal conditions; 8-15 during a spike."""
    global _es
    if not ES_URL or not ES_API_KEY:
        logger.warning("No Elasticsearch config — alert feed disabled (ES_URL=%s)", ES_URL)
        return
    _es = AsyncElasticsearch(ES_URL, api_key=ES_API_KEY)
    logger.info("Alert feed started — writing to index: %s", ALERTS_INDEX)
    while True:
        try:
            count = random.randint(8, 15) if _spike_active else random.randint(1, 3)
            for _ in range(count):
                alert = _make_alert(spike=_spike_active)
                await _es.index(index=ALERTS_INDEX, document=alert)
                logger.info("Alert generated: %s (score=%d, type=%s)",
                            alert["alert_id"], alert["risk_score"], alert["alert_type"])
        except Exception as e:
            logger.error("Alert feed error: %s", e)
        interval = random.uniform(5, 15) if _spike_active else random.uniform(30, 60)
        await asyncio.sleep(interval)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_baseline_feed())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    if _es:
        await _es.close()


app = FastAPI(title=SERVICE_NAME, lifespan=lifespan)

from otel_setup import setup_otel
tracer = setup_otel(app, SERVICE_NAME, SERVICE_VERSION)


@app.get("/health")
async def health():
    return {"status": "ok", "service": SERVICE_NAME, "spike_active": _spike_active}


@app.post("/scenario/fraud")
async def trigger_fraud_scenario():
    global _spike_active
    _spike_active = True
    logger.warning("SCENARIO: Fraud spike activated")
    return {"status": "fraud_spike_active"}


@app.post("/scenario/reset")
async def reset_scenario():
    global _spike_active
    _spike_active = False
    logger.info("SCENARIO: Reset to baseline")
    return {"status": "baseline"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8005)))
