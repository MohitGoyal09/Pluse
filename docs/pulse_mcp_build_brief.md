# Pulse MCP Build Brief

This document is meant to be handed directly to a Codex CLI agent inside an IDE. It contains the product context, Crustdata context, competitor context, architecture, tool design, implementation plan, and acceptance criteria needed to start building without reading the original chat.

## 1. Project Summary

Build **Pulse**, an MCP server that gives Claude cohort-level company intelligence tools on top of Crustdata.

One-line pitch:

> Pulse lets Claude compare companies, read hiring and headcount patterns as organizational signals, classify what phase a company is entering, and produce actionable company intelligence briefs.

The important distinction:

- Crustdata's native MCP/API surface gives Claude strong company/person/job/web lookup tools.
- Pulse should give Claude higher-level **cohort analysis** tools.
- Claude remains the agent and reasoning engine.
- Pulse exposes structured tools that make Crustdata data easier for Claude to reason over.

Do not build a normal web app first. Do not build a backend that calls Anthropic as the primary agent loop. The target form factor is MCP-native: Claude Code, Claude Desktop, or Cursor calls Pulse tools.

## 2. Why This Project Exists

Crustdata is hiring Applied AI engineers to help customers build specialized AI agents on top of Crustdata plus Claude.

The hiring post emphasizes:

- software is no longer only deterministic
- software does not need to be accessed only through a browser
- the role involves defining and building a new category of software
- the role involves helping customers build specialized AI agents on Crustdata plus Claude
- candidates should reach out with a working version of something built on Crustdata

Pulse is designed to demonstrate exactly that.

It is not a generic dashboard. It is a Claude-native agent tool layer that turns Crustdata's raw business data into organizational intelligence.

## 3. What Crustdata Is

Crustdata is a real-time B2B data layer for AI agents. It exposes APIs and MCP tools for company data, people data, jobs, posts, web search, enrichment, and change monitoring.

Mental model:

> Google is built for humans clicking links. Crustdata is trying to become the structured data interface AI agents use to understand companies, people, and business events on the live web.

Crustdata product areas:

- Company Search
- Company Identify
- Company Enrichment
- Company Autocomplete
- Person Search
- Person Enrichment
- Person Autocomplete
- Jobs Search
- Web Search
- Web Fetch
- Social/posts tools
- Watcher/webhook tools
- Full company and people datasets
- MCP server for Claude and other MCP clients

Crustdata buyer/use-case areas:

- AI SDR and GTM automation
- sales intelligence
- recruiting intelligence
- VC and PE deal sourcing
- customer success champion tracking
- competitor monitoring
- market research
- internal data enrichment workflows
- AI agent infrastructure

## 4. Market Context

Crustdata sits across several overlapping markets.

### B2B data providers

Adjacent or competing vendors:

- ZoomInfo
- Clearbit
- People Data Labs
- Proxycurl
- Coresignal
- Apollo
- Bright Data
- Scrapin

Traditional value:

- find companies
- enrich accounts
- find people
- get contact/profile data
- fill CRMs

Crustdata's sharper positioning:

- real-time data
- agent-ready APIs
- MCP access
- live web/search/fetch tools
- watcher/webhook workflows
- multiple business data sources unified for AI agents

### Sales and GTM intelligence

Crustdata can support:

- buying signal detection
- account prioritization
- decision-maker discovery
- personalized outreach
- pipeline enrichment
- live account monitoring

### Recruiting intelligence

Crustdata can support:

- candidate search
- career movement tracking
- company hiring trend analysis
- talent mapping
- recruiting outreach

### VC and investment sourcing

Crustdata can support:

- founder discovery
- stealth company detection
- hiring/funding/news/post signals
- thesis-driven company search
- investment memo generation

### Agent infrastructure

This is the most important framing.

Crustdata is trying to be the way AI agents interface with business information on the internet. The old workflow was human search plus manual analysis. The new workflow is agent search plus structured data plus reasoning plus action.

## 5. Competitor Artifact: Signal-Driven SDR Agent

A public competitor project built for the same Crustdata hiring prompt takes a focused
signal-driven SDR angle.

