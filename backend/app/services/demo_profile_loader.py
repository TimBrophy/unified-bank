"""Load demo personas from Elasticsearch with JSON fallback."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from app.config import settings
from app.elasticsearch.client import get_es_client

logger = logging.getLogger(__name__)

_DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "profiles.json"

GUEST_PROFILE: dict[str, Any] = {
    "id": "guest",
    "name": "Guest",
    "avatar": "",
    "role": "New Visitor",
    "tagline": "Browsing without personalisation",
}


def _budget_label(band: str | None) -> str:
    return {
        "budget": "Budget",
        "mid": "Mid-range",
        "premium": "Premium",
        "luxury": "Luxury",
    }.get(band or "", band or "—")


def map_es_source_to_profile(source: dict[str, Any]) -> dict[str, Any]:
    """Map Elasticsearch user profile _source to DemoProfile JSON."""
    user_id = source.get("userId") or source.get("id", "")
    display_name = source.get("displayName") or source.get("name", user_id)
    persona = source.get("personaLabel", "")
    summary = source.get("personaSummary") or source.get("demoScenario") or ""

    preferred_brands = source.get("preferredBrands") or []
    avoid_brands = source.get("avoidBrands") or []
    preferred_categories = source.get("preferredCategories") or []
    preferred_colours = source.get("preferredColours") or []
    preferred_departments = source.get("preferredDepartments") or []
    occasion_tags = source.get("occasionTags") or []
    dietary = source.get("dietaryPreferences") or []

    stats: list[dict[str, Any]] = []
    if source.get("age") is not None:
        stats.append({"label": "Age", "value": source["age"], "format": "plain"})
    if persona:
        stats.append({"label": "Persona", "value": persona, "format": "plain"})
    if source.get("budgetBand"):
        stats.append(
            {
                "label": "Budget",
                "value": _budget_label(source.get("budgetBand")),
                "format": "plain",
            }
        )
    if source.get("typicalPriceMin") is not None and source.get("typicalPriceMax") is not None:
        stats.append(
            {
                "label": "Typical spend",
                "value": f"£{source['typicalPriceMin']}–£{source['typicalPriceMax']}",
                "format": "plain",
            }
        )

    attributes: list[dict[str, Any]] = []
    pref_items: list[dict[str, str]] = []
    if preferred_departments:
        pref_items.append(
            {"label": "Departments", "value": ", ".join(preferred_departments)}
        )
    if preferred_categories:
        pref_items.append(
            {"label": "Categories", "value": ", ".join(preferred_categories[:6])}
        )
    if preferred_brands:
        pref_items.append({"label": "Brands", "value": ", ".join(preferred_brands)})
    if avoid_brands:
        pref_items.append({"label": "Avoids", "value": ", ".join(avoid_brands)})
    if preferred_colours:
        pref_items.append({"label": "Colours", "value": ", ".join(preferred_colours)})
    if source.get("clothingSize"):
        pref_items.append({"label": "Clothing size", "value": str(source["clothingSize"])})
    if source.get("shoeSize"):
        pref_items.append({"label": "Shoe size", "value": str(source["shoeSize"])})
    if pref_items:
        attributes.append({"title": "Shopping preferences", "items": pref_items})

    sparks_items: list[dict[str, str]] = []
    if source.get("sparksMember") is not None:
        sparks_items.append(
            {
                "label": "Sparks member",
                "value": "Yes" if source["sparksMember"] else "No",
            }
        )
    if source.get("sparksOfferAffinity"):
        sparks_items.append(
            {"label": "Offer affinity", "value": str(source["sparksOfferAffinity"])}
        )
    if source.get("sparksMemberSince"):
        sparks_items.append(
            {"label": "Member since", "value": str(source["sparksMemberSince"])}
        )
    if sparks_items:
        attributes.append({"title": "Sparks loyalty", "items": sparks_items})

    tags: list[dict[str, Any]] = []
    if occasion_tags:
        tags.append({"title": "Occasions", "values": occasion_tags})
    if dietary:
        tags.append({"title": "Dietary", "values": dietary})
    if source.get("engagementLevel"):
        tags.append(
            {
                "title": "Engagement",
                "values": [str(source["engagementLevel"])],
            }
        )

    extensions: dict[str, Any] = {
        "budgetLevel": source.get("budgetBand"),
        "shoppingFrequency": source.get("engagementLevel"),
        "priceSensitivity": source.get("priceSensitivity"),
        "hfssConscious": source.get("hfssConscious"),
        "personalizationStrength": source.get("personalizationStrength"),
        "demoScenario": source.get("demoScenario"),
        "personaSummary": source.get("personaSummary"),
        "preferredDepartments": preferred_departments,
        "dietaryPreferences": dietary,
    }
    if source.get("clothingSize") or source.get("shoeSize"):
        extensions["style"] = {
            "sizes": {
                **({"tops": str(source["clothingSize"])} if source.get("clothingSize") else {}),
                **({"shoes": str(source["shoeSize"])} if source.get("shoeSize") else {}),
            },
            "colourPalette": {
                "loves": [c.lower() for c in preferred_colours],
                "avoids": [],
            },
            "styleIdentity": persona,
        }

    profile: dict[str, Any] = {
        "id": user_id,
        "name": display_name,
        "avatar": source.get("avatar", ""),
        "role": persona,
        "tagline": summary[:200] if summary else persona,
        "memberSince": source.get("sparksMemberSince"),
        "stats": stats or None,
        "attributes": attributes or None,
        "tags": tags or None,
        "searchPersonalization": {
            "preferredBrands": preferred_brands,
            "excludedBrands": avoid_brands,
            "preferredCategories": preferred_categories,
            "boosts": {
                "departmentName": preferred_departments,
                "colour": preferred_colours,
            },
        },
        "extensions": extensions,
    }
    return {k: v for k, v in profile.items() if v is not None}


def _normalize_profile(entry: dict[str, Any]) -> dict[str, Any]:
    if entry.get("userId") and not entry.get("id"):
        return map_es_source_to_profile(entry)
    if entry.get("id") == "guest":
        return dict(GUEST_PROFILE)
    return entry


def load_fallback_profiles() -> list[dict[str, Any]]:
    if not _DATA_PATH.exists():
        logger.warning("Fallback profiles file missing: %s", _DATA_PATH)
        return []
    raw = json.loads(_DATA_PATH.read_text(encoding="utf-8"))
    if isinstance(raw, dict) and "users" in raw:
        return [map_es_source_to_profile(u) for u in raw["users"]]
    if isinstance(raw, list):
        return [_normalize_profile(p) for p in raw]
    return []


def fetch_profiles_from_es() -> list[dict[str, Any]]:
    es = get_es_client()
    index = settings.DEMO_USER_PROFILES_INDEX
    if not index:
        raise ValueError("DEMO_USER_PROFILES_INDEX not configured")

    resp = es.search(
        index=index,
        body={
            "query": {"match_all": {}},
            "size": 20,
            "sort": [{"displayName": "asc"}],
        },
    )
    hits = resp.get("hits", {}).get("hits", [])
    profiles: list[dict[str, Any]] = []
    for hit in hits:
        source = hit.get("_source") or {}
        if source:
            profiles.append(map_es_source_to_profile(source))
    return profiles


def list_demo_profiles() -> list[dict[str, Any]]:
    """Guest first, then ES profiles or local JSON fallback."""
    profiles: list[dict[str, Any]] = []
    if settings.DEMO_USER_PROFILES_INDEX:
        try:
            profiles = fetch_profiles_from_es()
            logger.info(
                "Loaded %d profiles from ES index %s",
                len(profiles),
                settings.DEMO_USER_PROFILES_INDEX,
            )
        except Exception as exc:
            logger.warning("ES profile fetch failed, using fallback: %s", exc)
            profiles = load_fallback_profiles()
    else:
        profiles = load_fallback_profiles()

    return [dict(GUEST_PROFILE), *profiles]


def get_demo_profile(profile_id: str) -> dict[str, Any] | None:
    if profile_id == "guest":
        return dict(GUEST_PROFILE)

    for profile in list_demo_profiles():
        if profile.get("id") == profile_id:
            return profile
    return None
