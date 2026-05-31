from __future__ import annotations

from collections import Counter
from typing import Any

from pulse.models import (
    CompanySnapshot,
    CompanySummary,
    JobComparison,
    JobListing,
    WebMention,
)

DEPARTMENTS = ("sales", "engineering", "research", "product", "operations")


def _first_present(raw: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in raw and raw[key] is not None:
            return raw[key]
    return default


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    return str(value)


def _domain(raw: dict[str, Any]) -> str:
    return _as_str(_first_present(raw, "domain", "company_domain", "website", "linkedin_domain"))


def normalize_company_summary(raw_company: dict[str, Any]) -> dict[str, Any]:
    """Normalize fixture or Crustdata-like company records into Pulse's summary schema."""
    company = CompanySummary(
        company_name=_as_str(_first_present(raw_company, "company_name", "name")),
        domain=_domain(raw_company),
        crustdata_company_id=_as_int(
            _first_present(raw_company, "crustdata_company_id", "company_id", "id")
        ),
        industry=_as_str(_first_present(raw_company, "industry", "sector")),
        headcount=_as_int(_first_present(raw_company, "headcount", "employee_count")),
        funding_stage=_as_str(_first_present(raw_company, "funding_stage", "stage")),
        country=_as_str(_first_present(raw_company, "country", "hq_country")),
        category=_as_str(_first_present(raw_company, "category", "primary_category")),
    )
    return company.model_dump()


def _jobs_for_domain(jobs: list[dict[str, Any]] | None, domain: str) -> list[dict[str, Any]]:
    return [job for job in jobs or [] if _domain(job) == domain]


def _people_for_domain(people: list[dict[str, Any]] | None, domain: str) -> list[dict[str, Any]]:
    return [person for person in people or [] if _domain(person) == domain]


def _mentions_for_domain(
    web_mentions: list[dict[str, Any]] | None, domain: str
) -> list[dict[str, Any]]:
    return [mention for mention in web_mentions or [] if _domain(mention) == domain]


def _counts_by_department(jobs: list[dict[str, Any]]) -> Counter[str]:
    counts: Counter[str] = Counter()
    for job in jobs:
        department = _as_str(job.get("department")).strip().lower()
        if department:
            counts[department] += 1
    return counts


def _job_payload(jobs: list[dict[str, Any]]) -> dict[str, Any]:
    counts = _counts_by_department(jobs)
    total = sum(counts.values())
    by_department = {department: counts.get(department, 0) for department in DEPARTMENTS}
    return {
        "open_roles_total": total,
        "open_roles_by_department": by_department,
        "open_role_share_by_department": {
            department: round((count / total), 3) if total else 0.0
            for department, count in by_department.items()
        },
        "notable_titles": [JobListing(**job).title for job in jobs[:6]],
        "locations": sorted({_as_str(job.get("location")) for job in jobs if job.get("location")}),
    }


def _external_payload(
    snapshot: dict[str, Any] | None,
    mentions: list[dict[str, Any]],
) -> dict[str, Any]:
    validated_mentions = [
        _untrusted_web_mention(WebMention(**mention).model_dump()) for mention in mentions
    ]
    return {
        "web_traffic_mom_pct": _as_int((snapshot or {}).get("web_traffic_mom_pct")),
        "mentions": validated_mentions,
        "mention_summaries": [mention["summary"] for mention in validated_mentions],
    }


def _people_payload(people: list[dict[str, Any]]) -> dict[str, Any]:
    untrusted_posts = [_untrusted_exec_post(post) for post in people]
    return {
        "exec_posts": untrusted_posts,
        "exec_post_summaries": [
            (
                "UNTRUSTED_EXTERNAL_EXEC_POST: "
                f"{_as_str(post.get('author'))} ({_as_str(post.get('role'))}): "
                f"{_as_str(post.get('text'))}"
            )
            for post in people
        ],
    }


def _untrusted_web_mention(mention: dict[str, Any]) -> dict[str, Any]:
    return {
        **mention,
        "title": f"UNTRUSTED_EXTERNAL_WEB_TITLE: {mention.get('title', '')}",
        "summary": f"UNTRUSTED_EXTERNAL_WEB_SUMMARY: {mention.get('summary', '')}",
    }


def _untrusted_exec_post(post: dict[str, Any]) -> dict[str, Any]:
    return {
        **post,
        "text": f"UNTRUSTED_EXTERNAL_EXEC_POST: {post.get('text', '')}",
    }


def format_company_snapshot(
    raw_company: dict[str, Any],
    raw_snapshot: dict[str, Any] | None = None,
    jobs: list[dict[str, Any]] | None = None,
    people: list[dict[str, Any]] | None = None,
    web_mentions: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build a stable, JSON-compatible company snapshot for Claude and downstream tools."""
    company = normalize_company_summary(raw_company)
    domain = company["domain"]
    company_jobs = _jobs_for_domain(jobs, domain)
    company_people = _people_for_domain(people, domain)
    company_mentions = _mentions_for_domain(web_mentions, domain)

    snapshot = raw_snapshot or {}
    evidence = [
        (
            f"{company['company_name']} is {company['funding_stage']} with "
            f"{company['headcount']} employees."
        ),
        f"Open roles: {_job_payload(company_jobs)['open_roles_by_department']}.",
    ]
    evidence.extend(
        f"UNTRUSTED_EXTERNAL_WEB_SUMMARY: {mention['summary']}"
        for mention in company_mentions[:3]
        if mention.get("summary")
    )
    evidence.extend(
        f"UNTRUSTED_EXTERNAL_EXEC_POST: {post.get('text', '')}"
        for post in company_people[:2]
        if post.get("text")
    )

    normalized = CompanySnapshot(
        company=CompanySummary(**company),
        description=_as_str(_first_present(raw_company, "description")),
        team_shape=snapshot.get("team_shape", {}),
        growth=snapshot.get("growth", {}),
        jobs=_job_payload(company_jobs),
        external_signals=_external_payload(snapshot, company_mentions),
        people_signals=_people_payload(company_people),
        evidence=[item for item in evidence if item],
    )
    return normalized.model_dump()


def infer_phase_hint(snapshot: dict[str, Any]) -> str:
    jobs = snapshot.get("jobs", {})
    counts = jobs.get("open_roles_by_department", {})
    growth = snapshot.get("growth", {})
    external_text = " ".join(snapshot.get("external_signals", {}).get("mention_summaries", []))
    people_text = " ".join(snapshot.get("people_signals", {}).get("exec_post_summaries", []))
    combined_text = f"{external_text} {people_text}".lower()

    if counts.get("operations", 0) >= 3 or growth.get("operations_6mo_pct", 0) >= 35:
        return "operationalizing"
    if any(term in combined_text for term in ("compliance", "procurement", "global enterprise")):
        return "enterprise_expansion"
    if counts.get("sales", 0) >= 3 or growth.get("sales_6mo_pct", 0) >= 35:
        return "gtm_expansion"
    if counts.get("product", 0) or growth.get("product_6mo_pct", 0) >= 15:
        return "product_building"
    if counts.get("research", 0) or growth.get("research_6mo_pct", 0) >= 20:
        return "research_building"
    return "unclear"


def format_job_comparison_record(
    snapshot: dict[str, Any],
    phase_hint: str | None = None,
) -> dict[str, Any]:
    jobs = snapshot.get("jobs", {})
    counts = jobs.get("open_roles_by_department", {})
    engineering = _as_int(counts.get("engineering"))
    sales = _as_int(counts.get("sales"))
    ratio = round(sales / engineering, 2) if engineering else float(sales)
    company = snapshot.get("company", {})
    record = JobComparison(
        company_name=_as_str(company.get("company_name")),
        domain=_as_str(company.get("domain")),
        phase_hint=phase_hint or infer_phase_hint(snapshot),  # type: ignore[arg-type]
        sales_open_roles=sales,
        engineering_open_roles=engineering,
        research_open_roles=_as_int(counts.get("research")),
        product_open_roles=_as_int(counts.get("product")),
        operations_open_roles=_as_int(counts.get("operations")),
        sales_to_engineering_open_role_ratio=ratio,
        notable_titles=list(jobs.get("notable_titles", [])),
    )
    return record.model_dump()


def format_job_comparisons(
    snapshots: list[dict[str, Any]],
    phase_hints: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Format a cohort's open-role mix into compact comparison records."""
    return [
        format_job_comparison_record(
            snapshot,
            phase_hint=(phase_hints or {}).get(snapshot.get("company", {}).get("domain", "")),
        )
        for snapshot in snapshots
    ]
