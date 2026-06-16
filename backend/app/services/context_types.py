"""Shared types for the agent context pack pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ClientContext:
    """Browser-collected context sent with every context build request."""

    query: str
    profile_id: str | None = None
    profile_context: str | None = None
    recently_viewed: list[str] = field(default_factory=list)
    active_filters: dict[str, str] = field(default_factory=dict)
    selected_result_id: str | None = None
    ui_state: dict[str, Any] = field(default_factory=dict)
