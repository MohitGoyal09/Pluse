# Reviewer Response

```text
Hey Crustdata team,

I built Pulse, a Claude-native MCP server that turns Crustdata-style company, jobs, people,
and web data into cohort-level company intelligence.

A signal-triggered SDR path is useful, but I took a different wedge: tools that let Claude
compare a cohort of companies, read hiring mix as an organizational signal, classify what
operating phase each company is entering, and produce evidence-backed briefs.

Example prompt:
"Find 5 Series A/B AI infrastructure companies in the US. Compare their hiring patterns and
tell me which are moving from product-building into GTM expansion."

Pulse returns:
- normalized company snapshots
- cross-company hiring comparisons
- deterministic phase classifications
- confidence and counter-evidence
- structured company and cohort briefs

The repo runs without keys in mock mode, includes saved example outputs, and exposes the MVP
through FastMCP for Claude Code / Desktop / Cursor.
```
