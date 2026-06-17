"""Access-control demo API — personas and role descriptors for DLS/FLS UI."""

import json
import logging
from typing import Any

from fastapi import APIRouter, HTTPException

from ..access.personas import (
    ACCESS_OVERVIEW,
    PERSONAS,
    PERSONAS_BY_ID,
    Persona,
    get_persona,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/access", tags=["access"])


def _persona_public(persona: Persona) -> dict[str, Any]:
    return {
        "id": persona.id,
        "label": persona.label,
        "sublabel": persona.sublabel,
        "icon": persona.icon,
        "tone": persona.tone,
        "role_id": persona.role_id,
        "description": persona.description,
        "can_see": persona.can_see,
        "restrictions": persona.restrictions,
        "dls": persona.dls,
        "dls_labels": persona.dls_labels,
        "fls_except": persona.fls_except,
        "role_descriptor": persona.role_descriptor,
    }


@router.get("/personas")
def list_personas() -> dict[str, Any]:
    """All demo personas with access summary and ES role descriptor."""
    if not PERSONAS:
        return {"personas": []}
    return {"personas": [_persona_public(p) for p in PERSONAS]}


@router.get("/personas/{persona_id}/role")
def persona_role(persona_id: str) -> dict[str, Any]:
    """Elasticsearch role descriptor for one persona."""
    if persona_id not in PERSONAS_BY_ID:
        raise HTTPException(status_code=404, detail=f"Unknown persona '{persona_id}'")
    persona = PERSONAS_BY_ID[persona_id]
    descriptor = {persona.role_id: persona.role_descriptor}
    return {
        "persona_id": persona.id,
        "role_id": persona.role_id,
        "role_descriptor": descriptor,
        "create_command": f"PUT _security/role/{persona.role_id}\n"
        + json.dumps(persona.role_descriptor, indent=2),
    }


@router.get("/overview")
def overview() -> dict[str, Any]:
    """Unscoped totals for access-scope banner narration."""
    return {
        "total_machines": ACCESS_OVERVIEW.get("total_entities", 0),
        "total_facilities": ACCESS_OVERVIEW.get("total_facilities", 0),
        "total_programs": ACCESS_OVERVIEW.get("total_programs", 0),
    }
