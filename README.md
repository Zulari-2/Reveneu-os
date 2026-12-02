# Revenue OS

AI revenue infrastructure by Apex Revenue. Multi-tenant B2B outbound sales platform: scrape and qualify leads, write personalized outreach, respond to replies, book meetings, run meeting intelligence. Open-source services do the heavy lifting; n8n is strictly an internal operations tool.

This repository is the handoff package and the shared memory for every AI agent building Revenue OS. It contains:

- `STATE.md` - live project status: done, in progress, next tasks, open decisions. Every agent reads this first and updates it at session end.
- `BUILD_LOG.md` - append-only work history per agent and session.
- `docs/AGENT_PROTOCOL.md` - the rules every agent follows (claiming work, evidence, conflict handling, prohibited actions).
- `docs/REDESIGN_BRIEF_V3.md` - **the approved v3 redesign** (human-approved 2026-12-03): the hybrid architecture that won a 200-trial tournament, the licensing analysis, the migration map for the current 17 workflows, the cost model, and the 4-phase / 8-week roadmap with exit gates.
- `docs/PATTERNS.md` - the 12 mandatory engineering patterns for everything built from now on (suppression gate, dry-run default, deterministic ICP scoring, RLS multi-tenancy, compliance red lines).
- `coolify/` - deployment blueprints for the whole platform: service fleet with sizing (`SERVICES.md`), step-by-step manual (`DEPLOY.md`), reference compose, `.env.example`.
- `scripts/tournament.py` + `scripts/tournament_results.json` - the reproducible architecture tournament evidence (200 trials, seed 42).
- `workflows/` - the legacy n8n exports (13 JSONs), kept as reference behavior during the migration; their disposition is documented in `workflows/README.md` and brief Chapter 6.
- `docs/WORKFLOW_ANALYSIS.md`, `docs/REDESIGN_BRIEF.md` (v2), `docs/INSTANCE_NOTES.md` - historical analysis; v2 is superseded by the v3 brief.

## Current state in one paragraph

The pipeline works as a single-tenant prototype: Apify and Relevance AI source leads, Google Sheets is the database, Perplexity/Apileague/TrustPilot research each lead, OpenAI/Groq/Gemini agents write and score emails, Gmail sends them, and calendar agents book meetings. It is structurally unable to serve many customers: Sheets as a database, one Gmail sender with no warmup or enforced suppression, sequence logic duplicated across three workflows, and an n8n license that forbids offering n8n to tenants as a service.

## The approved v3 architecture (2026-12-03)

A hybrid that won a 200-trial Monte Carlo tournament against five alternatives (final score 7.17 vs 6.82 for the runner-up; 90% head-to-head win rate):

- **Warmbly** (Apache 2.0) is the delivery engine: warmup pool, per-mailbox caps, suppression, unified reply inbox with triage. This deletes the hardest 60% of the legacy n8n workload.
- **PostgreSQL 16 + pgvector + row-level security** is the single data plane for thousands of tenants.
- **LiteLLM** is the AI gateway: fallback, per-tenant budgets, spend tracking.
- **n8n stays internal-only** (webhook fan-out, Cal.com booking flows, nightly reports) — tenants never touch it, which keeps the free Sustainable Use License valid.
- **Coolify** operates everything on cheap Hetzner-class VPS: ~EUR 61/month pilot, ~EUR 20 per tenant at any scale.

## How to use this repo with an AI agent

1. Start with `STATE.md`, then `docs/AGENT_PROTOCOL.md`. The protocol is mandatory for every session.
2. Use `docs/REDESIGN_BRIEF_V3.md` for the approved target architecture and the migration map. `docs/PATTERNS.md` is binding for every line of new code.
3. Follow `coolify/DEPLOY.md` phase by phase when standing up infrastructure; respect the exposure rules (n8n gets no public domain).
4. Treat `workflows/` as reference behavior, not as the foundation. Retire each export only after its replacement passes the exit criteria in brief Chapter 8.
5. Reproduce the architecture decision with `python3 scripts/tournament.py` (deterministic, seed 42).
