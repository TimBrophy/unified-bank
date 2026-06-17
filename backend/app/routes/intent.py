"""Intent detection API for search copilot routing."""

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.services.intent_detection import (
    DetectMode,
    IntentDetectResponse,
    detect_intent as run_detect_intent,
)

router = APIRouter(prefix="/api/intent", tags=["intent"])


class IntentDetectRequest(BaseModel):
    query: str = Field(..., min_length=1)
    """Detection strategy. `auto` uses INTENT_DETECT_MODE from backend/.env."""
    mode: DetectMode = "auto"


@router.post("/detect", response_model=IntentDetectResponse)
def detect_intent(body: IntentDetectRequest) -> IntentDetectResponse:
    return run_detect_intent(body.query, body.mode)