Its one-line idea:

> A signal-driven AI SDR agent built on Crustdata + Claude, packaged as an MCP server.

The project watches for buying signals:

- new VP of Sales
- funding round
- sales hiring surge

Then Claude:

- researches the account
- finds the decision maker
- explains why now matters
- drafts personalized outbound

Competitor strengths:

- MCP-native
- no separate web app
- mock mode works without Crustdata keys
- can flip to live mode with a token
- signal diffing over a stored snapshot
- clear reasoning trace
- tests
- polished README
- narrow enough to demo well

Key insight:

> Crustdata's moat is not just data access; it is freshness and change detection.

Limitations:

- it is mostly one workflow: AI SDR buying signals
- it is narrow in customer surface
- it does not deeply support cross-company cohort analysis
- it does not fully demonstrate broader forward-deployed customer workflow design
- some live API shapes appear simplified or best-effort and should be verified against current Crustdata docs
- watcher schema is partly inferred

## 6. Pulse Differentiation

Do not clone a signal-driven SDR workflow.

That workflow asks:

> Is this company showing buying intent right now?

Pulse asks:

> What is this company trying to become, and what does that imply?

The competitor pattern is an SDR signal agent.

Pulse is a cohort-level organizational intelligence layer for Claude.

Pulse should analyze:

- current headcount shape
- hiring mix by function
- job title semantics
- funding stage
- web traffic or external attention
- founder/exec public posts
- recent web/news context
- cross-company comparisons

Pulse outputs:

- company phase
- gap analysis
- founder alignment
- trajectory
- entry point
- confidence score
- signal quality
- evidence

This can help multiple customer types:

- Sales: which companies are entering GTM expansion?
- VC: which companies are becoming enterprise-ready or category leaders?
- Recruiting: which teams are scaling functions and need talent?
- Partnerships: who is expanding into a compatible direction?
- Market research: how is a cohort evolving?

## 7. Core Product Insight

The intelligence is in the gap between:

1. what the company currently is, and
2. what the company is hiring/building toward.

Examples:

- Engineering headcount flat but sales hiring exploding: GTM expansion.
- Research hiring up but sales flat: still product/research phase.
- Web traffic up but PM/ops hiring flat: productization or operational gap.
- Founder posting research themes while company hires enterprise sales: possible narrative-to-GTM transition.
- Headcount growth plus new customer-facing roles: scaling from product-market fit to revenue motion.

Pulse gives Claude tools to detect and explain these patterns.

## 8. Current Crustdata API Notes

Use current Crustdata docs as the source of truth before implementation.

Known current API areas from docs:

- `POST /company/search`
- `POST /company/identify`
- `POST /company/enrich`
- `POST /company/search/autocomplete`
- `POST /person/search`
- `POST /person/enrich`
- `POST /person/search/autocomplete`
- `POST /job/search`
- `POST /web/search/live`
- `POST /web/enrich/live`

Headers:

- `authorization: Bearer YOUR_API_KEY`
- `content-type: application/json`
- `x-api-version: 2025-11-01`

Important warning:

Some older examples online use endpoints like `/screener/screen/`, `/screener/company`, or `/data/web-search/v2/`. Do not assume these are current. If using them, verify with the latest docs first. Prefer the current docs endpoints above.

Source docs to check before live mode:

- https://docs.crustdata.com/llms.txt
- https://docs.crustdata.com/openapi-specs/2025-11-01/introduction.md
- https://docs.crustdata.com/company-docs/search/introduction.md
- https://docs.crustdata.com/company-docs/enrichment/introduction.md
- https://docs.crustdata.com/person-docs/search/introduction.md
- https://docs.crustdata.com/job-docs/search/introduction.md
- https://docs.crustdata.com/web-docs/search/introduction.md
- https://docs.crustdata.com/general/mcp.md

## 9. Product Form Factor

Build Pulse as an MCP server.

Claude is the agent. Pulse exposes tools.

Recommended stack:

- Python
- FastMCP
- Pydantic or dataclasses for typed models
- HTTPX for live API calls
- local fixtures for mock mode
- pytest for tests
- Markdown docs

