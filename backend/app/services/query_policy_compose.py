"""Compile agent context from policy, metadata, and product matches."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any


def wrap_query(query: str) -> str:
    q = query.strip()
    if not q:
        return "START  END"
    return f"START {q} END"


@dataclass
class PolicyHit:
    policy_id: str
    priority: int
    rule_type: str
    rule_args: dict[str, Any]
    description: str = ""
    highlight: str | None = None


@dataclass
class AgentRecommendations:
    """Structured hints for the agent — not enforced filters."""

    original_query: str
    wrapped_query: str
    rewritten_query: str
    matched_policies: list[PolicyHit] = field(default_factory=list)
    hints: list[str] = field(default_factory=list)
    suggested_department: str | None = None
    suggested_max_price: float | None = None
    exclusions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_query": self.original_query,
            "wrapped_query": self.wrapped_query,
            "rewritten_query": self.rewritten_query,
            "suggested_department": self.suggested_department,
            "suggested_max_price": self.suggested_max_price,
            "exclusions": self.exclusions,
            "hints": self.hints,
            "matched_policies": [
                {
                    "policy_id": p.policy_id,
                    "priority": p.priority,
                    "rule_type": p.rule_type,
                    "description": p.description,
                    "agent_hint": p.rule_args.get("agent_hint"),
                    "rule_args": p.rule_args,
                }
                for p in self.matched_policies
            ],
        }


def hits_from_es(percolate_response: dict[str, Any]) -> list[PolicyHit]:
    hits = percolate_response.get("hits", {}).get("hits", [])
    out: list[PolicyHit] = []
    for hit in hits:
        src = hit.get("_source", {})
        hl = (hit.get("highlight") or {}).get("query_text", [None])
        out.append(
            PolicyHit(
                policy_id=src.get("policy_id", hit.get("_id", "?")),
                priority=int(src.get("priority", 0)),
                rule_type=src.get("rule_type", ""),
                rule_args=src.get("rule_args") or {},
                description=src.get("description", ""),
                highlight=hl[0] if hl else None,
            )
        )
    out.sort(key=lambda p: p.priority, reverse=True)
    return out


def _strip_phrases(query: str, phrases: list[str]) -> str:
    q = query
    for phrase in sorted(phrases, key=len, reverse=True):
        q = re.sub(re.escape(phrase), " ", q, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", q).strip()


def compose_recommendations(
    original_query: str, policies: list[PolicyHit]
) -> AgentRecommendations:
    """Turn matched policies into agent hints (first-wins per hint category)."""
    rec = AgentRecommendations(
        original_query=original_query,
        wrapped_query=wrap_query(original_query),
        rewritten_query=original_query.strip(),
    )
    rec.matched_policies = policies

    seen_dept = False
    seen_price = False
    consume: list[str] = []

    for policy in policies:
        args = policy.rule_args
        hint = args.get("agent_hint")
        if hint and hint not in rec.hints:
            rec.hints.append(hint)

        if policy.rule_type == "department_hint" and not seen_dept:
            seen_dept = True
            rec.suggested_department = args.get("departmentName")

        elif policy.rule_type == "price_hint" and not seen_price:
            seen_price = True
            cap = args.get("max_price")
            if cap is not None:
                rec.suggested_max_price = float(cap)
            consume.extend(args.get("consume_phrases") or [])

        elif policy.rule_type == "exclusion_hint":
            for term in args.get("exclude_terms") or []:
                if term not in rec.exclusions:
                    rec.exclusions.append(term)
            consume.extend(args.get("consume_phrases") or [])

        elif policy.rule_type == "dietary_hint":
            for term in args.get("exclude_terms") or []:
                if term not in rec.exclusions:
                    rec.exclusions.append(term)
            consume.extend(args.get("consume_phrases") or [])

    if consume:
        rec.rewritten_query = (
            _strip_phrases(rec.rewritten_query, consume) or rec.rewritten_query
        )

    return rec


def format_metadata_hit(hit: dict[str, Any]) -> dict[str, Any]:
    src = hit.get("_source", {})
    return {
        "docType": src.get("docType"),
        "field": src.get("field"),
        "value": src.get("value"),
        "scopeLabel": src.get("scopeLabel"),
        "description": src.get("description"),
        "exampleFilter": src.get("exampleFilter"),
        "score": hit.get("_score"),
    }


def build_metadata_search_body(query: str, *, size: int = 5) -> dict[str, Any]:
    return {
        "size": size,
        "query": {"semantic": {"field": "jinaSemanticText", "query": query}},
        "_source": [
            "docType",
            "field",
            "value",
            "scopeLabel",
            "description",
            "exampleFilter",
            "departments",
        ],
    }
