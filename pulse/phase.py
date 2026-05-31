from __future__ import annotations

from collections import defaultdict
from typing import Any

from pulse.models import PhaseClassification

PHASES = (
    "research_building",
    "product_building",
    "gtm_expansion",
    "enterprise_expansion",
    "operationalizing",
    "international_expansion",
)


def _int_at(mapping: dict[str, Any], key: str) -> int:
    try:
        return int(mapping.get(key, 0))
    except (TypeError, ValueError):
        return 0


def _text_blob(snapshot: dict[str, Any]) -> str:
    evidence = snapshot.get("evidence", [])
    mentions = snapshot.get("external_signals", {}).get("mention_summaries", [])
    posts = snapshot.get("people_signals", {}).get("exec_post_summaries", [])
    titles = snapshot.get("jobs", {}).get("notable_titles", [])
    return " ".join(str(item) for item in [*evidence, *mentions, *posts, *titles]).lower()


def _add(
    scores: dict[str, int],
    evidence: dict[str, list[str]],
    phase: str,
    points: int,
    reason: str,
) -> None:
    scores[phase] += points
    evidence[phase].append(reason)


def _score_snapshot(snapshot: dict[str, Any]) -> tuple[dict[str, int], dict[str, list[str]]]:
    scores: dict[str, int] = defaultdict(int)
    evidence: dict[str, list[str]] = defaultdict(list)
    company = snapshot.get("company", {})
    team = snapshot.get("team_shape", {})
    growth = snapshot.get("growth", {})
    jobs = snapshot.get("jobs", {})
    counts = jobs.get("open_roles_by_department", {})
    text = _text_blob(snapshot)

    headcount = _int_at(company, "headcount")
    funding_stage = str(company.get("funding_stage", "")).lower()
    sales_roles = _int_at(counts, "sales")
    engineering_roles = _int_at(counts, "engineering")
    research_roles = _int_at(counts, "research")
    product_roles = _int_at(counts, "product")
    operations_roles = _int_at(counts, "operations")

    if research_roles >= 1:
        _add(
            scores,
            evidence,
            "research_building",
            12 + min(research_roles, 3) * 4,
            "Research roles are open.",
        )
    if _int_at(team, "research_pct") >= 18:
        _add(
            scores,
            evidence,
            "research_building",
            14,
            "Research is a large share of the current team.",
        )
    if _int_at(growth, "research_6mo_pct") >= 18:
        _add(scores, evidence, "research_building", 16, "Research headcount is growing quickly.")
    if any(term in text for term in ("benchmark", "retrieval", "research", "evals")):
        _add(
            scores, evidence, "research_building", 8, "Public or hiring language is research-heavy."
        )

    if product_roles >= 1:
        _add(
            scores,
            evidence,
            "product_building",
            14 + min(product_roles, 3) * 4,
            "Product-facing roles are open.",
        )
    if _int_at(team, "product_pct") >= 8:
        _add(
            scores, evidence, "product_building", 10, "Product is visible in the current team mix."
        )
    if _int_at(growth, "product_6mo_pct") >= 12:
        _add(scores, evidence, "product_building", 14, "Product headcount is expanding.")
    if any(
        term in text
        for term in ("developer experience", "developer workflows", "launch", "product")
    ):
        _add(
            scores,
            evidence,
            "product_building",
            8,
            "Signals point to packaging or developer experience work.",
        )

    if sales_roles >= 3:
        _add(
            scores, evidence, "gtm_expansion", 24, "Sales roles dominate the current hiring slate."
        )
    elif sales_roles >= 1:
        _add(scores, evidence, "gtm_expansion", 8, "Some sales hiring is present.")
    if _int_at(growth, "sales_6mo_pct") >= 30:
        _add(scores, evidence, "gtm_expansion", 24, "Sales headcount has accelerated.")
    if sales_roles and engineering_roles and sales_roles / engineering_roles >= 1:
        _add(
            scores,
            evidence,
            "gtm_expansion",
            10,
            "Sales hiring is at least as heavy as engineering hiring.",
        )
    if any(
        term in text
        for term in ("account executive", "sdr", "revops", "sales engineer", "buyer-ready")
    ):
        _add(scores, evidence, "gtm_expansion", 12, "Role titles and messaging show GTM buildout.")

    enterprise_terms = (
        "enterprise",
        "procurement",
        "compliance",
        "security",
        "implementation",
        "customer success",
    )
    if any(term in text for term in enterprise_terms):
        _add(
            scores,
            evidence,
            "enterprise_expansion",
            24,
            "External or hiring signals reference enterprise adoption.",
        )
    if operations_roles >= 2 and sales_roles >= 1:
        _add(
            scores,
            evidence,
            "enterprise_expansion",
            12,
            "Sales and post-sale operations are both hiring.",
        )
    if funding_stage in {"series b", "series c"} and headcount >= 150:
        _add(
            scores,
            evidence,
            "enterprise_expansion",
            10,
            "Stage and headcount support enterprise scaling.",
        )
    if _int_at(growth, "operations_6mo_pct") >= 25 and _int_at(growth, "sales_6mo_pct") >= 25:
        _add(scores, evidence, "enterprise_expansion", 10, "Sales and operations are both growing.")

    ops_terms = (
        "reliability",
        "support",
        "cost controls",
        "sre",
        "site reliability",
        "finance operations",
    )
    if operations_roles >= 3:
        _add(scores, evidence, "operationalizing", 24, "Operations roles dominate open hiring.")
    elif operations_roles >= 1:
        _add(scores, evidence, "operationalizing", 8, "Operations hiring is present.")
    if _int_at(team, "operations_pct") >= 15:
        _add(scores, evidence, "operationalizing", 12, "Operations is a large share of the team.")
    if _int_at(growth, "operations_6mo_pct") >= 35:
        _add(scores, evidence, "operationalizing", 24, "Operations headcount is growing quickly.")
    if any(term in text for term in ops_terms):
        _add(
            scores,
            evidence,
            "operationalizing",
            18,
            "Reliability, support, or control language is prominent.",
        )

    if any(term in text for term in ("international", "emea", "apac", "global expansion")):
        _add(
            scores,
            evidence,
            "international_expansion",
            24,
            "Signals indicate international expansion.",
        )
    if any(
        "remote" not in str(location).lower() and "," not in str(location)
        for location in jobs.get("locations", [])
    ):
        _add(
            scores,
            evidence,
            "international_expansion",
            6,
            "Hiring locations may include non-US expansion.",
        )

    return dict(scores), dict(evidence)