Do not require a Crustdata API key to demo. Mock mode should be default.

Live mode:

- if `CRUSTDATA_API_TOKEN` is set, hit the live Crustdata API
- otherwise serve realistic fixture data

No Anthropic API key should be needed for core MCP usage because Claude Code/Desktop/Cursor is already the reasoning agent.

## 10. Proposed Repository Structure

```text
pulse/
├── pulse/
│   ├── __init__.py
│   ├── server.py             # FastMCP server and tool definitions
│   ├── crustdata.py          # mock/live Crustdata client
│   ├── models.py             # typed contracts for snapshots, cohorts, briefs
│   ├── formatters.py         # turn raw API responses into Claude-readable objects
│   ├── phase.py              # deterministic phase heuristics and evidence assembly
│   ├── fixtures/
│   │   ├── companies.json
│   │   ├── company_snapshots.json
│   │   ├── jobs.json
│   │   ├── people.json
│   │   ├── posts.json
│   │   └── web_mentions.json
│   └── examples/
│       ├── ai_infra_cohort_brief.md
│       ├── acme_company_brief.json
│       └── cohort_comparison.json
├── tests/
│   ├── test_client_mock.py
│   ├── test_formatters.py
│   ├── test_phase.py
│   ├── test_tools.py
│   └── test_demo_outputs.py
├── docs/
│   ├── crustdata_context.md
│   ├── competitor_context.md
│   ├── product_thesis.md
│   └── live_api_assumptions.md
├── scripts/
│   └── demo.py
├── .mcp.json
├── .env.example
├── README.md
├── requirements.txt
└── pytest.ini
```

## 11. MCP Tools To Implement

### Tool 1: `get_cohort`

Purpose:

Find a batch of companies matching ICP-like criteria.

Signature:

```python
def get_cohort(
    funding_stages: list[str] | None = None,
    headcount_min: int | None = None,
    headcount_max: int | None = None,
    category: str | None = None,
    country: str | None = None,
    limit: int = 10,
) -> list[dict]:
    ...
```

Returns:

```json
[
  {
    "company_name": "Acme AI",
    "domain": "acmeai.com",
    "crustdata_company_id": 123,
    "industry": "AI infrastructure",
    "headcount": 142,
    "funding_stage": "Series A",
    "country": "USA"
  }
]
```

Mock mode:

- filter fixture companies locally

Live mode:

- map inputs to `POST /company/search` filters
- request only needed fields

### Tool 2: `get_company_snapshot`

Purpose:

Return a Claude-readable organizational snapshot for one company.

Signature:

```python
def get_company_snapshot(domain: str) -> dict:
    ...
```

Returns:

```json
{
  "company": {
    "name": "Acme AI",
    "domain": "acmeai.com",
    "description": "Enterprise AI infra platform",
    "industry": "AI infrastructure",
    "funding_stage": "Series A",
    "headcount": 142
  },
  "team_shape": {
    "engineering_pct": 58,
    "sales_pct": 9,
    "product_pct": 5,
    "research_pct": 14
  },
  "growth": {
    "headcount_6mo_pct": 18,
    "engineering_6mo_pct": 4,
    "sales_6mo_pct": 52
  },
  "jobs": {
    "total_open_roles": 16,
    "sales_open_roles": 7,
    "engineering_open_roles": 4,
    "research_open_roles": 2,
    "product_open_roles": 0,
    "sample_titles": [
      "Enterprise Account Executive",
      "Sales Engineer",
      "ML Inference Engineer"
    ]
  },
  "external_signals": {
    "web_traffic_mom_pct": 31,
    "recent_mentions": []
  },
  "people_signals": {
    "founders": [],
    "exec_posts": []
  }
}
```

Implementation:

- combine company enrichment, job search, optional person/founder/post/web data
- shape data for Claude, not for UI
- include evidence and raw counts
- avoid overlong payloads

### Tool 3: `compare_cohort_jobs`

Purpose:

Compare hiring mix across multiple companies.

Signature:

```python
def compare_cohort_jobs(domains: list[str]) -> list[dict]:
    ...
```

