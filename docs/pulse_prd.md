# Pulse PRD

## Problem Statement

Claude can use Crustdata's native APIs and MCP tools to look up companies, people, jobs, and web context, but the raw data surface is still lookup-oriented. Users who want market, sales, recruiting, or investment intelligence need Claude to compare groups of companies, interpret hiring and headcount patterns, identify operating phase shifts, and return evidence-backed briefs.

Pulse solves the gap between raw Crustdata access and cohort-level organizational intelligence. It should let Claude answer questions like: "Which Series A/B AI infrastructure companies are moving from product buildout into GTM expansion?" without requiring the user to manually chain company search, enrichment, jobs search, web search, and heuristic analysis.

## Solution

Build Pulse as a Python/FastMCP server that exposes higher-level intelligence tools on top of Crustdata data. Claude remains the reasoning agent. Pulse provides deterministic, structured tools that gather and normalize evidence from Crustdata-style company, job, person, and web data.

The first implementation must run in mock mode without any API key. Live mode should be scaffolded against the current Crustdata API version `2025-11-01` and enabled when `CRUSTDATA_API_TOKEN` is present.

## Project Context and Positioning

Crustdata already provides native APIs and an MCP server for direct access to company, people, jobs, posts, watcher, and web data. Pulse should not compete with that surface by becoming another generic lookup wrapper.

Pulse's value is interpretation across a cohort. It turns raw signals into an operating read: company phase, hiring mix, growth trajectory, likely gaps, confidence, and evidence. This makes Pulse useful for sales intelligence, investment sourcing, recruiting, partnerships, and market research.

The project is also intentionally MCP-native. Do not build a web dashboard first. The primary user experience is a Claude prompt that triggers Pulse tools, receives compact evidence, and produces a final narrative answer.

## Source Context

Primary local context lives in `docs/pulse_mcp_build_brief.md`.

Current Crustdata docs checked for this PRD:

- API introduction: `https://docs.crustdata.com/openapi-specs/2025-11-01/introduction`
- Documentation index: `https://docs.crustdata.com/llms.txt`
- Company Search: `https://docs.crustdata.com/company-docs/search/introduction`
- Company Identify: `https://docs.crustdata.com/company-docs/identify/reference`
- Company Enrich: `https://docs.crustdata.com/company-docs/enrichment/introduction`
- Jobs Search: `https://docs.crustdata.com/job-docs/search/introduction`
- Person Search: `https://docs.crustdata.com/person-docs/search/introduction`
- Web Search: `https://docs.crustdata.com/web-docs/search/introduction`
- Web Fetch: `https://docs.crustdata.com/web-docs/fetch/introduction`
- Crustdata MCP: `https://docs.crustdata.com/general/mcp`

Important API facts:

- Base URL: `https://api.crustdata.com`.
- Required headers: `Authorization: Bearer <key>`, `content-type: application/json`, and `x-api-version: 2025-11-01`.
- Company and Person live endpoints may be plan-specific or enterprise-only.
- Prefer current endpoints over legacy `/screener/*` or `/data_lab/*` paths.
- Always request explicit `fields` for search/enrich calls to keep payloads small and predictable.

## User Stories

1. As a Claude user, I want to find a cohort of companies by category, funding stage, geography, and headcount, so that I can start an analysis from a relevant target list.
2. As a Claude user, I want each company normalized into a common snapshot, so that comparisons are not blocked by raw API shape differences.
3. As a sales strategist, I want to identify companies with rising GTM hiring, so that I can prioritize accounts entering revenue expansion.
4. As an investor, I want to compare hiring mix across a cohort, so that I can infer which companies are scaling research, product, enterprise sales, or operations.
5. As a recruiter, I want to see functional hiring gaps, so that I can identify teams likely to need specific talent.
6. As a market researcher, I want web and news signals included as supporting evidence, so that the analysis reflects external momentum.
7. As a Claude user without a Crustdata key, I want realistic mock data, so that I can demo the concept immediately.
8. As a developer, I want live API request construction tested without making real network calls, so that the integration stays current and safe.
9. As a reviewer, I want example briefs and JSON outputs, so that I can evaluate the product quickly.
10. As an MCP client user, I want clear tool descriptions and JSON-compatible responses, so that Claude can call tools reliably.

## Implementation Decisions

- Build a Python package named `pulse` under this repository.
- Use FastMCP for the server and tool registration.
- Use Pydantic models or dataclasses for durable contracts: company summary, company snapshot, job mix, phase classification, company brief, and cohort brief.
- Use HTTPX for live Crustdata calls.
- Keep mock mode as the default behavior when `CRUSTDATA_API_TOKEN` is unset.
- Store realistic fixtures under `pulse/fixtures/` for companies, snapshots, jobs, people/posts, and web mentions.
- Keep the Crustdata client as a deep module. Its external interface should expose business actions like `search_companies`, `identify_company`, `enrich_company`, `search_jobs`, `search_people`, `search_web`, and `fetch_web`, while hiding endpoint details and headers.
- Keep the formatter layer separate from the client. Formatters convert raw fixture/API-like responses into compact Claude-readable objects.
- Keep phase classification deterministic. It should return phase, confidence, evidence, counter-evidence, and signal quality.
- Generate briefs as structured evidence objects first. In mock/demo mode, include polished text fields to prove output quality; in live mode, prefer evidence that Claude can synthesize.

## API Mapping

Pulse should map tools to current Crustdata endpoints as follows:

