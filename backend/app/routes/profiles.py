"""Demo User Profiles API

Serves demo personas from Elasticsearch (when DEMO_USER_PROFILES_INDEX is set)
or from backend/data/profiles.json as fallback.

Endpoints:
  GET  /api/profiles         — List all profiles (guest first)
  GET  /api/profiles/{id}    — Get a single profile by ID
"""

import logging
from typing import Any

from fastapi import APIRouter, HTTPException

from app.services.demo_profile_loader import get_demo_profile, list_demo_profiles

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/profiles", tags=["profiles"])


@router.get("/")
async def list_profiles() -> list[dict[str, Any]]:
    """Return guest first, then profiles from ES or local fallback."""
    return list_demo_profiles()


@router.get("/{profile_id}")
async def get_profile(profile_id: str) -> dict[str, Any]:
    """Return a single profile by ID."""
    profile = get_demo_profile(profile_id)
    if not profile:
        raise HTTPException(status_code=404, detail=f"Profile '{profile_id}' not found")
    return profile


@router.post("/reload")
async def reload_profiles() -> dict[str, str]:
    """No-op for ES-backed profiles; kept for dev API compatibility."""
    profiles = list_demo_profiles()
    return {"status": "ok", "count": str(len(profiles))}
