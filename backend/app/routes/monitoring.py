"""Monitoring console demo API — fixture fleet data with persona-scoped filtering."""

import json
import logging
import uuid
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from ..access.deps import active_persona
from ..access.personas import Persona, apply_persona_to_record
from ..monitoring.predictive import get_predictive_alert, list_predictive_alerts

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/monitoring", tags=["monitoring"])

FIXTURE_PATH = Path(__file__).resolve().parents[2] / "data" / "monitoring_fixture.json"


def _load_fixture() -> dict[str, Any]:
    if not FIXTURE_PATH.exists():
        return {"summary": {}, "entities": []}
    with FIXTURE_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


def _status_rank(status: str) -> int:
    order = {"Alarm": 0, "Critical": 0, "Warning": 1, "Running": 2, "Idle": 3, "Offline": 4}
    return order.get(status, 5)


@router.get("/fleet")
def fleet(persona: Persona = Depends(active_persona)) -> dict[str, Any]:
    """Fleet summary + entity rows scoped to the active persona."""
    raw = _load_fixture()
    entities: list[dict[str, Any]] = []
    for row in raw.get("entities", []):
        scoped = apply_persona_to_record(row, persona)
        if scoped is not None:
            entities.append(scoped)

    entities.sort(key=lambda e: (_status_rank(str(e.get("status", ""))), e.get("entity_name", "")))

    alarm_events = sum(int(e.get("active_alarm_count") or 0) for e in entities)
    online = sum(1 for e in entities if e.get("status") not in ("Offline",))
    utilization = [float(e["utilization"]) for e in entities if e.get("utilization") is not None]
    avg_util = round(sum(utilization) / len(utilization), 1) if utilization else 0.0

    facilities = sorted({str(e.get("facility")) for e in entities if e.get("facility")})

    return {
        "summary": {
            "total": len(entities),
            "online": online,
            "alarm_count": alarm_events,
            "avg_utilization": avg_util,
            "facilities": len(facilities),
        },
        "entities": entities,
        "facilities": facilities,
        "persona_id": persona.id,
    }


@router.get("/predictive/candidates")
def predictive_candidates(persona: Persona = Depends(active_persona)) -> dict[str, Any]:
    """Persona-scoped machines that have a predictive early-warning story."""
    alerts = list_predictive_alerts(persona)
    return {"alerts": alerts, "persona_id": persona.id}


@router.get("/predictive/{entity_id}")
def predictive_detail(entity_id: str, persona: Persona = Depends(active_persona)) -> dict[str, Any]:
    """Full predictive alert payload for one entity."""
    alert = get_predictive_alert(entity_id, persona)
    if alert is None:
        raise HTTPException(status_code=404, detail="No predictive story for this entity")
    return alert


class PredictiveDispatchRequest(BaseModel):
    entity_name: str
    recipient: Optional[str] = None
    summary: Optional[str] = None


@router.post("/predictive/dispatch")
def predictive_dispatch(
    req: PredictiveDispatchRequest,
    persona: Persona = Depends(active_persona),
) -> dict[str, str]:
    """Template stub — simulates kicking off a maintenance workflow."""
    alert = get_predictive_alert(req.entity_name, persona)
    if alert is None:
        raise HTTPException(status_code=404, detail="Entity not found or not visible to persona")
    execution_id = f"demo-{uuid.uuid4().hex[:8]}"
    return {"execution_id": execution_id}


@router.get("/predictive/dispatch/{execution_id}")
def predictive_dispatch_status(execution_id: str) -> dict[str, Any]:
    """Template stub — returns a completed mock execution for demo UI."""
    if not execution_id.startswith("demo-"):
        raise HTTPException(status_code=404, detail="Execution not found")
    return {"status": "completed", "execution_id": execution_id, "kibana_url": None}
