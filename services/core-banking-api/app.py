import asyncio
import logging
import os
import random
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, HTTPException

SERVICE_NAME = os.getenv("SERVICE_NAME", "core-banking-api")
SERVICE_VERSION = os.getenv("SERVICE_VERSION", "1.0.0")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(SERVICE_NAME)

ACCOUNTS = {
    f"ACC{i:06d}": {
        "id": f"ACC{i:06d}",
        "customer_id": f"CUST{i:05d}",
        "balance": round(random.uniform(1000, 250000), 2),
        "currency": "GBP",
        "type": random.choice(["current", "savings", "business"]),
        "status": "active",
    }
    for i in range(1, 201)
}


async def _traffic_loop():
    account_ids = list(ACCOUNTS.keys())
    port = os.getenv("PORT", "8001")
    while True:
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                acc = random.choice(account_ids)
                await client.get(f"http://localhost:{port}/api/accounts/{acc}/balance")
        except Exception:
            pass
        await asyncio.sleep(random.uniform(0.5, 3.0))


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


@app.get("/api/accounts/{account_id}")
async def get_account(account_id: str):
    with tracer.start_as_current_span("get_account") as span:
        span.set_attribute("account.id", account_id)
        await asyncio.sleep(random.uniform(0.01, 0.08))
        if account_id not in ACCOUNTS:
            raise HTTPException(status_code=404, detail="Account not found")
        logger.info("Account lookup: %s", account_id)
        return ACCOUNTS[account_id]


@app.get("/api/accounts/{account_id}/balance")
async def get_balance(account_id: str):
    with tracer.start_as_current_span("get_balance") as span:
        span.set_attribute("account.id", account_id)
        await asyncio.sleep(random.uniform(0.005, 0.04))
        if account_id not in ACCOUNTS:
            raise HTTPException(status_code=404, detail="Account not found")
        return {"account_id": account_id, "balance": ACCOUNTS[account_id]["balance"], "currency": "GBP"}


@app.post("/api/accounts/{account_id}/debit")
async def debit_account(account_id: str, amount: float):
    with tracer.start_as_current_span("debit_account") as span:
        span.set_attribute("account.id", account_id)
        span.set_attribute("transaction.amount", amount)
        await asyncio.sleep(random.uniform(0.02, 0.12))
        if account_id not in ACCOUNTS:
            raise HTTPException(status_code=404, detail="Account not found")
        if ACCOUNTS[account_id]["balance"] < amount:
            logger.warning("Insufficient funds: %s requested %.2f", account_id, amount)
            raise HTTPException(status_code=422, detail="Insufficient funds")
        ACCOUNTS[account_id]["balance"] -= amount
        logger.info("Debit %.2f from %s", amount, account_id)
        return {"status": "success", "new_balance": ACCOUNTS[account_id]["balance"]}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", 8001)))
