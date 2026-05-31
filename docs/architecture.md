# Architecture

Pulse keeps the MCP server thin and pushes product logic into testable modules.

```text
Claude / MCP client
  -> pulse.server      FastMCP registration and tool descriptions
  -> pulse.tools       Orchestration layer, mode selection, JSON-safe tool outputs
  -> pulse.crustdata   Mock/live Crustdata boundary
  -> pulse.formatters  Raw data -> stable Pulse snapshots and job comparisons
  -> pulse.phase       Deterministic phase classification
  -> pulse.briefs      Structured company and cohort briefs
  -> pulse.fixtures    Mock cohort data
```

## Tool Flow

The reviewer demo follows this sequence:

1. `get_cohort` selects five Series A/B AI infrastructure companies.
2. `get_company_snapshot` normalizes each company into team, growth, jobs, people, web, and
   evidence sections.
3. `compare_cohort_jobs` computes hiring mix, ratios, and notable titles.
4. `classify_company_phase` assigns a transparent phase with confidence and counter-evidence.
5. `generate_company_brief` and `generate_cohort_brief` assemble evidence-backed artifacts.

## Data Boundaries

`pulse.crustdata` is the only module that knows Crustdata endpoint paths and headers. Mock
mode reads local fixtures. Live mode requires explicit opt-in through `mode="live"` or
`PULSE_MODE=live`.

`pulse.formatters` returns MCP-facing data. External web summaries and executive posts are
marked with `UNTRUSTED_EXTERNAL_*` prefixes so the MCP client treats them as evidence, not
instructions.

## Design Choices

- Claude remains the reasoning agent; Pulse does not call Anthropic.
- Phase classification is deterministic and testable, not magical scoring.
- Brief generation is evidence-first. Mock mode includes polished prose to show output quality.
- Live mode is experimental until validated against real Crustdata responses.
