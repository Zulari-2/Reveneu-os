# STATE

The live status of the Revenue OS build. Every agent reads this first and updates it at session end. Last updated: 2026-12-02 (Orchestrator session).

## Current phase

Phase 0 (repair the pipeline). Gate: one lead flows end to end, 20 consecutive green executions.

## Operating model

Orchestrator: the agent that has read docs/ORCHESTRATOR.md this session. Work runs in parallel lanes (see docs/ORCHESTRATOR.md lane map). Claim a lane by writing your agent name under "In progress" and committing. Read docs/PROJECT_INSTRUCTIONS.md for the full rules.

## Done

- 2026-12-02: Handoff repo created. README, docs/WORKFLOW_ANALYSIS.md, docs/REDESIGN_BRIEF.md, docs/INSTANCE_NOTES.md published.
- 2026-12-02: All 17 production workflows exported to workflows/. Four stored base64-encoded (.json.b64, decode instructions in workflows/README.md).
- 2026-12-02: n8n instance defect log documented (If-node bug, merge starvation, Data Table shapes, MCP toggle).
- 2026-12-02: Agent operating system live: AGENT_PROTOCOL, STATE, BUILD_LOG, PROJECT_INSTRUCTIONS, ORCHESTRATOR lane map.

## In progress (lanes)

| Lane | Task | Owner | Status |
|---|---|---|---|
| A | Pipeline repair on live n8n instance (Phase 0) | unassigned | not started |
| B | infra/: docker-compose + setup scripts (n8n queue mode, Postgres 16, Valkey, backups) | unassigned | not started |
| C | db/: Postgres schema + RLS migrations | unassigned | not started |
| D | workflows-src/: sequence engine v1 (one parameterized workflow replaces Email_1/2/3) | unassigned | blocked by C draft |
| E | gate/: compliance gate module + tests | unassigned | blocked by C draft |
| F | .github/ + docs/adr/: CI scaffold (lint, workflow validation) | unassigned | not started |

## Next tasks (priority order)

1. Human (tonight): create Hetzner account + one CX23 VPS. Answer MTA decision (self-hosted only vs SES fallback allowed).
2. Lane A: repair sequence pipeline using Code-node branching and chained merges (docs/INSTANCE_NOTES.md). Gate: 20 green runs.
3. Lanes B, C, F: build in parallel, no dependencies between them.
4. Lanes D, E: start when lane C commits a schema draft.

## Open decisions (human must answer)

1. MTA strategy: pure self-hosted Postal, or Amazon SES fallback allowed if phase 3 inbox placement stalls below 40 percent. Blocks all sending infrastructure.
2. VPS account creation and billing (Hetzner CX23 EUR 5.99 recommended). Human action.
3. Domain registrar and first 5 sending domains for phase 3. Human action, needed by week 9.

## Infrastructure

- n8n production instance: echo010-revenue-os.hf.space (MCP-connected, 17 workflows available in MCP).
- GitHub repo: this repository, owner Zulari-2.
- VPS: none yet.
- Postgres: none yet.

## Known environment constraints for agents

- The Vibe n8n connector can read and author workflows on the connected instance; per-workflow "Available in MCP" must be enabled in the n8n UI.
- Vibe agents cannot SSH into a VPS. Infra is delivered as scripts in the repo; the human pastes commands at setup, deploys run via GitHub Actions afterwards.
- Four workflow exports push to GitHub only in base64 form (see workflows/README.md).
