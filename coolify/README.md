# Coolify deployment blueprints

This directory is the operations blueprint for the v3 architecture approved in
`docs/REDESIGN_BRIEF_V3.md` (Decision 5). It contains the deployment manual
(this file) and `.env.example`. Everything runs on Coolify (Apache 2.0) on
Hetzner-class VPS instances. Software licensing cost is zero: every component
is Apache 2.0, MIT, BSD or AGPL (AGPL components are used over the network
only, never redistributed).

## Service inventory

| Service | Role | Plane | License | Phase |
|---------|------|-------|---------|-------|
| PostgreSQL 16 (+ pgvector) | Single source of truth, RLS multi-tenancy | Data | PostgreSQL | 1 |
| Valkey | Queues, cache, rate-limit counters | Data | BSD-3 | 1 |
| LiteLLM | AI gateway: fallback, budgets, rate limits, spend tracking | Intelligence | MIT | 1 |
| n8n | Internal operations orchestrator ONLY — tenants never touch it | Orchestration | SUL (free for internal use) | 1 |
| Warmbly | Delivery engine: warmup pool, campaigns, caps, suppression, inbox triage | Delivery | Apache 2.0 | 2 |
| Reacher | Email verification gate before sequence entry | Data | AGPL-3.0 (backend) / MIT (core lib) | 2 |
| Crawl4AI (+ Playwright) | Public-web research scraping; no LinkedIn | Intelligence | Apache 2.0 | 3 |
| Cal.com | Self-hosted meeting scheduling | Product | AGPL-3.0 | 4 |
| NocoDB | Tenant data views / operator CRM views | Product | AGPL-3.0 | 4 |
| Uptime Kuma | Service health monitoring | Operations | MIT | 1 |
| Grafana + Prometheus | Metrics: queue depth, bounce rates, LLM spend per tenant | Operations | AGPL-3.0 / Apache 2.0 | 4 |

## Prerequisites

1. One VPS for the pilot: 2 vCPU / 4 GB RAM (Hetzner CX-class, ~EUR 6-26/month
   depending on stage; see the cost model in Chapter 7 of the brief). Ubuntu
   24.04 LTS.
2. Install Coolify on the VPS with the official one-line installer, then
   **put the Coolify panel behind a VPN or firewall allow-list** — the panel
   is the keys to the fleet and is never exposed publicly.
3. Enable automatic TLS through the built-in Traefik proxy for every service
   that gets a public hostname (Warmbly UI, Cal.com, NocoDB). Data-plane and
   orchestration services (Postgres, Valkey, n8n, Reacher, LiteLLM) listen on
   the Coolify private network or localhost only.
4. Copy `.env.example` into Coolify's environment settings (or per-service
   environment blocks) and fill in the real values. Never commit real
   secrets; the repo carries only `.env.example`.

## Deployment order (matches the roadmap in Chapter 8)

### Phase 1 — Foundation (weeks 1-2)

1. **PostgreSQL 16** via the Coolify one-click service. Enable the `pgvector`
   extension on init (one-time SQL: `CREATE EXTENSION IF NOT EXISTS vector;`).
   RLS policies are delivered by `db/` migrations (Lane C); every platform
   table carries `tenant_id` with an RLS policy.
2. **Valkey** via the Coolify one-click service. Keep it on the private
   network; set a max-memory policy (`allkeys-lru` for cache keys).
3. **LiteLLM** from its Docker image. Configure the primary + fallback model
   list, per-tenant budgets and rate limits in its config. Point `LITELLM_MASTER_KEY`
   at a strong secret; platform services call the gateway, tenants never do.
4. **n8n**: redeploy as an internal-only instance. No public hostname (bind to
   the Coolify internal network or protect with an auth proxy). Concurrency
   zero, and obey the instance rules in `docs/INSTANCE_NOTES.md` (no If/Switch
   branching, chained two-input merges, Postgres memory tables). Run exactly
   one internal flow end-to-end as the phase-1 exit gate.
5. **Uptime Kuma**: add monitors for every service above.

Exit gate: all services green in Uptime Kuma; one n8n internal flow runs
end-to-end.

### Phase 2 — Engine (weeks 3-4)

6. **Warmbly** self-hosted via its Docker Compose deployment (control plane:
   API, consumer, its own Postgres, Redis-compatible store, event bus;
   execution plane: Go workers that scale horizontally). Verify health with
   the included `make doctor` check and the `warmblyctl` CLI. Connect the
   first tenant's mailboxes and start warmup immediately — warmup takes two
   weeks of wall-clock time and gates everything downstream.
7. **Reacher** from its Docker image, on the private network. Wire it as the
   verification gate: no lead enters a Warmbly sequence until Reacher accepts
   the address. Import the existing suppression list into Warmbly.

Exit gate: mailboxes warm for 2 weeks; a test campaign delivers with zero
spam-folder placement.

### Phase 3 — Intelligence (weeks 5-6)

8. **Crawl4AI** (+ Playwright) as a worker service for public-web research.
   LinkedIn is never scraped — compliance red line (Decision 3).
9. ICP scoring is deterministic SQL in the platform Postgres (six dimensions:
   industry fit, company size, hiring signals, tech-stack match, trigger
   events, geography) — no extra service to deploy.
10. The drafting service calls LiteLLM with JSON-schema-constrained output,
    `dry_run` defaults to true, and the first send to any new lead requires
    human approval.

Exit gate: 100 leads researched, scored, drafted, approved and sent through
Warmbly.

### Phase 4 — Productization (weeks 7-8)

11. **Cal.com** self-hosted: booking pages per tenant; webhooks feed n8n
    meeting flows.
12. **NocoDB** against the platform Postgres for tenant data views.
13. **Grafana + Prometheus**: queue depth, bounce rates, LLM spend per tenant.
14. Warmbly REST API integration for tenant provisioning; runbook written;
    backup/restore drill completed.

Exit gate: a second tenant onboarded end-to-end in under one day without
engineering help.

## Networking and exposure rules

| Publicly exposed (Traefik TLS) | Internal only |
|--------------------------------|---------------|
| Warmbly UI (tenant-facing) | n8n, Postgres (platform), Postgres (Warmbly), Valkey |
| Cal.com (booking pages) | Reacher, LiteLLM, Crawl4AI |
| NocoDB (data views) | Grafana (operator-only, VPN) |
| | Coolify panel (VPN only) |

Tenants interact with Warmbly, Cal.com and NocoDB — never with n8n. This is
the boundary that keeps the n8n Sustainable Use License valid (Decision 1 and
Chapter 3 of the brief).

## Backups and operations

- Coolify-managed volume snapshots plus Postgres logical dumps (`pg_dump`) on
  a schedule; **restore-tested monthly** — a backup that has never been
  restored is not a backup.
- Warmbly: run `make doctor` after every upgrade; pin the Warmbly version in
  Coolify and read the changelog before bumping (Apache 2.0 is irrevocable
  for existing versions, so upgrades are deliberate, not automatic).
- Amazon SES remains configured as overflow fallback only (Decision 2).
- Fleet growth beyond one VPS: use Coolify's multi-server mode; Warmbly Go
  workers scale horizontally by design.
