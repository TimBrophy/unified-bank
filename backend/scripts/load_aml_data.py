"""
Seed script for the Unified Bank AML demo.

Generates and indexes three datasets into Elastic Cloud Serverless:
  - aml-alerts   : 100 historical alerts (backdated 90 days)
  - kyc-profiles : 50 entity profiles (cross-referenced by alerts/cases)
  - aml-cases    : 75 prior investigation records

Run from the project root:
    python backend/scripts/load_aml_data.py
"""
import os
import random
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv

# ── credentials ──────────────────────────────────────────────────────────────
root = Path(__file__).resolve().parents[2]
load_dotenv(root / "backend" / ".env")
secrets = root / ".secrets" / "ootb-admin.env"
if secrets.exists():
    load_dotenv(secrets, override=True)

ES_URL   = os.getenv("ELASTICSEARCH_URL", "")
API_KEY  = os.getenv("ADMIN_API_KEY") or os.getenv("ELASTIC_API_KEY", "")

if not ES_URL or not API_KEY:
    print("ERROR: ELASTICSEARCH_URL and ELASTIC_API_KEY must be set in backend/.env")
    sys.exit(1)

from elasticsearch import Elasticsearch
es = Elasticsearch(ES_URL, api_key=API_KEY)

# ── shared reference data ─────────────────────────────────────────────────────
ALERT_TYPES = [
    "structuring", "rapid_movement", "high_risk_jurisdiction",
    "shell_company_pattern", "round_number_transactions", "layering",
    "unusual_cash_activity", "pep_exposure", "smurfing", "trade_based_ml",
]
FLAGGING_RULES = [
    "RULE-AML-001: Transaction velocity > 5 in 1h",
    "RULE-AML-002: Cross-border > £10,000",
    "RULE-AML-003: Cash deposit pattern detected",
    "RULE-AML-004: PEP counterparty identified",
    "RULE-AML-005: Structuring below CTR threshold",
    "RULE-AML-006: High-risk jurisdiction transfer",
    "RULE-AML-007: Circular fund flow pattern",
    "RULE-AML-008: Unusual wire frequency",
    "RULE-AML-009: Dormant account reactivation",
    "RULE-AML-010: Trade invoice discrepancy",
]
JURISDICTIONS = [
    "UK", "UK", "UK", "United States", "Germany", "France",
    "Cayman Islands", "British Virgin Islands", "Panama",
    "UAE", "Singapore", "Hong Kong", "Malta", "Seychelles",
]
HIGH_RISK_JURISDICTIONS = {"Cayman Islands", "British Virgin Islands", "Panama", "Seychelles"}
ENTITY_TYPES = ["individual", "corporate", "trust", "foundation"]
ENTITY_NAMES = [
    "Harrington Capital Ltd", "Westbrook Trading Co", "Lakeview Holdings",
    "Meridian Finance Group", "Apex Ventures LLC", "Orion Asset Management",
    "Bellamy Consulting", "Sterling Private Wealth", "Northgate Nominees",
    "Pacific Basin Enterprises", "Riviera Trust", "Cascades Investment Fund",
    "J. Thornton-Shaw", "M. Delacroix", "A. Kowalski", "P. Nakamura",
    "S. Al-Rashid", "B. Okonkwo", "C. Evangelista", "R. Petrov",
    "Falconer Brothers Ltd", "Crescent Moon Holdings", "Vanguard Trustees",
    "Sovereign Wealth Advisors", "Citadel Trading Partners",
    "E. Voss", "T. Marchetti", "I. Khoury", "L. Ferreira", "D. Osei",
    "Trident Maritime Ltd", "Goldbridge Capital", "Elara Technology Group",
    "Whitmore & Sons", "Fairfax Nominees", "Archway Trust",
    "F. Lindqvist", "G. Ivanova", "H. Müller", "N. Yamamoto", "O. Chen",
    "Redwood Commodities", "Atlas Logistics BV", "Phoenix Trade Finance",
    "Coastline Properties Ltd", "Zenith Wealth Management",
    "K. Balogun", "V. Sorokin", "W. Johansson", "X. Dupont", "Y. Nguyen",
]
DISPOSITIONS = ["closed_no_action", "sar_filed", "escalated_to_fiu", "enhanced_monitoring", "account_closed"]
CASE_STATUSES = ["open", "in_review", "pending_sar", "closed"]
ANALYSTS = ["A. Barnes", "D. Patel", "F. Nguyen", "G. Okafor", "H. Schmidt", "J. Lim"]
INVESTIGATION_TYPES = ["transaction_monitoring", "kyc_refresh", "referral_external", "law_enforcement_request", "periodic_review"]