Returns sorted table:

```json
[
  {
    "company_name": "Acme AI",
    "domain": "acmeai.com",
    "phase_hint": "gtm_expansion",
    "sales_open_roles": 7,
    "engineering_open_roles": 4,
    "research_open_roles": 2,
    "product_open_roles": 0,
    "sales_to_engineering_open_role_ratio": 1.75,
    "notable_titles": ["Enterprise Account Executive", "Sales Engineer"]
  }
]
```

This is a key differentiator from Crustdata's native MCP and SDR signal tools. It gives Claude cross-company context.

### Tool 4: `classify_company_phase`

Purpose:

Return deterministic phase classification plus evidence.

Signature:

```python
def classify_company_phase(domain: str) -> dict:
    ...
```

Potential phases:

- `research_building`
- `product_building`
- `gtm_expansion`
- `enterprise_expansion`
- `operationalizing`
- `international_expansion`
- `unclear`

Output:

```json
{
  "company_name": "Acme AI",
  "domain": "acmeai.com",
  "phase": "gtm_expansion",
  "confidence": 78,
  "evidence": [
    "Sales roles are 44% of open roles",
    "Sales headcount grew 52% in 6 months",
    "Engineering growth is flat at 4%",
    "Recent posts emphasize enterprise customers"
  ],
  "counter_evidence": [
    "Research roles still open, suggesting product depth is still active"
  ],
  "signal_quality": "high"
}
```

Important:

- This tool should not pretend to be perfectly intelligent.
- It should produce a strong evidence bundle for Claude to reason over.
- Prefer transparent heuristics over magical scoring.

### Tool 5: `generate_company_brief`

Purpose:

Generate a structured company intelligence brief object using snapshot plus phase evidence.

Signature:

```python
def generate_company_brief(domain: str) -> dict:
    ...
```

Output:

```json
{
  "company": "Acme AI",
  "domain": "acmeai.com",
  "phase": "gtm_expansion",
  "phase_evidence": "...",
  "gap_analysis": "...",
  "founder_alignment": "...",
  "trajectory": "...",
  "entry_point": "...",
  "confidence_score": 78,
  "signal_quality": "high",
  "evidence": []
}
```

Question:

- Should this tool itself synthesize prose, or only return structured evidence for Claude to synthesize?

Recommendation:

- In mock/demo mode, the tool can return a pre-rendered brief to prove output quality.
- In real MCP usage, prefer returning structured evidence and let Claude write the final narrative.

### Tool 6: `generate_cohort_brief`

Purpose:

Produce a cohort-level comparison.

Signature:

```python
def generate_cohort_brief(domains: list[str]) -> dict:
    ...
```

Output:

```json
{
  "cohort": "Series A/B AI infrastructure companies",
  "companies_analyzed": 5,
  "phase_distribution": {
    "gtm_expansion": 2,
    "product_building": 2,
    "research_building": 1
  },
  "top_phase_shifts": [],
  "most_interesting_companies": [],
  "cross_company_pattern": "The cohort is splitting between product-depth hiring and GTM scale-up."
}
```

### Tool 7: `export_brief`

Purpose:

Export a brief as Markdown, JSON, or Slack-style payload.

Signature:

```python
def export_brief(domain: str, format: str = "markdown") -> dict:
    ...
```

Formats:

- `markdown`
- `json`
- `slack`

This helps the artifact feel practically useful.

## 12. Claude Usage Flow

Example user prompt in Claude Code:

```text
Use Pulse to find 5 Series A/B AI infrastructure companies in the US.
Compare their hiring patterns and tell me which are moving from product-building into GTM expansion.
For the top 2, produce an organizational intelligence brief and the best entry point for a vendor, investor, or recruiter.
```

Expected Claude tool sequence:

1. `get_cohort(funding_stages=["Series A", "Series B"], category="AI infrastructure", country="USA", limit=5)`
2. `get_company_snapshot(domain)` for each company
3. `compare_cohort_jobs(domains=[...])`
4. `classify_company_phase(domain)` for top candidates
5. `generate_company_brief(domain)` for top candidates
6. Claude writes final answer using evidence from tools