def _signal_quality(
    snapshot: dict[str, Any], scores: dict[str, int], top: int, runner_up: int
) -> str:
    total_roles = _int_at(snapshot.get("jobs", {}), "open_roles_total")
    evidence_count = len(snapshot.get("evidence", []))
    has_external = bool(snapshot.get("external_signals", {}).get("mentions"))
    if total_roles <= 1 or evidence_count <= 2:
        return "low"
    if top - runner_up <= 8:
        return "low"
    if top >= 48 and total_roles >= 4 and has_external:
        return "high"
    return "medium"


def classify_company_phase(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Deterministically classify company phase from a normalized Pulse snapshot."""
    scores, evidence_by_phase = _score_snapshot(snapshot)
    ordered = sorted(
        ((phase, scores.get(phase, 0)) for phase in PHASES), key=lambda item: item[1], reverse=True
    )
    top_phase, top_score = ordered[0]
    runner_up_phase, runner_up_score = ordered[1]
    spread = top_score - runner_up_score
    top_pair = {top_phase, runner_up_phase}

    counter_evidence: list[str] = []
    for phase, score in ordered[1:4]:
        if score >= 24 or top_score - score <= 12:
            reasons = evidence_by_phase.get(phase, [])
            counter_evidence.append(
                f"{phase} also has support ({score} points): "
                f"{reasons[0] if reasons else 'mixed signals present'}"
            )

    research_product_tie = top_pair <= {"research_building", "product_building"} and top_score >= 48
    enterprise_overlap = (
        top_phase == "enterprise_expansion"
        and top_score >= 50
        and runner_up_phase in {"gtm_expansion", "operationalizing"}
    )
    early_stage_conflict = (
        top_phase in {"research_building", "product_building"}
        and scores.get("gtm_expansion", 0) >= 24
        and scores.get("enterprise_expansion", 0) >= 20
    )
    ambiguous = (
        top_score < 36
        or early_stage_conflict
        or (spread <= 8 and not research_product_tie and not enterprise_overlap)
        or (len(counter_evidence) >= 3 and not enterprise_overlap)
    )

    if ambiguous:
        phase = "unclear"
        confidence = max(20, min(58, 30 + top_score // 2 - max(0, len(counter_evidence) - 1) * 6))
        evidence = [
            f"Top signal is {top_phase} but the score is not decisive.",
            *evidence_by_phase.get(top_phase, [])[:3],
        ]
    else:
        phase = top_phase
        confidence = max(50, min(94, 46 + top_score // 2 + min(spread, 30) // 2))
        evidence = evidence_by_phase.get(top_phase, [])[:5]

    quality = _signal_quality(snapshot, scores, top_score, runner_up_score)
    if phase != "unclear" and quality == "low" and top_score >= 48:
        quality = "medium"
    if phase == "unclear" and quality == "high":
        quality = "medium"
    if phase == "unclear" and not counter_evidence:
        counter_evidence.append(
            "Available data is too thin to distinguish a single operating phase."
        )

    company = snapshot.get("company", {})
    result = PhaseClassification(
        company_name=str(company.get("company_name", "")),
        domain=str(company.get("domain", "")),
        phase=phase,  # type: ignore[arg-type]
        confidence=confidence,
        evidence=evidence,
        counter_evidence=counter_evidence,
        signal_quality=quality,  # type: ignore[arg-type]
    )
    return result.model_dump()
