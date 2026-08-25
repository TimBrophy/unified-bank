import asyncio
import logging
import os
import random
import uuid
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

SERVICE_NAME = os.getenv("SERVICE_NAME", "payment-processor")
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "1.0.0")
CORE_BANKING_URL = os.getenv("CORE_BANKING_URL", "http://core-banking-api:8001")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(SERVICE_NAME)

_latency_multiplier = 1.0
_error_rate = 0.0


class PaymentRequest(BaseModel):
    from_account: str
    to_account: str
    amount: float
    currency: str = "GBP"
    reference: str = ""


async def _traffic_loop():
    accounts = [f"ACC{i:06d}" for i in range(1, 201)]
    port = os.getenv("PORT", "8002")
    while True:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                await client.post(
                    f"http://localhost:{port}/api/payments",
                    json={
                        "from_account": random.choice(accounts),
                        "to_account": random.choice(accounts),
                        "amount": round(random.uniform(10, 5000), 2),
                        "currency": "GBP",
                    }
                )
        except Exception:
            pass
        await asyncio.sleep(random.uniform(1.0, 5.0))


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(_traffic_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title=SERVICE_NAME, lifespan=lifespan)

from otel_setup import setup_otel
tracer = setup_otel(app, SERVICE_NAME, SERVICE_VERSION)


@app.get("/health")
async def health():
    return {"status": "ok", "service": SERVICE_NAME, "latency_multiplier": _latency_multiplier}


@app.post("/api/payments")
async def process_payment(req: PaymentRequest):
    with tracer.start_as_current_span("process_payment") as span:
        tx_id = str(uuid.uuid4())[:8]
        span.set_attribute("payment.transaction_id", tx_id)
        span.set_attribute("payment.amount", req.amount)
        span.set_attribute("payment.currency", req.currency)

        await asyncio.sleep(random.uniform(0.05, 0.2) * _latency_multiplier)

        if random.random() < _error_rate:
            logger.error("Payment failure: %s — upstream timeout", tx_id)
            raise HTTPException(status_code=503, detail="Payment gateway timeout")

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    f"{CORE_BANKING_URL}/api/accounts/{req.from_account}/debit",
                    params={"amount": req.amount}
                )
                if resp.status_code != 200:
                    raise HTTPException(status_code=422, detail="Core banking rejected debit")
        except httpx.TimeoutException:
            logger.error("Core banking timeout for tx %s", tx_id)
            raise HTTPException(status_code=504, detail="Core banking timeout")

        logger.info("Payment processed: %s — %.2f %s", tx_id, req.amount, req.currency)
        return {"transaction_id": tx_id, "status": "settled", "amount": req.amount}


@app.post("/scenario")
async def set_scenario(latency_multiplier: float = 1.0, error_rate: float = 0.0):
    global _latency_multiplier, _error_rate
    _latency_multiplier = latency_multiplier
    _error_rate = error_rate
    logger.warning("Scenario: latency=%.1fx error_rate=%.0f%%", latency_multiplier, error_rate * 100)
    return {"status": "applied"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8002)))
