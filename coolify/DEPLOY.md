# Revenue OS — Deployment Manual (Coolify)

From a blank VPS to the running v3 platform. Read `coolify/SERVICES.md` first (fleet, rules, deployment order per phase). All services deploy through Coolify; agents never SSH into a VPS — the human pastes commands at setup time, day-2 operations happen through Coolify.

## 0. Prerequisites

- One VPS, phase 1: Hetzner CX22-class, 2 vCPU / 4 GB, Ubuntu 24.04 (~EUR 4–6/mo).
- A domain you control, with DNS access.
- SSH key auth to the VPS (password auth disabled).
- Decisions 1–5 of `docs/REDESIGN_BRIEF_V3.md` are approved (they are — 2026-12-03).

## 1. Install Coolify

1. Point a DNS A record `coolify.<domain>` at the VPS IP.
2. Run the official Coolify install script on the VPS (see the Coolify docs installation page — one command, installs Docker and the panel).
3. Open the panel, create the admin account, register the local server.
4. In Settings, set the base domain so Coolify can generate TLS certificates (Traefik, automatic HTTPS).

## 2. Security baseline (do this before exposing anything)

- Cloud firewall: allow only 80, 443, and SSH. Nothing else public.
- Coolify panel: restrict to VPN (WireGuard) or an IP allowlist.
- n8n gets an internal hostname (`n8n.internal.<domain>`), basic auth enabled, never linked from any tenant-facing page.
- Warmbly and Cal.com are the tenant-facing surfaces; everything else is operator-only.

## 3. Phase 1 — foundation (weeks 1–2)

Deploy in this order; each step must be green in Uptime Kuma before the next:

1. **PostgreSQL 16** (Coolify database resource). Set the credentials from `.env.example`, then run once via the Coolify terminal: `CREATE EXTENSION IF NOT EXISTS vector;`
2. **Valkey** (Coolify database resource or `valkey/valkey` image).
3. **LiteLLM** (Coolify app). Mount the config with virtual keys per tenant, budgets, and primary/fallback models. Check spend tracking works.
4. **n8n** (Coolify app, one-click template works). Set the encryption key, internal hostname, basic auth, webhook URL. Import one internal test flow and run it end-to-end.
5. **Uptime Kuma** (Coolify app). Add HTTP(S) monitors for every deployed service plus TCP monitors for Postgres and Valkey. Wire the Slack webhook.

**Exit criteria:** all services green in Uptime Kuma; one internal n8n flow runs end-to-end. Also in this phase: the repo cleanup already done on branch `redesign-v3` (retired `.b64` exports).

## 4. Phase 2 — engine (weeks 3–4)

1. **Warmbly**: deploy from the upstream Docker Compose. Keep its internal Postgres and Redis inside its own stack (rule 3 in `SERVICES.md`). Run `make doctor`.
2. **Connect the first tenant's mailboxes** (their own Google/M365 accounts — Decision 2) and **start warmup immediately**: warmup takes ~2 weeks of wall-clock time, so starting it now costs nothing and saves the schedule.
3. **Reacher**: deploy as a Coolify app; wire it as the verification gate — every lead must pass verification before entering any sequence.
4. **Import the suppression list** into Warmbly. In the legacy system the list existed but was never checked; from now on it is enforced by the engine.

**Exit criteria:** mailboxes warm for 2 weeks; a first test campaign delivered with zero spam-folder placement.

## 5. Phase 3 — intelligence (weeks 5–6)

1. **Crawl4AI workers**: Coolify apps with Playwright browser dependencies. Public web only — LinkedIn is never scraped (compliance red line, Decision 3).
2. **SQL six-dimension scoring** in the platform Postgres: industry fit, company size, hiring signals, tech-stack match, trigger events, geography. Auditable, zero marginal cost.
3. **Drafting service** via LiteLLM: JSON-schema-constrained output, dry-run mode as default, first send to any new lead requires human approval.

**Exit criteria:** 100 leads researched → scored → drafted → human-approved → sent through Warmbly.

## 6. Phase 4 — productization (weeks 7–8)

1. **Cal.com** self-hosted; booking webhooks trigger the n8n meeting-preparation flow.
2. **NocoDB** connected read-mostly to the platform Postgres through an RLS-respecting role.
3. **Grafana + Prometheus**: queue depth, bounce rates, LLM spend per tenant.
4. **Tenant provisioning** via the Warmbly REST API (a small script or n8n flow: create tenant → connect mailbox → apply caps → activate).
5. **Runbook + backup/restore drill** (below).

**Exit criteria:** second tenant onboarded end-to-end in under one day without engineering help.

## 7. Backups and restore drills

- Coolify scheduled backups: platform Postgres daily dump, 30-day retention. Warmbly's control DB and Cal.com DB get their own Coolify backup schedules.
- **Monthly restore drill:** restore the latest dump to a scratch database, verify row counts and that RLS policies still hold (a tenant-role query must never see another tenant's rows). An untested backup is not a backup.

## 8. Day-2 operations

- Uptime Kuma alerts → Slack webhook (all services).
- Warmbly: `make doctor` weekly; `warmblyctl` for routine ops.
- Apply Coolify updates promptly (brief §9 risk table); every service is a standard Docker image recoverable without Coolify if the panel dies.
- Scale levers in order: add Warmbly worker containers → bigger VPS → Coolify multi-server mode → Postgres read replicas.
