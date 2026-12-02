# Revenue OS — Service Blueprint (Coolify)

Deployment blueprint for the approved v3 architecture (`docs/REDESIGN_BRIEF_V3.md`). Every service below is open source and deployed through Coolify as a standard Docker application or database. Environment values: `coolify/.env.example`. Step-by-step: `coolify/DEPLOY.md`.

## Fleet overview

| # | Service | Plane | License | Pilot sizing | Purpose |
|---|---------|-------|---------|--------------|---------|
| 1 | PostgreSQL 16 + pgvector | Data | PostgreSQL License | 1 vCPU / 1 GB | Single source of truth; RLS tenant isolation |
| 2 | Valkey | Data | BSD-3 | 0.25 vCPU / 256 MB | Platform queues, cache, rate-limit counters |
| 3 | Reacher | Intelligence | Backend AGPL / core MIT | 0.5 vCPU / 512 MB | Email verification gate before sequence entry |
| 4 | LiteLLM | Intelligence | MIT | 0.5 vCPU / 512 MB | AI gateway: fallback, per-tenant budgets, spend tracking |
| 5 | Warmbly | Delivery | Apache 2.0 | 1 vCPU / 1 GB | Sending engine: warmup pool, caps, spacing, suppression, triage |
| 6 | n8n | Orchestration | Sustainable Use License (internal only) | 0.5 vCPU / 1 GB | Internal ops glue; tenants never touch it |
| 7 | Cal.com | Delivery | AGPL | 0.5 vCPU / 512 MB | Tenant booking pages (phase 4) |
| 8 | NocoDB | Data | AGPL | 0.5 vCPU / 512 MB | Tenant data views over the platform Postgres (phase 4) |
| 9 | Uptime Kuma | Operations | MIT | 0.25 vCPU / 128 MB | Uptime monitoring and alerting |
| 10 | Grafana + Prometheus | Operations | AGPL (Grafana) | 0.5 vCPU / 512 MB | Queue depth, bounce rates, LLM spend per tenant (phase 4) |

Phase-1 subset (Postgres, Valkey, LiteLLM, n8n, Uptime Kuma, Coolify itself) fits the initial one 2vCPU/4GB VPS (`REDESIGN_BRIEF_V3.md` §8). The full fleet from phase 2 onward runs on a single CX32-class VPS first, then splits via Coolify multi-server mode.

## Non-negotiable rules

1. **n8n is internal-only** (Sustainable Use License compliance, brief §3). It never gets a tenant-facing domain, tenants never receive credentials, and access goes through basic auth plus VPN/IP allowlist.
2. **AGPL services (Cal.com, NocoDB, Reacher backend, Grafana) are used over the network only** — never relicensed or distributed as part of a packaged offering (brief §7). Counsel review before any packaged distribution.
3. **Warmbly ships its own control-plane Postgres and Redis inside its compose stack.** They stay separate from the platform Postgres and Valkey. Never point Warmbly at the platform database.
4. **The Coolify panel sits behind a VPN** (brief §9, Coolify risk row).

## Service details

### 1. PostgreSQL 16 (platform DB)
- Deploy as a Coolify PostgreSQL database. After first start: `CREATE EXTENSION IF NOT EXISTS vector;`
- Every platform table carries `tenant_id` with an RLS policy (`docs/PATTERNS.md` P9).
- Holds leads, scores, drafts, events, idempotency keys. Not Warmbly's control store (see rule 3).
- Backups: Coolify scheduled daily dump, 30-day retention, restore-tested monthly (`DEPLOY.md` §7).

### 2. Valkey
- Platform queues, caching, and rate-limit counters for platform services.
- Separate from Warmbly's internal Redis (rule 3).

### 3. Reacher
- Self-hosted email verification API. Every lead is verified before entering any sequence (`docs/PATTERNS.md` P3 — the suppression/verification gap found in the legacy pipeline closes here).
- Batch verification results stored in the platform Postgres.

### 4. LiteLLM
- Single AI gateway for all LLM calls. Services and n8n talk to LiteLLM; nothing calls providers directly.
- Virtual keys per tenant, monthly budget caps, spend tracking, primary/backup model fallback (brief §5.3).

### 5. Warmbly (delivery engine)
- Deploy from the upstream Docker Compose (control plane: backend API, consumer, Postgres, Redis, event bus; execution plane: Go workers that send and sync mail).
- First scale lever: add worker containers when queues back up (workers scale horizontally by design).
- Health check after deploy: `make doctor`. Operations CLI: `warmblyctl`.
- n8n integration via the official MIT-licensed n8n node and signed webhooks — no hand-rolled glue.
- Tenants connect their own Google/M365 mailboxes; the warmup pool warms them; SES remains an overflow fallback only (adopted Decision 2).

### 6. n8n (internal orchestration)
- Scope: Warmbly webhook fan-out (Slack, CRM sync), Cal.com booking → meeting preparation, nightly per-tenant reports, and the three surviving meeting workflows from the migration map.
- Authoring constraints from `docs/INSTANCE_NOTES.md` carry over (no If/Switch branching, chained two-input merges, Postgres memory tables, concurrency zero).

### 7. Cal.com (phase 4)
- Self-hosted booking; webhooks trigger n8n meeting-preparation flows.

### 8. NocoDB (phase 4)
- Read-mostly views over the platform Postgres so operators and tenants review SQL scores without SQL access (`docs/PATTERNS.md` P7).

### 9. Uptime Kuma
- HTTP(S) monitors for every service, TCP monitors for Postgres and Valkey. Alerts to the Slack webhook.

### 10. Grafana + Prometheus (phase 4)
- Exporters: Postgres, Valkey, Warmbly metrics, LiteLLM spend, n8n queue depth. Per-tenant dashboards.

### Crawl4AI workers (phase 3)
- Research scraping runs in worker containers with Playwright browser dependencies, deployed as Coolify apps. Not a long-running API — scale with queue depth.

## Deployment order by phase

- **Phase 1 (weeks 1–2):** Coolify → 1 Postgres → 2 Valkey → 4 LiteLLM → 6 n8n (internal) → 9 Uptime Kuma. Exit: all green in Uptime Kuma; one internal n8n flow end-to-end.
- **Phase 2 (weeks 3–4):** 5 Warmbly (start mailbox warmup immediately — wall-clock 2 weeks) → 3 Reacher → suppression import. Exit: first test campaign delivered, zero spam-folder placement.
- **Phase 3 (weeks 5–6):** Crawl4AI workers → SQL six-dimension scoring → drafting service via LiteLLM. Exit: 100 leads researched → scored → drafted → approved → sent.
- **Phase 4 (weeks 7–8):** 7 Cal.com → 8 NocoDB → 10 Grafana + provisioning via Warmbly REST API. Exit: second tenant onboarded in under a day.

## Sizing by stage (brief §7)

| Stage | VPS budget (EUR/mo) | Notes |
|---|---|---|
| Pilot (1–3 tenants) | 26 | Phase-1 subset on one small VPS |
| Early (10 tenants) | 75 | Second VPS or one larger box; Warmbly workers split out |
| Growth (50 tenants) | 260 | Coolify multi-server mode; Postgres on its own machine |
| Scale (200+) | 900 | Postgres read replicas; workers distributed |
