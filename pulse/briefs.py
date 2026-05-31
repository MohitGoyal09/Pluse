from __future__ import annotations

from collections import Counter
from typing import Any

from pulse.models import CohortBrief, CompanyBrief


def generate_company_brief(
    snapshot: dict[str, Any],
    phase_classification: dict[str, Any],
    job_comparison: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Assemble a structured, JSON-compatible company intelligence brief."""
    company = snapshot.get("company", {})
    jobs = job_comparison or {}
    phase = phase_classification.get("phase", "unclear")
    evidence = list(
        dict.fromkeys([*phase_classification.get("evidence", []), *snapshot.get("evidence", [])])
    )

    if phase == "gtm_expansion":
        gap = "The company appears to be converting product traction into repeatable sales motion."
        entry = "Target revenue leadership, sales engineering, and RevOps around buyer enablement."
    elif phase == "enterprise_expansion":
        gap = "The company is adding enterprise sales and post-sale capacity for larger accounts."
        entry = "Lead with security, compliance, implementation, or customer success leverage."
    elif phase == "operationalizing":
        gap = (
            "The company is hardening delivery, support, reliability, and internal "
            "operating controls."
        )
        entry = (
            "Prioritize operations, platform, support, and finance leaders with "
            "efficiency messaging."
        )
    elif phase in {"product_building", "research_building"}:
        gap = (
            "The company is still concentrating on technical depth, product shape, and "
            "proof points."
        )
        entry = (
            "Approach product, engineering, or founder teams with developer and research leverage."
        )
    else:
        gap = "Signals are mixed enough that the next phase is not yet reliable."
        entry = (
            "Use a discovery-led entry point and validate whether the team is "
            "prioritizing product, GTM, or operations."
        )

    brief = CompanyBrief(
        company=str(company.get("company_name", "")),
        domain=str(company.get("domain", "")),
        phase=phase,
        phase_evidence=" ".join(phase_classification.get("evidence", [])[:2]),
        gap_analysis=gap,
        founder_alignment=" ".join(
            snapshot.get("people_signals", {}).get("exec_post_summaries", [])[:1]
        ),
        trajectory=(
            f"{company.get('funding_stage', 'Unknown stage')} company with "
            f"{company.get('headcount', 0)} employees and "
            f"{jobs.get('notable_titles', [])[:3]} as notable open roles."
        ),
        entry_point=entry,
        confidence_score=int(phase_classification.get("confidence", 0)),
        signal_quality=phase_classification.get("signal_quality", "low"),
        evidence=evidence[:10],
    )
    return brief.model_dump()


def generate_cohort_brief(
    cohort_name: str,
    company_briefs: list[dict[str, Any]],
    classifications: list[dict[str, Any]],
) -> dict[str, Any]:
    """Assemble structured cross-company evidence without calling an LLM."""
    distribution = Counter(item.get("phase", "unclear") for item in classifications)
    top_phase_shifts = [
        {
            "company": item.get("company_name"),
            "domain": item.get("domain"),
            "phase": item.get("phase"),
            "confidence": item.get("confidence"),
            "evidence": item.get("evidence", [])[:2],
        }
        for item in sorted(classifications, key=lambda row: row.get("confidence", 0), reverse=True)
        if item.get("phase") != "unclear"
    ]
    interesting = [
        {
            "company": brief.get("company"),
            "phase": brief.get("phase"),
            "entry_point": brief.get("entry_point"),
            "signal_quality": brief.get("signal_quality"),
        }
        for brief in company_briefs
    ]

    brief = CohortBrief(
        cohort=cohort_name,
        companies_analyzed=len(classifications),
        phase_distribution=dict(distribution),
        top_phase_shifts=top_phase_shifts[:5],
        most_interesting_companies=interesting[:5],
        cross_company_pattern=(
            "The cohort separates into technical builders, GTM scalers, enterprise operators, "
            "and companies with unresolved mixed signals."
        ),
    )
    return brief.model_dump()
