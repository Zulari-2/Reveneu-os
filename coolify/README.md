# Coolify deployment blueprints

Operations blueprint for the approved v3 architecture (`docs/REDESIGN_BRIEF_V3.md`, Decision 5).
Every service below is open source and deployed through Coolify on Hetzner-class VPS;
software licensing cost is zero. Start with `SERVICES.md`, then follow `DEPLOY.md`
phase by phase.

| File | Purpose |
|------|---------|
| `SERVICES.md` | Fleet blueprint: every service with plane, license and pilot sizing; non-negotiable rules; deployment order per phase; sizing by stage |
| `DEPLOY.md` | Step-by-step deployment manual from a blank VPS through all four phases, plus backups/restore drills and day-2 operations |
| `docker-compose.blueprint.yml` | Reference compose for the platform core (PostgreSQL 16 + pgvector, Valkey, LiteLLM, Reacher, n8n, Uptime Kuma, NocoDB, Cal.com, Grafana, Prometheus) — pin every tag to an exact released version before production; Warmbly installs via its own official installer |
| `.env.example` | Placeholder-only environment template matching the compose variable names. Generate real secrets with `openssl rand -hex 32`; NEVER commit real secrets |

## The three non-negotiable rules (details in `SERVICES.md`)

1. **n8n is internal-only** — tenants never get a domain, credentials or access.
   This boundary keeps the n8n Sustainable Use License free and valid (brief ch. 3).
2. **AGPL services (Cal.com, NocoDB, Reacher backend, Grafana) are used over the
   network only** — never relicensed or distributed as part of a packaged offering.
3. **Warmbly keeps its own control-plane Postgres and Redis** inside its compose
   stack, separate from the platform database.

## Tenant-facing surfaces

Warmbly UI (`mail.<domain>`) and Cal.com booking pages (`book.<domain>`) are the only
tenant-facing surfaces; NocoDB data views follow in phase 4. Everything else — n8n,
LiteLLM, Reacher, Postgres, Valkey, the Coolify panel — is operator-only, behind the
VPN where marked.
