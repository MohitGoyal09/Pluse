from __future__ import annotations

import json

import pytest

from pulse.server import mcp
from pulse.tools import (
    classify_company_phase,
    compare_cohort_jobs,
    export_brief,
    generate_cohort_brief,
    generate_company_brief,
    get_cohort,
    get_company_snapshot,
)

EXPECTED_TOOLS = {
    "get_cohort",
    "get_company_snapshot",
    "compare_cohort_jobs",
    "classify_company_phase",
    "generate_company_brief",
    "generate_cohort_brief",
    "export_brief",
}


def assert_json_serializable(value: object) -> None:
    json.dumps(value, sort_keys=True)


def test_mock_mode_works_without_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    cohort = get_cohort(funding_stage=["Series A", "Series B"])
    assert cohort["mode"] == "mock"
    assert cohort["count"] == 5
    assert {company["company_name"] for company in cohort["companies"]} == {
        "Acme AI",
        "VectorLake",
        "GuardRail Systems",
        "InferenceStack",
        "ModelForge",
    }
    assert_json_serializable(cohort)


def test_tool_outputs_are_json_serializable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    outputs = [
        get_cohort(mode="mock"),
        get_company_snapshot("acmeai.example", mode="mock"),
        compare_cohort_jobs(companies=["acmeai.example", "guardrailsystems.example"], mode="mock"),
        classify_company_phase("acmeai.example", mode="mock"),
        generate_company_brief("acmeai.example", mode="mock"),
        generate_cohort_brief(
            companies=["acmeai.example", "guardrailsystems.example"],
            mode="mock",
        ),
        export_brief(company="acmeai.example", output_format="markdown", mode="mock"),
        export_brief(company="acmeai.example", output_format="json", mode="mock"),
    ]

    for output in outputs:
        assert_json_serializable(output)


def test_live_mode_requires_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    with pytest.raises(ValueError, match="requires CRUSTDATA_API_TOKEN"):
        get_cohort(mode="live")


def test_auto_mode_stays_mock_even_when_token_exists(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CRUSTDATA_API_TOKEN", "test-token")
    monkeypatch.delenv("PULSE_MODE", raising=False)

    assert get_cohort(mode="auto")["mode"] == "mock"


def test_pulse_mode_live_requires_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PULSE_MODE", "live")
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    with pytest.raises(ValueError, match="PULSE_MODE=live"):
        get_cohort(mode="auto")


def test_export_brief_rejects_paths_outside_repo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    with pytest.raises(ValueError, match="within the repository"):
        export_brief(
            company="acmeai.example",
            output_format="markdown",
            output_path="../pulse-outside.md",
            mode="mock",
        )


def test_export_supplied_brief_does_not_require_live_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    exported = export_brief(
        brief={
            "company": "StaticCo",
            "domain": "static.example",
            "phase": "unclear",
            "confidence_score": 20,
            "signal_quality": "low",
            "phase_evidence": "Static evidence.",
            "gap_analysis": "Static gap.",
            "founder_alignment": "",
            "entry_point": "Static entry.",
        },
        output_format="markdown",
        mode="live",
    )

    assert exported["mode"] == "render"
    assert "StaticCo Pulse Brief" in exported["content"]


def test_phase_classification_uses_mock_signals(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    acme = classify_company_phase("Acme AI")["classification"]
    guardrail = classify_company_phase("guardrailsystems.example")["classification"]

    assert acme["phase"] == "gtm_expansion"
    assert acme["confidence"] >= 80
    assert guardrail["phase"] == "enterprise_expansion"
    assert guardrail["signal_quality"] in {"medium", "high"}


@pytest.mark.asyncio
async def test_mcp_server_exposes_expected_tools() -> None:
    registered = await mcp.list_tools()

    assert {tool.name for tool in registered} == EXPECTED_TOOLS
