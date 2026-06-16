"""Tests for context profile registry."""

from app.services.context_profiles import (
    resolve_context_profile,
    sources_for_profile,
)


def test_resolve_unknown_profile_falls_back_to_default():
    assert resolve_context_profile("not-a-real-profile") == "default"


def test_extended_profile_includes_policies_and_vocabulary():
    sources = sources_for_profile("extended")
    assert "policies" in sources
    assert "vocabulary" in sources
    assert "facets" in sources


def test_default_profile_is_minimal():
    sources = sources_for_profile("default")
    assert "policies" not in sources
    assert "facets" in sources
    assert "search_context" in sources
