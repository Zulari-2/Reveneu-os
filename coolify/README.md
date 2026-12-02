# Coolify Deployment Manual — Revenue OS v3

Blueprints for running the approved v3 architecture (see `docs/REDESIGN_BRIEF_V3.md`) on Coolify. The manual follows the four-phase roadmap; **per `docs/AGENT_PROTOCOL.md` section 6, no production deployment happens without explicit human instruction for that phase** — the human runs or approves each step below.

## 0. Prerequisites

- One VPS, 2 vCPU / 4 GB minimum (Hetzner CX-class or equivalent), Ubuntu 24.04 LTS, SSH key access. The pilot fits one box; Coolify multi-server mode absorbs growth.
- A domain with DNS on Cloudflare (or similar) pointing an A record at the VPS.
- Panel access secured behind a VPN (Tailscale/Wireguard) — never expose the Coolify panel publicly.
- Firewall: allow only 22, 80, 443. **Port 25 is not needed** — Decision 2 uses tenant-owned mailboxes; Amazon SES is the overflow fallback only.

## 1. Install Coolify

```bash
curl -fsSL https://cdn.coollabs.io/coolify/install.sh | bash
```

Create the admin account, enable automatic (or weekly) self-updates, and confirm the built-in Traefik proxy issues TLS for the first service.

## 2. Phase 1 — Platform core (weeks 1–2)

Deploy as Coolify resources (one-click templates or the Docker Compose blueprint in `coolify/docker-compose.blueprint.yml`; pin every image tag before production):

| Service | Image (pin before prod) | Notes |
|---------|--------------------------|-------|
| Postgres 16 + pgvector | `pgvector/pgvector:pg16` | Platform data plane. Enable RLS per `docs/PATTERNS.md` pattern 9. Nightly `pg_dump` + Coolify backup, off-site copy (Restic/S3), monthly restore drill |
| Valkey | `valkey/valkey:8.1-alpine` | Queues, cache, rate-limit counters |
| LiteLLM | `ghcr.io/berriai/litellm:main-stable` | AI gateway: model fallback, per-tenant budgets, spend tracking |
| n8n (internal-only) | `docker.n8n.io/n8nio/n8n` | **No public domain.** Reachable via VPN only. Sustainable Use License: internal use |
| Uptime Kuma | `louislam/uptime-kuma:1` | Monitors: Postgres, Valkey, LiteLLM, n8n, Warmbly API, Cal.com, NocoDB, TLS expiry |
| Grafana + Prometheus | `grafana/grafana`, `prom/prometheus` | Queue depth, bounce rate, LLM spend per tenant |

Load every secret from `coolify/.env.example` into Coolify environment variables (generate with `openssl rand -hex 32`). Never commit real values.

**Phase 1 exit criteria:** all services green in Uptime Kuma; n8n runs one internal flow end-to-end.

## 3. Phase 2 — Warmbly engine (weeks 3–4)

Warmbly manages its own control-plane/worker stack; install it with its official one-command installer rather than mixing it into the platform compose file:

```bash
curl -fsSL https://warmbly.com/install.sh | sh
```

1. Point the installer at the Warmbly hostname (e.g. `outreach.<tenant-domain>`); it pulls images, schedules backups and reports health for backend, worker and tracking services.
2. Connect the first tenant's mailboxes (Google Workspace / Microsoft 365 / SMTP+IMAP). Verify SPF, DKIM and DMARC on each sending domain; configure the tracking domain.
3. Start warmup immediately — it runs ~2 weeks before the first campaign send (`docs/PATTERNS.md` pattern 3).
4. Import the existing suppression history (the `opted_out` workflow's sheet) into Warmbly suppression lists.
5. Wire the Reacher verification gate: addresses from the research pipeline are verified (`reacher` service from phase 1) before they may enter any sequence.
6. Health check: `warmblyctl status` and `make doctor` inside the backend image.

**Phase 2 exit criteria:** mailbox warm for 2 weeks; first test campaign delivered with zero spam-folder placement.

## 4. Phase 3 — Intelligence (weeks 5–6)

- Build the research worker container (Crawl4AI + Playwright, public web only, robots-compliant, **LinkedIn excluded**) and deploy it as a Coolify service; store results in the platform Postgres + pgvector.
- Create the six-dimension SQL scoring views (`docs/REDESIGN_BRIEF_V3.md` 5.3); review scores in NocoDB.
- Deploy the drafting flow through LiteLLM: JSON-schema-validated output, dry-run default, human approval queue on first contact.

**Phase 3 exit criteria:** first 100 leads researched, scored, drafted, approved and sent through Warmbly.

## 5. Phase 4 — Productization (weeks 7–8)

- Cal.com (Coolify one-click template or the compose blueprint) with per-tenant event types; n8n internal flows handle booking → preparation → reminders.
- NocoDB per-tenant views for lead/score/draft review; Grafana per-tenant dashboards.
- Tenant provisioning through the Warmbly REST API (official n8n node + Go SDK available).
- Runbook + backup/restore drill; onboard a second tenant end-to-end as the gate.

**Phase 4 exit criteria:** second tenant onboarded in under one day without engineering help.

## 6. Operational rules

- **Secrets** live only in Coolify env vars; issues and docs refer to them by name (e.g. `LITELLM_MASTER_KEY`), never values.
- **Updates:** Coolify panel weekly; pinned service images reviewed monthly; Warmbly updated per its release notes; changes staged on a second Coolify server or during a maintenance window.
- **Backups:** Postgres nightly dump + WAL, Warmbly scheduled backups (installer-managed), off-site copy, monthly restore drill with checklist in the runbook.
- **Incidents:** Uptime Kuma alerting to Slack via the internal n8n webhook; bounce/complaint spikes auto-throttle in Warmbly; suppression gate violations are treated as production incidents.
- **Compliance red lines** (`docs/PATTERNS.md` pattern 10) apply to every deployment change: LinkedIn never scraped, RFC 8058 unsubscribe honored, dry-run default on anything new.
