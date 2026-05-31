# Repository Guidelines

## Project Structure & Module Organization

This repository currently contains `pulse_mcp_build_brief.md`, the source brief for building Pulse: a Python/FastMCP MCP server for cohort-level company intelligence on top of Crustdata. Treat that brief as the product and architecture source of truth until implementation files exist.

When scaffolding the project, follow the proposed structure from the brief:

- `pulse/` for package code such as `server.py`, `crustdata.py`, `models.py`, `formatters.py`, and `phase.py`.
- `pulse/fixtures/` for mock-mode JSON data.
- `pulse/examples/` for sample tool outputs and generated briefs.
- `tests/` for pytest coverage.
- `docs/` for Crustdata context, API assumptions, and product notes.
- `scripts/` for local demos and utility commands.

## Build, Test, and Development Commands

No runnable package is present yet. Once scaffolded, keep commands simple and document them in `README.md`.

Expected commands:

- `python -m pytest` runs the test suite.
- `python scripts/demo.py` exercises mock-mode outputs without API keys.
- `python -m pulse.server` starts the MCP server if the package exposes a module entry point.

Mock mode must work without `CRUSTDATA_API_TOKEN`. Live mode may use `CRUSTDATA_API_TOKEN` when present.

## Coding Style & Naming Conventions

Use Python with typed, small modules. Prefer Pydantic models or dataclasses for stable tool contracts, HTTPX for live Crustdata requests, and deterministic helpers for phase classification. Use `snake_case` for files, functions, fixtures, and MCP tool names, for example `get_company_snapshot` and `classify_company_phase`.

Keep tool outputs JSON-compatible and Claude-readable. Separate raw API/client behavior from formatting and classification logic.

## Testing Guidelines

Use pytest. Add tests alongside each implemented behavior:

- `test_client_mock.py` for fixture-backed client behavior.
- `test_formatters.py` for response shaping.
- `test_phase.py` for deterministic classification heuristics.
- `test_tools.py` for MCP tool contracts.
- `test_demo_outputs.py` for stable demo artifacts.

Cover missing or thin data, mock/live selection, and expected tool registration.

## Commit & Pull Request Guidelines

This directory has no Git history, so use conventional, imperative commit messages such as `Add mock Crustdata client` or `Implement phase classifier tests`.

Pull requests should include a short summary, test results, linked issue or prompt context when available, and screenshots only if UI or rendered documentation changes.

## Agent-Specific Instructions

Use `pulse_mcp_build_brief.md` before making product or architecture decisions. For web research, use the gstack `/browse` skill. Verify current Crustdata docs before live-mode API work, and do not rely on older endpoint examples unless confirmed current.
