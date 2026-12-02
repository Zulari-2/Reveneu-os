# STATE

The live status of the Revenue OS build. Every agent reads this first and updates it at session end. Last updated: 2026-12-03 (redesign session, branch `redesign-v3`).

## Current phase

**v3 architecture approved — migration planning done, execution pending PR merge.** The v3 redesign (`docs/REDESIGN_BRIEF_V3.md`, all 5 decisions human-approved 2026-12-03) replaces the old 7-phase plan with a 4-phase / 8-week roadmap (brief Chapter 8). The legacy pipeline keeps running until the Warmbly engine proves itself in v3 phase 2; no existing sequence is stopped during migration.

## Operating model

Orchestrator: the agent that has read docs/ORCHESTRATOR.md this session. Work runs in parallel lanes (see docs/ORCHESTRATOR.md lane map). Claim a lane by writing your agent name under "In progress" and committing. Read docs/PROJECT_INSTRUCTIONS.md for the full rules. NOTE: the lane map predates the v3 approval — v3 phases (brief ch. 8) and `coolify/DEPLOY.md` now define the work order.

## Done

- 2026-12-02: Handoff repo created. README, docs/WORKFLOW_ANALYSIS.md, docs/REDESIGN_BRIEF.md, docs/INSTANCE_NOTES.md published.
- 2026-12-02: All 17 production workflows exported to workflows/. Four stored base64-encoded (.json.b64).
- 2026-12-02: n8n instance defect log documented (If-node bug, merge starvation, Data Table shapes, MCP toggle).
- 2026-12-02: Agent operating system live: AGENT_PROTOCOL, STATE, BUILD_LOG, PROJECT_INSTRUCTIONS, ORCHESTRATOR lane map.
- 2026-12-03: Deep research round + first-principles value-chain decomposition + 200-trial Monte Carlo architecture tournament (6 architectures, 8 weighted criteria, 5 failure modes, seed 42). Winner: hybrid Design F (Warmbly + Postgres/RLS + LiteLLM + internal-only n8n + Coolify), final score 7.17, 90% head-to-head win rate.
- 2026-12-03: `docs/REDESIGN_BRIEF_V3.md` and `docs/PATTERNS.md` (12 mandatory patterns) published; **all 5 decisions human-approved — recorded in BUILD_LOG**.
- 2026-12-03: Branch `redesign-v3` carries the approved repository update: `coolify/` blueprints (SERVICES.md, DEPLOY.md, docker-compose.blueprint.yml, README index, .env.example), `scripts/tournament.py` + `scripts/tournament_results.json` (reproducible evidence), the 4 damaged `.b64` exports retired, both READMEs updated. Pull request open for human merge.

## In progress (lanes)

| Lane | Task | Owner | Status |
|---|---|---|---|
| PR | Merge `redesign-v3` PR (human action) | human | awaiting merge |
| A | Legacy pipeline repair on live n8n instance (keep sequences alive during migration) | unassigned | de-scoped: repair only what is needed to keep sending; do not invest in the legacy design |
| B | v3 Phase 1: Coolify + Postgres 16/pgvector/RLS + Valkey + LiteLLM + internal n8n + Uptime Kuma (`coolify/DEPLOY.md` §3) | unassigned | starts on PR merge |
| C | db/: Postgres schema + RLS migrations (`docs/PATTERNS.md` P9) | unassigned | starts on PR merge |
| D | v3 Phase 2: Warmbly self-hosted, mailboxes warming, Reacher gate, suppression import (`coolify/DEPLOY.md` §4) | unassigned | blocked by B |
| E | v3 Phase 3: Crawl4AI research + SQL scoring + LiteLLM drafting (`coolify/DEPLOY.md` §5) | unassigned | blocked by D exit criteria |
| F | .github/ CI scaffold (lint, workflow validation) | unassigned | starts on PR merge |

## Next tasks (priority order)

1. Human: merge the `redesign-v3` pull request. Then start mailbox warmup early — it takes 2 wall-clock weeks and gates v3 phase 2.
2. Lane B: v3 Phase 1 foundation per `coolify/DEPLOY.md` §3. Exit: all services green in Uptime Kuma; one internal n8n flow end-to-end.
3. Lane C: schema + RLS draft. Lanes B and C run in parallel.
4. Lane D: Warmbly engine + Reacher gate. Exit: 2 weeks warm; test campaign with zero spam-folder placement.
5. Legacy repair (lane A) shrinks to keeping current sends alive until domain-by-domain cutover.

## Open decisions (human must answer)

1. ~~MTA strategy~~ — RESOLVED by approved Decision 2: tenants connect their own Google/M365 mailboxes (warmed in the Warmbly pool); Amazon SES is overflow fallback only. No platform-owned MTA on port 25.
2. VPS account creation and billing (Hetzner CX-class, ~EUR 26/month for the pilot per brief ch. 7). Human action.
3. Domain registrar and first 5 sending domains for the warmup pool. Human action, needed before v3 phase 2 mailbox connect.

## Infrastructure

- n8n production instance: echo010-revenue-os.hf.space (MCP-connected; 13 legacy workflows remain, 4 damaged exports retired on this branch).
- GitHub repo: this repository, owner Zulari-2. Approved v3 work on branch `redesign-v3` (PR open).
- VPS: none yet.
- Postgres: none yet.

## Known environment constraints for agents

- The Vibe n8n connector can read and author workflows on the connected instance; per-workflow "Available in MCP" must be enabled in the n8n UI.
- Vibe agents cannot SSH into a VPS. Infra is delivered as blueprints in `coolify/`; the human pastes commands at setup, deploys run via Coolify/GitHub afterwards.
- All new n8n flows are INTERNAL ONLY (Sustainable Use License): tenants never receive a domain, credentials or access to n8n (`docs/REDESIGN_BRIEF_V3.md` ch. 3, `docs/PATTERNS.md` P1).
- Instance rules from `docs/INSTANCE_NOTES.md` carry over to all internal n8n flows (no If/Switch branching, chained two-input merges, Postgres memory tables, concurrency zero).
