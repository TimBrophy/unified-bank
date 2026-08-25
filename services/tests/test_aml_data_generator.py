"""
Unit tests for the AML seed data generator.

Validates document structure and field constraints without hitting Elasticsearch.
The script's index/bulk calls are mocked; only the generation logic is tested.
"""
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

_PROJECT_ROOT = Path(__file__).resolve().parents[2]

# ── load generator without executing the ES bulk calls ────────────────────────

@pytest.fixture(scope="module")
def gen():
    """Import load_aml_data with ES mocked out."""
    es_mock = MagicMock()
    es_mock.bulk.return_value = {"items": [], "errors": False}
    es_mock.count.return_value = {"count": 0}

    with patch.dict("os.environ", {
        "ELASTICSEARCH_URL": "https://mock.es.cloud",
        "ELASTIC_API_KEY": "mock-key",
    }):
        with patch("elasticsearch.Elasticsearch", return_value=es_mock):
            sys.path.insert(0, str(_PROJECT_ROOT / "backend" / "scripts"))
            import importlib
            import load_aml_data as mod
            importlib.reload(mod)
            sys.path.pop(0)
            return mod


# ── KYC profile tests ─────────────────────────────────────────────────────────

class TestKycProfile:
    def test_structure(self, gen):
        entity = gen.entities[0]
        doc = gen.make_kyc_profile(entity, 0)
        required = {
            "entity_id", "name", "entity_type", "jurisdiction", "risk_tier",
            "risk_score", "account_id", "edd_required", "edd_status",
            "onboarded_at", "last_review_date", "next_review_due",
            "beneficial_owner_verified", "source_of_funds_verified",
            "pep_status", "sanctions_screened", "document_status",
            "relationship_manager", "products",
        }
        assert required.issubset(doc.keys()), f"Missing: {required - doc.keys()}"

    def test_risk_tier_consistency(self, gen):
        for entity in gen.entities[:50]:
            doc = gen.make_kyc_profile(entity, 0)
            score = doc["risk_score"]
            expected = "high" if score >= 75 else ("medium" if score >= 50 else "low")
            assert doc["risk_tier"] == expected, f"score={score} tier mismatch"

    def test_edd_required_for_high_risk_jurisdictions(self, gen):
        for entity in gen.entities:
            if entity["jurisdiction"] in gen.HIGH_RISK_JURISDICTIONS:
                doc = gen.make_kyc_profile(entity, 0)
                assert doc["edd_required"] is True

    def test_products_is_list(self, gen):
        doc = gen.make_kyc_profile(gen.entities[0], 0)
        assert isinstance(doc["products"], list)
        assert len(doc["products"]) >= 1


# ── AML alert tests ───────────────────────────────────────────────────────────

class TestAmlAlert:
    def test_structure(self, gen):
        entity = gen.entities[0]
        doc = gen.make_alert(entity, 0)
        required = {
            "@timestamp", "alert_id", "alert_type", "risk_score", "risk_tier",
            "entity_id", "entity_name", "entity_type", "account_id", "jurisdiction",
            "flagging_rule", "detection_source", "transaction_amount",
            "transaction_count", "currency", "status", "cross_border",
        }
        assert required.issubset(doc.keys()), f"Missing: {required - doc.keys()}"

    def test_alert_id_prefix(self, gen):
        doc = gen.make_alert(gen.entities[0], 0)
        assert doc["alert_id"].startswith("AML-")
        assert len(doc["alert_id"]) == 12  # "AML-" + 8 hex chars

    def test_risk_tier_matches_score(self, gen):
        for i in range(30):
            doc = gen.make_alert(gen.entities[i % len(gen.entities)], i)
            score = doc["risk_score"]
            expected = "high" if score >= 75 else ("medium" if score >= 50 else "low")
            assert doc["risk_tier"] == expected

    def test_cross_border_flag(self, gen):
        for entity in gen.entities:
            doc = gen.make_alert(entity, 0)
            expected_cross_border = entity["jurisdiction"] != "UK"
            assert doc["cross_border"] == expected_cross_border

    def test_status_values(self, gen):
        valid = {"unassigned", "in_progress", "escalated", "closed_no_action", "sar_filed"}
        for i in range(50):
            doc = gen.make_alert(gen.entities[i % len(gen.entities)], i)
            assert doc["status"] in valid

    def test_assigned_to_only_when_not_unassigned(self, gen):
        for i in range(50):
            doc = gen.make_alert(gen.entities[i % len(gen.entities)], i)
            if doc["status"] == "unassigned":
                assert doc["assigned_to"] is None


# ── AML case tests ────────────────────────────────────────────────────────────

class TestAmlCase:
    def test_structure(self, gen):
        entity = gen.entities[0]
        doc = gen.make_case(entity, ["AML-AABBCCDD"], 0)
        required = {
            "@timestamp", "case_id", "case_type", "entity_id", "entity_name",
            "account_id", "jurisdiction", "related_alert_ids", "opened_at",
            "status", "assigned_analyst", "disposition", "sar_filed",
            "total_value_reviewed", "currency", "narrative",
        }
        assert required.issubset(doc.keys()), f"Missing: {required - doc.keys()}"

    def test_case_id_format(self, gen):
        for i in range(10):
            doc = gen.make_case(gen.entities[i], ["AML-AABBCCDD"], i)
            assert doc["case_id"].startswith("CASE-")

    def test_sar_reference_only_when_filed(self, gen):
        for i in range(50):
            doc = gen.make_case(gen.entities[i % len(gen.entities)], ["AML-AABBCCDD"], i)
            if doc["sar_filed"]:
                assert doc["sar_reference"] is not None
                assert doc["sar_reference"].startswith("SAR-")
            else:
                assert doc["sar_reference"] is None

    def test_related_alerts_is_list(self, gen):
        doc = gen.make_case(gen.entities[0], ["AML-AA", "AML-BB", "AML-CC"], 0)
        assert isinstance(doc["related_alert_ids"], list)
        assert len(doc["related_alert_ids"]) >= 1

    def test_status_values(self, gen):
        valid = {"open", "in_review", "pending_sar", "closed"}
        for i in range(75):
            doc = gen.make_case(gen.entities[i % len(gen.entities)], ["AML-AABBCCDD"], i)
            assert doc["status"] in valid
