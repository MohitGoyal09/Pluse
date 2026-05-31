# Competitive Notes: Signal-Driven SDR Tools vs Pulse

Signal-driven SDR projects are strong Crustdata hiring artifacts when they are narrow,
demoable, and complete: mock mode works without keys, the README shows a vivid terminal
flow, saved example output is committed, tests encode product decisions, and the docs
explain architecture and rollout.

Pulse adopts that packaging discipline while choosing a different product wedge.

## Signal-Driven SDR Tools

These tools ask:

> Is this account showing buying intent right now?

Its center of gravity is event detection for AI SDR workflows:

- diff live data against a prior snapshot
- detect funding, exec changes, and hiring surges
- research one account
- identify a buyer
- draft outbound

## Pulse

Pulse asks:

> What is this company trying to become, and what does that imply across a cohort?

Its center of gravity is organizational intelligence:

- compare a cohort of companies
- read function-level hiring mix
- classify operating phase
- expose gaps and counter-evidence
- generate company and cohort briefs for sales, investing, recruiting, partnerships, and research

## What We Borrowed

- Zero-key mock demo.
- MCP-native positioning.
- Saved example outputs.
- A reasoning trace in the demo.
- A docs hub with architecture, demo, and reviewer-facing response material.
- Tests that encode product decisions, not only mechanics.

## What We Intentionally Did Not Copy

- SDR-only buying signal workflow.
- Polling loop and watcher webhook, because Pulse is not a trigger system yet.
- Personalized outbound drafting as the core artifact.

## Future Parity Candidates

Pulse could later add a cohort-monitoring mode:

- store prior cohort snapshots
- diff function-level hiring mix over time
- emit phase-shift signals once
- optionally integrate Crustdata Watcher webhooks

That should remain a second product layer after the cohort intelligence MVP is solid.
