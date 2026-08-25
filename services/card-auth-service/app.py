import asyncio
import logging
import os
import random
import uuid
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

SERVICE_NAME = os.getenv("SERVICE_NAME", "card-auth-service")
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "1.0.0")
PAYMENT_PROCESSOR_URL = os.getenv("PAYMENT_PROCESSOR_URL", "http://payment-processor:8002")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(SERVICE_NAME)

CARD_NETWORKS = ["Visa", "Mastercard", "Amex"]
DECLINE_CODES = ["insufficient_funds", "suspected_fraud", "card_blocked", "expired_card"]


class CardAuthRequest(BaseModel):
    card_token: str
    merchant_id: str
    amount: float
    currency: str = "GBP"
    mcc: str = "5411"


async def _traffic_loop():
    merchants = [f"MERCH{i:04d}" for i in range(1, 51)]
    port = os.getenv("PORT", "8003")
    while True:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                await client.post(
                    f"http://localhost:{port}/api/authorize",
                    json={
                        "card_token": f"tok_{uuid.uuid4().hex[:16]}",
                        "merchant_id": random.choice(merchants),
                        "amount": round(random.uniform(5, 2000), 2),
                        "currency": "GBP",
                        "mcc": random.choice(["5411", "5812", "4111", "7011", "5999"]),
                    }
                )
        except Exception:
            pass
        await asyncio.sleep(random.uniform(0.3, 2.0))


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
    return {"status": "ok", "service": SERVICE_NAME}


@app.post("/api/authorize")
async def authorize_card(req: CardAuthRequest):
    with tracer.start_as_current_span("card_authorization") as span:
        auth_id = str(uuid.uuid4())[:12].upper()
        network = random.choice(CARD_NETWORKS)
        span.set_attribute("card.network", network)
        span.set_attribute("card.merchant_id", req.merchant_id)
        span.set_attribute("card.amount", req.amount)
        span.set_attribute("card.mcc", req.mcc)

        await asyncio.sleep(random.uniform(0.01, 0.05))

        if random.random() < 0.04:
            code = random.choice(DECLINE_CODES)
            logger.warning("Card declined: %s — %s — %.2f", auth_id, code, req.amount)
            span.set_attribute("authorization.result", "declined")
            return {"auth_id": auth_id, "status": "declined", "decline_code": code}

        if req.amount > 500:
            try:
                async with httpx.AsyncClient(timeout=3.0) as client:
                    await client.post(f"{PAYMENT_PROCESSOR_URL}/api/payments", json={
                        "from_account": f"ACC{random.randint(1, 200):06d}",
                        "to_account": f"ACC{random.randint(1, 200):06d}",
                        "amount": req.amount,
                        "currency": req.currency,
                    })
            except Exception as e:
                logger.error("Payment processor unreachable for auth %s: %s", auth_id, e)

        logger.info("Card authorised: %s — %s — %.2f %s", auth_id, network, req.amount, req.currency)
        span.set_attribute("authorization.result", "approved")
        return {"auth_id": auth_id, "status": "approved", "network": network}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8003)))
