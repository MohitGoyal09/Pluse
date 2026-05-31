from __future__ import annotations

from pulse.fixture_store import all_fixture_data
from pulse.formatters import format_company_snapshot
from pulse.phase import classify_company_phase


def _fixture_snapshots() -> dict[str, dict[str, object]]:
    fixtures = all_fixture_data()
    snapshots_by_domain = {item["domain"]: item for item in fixtures["snapshots"]}
    return {
        company["company_name"]: format_company_snapshot(
            company,
            snapshots_by_domain[company["domain"]],
            jobs=fixtures["jobs"],
            people=fixtures["people"],
            web_mentions=fixtures["web_mentions"],
        )
        for company in fixtures["companies"]
    }


def test_expected_fixture_phase_classifications() -> None:
    snapshots = _fixture_snapshots()

    assert classify_company_phase(snapshots["Acme AI"])["phase"] == "gtm_expansion"
    assert classify_company_phase(snapshots["VectorLake"])["phase"] in {
        "product_building",
        "research_building",
    }
    assert classify_company_phase(snapshots["GuardRail Systems"])["phase"] == "enterprise_expansion"
    assert classify_company_phase(snapshots["InferenceStack"])["phase"] == "operationalizing"

    modelforge = classify_company_phase(snapshots["ModelForge"])
    assert modelforge["phase"] == "unclear"
    assert modelforge["counter_evidence"]


def test_phase_classification_contract_and_confidence_range() -> None:
    classification = classify_company_phase(_fixture_snapshots()["GuardRail Systems"])

    assert set(classification) == {
        "company_name",
        "domain",
        "phase",
        "confidence",
        "evidence",
        "counter_evidence",
        "signal_quality",
    }
    assert 0 <= classification["confidence"] <= 100
    assert classification["signal_quality"] in {"high", "medium", "low"}
    assert classification["evidence"]


def test_thin_data_returns_unclear_low_confidence() -> None:
    thin_snapshot = {
        "company": {
            "company_name": "ThinCo",
            "domain": "thin.example",
            "headcount": 12,
            "funding_stage": "Seed",
        },
        "team_shape": {},
        "growth": {},
        "jobs": {"open_roles_total": 0, "open_roles_by_department": {}, "notable_titles": []},
        "external_signals": {"mentions": [], "mention_summaries": []},
        "people_signals": {"exec_post_summaries": []},
        "evidence": ["ThinCo has sparse available data."],
    }

    classification = classify_company_phase(thin_snapshot)

    assert classification["phase"] == "unclear"
    assert classification["confidence"] < 60
    assert classification["signal_quality"] == "low"
    assert classification["counter_evidence"]
