from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path
from typing import Any

from pulse.briefs import generate_cohort_brief as build_cohort_brief
from pulse.briefs import generate_company_brief as build_company_brief
from pulse.crustdata import CrustdataClient
from pulse.formatters import (
    format_company_snapshot,
    format_job_comparison_record,
    format_job_comparisons,
)
from pulse.phase import classify_company_phase as classify_snapshot_phase

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _client_for(mode: str) -> CrustdataClient:
    if mode == "mock":
        return CrustdataClient(token=None)
    if mode == "live":
        if not os.getenv("CRUSTDATA_API_TOKEN"):
            raise ValueError("mode='live' requires CRUSTDATA_API_TOKEN")
        return CrustdataClient.from_env()
    if mode != "auto":
        raise ValueError("mode must be 'auto', 'mock', or 'live'")
    if os.getenv("PULSE_MODE") == "live":
        if not os.getenv("CRUSTDATA_API_TOKEN"):
            raise ValueError("PULSE_MODE=live requires CRUSTDATA_API_TOKEN")
        return CrustdataClient.from_env()
    return CrustdataClient(token=None)


def _mode_for(client: CrustdataClient) -> str:
    return "mock" if client.is_mock else "live"


def _jsonable(value: Any) -> Any:
    json.dumps(value)
    return value


def _funding_stages(funding_stage: str | list[str] | None) -> list[str | None]:
    if funding_stage is None:
        return [None]
    if isinstance(funding_stage, list):
        return funding_stage
    if "/" not in funding_stage:
        return [funding_stage]
    cleaned = funding_stage.replace("Series", "")
    return [f"Series {part.strip()}" for part in cleaned.split("/") if part.strip()]


def _identify_company(client: CrustdataClient, company: str) -> dict[str, Any]:
    company = company.strip()
    if "." in company:
        result = client.identify_company(domain=company)
    elif company.isdigit():
        result = client.identify_company(company_id=int(company))
    else:
        result = client.identify_company(name=company)
    if not result:
        raise ValueError(f"Unknown company: {company}")
    return result


def _snapshot_for(client: CrustdataClient, company: str) -> dict[str, Any]:
    identified = _identify_company(client, company)
    if identified.get("crustdata_company_id"):
        enriched = client.enrich_company(company_id=identified.get("crustdata_company_id"))
    else:
        enriched = client.enrich_company(domain=identified.get("domain"))
    raw_company = enriched.get("company") or identified
    raw_snapshot = enriched.get("snapshot") or {}
    jobs = enriched.get("jobs", [])
    if not client.is_mock and raw_company.get("crustdata_company_id"):
        jobs = client.search_jobs(company_id=raw_company["crustdata_company_id"], limit=25)
    return format_company_snapshot(
        raw_company,
        raw_snapshot,
        jobs=jobs,
        people=enriched.get("people", []),
        web_mentions=enriched.get("web_mentions", []),
    )


def _selected_domains(
    client: CrustdataClient,
    companies: list[str] | None,
    *,
    category: str | None,
    funding_stage: str | list[str] | None,
    country: str | None,
    limit: int,
) -> list[str]:
    if companies:
        return [_identify_company(client, company)["domain"] for company in companies[:limit]]
    cohort = get_cohort(
        category=category,
        funding_stage=funding_stage,
        country=country,
        limit=limit,
        mode=_mode_for(client),
    )
    return [company["domain"] for company in cohort["companies"]]


def get_cohort(
    category: str | None = "AI infrastructure",
    funding_stage: str | list[str] | None = None,
    country: str | None = "USA",
    headcount_min: int | None = None,
    headcount_max: int | None = None,
    limit: int = 5,
    mode: str = "auto",
) -> dict[str, Any]:
    """Return a cohort of companies matching category, funding, geography, and size filters."""
    client = _client_for(mode)
    companies_by_domain: dict[str, dict[str, Any]] = {}
    for stage in _funding_stages(funding_stage):
        for company in client.search_companies(
            category=category,
            funding_stage=stage,
            country=country,
            headcount_min=headcount_min,
            headcount_max=headcount_max,
            limit=limit,
        ):
            companies_by_domain[company["domain"]] = company

    companies = list(companies_by_domain.values())[:limit]
    return _jsonable(
        {
            "mode": _mode_for(client),
            "filters": {
                "category": category,
                "funding_stage": funding_stage,
                "country": country,
                "headcount_min": headcount_min,
                "headcount_max": headcount_max,
                "limit": limit,
            },
            "count": len(companies),
            "companies": companies,
        }
    )


def get_company_snapshot(company: str, mode: str = "auto") -> dict[str, Any]:
    """Return a normalized company snapshot with hiring, team, people, web, and evidence signals."""
    client = _client_for(mode)
    return _jsonable({"mode": _mode_for(client), "snapshot": _snapshot_for(client, company)})


def compare_cohort_jobs(
    companies: list[str] | None = None,
    category: str | None = "AI infrastructure",
    funding_stage: str | list[str] | None = None,
    country: str | None = "USA",
    limit: int = 5,
    mode: str = "auto",
) -> dict[str, Any]:
    """Compare open roles across a cohort and compute functional hiring mix signals."""
    client = _client_for(mode)
    domains = _selected_domains(
        client,
        companies,
        category=category,
        funding_stage=funding_stage,
        country=country,
        limit=limit,
    )
    snapshots = [_snapshot_for(client, domain) for domain in domains]
    classifications = [classify_snapshot_phase(snapshot) for snapshot in snapshots]
    phase_hints = {item["domain"]: item["phase"] for item in classifications}
    comparisons = format_job_comparisons(snapshots, phase_hints)

    totals = Counter()
    for comparison in comparisons:
        totals["sales"] += comparison["sales_open_roles"]
        totals["engineering"] += comparison["engineering_open_roles"]
        totals["research"] += comparison["research_open_roles"]
        totals["product"] += comparison["product_open_roles"]
        totals["operations"] += comparison["operations_open_roles"]

    return _jsonable(
        {
            "mode": _mode_for(client),
            "count": len(comparisons),
            "totals": dict(totals),
            "comparisons": comparisons,
        }
    )