- `get_cohort`: use `POST /company/search` with nested filters, explicit fields, sorting, pagination, and optional autocomplete-derived values.
- `get_company_snapshot`: use `POST /company/enrich` by domain or company ID with fields such as `basic_info`, `headcount`, `funding`, `taxonomy`, `locations`, `hiring`, `people`, `news`, and `web_traffic`.
- `compare_cohort_jobs`: use `POST /company/identify` when only a domain/name is known, then `POST /job/search` filtered by `company.basic_info.company_id`. Use aggregations or returned rows to compute category counts.
- `classify_company_phase`: consume normalized snapshots and job comparisons rather than calling APIs directly.
- `generate_company_brief`: consume snapshot, phase, web/news, and people signals.
- `generate_cohort_brief`: consume cohort search results, normalized snapshots, and phase classifications.
- Optional web evidence: use `POST /web/search/live` with explicit `sources` and `POST /web/enrich/live` for selected URLs.

## MCP Tools

The MVP should expose these tools:

- `get_cohort`
- `get_company_snapshot`
- `compare_cohort_jobs`
- `classify_company_phase`
- `generate_company_brief`
- `generate_cohort_brief`
- `export_brief`

Each tool must return JSON-compatible dictionaries or lists. Tool descriptions should explain when Claude should use the tool, what inputs are accepted, and what evidence the output contains.

## Expected Demo Flow

The reviewer should be able to run a local demo prompt like:

```text
Find 5 Series A/B AI infrastructure companies in the US.
Compare their hiring patterns and tell me which are moving from product-building into GTM expansion.
For the top 2, produce an organizational intelligence brief and the best entry point for a vendor, investor, or recruiter.
```

Expected tool sequence:

1. `get_cohort` selects fixture or live companies.
2. `get_company_snapshot` normalizes each company.
3. `compare_cohort_jobs` computes hiring mix and notable titles.
4. `classify_company_phase` assigns phase labels with evidence.
5. `generate_company_brief` or `generate_cohort_brief` returns a structured brief.
6. Claude writes the final answer from Pulse evidence.

## Phase Classification Requirements

Supported phase labels:

- `research_building`
- `product_building`
- `gtm_expansion`
- `enterprise_expansion`
- `operationalizing`
- `international_expansion`
- `unclear`

The classifier should consider:

- share of open roles by function
- relative growth of sales, engineering, research, product, and operations
- funding stage and headcount range
- job title semantics such as AE, SDR, Sales Engineer, Research Scientist, RevOps, Customer Success, Security, Compliance, Implementation, Reliability
- founder/executive posts when fixture or live data is available
- web/news mentions for enterprise customers, partnerships, launches, or hiring surges

The classifier must expose uncertainty. Thin or contradictory evidence should reduce confidence and produce `counter_evidence`.

## Fixture Requirements

Create at least five fictional but realistic companies:

- Acme AI: GTM expansion
- VectorLake: research/product building
- GuardRail Systems: enterprise expansion
- InferenceStack: operationalizing
- ModelForge: unclear or mixed signals

Each company should include profile data, funding stage, headcount, department mix, growth metrics, job listings, founder/exec posts, and web/news mentions. Fixtures should be deliberately contrastive so demos show meaningful cohort differences.

## Acceptance Criteria

- `python -m pytest` runs successfully.
- The MCP server starts locally.
- The demo works without `CRUSTDATA_API_TOKEN`.
- Mock mode returns realistic data for all MVP tools.
- Live mode request construction uses current endpoint paths and headers.
- `get_cohort` supports category, funding stage, country, headcount range, and limit.
- `get_company_snapshot` returns a stable normalized schema.
- `compare_cohort_jobs` computes role counts, ratios, and notable titles.
- `classify_company_phase` returns deterministic phase, confidence, evidence, counter-evidence, and signal quality.
- Example JSON and Markdown briefs are committed.
- README includes quickstart, mock mode, live mode, MCP setup, example prompt, and example output.

## Build Plan

1. Bootstrap package metadata, dependencies, `.mcp.json`, `.env.example`, README skeleton, and pytest config.
2. Add typed models and fixtures for the five-company demo cohort.
3. Implement the mock/live Crustdata client and request builders.
4. Implement formatters that produce stable snapshots from fixture/API-like data.
5. Implement cohort, snapshot, and job comparison tools.
6. Implement phase classification and brief generation.
7. Expose tools through FastMCP and add a demo script.
8. Polish README, example outputs, and live API assumptions.

## Testing Decisions

Use pytest and test external behavior rather than private implementation details.

Required test areas:

- Mock client behavior when no token is set.
- Live client request construction, including base URL, bearer auth, version header, endpoint paths, fields, filters, and pagination inputs.
- Fixture loading and validation.
- Formatter output schemas for snapshots, job comparisons, and briefs.
- Phase classifier behavior for each fixture company.
- Thin-data and contradictory-signal cases.
- MCP server exposes the expected tool names.
- All tool outputs are JSON serializable.

Network tests should not call live Crustdata by default. Any optional live smoke test must be explicitly gated by environment variables.

## Out of Scope

- Building a browser-first dashboard.
- Building a CRM or sales automation product.
- Building a LangChain, CrewAI, or multi-agent framework.
- Calling Anthropic from the Pulse server.
- Replacing Crustdata's native MCP server.
- Depending on a live Crustdata key for the demo.
- Using legacy `/screener/*` or `/data_lab/*` endpoints unless explicitly documented in migration-only tests.

## Further Notes

Pulse should be positioned as a Claude-native intelligence layer, not a generic API wrapper. The core product promise is the analysis of the gap between what a company is today and what it appears to be building toward. Crustdata supplies the company, people, jobs, and web evidence; Pulse normalizes and scores that evidence so Claude can produce credible, actionable company intelligence.

The first build should optimize for a strong reviewer demo: realistic fixtures, tight tool schemas, deterministic outputs, clear tests, and a README that can get a Crustdata reviewer from clone to insight in under two minutes.