NOW = datetime.now(timezone.utc)


def random_ts(days_ago_min: int, days_ago_max: int) -> str:
    delta = timedelta(
        days=random.randint(days_ago_min, days_ago_max),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return (NOW - delta).isoformat()


def risk_tier(score: int) -> str:
    if score >= 75:
        return "high"
    if score >= 50:
        return "medium"
    return "low"


# ── build entities (shared across all three datasets) ─────────────────────────
print("Building shared entity pool...")
entities = []
for i, name in enumerate(ENTITY_NAMES):
    ent_type = "individual" if any(c in name and "." in name[:3] for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ") else random.choice(["corporate", "trust", "foundation"])
    # individuals have dots in name prefix like "J. Thornton-Shaw"
    if len(name.split()) == 2 and name[1] == ".":
        ent_type = "individual"
    jurisdiction = random.choice(JURISDICTIONS)
    score = random.randint(20, 98)
    entities.append({
        "entity_id": f"ENT-{1000 + i}",
        "name": name,
        "entity_type": ent_type,
        "jurisdiction": jurisdiction,
        "risk_tier": risk_tier(score),
        "risk_score": score,
        "account_id": f"ACC{random.randint(1, 200):06d}",
    })


# ── 1. kyc-profiles ───────────────────────────────────────────────────────────
def make_kyc_profile(entity: dict, idx: int) -> dict:
    edd_required = entity["jurisdiction"] in HIGH_RISK_JURISDICTIONS or entity["risk_tier"] == "high"
    onboarded = NOW - timedelta(days=random.randint(180, 1800))
    last_review = onboarded + timedelta(days=random.randint(30, 365))
    next_review = last_review + timedelta(days=365)
    return {
        "@timestamp": onboarded.isoformat(),
        "entity_id": entity["entity_id"],
        "name": entity["name"],
        "entity_type": entity["entity_type"],
        "jurisdiction": entity["jurisdiction"],
        "risk_tier": entity["risk_tier"],
        "risk_score": entity["risk_score"],
        "account_id": entity["account_id"],
        "edd_required": edd_required,
        "edd_status": random.choice(["completed", "in_progress", "outstanding"]) if edd_required else "not_required",
        "onboarded_at": onboarded.isoformat(),
        "last_review_date": last_review.isoformat(),
        "next_review_due": next_review.isoformat(),
        "review_overdue": next_review < NOW,
        "beneficial_owner_verified": random.choice([True, True, True, False]),
        "source_of_funds_verified": random.choice([True, True, False]),
        "pep_status": entity["jurisdiction"] in HIGH_RISK_JURISDICTIONS and random.random() < 0.3,
        "sanctions_screened": True,
        "sanctions_hit": random.random() < 0.05,
        "document_status": random.choice(["complete", "complete", "complete", "pending", "expired"]),
        "relationship_manager": random.choice(ANALYSTS),
        "products": random.sample(["current_account", "savings", "fx", "trade_finance", "private_banking", "custody"], k=random.randint(1, 3)),
    }


# ── 2. aml-alerts ─────────────────────────────────────────────────────────────
def make_alert(entity: dict, idx: int, status_weights=None) -> dict:
    score = random.randint(35, 98)
    statuses = ["unassigned", "in_progress", "escalated", "closed_no_action", "sar_filed"]
    weights  = status_weights or [0.30, 0.25, 0.15, 0.20, 0.10]
    status   = random.choices(statuses, weights=weights, k=1)[0]
    alert_ts = random_ts(1, 90)
    return {
        "@timestamp": alert_ts,
        "alert_id": f"AML-{uuid.uuid4().hex[:8].upper()}",
        "alert_type": random.choice(ALERT_TYPES),
        "risk_score": score,
        "risk_tier": risk_tier(score),
        "entity_id": entity["entity_id"],
        "entity_name": entity["name"],
        "entity_type": entity["entity_type"],
        "account_id": entity["account_id"],
        "jurisdiction": entity["jurisdiction"],
        "flagging_rule": random.choice(FLAGGING_RULES),
        "detection_source": random.choice(["fraud-detection-gateway", "transaction-monitoring", "name-screening", "rule-engine"]),
        "transaction_amount": round(random.uniform(500, 95000), 2),
        "transaction_count": random.randint(1, 47),
        "currency": random.choice(["GBP", "GBP", "GBP", "USD", "EUR"]),
        "status": status,
        "assigned_to": random.choice(ANALYSTS) if status != "unassigned" else None,
        "disposition": random.choice(DISPOSITIONS) if status in ("closed_no_action", "sar_filed") else None,
        "notes": "",
        "pep_involved": entity["jurisdiction"] in HIGH_RISK_JURISDICTIONS and random.random() < 0.25,
        "cross_border": entity["jurisdiction"] != "UK",
    }


# ── 3. aml-cases ─────────────────────────────────────────────────────────────
def make_case(entity: dict, alert_ids: list, idx: int) -> dict:
    opened = NOW - timedelta(days=random.randint(5, 365))
    closed = opened + timedelta(days=random.randint(7, 120)) if random.random() < 0.65 else None
    status = "closed" if closed and closed < NOW else random.choice(["open", "in_review", "pending_sar"])
    disposition = random.choice(DISPOSITIONS) if status == "closed" else None
    sar_filed = disposition == "sar_filed"
    return {
        "@timestamp": opened.isoformat(),
        "case_id": f"CASE-{2000 + idx:04d}",
        "case_type": random.choice(INVESTIGATION_TYPES),
        "entity_id": entity["entity_id"],
        "entity_name": entity["name"],
        "entity_type": entity["entity_type"],
        "account_id": entity["account_id"],
        "jurisdiction": entity["jurisdiction"],
        "related_alert_ids": alert_ids[:random.randint(1, min(3, len(alert_ids)))],
        "opened_at": opened.isoformat(),
        "closed_at": closed.isoformat() if closed else None,
        "status": status,
        "assigned_analyst": random.choice(ANALYSTS),
        "disposition": disposition,
        "sar_filed": sar_filed,
        "sar_reference": f"SAR-{random.randint(10000,99999)}" if sar_filed else None,
        "sar_filed_at": (opened + timedelta(days=random.randint(20, 60))).isoformat() if sar_filed else None,
        "total_value_reviewed": round(random.uniform(5000, 500000), 2),
        "currency": "GBP",
        "narrative": f"Investigation into {entity['name']} following {'structuring' if random.random() < 0.5 else 'unusual transaction'} pattern. "
                     f"{'SAR filed with NCA.' if sar_filed else 'Case ' + status + '.'}",
        "fiu_referral": sar_filed and random.random() < 0.4,
        "law_enforcement_contact": random.random() < 0.08,
    }


# ── index all three datasets ──────────────────────────────────────────────────
def bulk_index(index: str, docs: list):
    operations = []
    for doc in docs:
        operations.append({"index": {"_index": index}})
        operations.append(doc)
    resp = es.bulk(operations=operations, refresh=True)
    errors = [item for item in resp["items"] if "error" in item.get("index", {})]
    ok = len(docs) - len(errors)
    print(f"  ✓ {index}: {ok}/{len(docs)} indexed" + (f" ({len(errors)} errors)" if errors else ""))
    if errors:
        print("   First error:", errors[0]["index"]["error"])


print("\nPhase 2 — Seeding AML demo data")
print("=" * 45)

# KYC profiles (50)
print("\n[1/3] Generating KYC profiles...")
kyc_profiles = [make_kyc_profile(e, i) for i, e in enumerate(entities[:50])]
bulk_index("kyc-profiles", kyc_profiles)

# AML alerts (100) — spread across entities
print("\n[2/3] Generating AML alerts...")
alert_docs = []
entity_alert_map: dict[str, list] = {}
for i in range(100):
    entity = entities[i % len(entities)]
    alert = make_alert(entity, i)
    alert_docs.append(alert)
    entity_alert_map.setdefault(entity["entity_id"], []).append(alert["alert_id"])
bulk_index("aml-alerts", alert_docs)

# AML cases (75) — one or more per entity
print("\n[3/3] Generating AML cases...")
case_docs = []
for i in range(75):
    entity = entities[i % len(entities)]
    alert_ids = entity_alert_map.get(entity["entity_id"], [f"AML-{uuid.uuid4().hex[:8].upper()}"])
    case_docs.append(make_case(entity, alert_ids, i))
bulk_index("aml-cases", case_docs)

# ── final counts ──────────────────────────────────────────────────────────────
print("\nFinal document counts:")
for index in ("aml-alerts", "kyc-profiles", "aml-cases"):
    count = es.count(index=index)["count"]
    print(f"  {index}: {count} docs")

print("\nPhase 2 complete ✓")
