from __future__ import annotations

import json

from pulse.fixture_store import all_fixture_data
from pulse.formatters import format_company_snapshot, format_job_comparisons


def _snapshots() -> list[dict[str, object]]:
    fixtures = all_fixture_data()
    snapshots_by_domain = {item["domain"]: item for item in fixtures["snapshots"]}
    return [
        format_company_snapshot(
            company,
            snapshots_by_domain[company["domain"]],
            jobs=fixtures["jobs"],
            people=fixtures["people"],
            web_mentions=fixtures["web_mentions"],
        )
        for company in fixtures["companies"]
    ]


def test_company_snapshot_schema_is_stable_and_json_serializable() -> None:
    snapshot = _snapshots()[0]

    assert set(snapshot) == {
        "company",
        "description",
        "team_shape",
        "growth",
        "jobs",
        "external_signals",
        "people_signals",
        "evidence",
    }
    assert snapshot["company"]["company_name"] == "Acme AI"  # type: ignore[index]
    assert snapshot["jobs"]["open_roles_by_department"]["sales"] == 4  # type: ignore[index]
    assert snapshot["external_signals"]["mentions"][0]["source"] == "Tech Wire"  # type: ignore[index]
    assert snapshot["external_signals"]["mentions"][0]["summary"].startswith(  # type: ignore[index]
        "UNTRUSTED_EXTERNAL_WEB_SUMMARY:"
    )
    assert snapshot["people_signals"]["exec_posts"][0]["text"].startswith(  # type: ignore[index]
        "UNTRUSTED_EXTERNAL_EXEC_POST:"
    )
    json.dumps(snapshot)


def test_job_comparison_records_have_role_mix_and_notable_titles() -> None:
    comparisons = format_job_comparisons(_snapshots())
    acme = next(item for item in comparisons if item["company_name"] == "Acme AI")
    vectorlake = next(item for item in comparisons if item["company_name"] == "VectorLake")

    assert acme["sales_open_roles"] == 4
    assert acme["sales_to_engineering_open_role_ratio"] == 2.0
    assert "Enterprise Account Executive" in acme["notable_titles"]
    assert vectorlake["phase_hint"] in {"product_building", "research_building"}
    json.dumps(comparisons)
