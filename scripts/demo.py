from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pulse.tools import (
    PROJECT_ROOT,
    compare_cohort_jobs,
    export_brief,
    generate_cohort_brief,
    generate_company_brief,
    get_cohort,
)

DEFAULT_OUTPUT_DIR = PROJECT_ROOT / "pulse/examples"


def run_demo(write_examples: bool = True, output_dir: Path = DEFAULT_OUTPUT_DIR) -> dict[str, Any]:
    output_dir = _safe_output_dir(output_dir)
    trace = [
        "[pulse] -> get_cohort("
        'funding_stage=["Series A", "Series B"], category="AI infrastructure")',
        "[pulse] -> compare_cohort_jobs(companies=5)",
        "[pulse] -> classify_company_phase(each company)",
        "[pulse] -> generate_company_brief(top 2)",
        "[pulse] -> generate_cohort_brief(cohort)",
    ]
    cohort = get_cohort(funding_stage=["Series A", "Series B"], limit=5, mode="mock")
    domains = [company["domain"] for company in cohort["companies"]]
    jobs = compare_cohort_jobs(companies=domains, mode="mock")
    company_briefs = [
        generate_company_brief(domain, mode="mock")["brief"] for domain in domains[:2]
    ]
    cohort_brief = generate_cohort_brief(companies=domains, mode="mock")["brief"]

    outputs = {
        "reasoning_trace": trace,
        "cohort": cohort,
        "job_comparison": jobs,
        "cohort_brief": cohort_brief,
        "company_briefs": company_briefs,
    }

    if write_examples:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "mock_demo_outputs.json").write_text(
            json.dumps(outputs, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        export_brief(
            brief=cohort_brief,
            output_format="markdown",
            output_path=str(output_dir / "mock_cohort_brief.md"),
            mode="mock",
        )
        for brief in company_briefs:
            filename = f"{brief['domain'].replace('.', '_')}_brief.md"
            export_brief(
                brief=brief,
                output_format="markdown",
                output_path=str(output_dir / filename),
                mode="mock",
            )

    return outputs


def _safe_output_dir(output_dir: Path) -> Path:
    path = output_dir.expanduser()
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    resolved = path.resolve()
    if not resolved.is_relative_to(PROJECT_ROOT):
        raise ValueError("output directory must stay within the repository directory")
    return resolved


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Pulse mock-mode demo.")
    parser.add_argument(
        "--no-write",
        action="store_true",
        help="Print demo summary without writing files under pulse/examples.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for generated example artifacts.",
    )
    args = parser.parse_args()

    outputs = run_demo(write_examples=not args.no_write, output_dir=Path(args.output_dir))
    for step in outputs["reasoning_trace"]:
        print(step, file=sys.stderr)
    phase_distribution = outputs["cohort_brief"]["phase_distribution"]
    top_shifts = outputs["cohort_brief"]["top_phase_shifts"]

    print("Pulse mock demo complete")
    print(f"Companies: {outputs['cohort']['count']}")
    print(f"Phase distribution: {phase_distribution}")
    print("Top phase shifts:")
    for item in top_shifts:
        confidence = item.get("confidence_score", item.get("confidence"))
        print(f"- {item['company']}: {item['phase']} ({confidence})")
    if not args.no_write:
        print(f"Example artifacts written to {args.output_dir}")


if __name__ == "__main__":
    main()
