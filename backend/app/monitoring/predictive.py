"""Predictive monitoring helpers — fixture stories with persona scoping."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..access.personas import Persona, apply_persona_to_record

STORIES_PATH = Path(__file__).resolve().parents[2] / "data" / "predictive_stories.json"
FIXTURE_PATH = Path(__file__).resolve().parents[2] / "data" / "monitoring_fixture.json"


def load_predictive_stories() -> list[dict[str, Any]]:
    if not STORIES_PATH.exists():
        return []
    with STORIES_PATH.open(encoding="utf-8") as fh:
        data = json.load(fh)
    return list(data.get("stories", []))


def _entity_visible(entity_id: str, persona: Persona) -> bool:
    if not FIXTURE_PATH.exists():
        return True
    with FIXTURE_PATH.open(encoding="utf-8") as fh:
        entities = json.load(fh).get("entities", [])
    match = next((e for e in entities if e.get("entity_id") == entity_id), None)
    if not match:
        return True
    return apply_persona_to_record(match, persona) is not None


def story_to_alert(story: dict[str, Any]) -> dict[str, Any]:
    """Public alert payload for frontend components."""
    return {
        "available": True,
        "entity_id": story["entity_id"],
        "machine_name": story["entity_name"],
        "entity_name": story["entity_name"],
        "entity_type": story.get("entity_type"),
        "facility": story.get("facility"),
        "baseline": story.get("baseline"),
        "actual": story.get("actual"),
        "onset_timestamp": story.get("onset_timestamp"),
        "alarm_timestamp": story.get("alarm_timestamp"),
        "deviation": story.get("deviation"),
        "lead_time_hours": story.get("lead_time_hours"),
        "ml": story.get("ml"),
        "narrative": story.get("narrative"),
    }


def list_predictive_alerts(persona: Persona) -> list[dict[str, Any]]:
    alerts: list[dict[str, Any]] = []
    for story in load_predictive_stories():
        if not _entity_visible(story["entity_id"], persona):
            continue
        alerts.append(story_to_alert(story))
    alerts.sort(
        key=lambda a: (
            a.get("ml", {}).get("max_record_score", 0),
            a.get("deviation", {}).get("temperature_c", 0),
        ),
        reverse=True,
    )
    return alerts


def get_predictive_alert(entity_id: str, persona: Persona) -> dict[str, Any] | None:
    for story in load_predictive_stories():
        if story["entity_id"] != entity_id and story.get("entity_name") != entity_id:
            continue
        if not _entity_visible(story["entity_id"], persona):
            return None
        return story_to_alert(story)
    return None
