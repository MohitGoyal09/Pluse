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


def _live_stage_value(stage: str | None) -> str | None:
    if stage is None:
        return None
    normalized = stage.strip().lower().replace("-", " ").replace("_", " ")
    if normalized.startswith("series "):
        return normalized.replace(" ", "_")
    return stage


def _country_value(country: str | None) -> str | None:
    if country is None:
        return None
    normalized = country.strip().lower().replace(".", "")
    if normalized in {"us", "usa", "united states", "united states of america"}:
        return "USA"
    return country


def _category_terms(category: str | None) -> list[str]:
    if not category:
        return []
    terms = [category]
    lowered = category.lower()
    if "ai" in lowered or "artificial intelligence" in lowered:
        terms.extend(["AI", "Artificial Intelligence", "Machine Learning", "Generative AI"])
    if "infrastructure" in lowered:
        terms.extend(["Infrastructure", "Developer Tools", "Cloud Computing"])
    return list(dict.fromkeys(term for term in terms if term.strip()))


def _condition_group(conditions: list[dict[str, Any]], op: str = "and") -> dict[str, Any]:
    if len(conditions) == 1:
        return conditions[0]
    return {"op": op, "conditions": conditions}


def _live_category_fallback_filters(
    *,
    category: str,
    funding_stage: str | None,
    country: str | None,
    headcount_min: int | None,
    headcount_max: int | None,
) -> dict[str, Any]:
    category_conditions = []
    for term in _category_terms(category):
        category_conditions.extend(
            [
                {"field": "taxonomy.categories", "type": "(.)", "value": term},
                {
                    "field": "taxonomy.professional_network_specialities",
                    "type": "(.)",
                    "value": term,
                },
            ]
        )

    conditions: list[dict[str, Any]] = [_condition_group(category_conditions, op="or")]
    live_stage = _live_stage_value(funding_stage)
    if live_stage:
        conditions.append({"field": "funding.last_round_type", "type": "=", "value": live_stage})
    if country:
        conditions.append({"field": "locations.country", "type": "=", "value": country})
    if headcount_min is not None:
        conditions.append({"field": "headcount.total", "type": "=>", "value": headcount_min})
    if headcount_max is not None:
        conditions.append({"field": "headcount.total", "type": "=<", "value": headcount_max})
    return _condition_group(conditions)


def _category_score(company: dict[str, Any], category: str | None) -> int:
    terms = [term.lower() for term in _category_terms(category)]
    if not terms:
        return 0
    text = " ".join(
        str(company.get(field, ""))
        for field in ("company_name", "domain", "industry", "category", "description")
    ).lower()
    score = 0
    for term in terms:
        if term in text:
            score += 10 if term == str(category).lower() else 4
        else:
            score += sum(1 for piece in term.split() if len(piece) > 2 and piece in text)
    return score


def _rank_by_category(
    companies: list[dict[str, Any]], category: str | None
) -> list[dict[str, Any]]:
    return sorted(
        companies,
        key=lambda company: (_category_score(company, category), company.get("headcount", 0)),
        reverse=True,
    )


def _append_unique(
    companies_by_domain: dict[str, dict[str, Any]],
    companies: list[dict[str, Any]],
) -> None:
    for company in companies:
        domain = company.get("domain")
        if domain:
            companies_by_domain[domain] = company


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
    search_country = _country_value(country)
    companies_by_domain: dict[str, dict[str, Any]] = {}
    fallbacks_used: list[str] = []
    for stage in _funding_stages(funding_stage):
        strict_companies = client.search_companies(
            category=category,
            funding_stage=stage,
            country=search_country,
            headcount_min=headcount_min,
            headcount_max=headcount_max,
            limit=limit,
        )
        _append_unique(companies_by_domain, strict_companies)
        if client.is_mock or not category or len(companies_by_domain) >= limit:
            continue

        fallback_companies = client.search_companies(
            category=None,
            funding_stage=None,
            country=None,
            headcount_min=None,
            headcount_max=None,
            filters=_live_category_fallback_filters(
                category=category,
                funding_stage=stage,
                country=search_country,
                headcount_min=headcount_min,
                headcount_max=headcount_max,
            ),
            limit=max(limit * 3, 10),
        )
        if fallback_companies:
            fallbacks_used.append("category_keyword_search")
            _append_unique(companies_by_domain, _rank_by_category(fallback_companies, category))

    if not client.is_mock and category and len(companies_by_domain) < limit:
        broad_companies: list[dict[str, Any]] = []
        for stage in _funding_stages(funding_stage):
            broad_companies.extend(
                client.search_companies(
                    category=None,
                    funding_stage=stage,
                    country=search_country,
                    headcount_min=headcount_min,
                    headcount_max=headcount_max,
                    limit=max(limit * 5, 20),
                )
            )
        if broad_companies:
            fallbacks_used.append("broad_ranked_search")
            _append_unique(companies_by_domain, _rank_by_category(broad_companies, category))

    companies = list(companies_by_domain.values())[:limit]
    return _jsonable(
        {
            "mode": _mode_for(client),
            "search_strategy": "strict" if not fallbacks_used else "strict_with_fallbacks",
            "fallbacks_used": list(dict.fromkeys(fallbacks_used)),
            "filters": {
                "category": category,
                "funding_stage": funding_stage,
                "country": search_country,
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
