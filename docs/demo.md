# Demo Guide

Run the mock demo:

```bash
uv run pulse-demo
```

If `uv` is unavailable on PATH in this shell, the local venv works too:

```bash
.venv/bin/python -m scripts.demo
```

The demo prints a short reasoning trace to stderr:

```text
[pulse] ▶ get_cohort(funding_stage=["Series A", "Series B"], category="AI infrastructure")
[pulse] ▶ compare_cohort_jobs(companies=5)
[pulse] ▶ classify_company_phase(each company)
[pulse] ▶ generate_company_brief(top 2)
[pulse] ▶ generate_cohort_brief(cohort)
```

It writes reviewer-facing artifacts under `pulse/examples/`:

- `mock_demo_outputs.json`
- `mock_cohort_brief.md`
- `acmeai_example_brief.md`
- `vectorlake_example_brief.md`

## Demo Prompt

```text
Find 5 Series A/B AI infrastructure companies in the US.
Compare their hiring patterns and tell me which are moving from product-building into GTM expansion.
For the top 2, produce an organizational intelligence brief and the best entry point for a vendor, investor, or recruiter.
```

## Expected Readout

The mock cohort intentionally splits across operating phases:

- Acme AI: GTM expansion
- VectorLake: research/product building
- GuardRail Systems: enterprise expansion
- InferenceStack: operationalizing
- ModelForge: unclear/mixed signals

This contrast is the point of Pulse: Claude receives structured evidence that helps it explain
why one company looks like a GTM scaler while another still looks like a technical builder.
