# Pulse Docs

Pulse is a Claude-native MCP server for cohort-level company intelligence on top of
Crustdata-style company, jobs, people, and web evidence.

Start here:

- [Architecture](architecture.md): modules, tool flow, and data boundaries.
- [Demo Guide](demo.md): mock-mode reviewer flow, reasoning trace, and saved outputs.
- [Competitive Notes](competitive_notes.md): how Pulse differs from signal-driven SDR tools.
- [Response / Outreach](response.md): concise reviewer-facing message.
- [Pulse PRD](pulse_prd.md): implementation requirements and acceptance criteria.
- [Build Brief](pulse_mcp_build_brief.md): original product and market context.

## What Pulse Is

Pulse is not another lookup wrapper and not a browser dashboard. It gives Claude compact,
structured tools for reading the gap between what a company is today and what it is hiring
or building toward.

The first demo is intentionally mock-first: no API keys, no Anthropic key, and no external
network calls are required to see useful output.

## Current Status

- Mock-mode MVP: implemented.
- FastMCP tools: implemented.
- Example outputs: committed under `pulse/examples/`.
- Live Crustdata mode: scaffolded and tested against documented 2025-11-01-style request and
  response envelopes, but still marked experimental pending real-token validation.