def classify_company_phase(company: str, mode: str = "auto") -> dict[str, Any]:
    """Classify a company phase from normalized operating signals."""
    client = _client_for(mode)
    classification = classify_snapshot_phase(_snapshot_for(client, company))
    return _jsonable({"mode": _mode_for(client), "classification": classification})


def generate_company_brief(company: str, mode: str = "auto") -> dict[str, Any]:
    """Generate a structured organizational intelligence brief for one company."""
    client = _client_for(mode)
    snapshot = _snapshot_for(client, company)
    classification = classify_snapshot_phase(snapshot)
    comparison = format_job_comparison_record(snapshot, classification["phase"])
    brief = build_company_brief(snapshot, classification, comparison)
    return _jsonable({"mode": _mode_for(client), "brief": brief})


def generate_cohort_brief(
    companies: list[str] | None = None,
    category: str | None = "AI infrastructure",
    funding_stage: str | list[str] | None = None,
    country: str | None = "USA",
    limit: int = 5,
    mode: str = "auto",
) -> dict[str, Any]:
    """Generate a cross-company brief with phase distribution and top operating shifts."""
    client = _client_for(mode)
    domains = _selected_domains(
        client,
        companies,
        category=category,
        funding_stage=funding_stage,
        country=country,
        limit=limit,
    )
    snapshots = [_snapshot_for(client, domain) for domain in domains]
    classifications = [classify_snapshot_phase(snapshot) for snapshot in snapshots]
    comparisons_by_domain = {
        comparison["domain"]: comparison
        for comparison in format_job_comparisons(
            snapshots,
            {item["domain"]: item["phase"] for item in classifications},
        )
    }
    company_briefs = [
        build_company_brief(
            snapshot,
            classification,
            comparisons_by_domain[snapshot["company"]["domain"]],
        )
        for snapshot, classification in zip(snapshots, classifications, strict=True)
    ]
    cohort_name = f"{country or 'Any country'} {category or 'company'} cohort"
    brief = build_cohort_brief(cohort_name, company_briefs, classifications)
    return _jsonable(
        {
            "mode": _mode_for(client),
            "brief": brief,
            "company_briefs": company_briefs,
            "phase_classifications": classifications,
        }
    )


def export_brief(
    brief: dict[str, Any] | None = None,
    company: str | None = None,
    output_format: str = "markdown",
    output_path: str | None = None,
    mode: str = "auto",
) -> dict[str, Any]:
    """Render a company or cohort brief as Markdown or JSON, optionally writing it to a file."""
    path = _safe_output_path(output_path) if output_path else None
    render_mode = "render"

    if brief is None:
        if company:
            generated = generate_company_brief(company, mode=mode)
        else:
            generated = generate_cohort_brief(mode=mode)
        render_mode = generated["mode"]
        brief = generated["brief"]

    if output_format not in {"markdown", "json"}:
        raise ValueError("output_format must be 'markdown' or 'json'")

    if output_format == "json":
        content = json.dumps(brief, indent=2, sort_keys=True)
    else:
        content = _to_markdown(brief)
    written_path = None
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content + "\n", encoding="utf-8")
        written_path = str(path)

    return _jsonable(
        {
            "mode": render_mode,
            "format": output_format,
            "content": content,
            "written_path": written_path,
        }
    )


def _safe_output_path(output_path: str) -> Path:
    path = Path(output_path).expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    resolved = path.resolve()
    if not resolved.is_relative_to(PROJECT_ROOT):
        raise ValueError("output_path must stay within the repository directory")
    return resolved


def _to_markdown(brief: dict[str, Any]) -> str:
    if "phase_distribution" in brief:
        return _cohort_markdown(brief)
    return _company_markdown(brief)


def _company_markdown(brief: dict[str, Any]) -> str:
    return "\n".join(
        [
            f"# {brief['company']} Pulse Brief",
            "",
            f"- Domain: {brief['domain']}",
            f"- Phase: {brief['phase']}",
            f"- Confidence: {brief['confidence_score']} ({brief['signal_quality']} signal quality)",
            "",
            "## Phase Evidence",
            brief["phase_evidence"],
            "",
            "## Gap Analysis",
            brief["gap_analysis"],
            "",
            "## Founder Alignment",
            brief["founder_alignment"],
            "",
            "## Entry Point",
            brief["entry_point"],
        ]
    )


def _cohort_markdown(brief: dict[str, Any]) -> str:
    lines = [
        f"# {brief['cohort']} Pulse Brief",
        "",
        f"Companies analyzed: {brief['companies_analyzed']}",
        "",
        "## Phase Distribution",
    ]
    lines.extend(f"- {phase}: {count}" for phase, count in brief["phase_distribution"].items())
    lines.extend(["", "## Top Phase Shifts"])
    lines.extend(
        f"- {item['company']}: {item['phase']} ({item['confidence']})"
        for item in brief["top_phase_shifts"]
    )
    lines.extend(["", "## Pattern", brief["cross_company_pattern"]])
    return "\n".join(lines)
