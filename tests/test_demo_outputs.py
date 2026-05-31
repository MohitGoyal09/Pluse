from __future__ import annotations

import json

from pulse.briefs import generate_cohort_brief, generate_company_brief
from pulse.fixture_store import all_fixture_data
from pulse.formatters import (
    format_company_snapshot,
    format_job_comparison_record,
    format_job_comparisons,
)
from pulse.phase import classify_company_phase


def test_demo_outputs_are_json_serializable() -> None:
    fixtures = all_fixture_data()
    raw_snapshots = {item["domain"]: item for item in fixtures["snapshots"]}
    snapshots = [
        format_company_snapshot(
            company,
            raw_snapshots[company["domain"]],
            jobs=fixtures["jobs"],
            people=fixtures["people"],
            web_mentions=fixtures["web_mentions"],
        )
        for company in fixtures["companies"]
    ]
    classifications = [classify_company_phase(snapshot) for snapshot in snapshots]
    comparisons = format_job_comparisons(snapshots)
    comparison_by_domain = {item["domain"]: item for item in comparisons}
    company_briefs = [
        generate_company_brief(
            snapshot,
            classification,
            comparison_by_domain[snapshot["company"]["domain"]],
        )
        for snapshot, classification in zip(snapshots, classifications, strict=True)
    ]
    cohort_brief = generate_cohort_brief(
        "Series A/B AI infrastructure companies in the US",
        company_briefs,
        classifications,
    )

    payload = {
        "snapshots": snapshots,
        "job_comparisons": comparisons,
        "phase_classifications": classifications,
        "company_briefs": company_briefs,
        "cohort_brief": cohort_brief,
    }

    json.dumps(payload)
    assert cohort_brief["companies_analyzed"] == 5
    assert format_job_comparison_record(snapshots[0])["company_name"] == "Acme AI"
