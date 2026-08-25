import asyncio
import logging
import os
import random
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException

SERVICE_NAME = os.getenv("SERVICE_NAME", "customer-portal")
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "1.0.0")
CORE_BANKING_URL = os.getenv("CORE_BANKING_URL", "http://core-banking-api:8001")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(SERVICE_NAME)

ACTIONS = ["login", "view_balance", "view_statements", "transfer_initiation", "logout"]


async def _traffic_loop():
    accounts = [f"ACC{i:06d}" for i in range(1, 201)]
    port = os.getenv("PORT", "8004")
    while True:
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                action = random.choice(ACTIONS)
                if action in ("view_balance", "view_statements"):
                    acc = random.choice(accounts)
                    await client.get(f"http://localhost:{port}/api/portal/accounts/{acc}")
        except Exception:
            pass
        await asyncio.sleep(random.uniform(1.0, 6.0))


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


@app.get("/api/portal/accounts/{account_id}")
async def portal_account_view(account_id: str):
    with tracer.start_as_current_span("portal_account_view") as span:
        span.set_attribute("account.id", account_id)
        await asyncio.sleep(random.uniform(0.02, 0.1))
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{CORE_BANKING_URL}/api/accounts/{account_id}")
                if resp.status_code == 404:
                    raise HTTPException(status_code=404, detail="Account not found")
                data = resp.json()
        except httpx.TimeoutException:
            logger.error("Core banking timeout for portal account view: %s", account_id)
            raise HTTPException(status_code=504, detail="Core banking timeout")
        logger.info("Portal: customer viewed account %s", account_id)
        return {"account": data, "portal_session": f"sess_{account_id}"}


@app.get("/api/portal/accounts/{account_id}/statements")
async def portal_statements(account_id: str, months: int = 3):
    with tracer.start_as_current_span("portal_statements") as span:
        span.set_attribute("account.id", account_id)
        span.set_attribute("statements.months", months)
        await asyncio.sleep(random.uniform(0.05, 0.2))
        logger.info("Portal: statement download for %s (%d months)", account_id, months)
        return {"account_id": account_id, "months": months, "statement_count": months}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8004)))
