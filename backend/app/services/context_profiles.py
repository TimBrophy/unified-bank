"""Context pack profiles — which backend sources run per demo."""

from __future__ import annotations

# Source ids map to fetch functions in context_builder.py
DEFAULT_PROFILE = "default"

CONTEXT_PROFILES: dict[str, list[str]] = {
    # Minimal template profile — works with any SEARCH_INDEX
    "default": [
        "search_context",
        "recently_viewed",
        "facets",
    ],
    # Extended profile — optional ES indices for profiles, policies, vocabulary
    "extended": [
        "customer_profile",
        "search_context",
        "policies",
        "vocabulary",
        "recently_viewed",
        "facets",
    ],
}


def resolve_context_profile(name: str | None) -> str:
    """Return a registered profile id, falling back to default."""
    key = (name or DEFAULT_PROFILE).strip().lower()
    return key if key in CONTEXT_PROFILES else DEFAULT_PROFILE


def sources_for_profile(name: str | None) -> list[str]:
    return CONTEXT_PROFILES[resolve_context_profile(name)]
