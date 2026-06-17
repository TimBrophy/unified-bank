"""Load demo personas from backend/data/access_personas.json."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "access_personas.json"
DEFAULT_PERSONA_ID = "full_access"
PERSONA_HEADER = "x-demo-persona"


@dataclass(frozen=True)
class PersonaFilter:
    type: str
    field: str
    values: list[str]


@dataclass(frozen=True)
class Persona:
    id: str
    label: str
    sublabel: str
    icon: str
    tone: str
    role_id: str
    description: str
    can_see: list[str]
    restrictions: list[str]
    dls: dict[str, Any] | None
    dls_labels: list[dict[str, str]]
    fls_except: list[str]
    filter: PersonaFilter | None
    role_descriptor: dict[str, Any]


def _parse_filter(raw: dict[str, Any] | None) -> PersonaFilter | None:
    if not raw:
        return None
    return PersonaFilter(
        type=raw.get("type", "term"),
        field=raw["field"],
        values=list(raw.get("values", [])),
    )


def _parse_persona(raw: dict[str, Any]) -> Persona:
    return Persona(
        id=raw["id"],
        label=raw["label"],
        sublabel=raw.get("sublabel", ""),
        icon=raw.get("icon", "user"),
        tone=raw.get("tone", "primary"),
        role_id=raw.get("role_id", raw["id"]),
        description=raw.get("description", ""),
        can_see=list(raw.get("can_see", [])),
        restrictions=list(raw.get("restrictions", [])),
        dls=raw.get("dls"),
        dls_labels=list(raw.get("dls_labels", [])),
        fls_except=list(raw.get("fls_except", [])),
        filter=_parse_filter(raw.get("filter")),
        role_descriptor=dict(raw.get("role_descriptor", {})),
    )


def load_access_config() -> dict[str, Any]:
    if not DATA_PATH.exists():
        return {"overview": {}, "personas": []}
    with DATA_PATH.open(encoding="utf-8") as fh:
        return json.load(fh)


_config = load_access_config()
PERSONAS: list[Persona] = [_parse_persona(p) for p in _config.get("personas", [])]
PERSONAS_BY_ID: dict[str, Persona] = {p.id: p for p in PERSONAS}
ACCESS_OVERVIEW: dict[str, Any] = dict(_config.get("overview", {}))


def get_persona(persona_id: str | None) -> Persona:
    if not PERSONAS:
        raise RuntimeError("No access personas configured in backend/data/access_personas.json")
    if persona_id and persona_id in PERSONAS_BY_ID:
        return PERSONAS_BY_ID[persona_id]
    return PERSONAS_BY_ID.get(DEFAULT_PERSONA_ID, PERSONAS[0])


def apply_persona_to_record(record: dict[str, Any], persona: Persona) -> dict[str, Any] | None:
    """Apply demo-tier DLS/FLS — returns None when record is hidden."""
    if persona.filter and persona.filter.type == "term":
        if record.get(persona.filter.field) not in persona.filter.values:
            return None
    out = dict(record)
    for field in persona.fls_except:
        if field in out and out[field] is not None:
            out[field] = None
            out[f"{field}_redacted"] = True
    return out