## 13. Example Output Brief

```json
{
  "company": "Acme AI",
  "domain": "acmeai.com",
  "phase": "gtm_expansion",
  "phase_evidence": "Sales roles now represent 44% of all open jobs, sales headcount grew 52% over six months, and engineering growth is nearly flat at 4%. This suggests the company is shifting from product buildout to revenue scaling.",
  "gap_analysis": "The company has no product management openings despite heavy enterprise sales hiring. This suggests a product-sales alignment gap may emerge as AEs bring more customer requirements into the roadmap.",
  "founder_alignment": "Founder posts are still research-heavy, while hiring patterns show enterprise GTM expansion. This may indicate the company is using research credibility to support enterprise sales, or that leadership narrative has not caught up to the operating phase.",
  "trajectory": "Likely moving from founder-led technical selling toward repeatable enterprise GTM over the next 6-12 months.",
  "entry_point": "Help the company translate technical differentiation into enterprise buying criteria. Relevant for sales tooling, product marketing, technical sales enablement, recruiting, or investment diligence.",
  "confidence_score": 78,
  "signal_quality": "high"
}
```

## 14. Fixture Design

Mock data is critical. The demo must work without keys.

Create at least 5 fictional but realistic companies:

1. Acme AI: GTM expansion
2. VectorLake: research/product building
3. GuardRail Systems: enterprise expansion
4. InferenceStack: operationalizing
5. ModelForge: unclear/mixed signals

Each should include:

- company profile
- funding stage
- headcount
- department breakdown
- recent growth metrics
- job listings
- founder/exec posts
- web mentions

The fixture set should be deliberately designed so Pulse can show meaningful contrast across the cohort.

## 15. Phase Classification Heuristics

Keep the first version simple and testable.

Example rules:

### GTM expansion

Signals:

- sales roles are high share of open roles
- sales headcount growth exceeds engineering growth
- recent funding
- roles like AE, SDR, RevOps, Sales Engineer

### Product building

Signals:

- engineering/product roles dominate
- low sales hiring
- founder posts about product, architecture, or roadmap
- early funding stage

### Research building

Signals:

- research/ML roles dominate
- job titles mention research scientist, evals, foundation models, inference, benchmarks
- low GTM hiring

### Enterprise expansion

Signals:

- roles mention solutions engineer, customer success, enterprise AE, security/compliance, implementation
- web mentions include enterprise customers or partnerships

### Operationalizing

Signals:

- roles mention operations, finance, legal, people, infrastructure, reliability, support
- headcount already larger
- hiring becomes less product-heavy

### Unclear

Signals:

- thin data
- contradictory signals
- low confidence

## 16. Tests To Add

Minimum tests:

- mock mode works without `CRUSTDATA_API_TOKEN`
- live mode client builds current-docs-style requests
- `get_cohort` filters fixtures correctly
- `get_company_snapshot` returns expected shape
- `compare_cohort_jobs` sorts and calculates ratios correctly
- `classify_company_phase` returns expected phase for each fixture company
- `generate_company_brief` includes evidence and confidence score
- MCP server exposes expected tools
- JSON outputs are serializable

Do not overbuild. Tests should encode product decisions and data contracts.

## 17. README Requirements

The README should be written for Crustdata reviewers.

Must include:

- one-line pitch
- why this exists
- how it differs from signal-driven SDR tools
- quickstart under 60 seconds
- mock mode explanation
- Claude Code MCP setup
- example Claude prompt
- example output
- live mode instructions
- test command

Suggested README opener:

```text
# Pulse

Pulse is an MCP server that gives Claude cohort-level company intelligence tools on top of Crustdata.

Crustdata's native tools are excellent for searching and enriching companies, people, jobs, and web context. Pulse adds the layer Claude needs for multi-company reasoning: cohort selection, hiring-mix comparison, phase classification, organizational gap detection, and structured intelligence briefs.
```

## 18. Outreach Positioning

Suggested outreach:

```text
Hey Crustdata team,

I built Pulse, a Claude-native MCP server that turns Crustdata company/job/people/web data into cohort-level company intelligence.

Instead of building another AI SDR agent, I focused on a layer your customers will repeatedly need: tools that let Claude compare a cohort of companies, read hiring patterns as organizational signals, classify what phase each company is entering, and generate actionable briefs.

Example prompt:
"Find 5 Series A/B AI infrastructure companies in the US. Compare their hiring patterns and tell me which are moving from product-building into GTM expansion."

Pulse returns structured snapshots, cross-company hiring comparisons, phase classifications, and evidence-backed briefs.

Repo:
Demo:
Example output:
```

## 19. Build Phases

### Phase 0: Repo bootstrap

Create Python package, requirements, pytest config, README skeleton, `.mcp.json`, `.env.example`.

Exit criteria:

- `python -m pytest` runs
- `python -m pulse.server --demo` or `python scripts/demo.py` can run placeholder output

### Phase 1: Models and fixtures

Create typed models and realistic fixtures for 5 companies.

Exit criteria:

- fixture loader works
- each company has snapshot/jobs/posts/web data

### Phase 2: Crustdata client

Implement mock/live toggle.

Exit criteria:

- no token -> fixtures
- token -> builds live requests with current Crustdata headers
- live request construction covered by tests, even if not executed

### Phase 3: Formatter layer

Convert raw fixture/API-ish responses into Claude-readable snapshots.

Exit criteria:

- `get_company_snapshot` returns stable schema
- tests cover missing/thin data

### Phase 4: Cohort and comparison tools

Implement `get_cohort` and `compare_cohort_jobs`.

Exit criteria:

- demo can compare 5 companies
- ratios and phase hints are correct

### Phase 5: Phase classification

Implement deterministic phase heuristics.

Exit criteria:

- each fixture company classifies as intended
- evidence and counter-evidence included

### Phase 6: Brief generation and export

Implement `generate_company_brief`, `generate_cohort_brief`, and `export_brief`.

Exit criteria:

- saved example outputs exist
- JSON and Markdown export work

### Phase 7: MCP server

Expose tools via FastMCP.

Exit criteria:

- Claude Code can connect via `.mcp.json`
- tools have strong descriptions
- tool calls return clean JSON-compatible dicts

### Phase 8: Polish and application packaging

Write final README, docs, example outputs, and outreach message.

Exit criteria:

- reviewer can understand and run in under 2 minutes
- tests pass
- README differentiates from signal-driven SDR tools clearly

## 20. Non-Goals

Do not build:

- a full CRM
- a generic dashboard
- an SDR signal-tool clone
- a broad agent framework
- a LangChain/CrewAI multi-agent system
- a complex database-backed product
- a browser-first app as the main artifact

Do build:

- a small, sharp MCP server
- realistic fixtures
- reliable tool outputs
- good docs
- a demo that clearly shows cohort-level reasoning

## 21. Acceptance Criteria

The project is successful if:

- it runs without API keys in mock mode
- it exposes MCP tools Claude can call
- it clearly uses Crustdata concepts
- it differentiates from signal-driven SDR tools
- it supports cohort-level analysis
- it produces a convincing company intelligence brief
- it includes tests
- it has current-docs-aware API scaffolding
- it has a polished README and example output

## 22. Final Strategic Guidance

Pulse should feel like a Crustdata customer solution, not a portfolio toy.

The user reviewing it should think:

> This person understands that Crustdata is not just a lookup API. They understand how fresh company, job, person, and web data becomes agentic business intelligence.

The core demo should stay simple:

1. pick a cohort
2. compare hiring patterns
3. classify company phase
4. produce evidence-backed briefs
5. export useful output

That is enough.

## 23. Start Command For Codex CLI Agent

Give the next agent this instruction:

```text
Read /Users/mohit/pulse_mcp_build_brief.md fully. Then create a new repo/package for Pulse in the current workspace. Build the MCP-native mock-mode MVP first: fixtures, models, mock client, cohort tools, phase classifier, brief generator, tests, README, and .mcp.json. Do not require Crustdata or Anthropic keys for the first demo. Use current Crustdata docs endpoint names in live-mode scaffolding and clearly mark live API assumptions.
```
