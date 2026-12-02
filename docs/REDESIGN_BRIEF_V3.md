# Revenue OS — Redesign Brief v3 (Approved)

> **Status:** APPROVED. All five decisions in Chapter 10 were confirmed by the human on 2026-12-03 (recorded in `BUILD_LOG.md`). This brief supersedes `docs/REDESIGN_BRIEF.md` (v2, kept for history). Execution of Decision 5 happens on branch `redesign-v3` via pull request.
>
> **Evidence pack:** the architecture tournament is reproducible — `python3 scripts/tournament.py`, results in `scripts/tournament_results.json`. All external facts below were re-verified against live sources on 2026-12-02/03.

---

## 0. Executive summary

This brief answers one question: what is the winning architecture for a Revenue OS that serves thousands of companies worldwide, runs on cheap VPS infrastructure managed through Coolify, keeps software licensing cost at zero, and actually delivers the promised value — booked meetings — rather than merely sending emails.

The winning design is a **hybrid**:

- **Warmbly** (Apache 2.0 open-source cold outreach and warmup platform) as the delivery engine;
- **PostgreSQL 16 with row-level security** as the tenant-isolated data plane;
- **LiteLLM** as the AI gateway;
- **n8n kept strictly as an internal operations orchestrator** — never exposed to tenants, which keeps the free Sustainable Use License valid;
- everything deployed and operated on **Coolify**.

This design won a 200-trial Monte Carlo tournament of six competing architectures with a 90% head-to-head win rate and a final score of 7.17 versus 6.82 for the next best option, while the current n8n-centered architecture scored effectively zero once license and deliverability failure modes were priced in.

Cost starts at roughly **EUR 61 per month** for a pilot of one to three tenants (~EUR 20 per tenant) and rises to about **EUR 3,900 per month at 200+ tenants** — at which point per-tenant revenue, not infrastructure, is the constraint. Migration completes in **four phases over roughly eight weeks** without stopping existing sequences.

## 1. Background, mandate and method

### 1.1 Why this document exists

The repository contains 17 n8n workflows implementing an AI SDR pipeline: lead scraping, research, RAG-grounded drafting, email sequences, reply handling, meeting scheduling and reminders. Prior analysis (`docs/WORKFLOW_ANALYSIS.md`) found the system functional as a prototype but structurally unable to serve many customers: Google Sheets used as a database, a single Gmail sender with no warmup or suppression enforcement, sequence logic duplicated across three workflows, single-tenant hardcoding, nine or more paid SaaS dependencies, and LinkedIn scraping that violates the platform's terms of service.

The mandate for this round was explicit: go deeper than the previous proposal. Apply first-principles thinking to the whole value chain; search the web exhaustively for the best open-source tool at every layer; decide freely between building from scratch, stitching open-source components with code, or keeping n8n at the center; and run hundreds of virtual trials until one design clearly wins. This document is the result.

### 1.2 Method: research, first principles, tournament

Three methods were combined.

**First**, a fresh round of web research (November–December 2026) covered the orchestration layer (n8n queue mode limits, Windmill, Temporal, Trigger.dev), email infrastructure (Postal, Stalwart, Amazon SES, warmup practice), the data layer (Twenty CRM, Reacher, Crawl4AI, Crawlee, Firecrawl), the AI layer (LiteLLM gateway patterns, structured outputs), licensing (n8n Sustainable Use License FAQ and community clarifications), hosting (Coolify production experiences), and the new generation of open-source AI SDR projects discovered during research: Sellbird (7.8k stars, AGPL-3.0), DeskcommCRM (5.6k, MIT), OpenOutreach (3.8k, Apache 2.0) and **Warmbly** (1.1k stars, 4,948 commits, Apache 2.0, github.com/warmbly/warmbly).

**Second**, the Revenue OS value chain was decomposed from first principles into eight functions a system must perform to convert strangers into meetings: discover, research, score, verify, draft, deliver, converse, and schedule. Each function was mapped to candidate open-source tools with explicit alternatives considered and rejected (Chapter 2).

**Third**, six complete architectures were defined and competed in a Monte Carlo tournament: 200 randomized trials per architecture, each scored on eight weighted criteria (value delivery 22%, license safety 16%, scale to thousands 14%, multi-tenancy 14%, cost at scale 12%, manageability 10%, failure isolation 7%, development speed 5%) minus expected damage from five modeled failure modes (tenant spikes, LLM hallucination, deliverability collapse, maintenance burden, license audit), with execution noise. The simulation script and full results are preserved in `scripts/tournament.py` and `scripts/tournament_results.json`.

## 2. First-principles decomposition of the value chain

Strip away every tool and vendor, and a Revenue OS does exactly eight things. Each has a different economics profile — some are commodities best adopted as open source, some are differentiators worth owning in code, and some are liabilities that should not be built at all. The winning architecture puts each function where it belongs.

| # | Function | Economics | Winning choice |
|---|----------|-----------|----------------|
| 1 | Discover companies matching ICP | Commodity; data sources are interchangeable | Crawl4AI + Playwright on the public web; OSM/business directories; **no LinkedIn** |
| 2 | Research signals (tech, hiring, news) | Commodity with curation value | Crawl4AI fetch → Postgres + pgvector storage |
| 3 | Score against ICP | Must be auditable; LLM scoring is expensive and opaque | Deterministic SQL scoring (six dimensions), reviewed in NocoDB |
| 4 | Verify email addresses | Commodity; bad data poisons everything downstream | Reacher, self-hosted, before any sequence entry |
| 5 | Draft personalized messages | Differentiator, but must be schema-constrained | LLM via LiteLLM gateway; JSON schema; dry-run default; human approval gate |
| 6 | Deliver (send, warmup, throttle, suppress) | The hardest problem; reputation lives here | Warmbly engine: warmup pool, per-mailbox caps, spacing, suppression, bounce webhooks |
| 7 | Converse (triage replies, answer, escalate) | Differentiator for reply quality; plumbing is commodity | Warmbly unified inbox + triage; n8n playbooks for escalation |
| 8 | Schedule meetings | Commodity; Cal.com is the open standard | Cal.com self-hosted; n8n handles booking webhooks |

Two conclusions fall out of this table. First, the differentiators (drafting quality, reply handling, ICP fit) are exactly where small amounts of custom code add value, while the two hardest plumbing problems — deliverability and multi-tenant data — should be delegated to mature open-source engines rather than rebuilt. Second, nothing in the chain requires a visual workflow editor at runtime; orchestration is a thin glue layer, which means n8n can shrink from *the system* to *a tool the operator uses*, with major licensing and stability benefits explained next.

## 3. The decisive constraint: n8n licensing

The single most important finding of this research round is legal, not technical. The free self-hosted n8n edition is governed by the **Sustainable Use License**. According to n8n's own license FAQ and community clarifications, you may use n8n internally in your own business and charge for services you build around it, but you may **not** offer n8n itself as a hosted service to customers — no SaaS resale, no white-labeling, no charging tenants to use your n8n instance. Multi-tenant embedding requires the paid Embed license.

This kills any architecture where tenants touch n8n directly — including the current repository's implicit direction and including the earlier "n8n queue mode with per-tenant workflows" pattern. The tournament priced this in as a license-audit failure mode with 95% probability for the n8n-centered design, and it is why that design's expected score collapses to zero.

**The rule for v3 is absolute: tenants never see n8n.** Tenants interact with Warmbly's web UI, Cal.com booking pages, NocoDB views and the operator's marketing site. n8n remains an internal operations tool — exactly what the Sustainable Use License permits for free.

## 4. The architecture tournament: 200 virtual trials

Six architectures competed:

- **A. n8n-center (current)** — n8n does scraping, LLM calls, sending, everything.
- **B. Code-first (all custom)** — build everything from scratch in Python/TypeScript.
- **C. Warmbly open-stack** — Warmbly at the core, no n8n at all.
- **D. Temporal + custom workers** — Temporal workflow engine with custom Python activities.
- **E. Windmill + scripts** — Windmill open-source automation with inline scripts.
- **F. Hybrid** — n8n for internal orchestration, Warmbly as engine, Coolify for operations, Postgres RLS for tenancy, LiteLLM for AI.

Each was scored on the eight criteria, then subjected to simulated failure events across 200 trials with randomized severity.

| Rank | Architecture | Final score (base) | Win rate | Dominant failure mode |
|------|--------------|--------------------|----------|------------------------|
| 1 | **F. Hybrid: n8n + Warmbly + Coolify** | **7.17 (8.59)** | **90%** | Mild maintenance burden only |
| 2 | C. Warmbly open-stack (no n8n) | 6.82 (8.32) | 10% | Loses n8n glue speed for integrations |
| 3 | D. Temporal + custom workers | 5.34 (7.43) | 1% | High complexity; deliverability unsolved |
| 4 | E. Windmill + scripts | 4.73 (7.13) | 0% | Deliverability unsolved; less mature ecosystem |
| 5 | B. Code-first (all custom) | 3.67 (6.56) | 0% | 12–18 months rebuild; maintenance burden 0.85/yr |
| 6 | A. n8n-center (current) | 0.00 (3.14) | 0% | License audit 95% + deliverability collapse 80% |

The result is robust, not marginal. Design F beats the second-place pure open-stack because n8n, used internally and legally, is simply the fastest way to wire webhooks, Slack notifications, CRM syncs and Cal.com triggers — the 10–15% of glue that would otherwise be custom code in design C. It beats Temporal and Windmill because neither solves the two problems that actually kill AI SDR products: email deliverability and multi-tenant data isolation. It beats building from scratch for the same reason Warmbly exists: the delivery engine alone represents an estimated two years and 4,948 commits of work. And it beats the current design on every axis.

## 5. The winning stack, layer by layer

The architecture is organized into five planes. Tenants and their data live in the data and delivery planes; intelligence is stateless and swappable; orchestration is internal-only; operations sits on top of everything. Every component is open source and self-hosted on Coolify, with exactly two pay-per-use exceptions (Amazon SES fallback and LLM API usage through LiteLLM).

### 5.1 Delivery plane — Warmbly as the engine

Warmbly (Apache 2.0, by Mindroot Ltd) is the single most consequential discovery of this research. It is a production-grade cold outreach platform: multi-step campaigns across tenant-owned mailboxes, a warmup pool of monitored mailboxes, per-mailbox daily caps and spacing, SPF/DMARC checks on mailbox connection, inbox-placement monitoring that automatically lowers volume when a mailbox degrades, bounce and complaint handling with suppression lists, a unified reply inbox with automated triage categories, a REST API with signed webhooks, and a control-plane/execution-plane split (backend API, consumer, Postgres, Redis and an event bus on the control side; Go workers that send and sync mail on the execution side) so workers scale horizontally. Self-hosting is one command via Docker Compose; an operator CLI (`warmblyctl`) and a `make doctor` health check are included, and integrations ship as an official MIT-licensed n8n node plus a Go SDK — which is what makes the hybrid wiring in 5.4 cheap.

Adopting Warmbly deletes the hardest 60% of the current n8n workload: `Email_Preparation`, the `Email_1/2/3_T2` sequence senders, the open/click tracking flows, `opted_out`, and the reply-handling workflows all collapse into the engine. The open/click tracking flows in particular — separate n8n flows that parse engagement webhooks — are replaced by Warmbly's native engagement tracking.

### 5.2 Data plane — one Postgres, thousands of tenants

PostgreSQL 16 with the pgvector extension and row-level security (RLS) is the single source of truth. Every table carries a `tenant_id` with an RLS policy, so one database serves all tenants with enforceable isolation — the pattern validated at scale across the SaaS industry, and far cheaper than instance-per-tenant at hundreds of tenants. Warmbly's own Postgres remains its control store; the platform Postgres holds leads, scores, drafts, events, and idempotency keys. Valkey (the BSD-licensed Redis fork) handles queues, caching and rate-limit counters for platform services. Reacher, self-hosted, verifies every email address before it enters any sequence — closing the suppression gap found in the current system, where the suppression list existed but was never checked.

### 5.3 Intelligence plane — cheap where possible, LLM only where it pays

ICP scoring is deterministic SQL: six dimensions (industry fit, company size, hiring signals, tech-stack match, trigger events, geography) computed in Postgres, fully auditable, zero marginal cost per lead. Crawl4AI with Playwright performs research scraping on the public web; LinkedIn is never scraped, honoring the compliance red line. LLM work is confined to drafting and reply triage, routed through a LiteLLM gateway that provides provider fallback (primary and backup models), per-tenant budget caps, rate limiting and spend tracking. Drafts are constrained by JSON schema so structured output (subject, body, personalization evidence, confidence) is guaranteed, the dry-run mode is the default, and the first send to any new lead requires human approval.

### 5.4 Orchestration plane — n8n, small and legal

n8n remains in the stack but shrinks to internal operations: Warmbly webhooks fan out to Slack and the CRM; Cal.com booking events trigger meeting-preparation workflows; nightly jobs compile per-tenant reports; the meeting workflows survive nearly unchanged. This is exactly the use the Sustainable Use License permits: internal business automation. The `docs/INSTANCE_NOTES.md` rules for the n8n instance (no If/Switch branching, chained two-input merges, Postgres memory tables, concurrency zero) carry over to these internal workflows. Integration with the engine is first-class: Warmbly publishes an official n8n node (MIT) plus a Go SDK and signed webhooks, so none of this glue is hand-rolled.

### 5.5 Operations plane — Coolify runs everything

Coolify (Apache 2.0) deploys and operates the entire fleet: Warmbly, Postgres, Valkey, Reacher, LiteLLM, n8n, Cal.com, NocoDB, Uptime Kuma, and Grafana with Prometheus. It provides one-command deploys from Git, automatic TLS through Traefik, multi-server management when the fleet outgrows one VPS, and hundreds of one-click templates. Uptime Kuma monitors every service; Prometheus and Grafana track queue depth, bounce rates and LLM spend per tenant. The operational risk profile of Coolify itself is acceptable for this scale: the panel is kept behind a VPN, updates are applied promptly, and backups are restore-tested monthly. Deployment blueprints live in `coolify/`.

## 6. Migration map: from the current 17 workflows to the new stack

Reconciled against the live tree on 2026-12-03 (the December 2026 analysis snapshot differs slightly: the `_diag_*.json` diagnostic files referenced there are no longer present, and the damaged `.b64` set is the four files below). Nothing is deleted without a replacement: **fourteen** workflows retire into Warmbly, the research pipeline, the drafting service and the booking stack; **three** survive as smaller n8n internal flows; the four damaged `.b64` exports are retired (recoverable in git history).

| Current file in `workflows/` | Disposition in v3 |
|------------------------------|-------------------|
| `vj0hK0s7f2IvXuLa_Email_1_T_2.json` | Replaced by Warmbly sequences (step 1) |
| `FGUgXfwLhgzU8jvO_Email_2_T_2.json` | Replaced by Warmbly sequences (step 2) |
| `LewibqX6hVD6wWU2_Email_3_T2.json` | Replaced by Warmbly sequences (step 3) |
| `nVBH28XdSMV1Zqob_Email_opened.json` | Replaced by Warmbly native engagement tracking |
| `nn9CyZ0wxRiEogMN_Link_Clicked.json` | Replaced by Warmbly native engagement tracking |
| `LTJGIsAeI8mQ61Go_opted_out.json` | Replaced by Warmbly suppression lists (actually enforced, unlike today) |
| `ZCc0tV0d9nex4rqP_Inbox_AI_Agent.json` | Replaced by Warmbly unified inbox triage + one n8n escalation playbook |
| `bcBePPvedN9pR65L_Lead_Research.json` | Replaced by Crawl4AI research pipeline + pgvector research store |
| `jTvbB5ysgjmsqUdI_Email_Preparation.json` | Replaced by LiteLLM drafting service with JSON schema + dry-run default |
| `pJpTO0wz9clvYi5l_QDRANT_RAG.json` | Replaced by Postgres + pgvector (one database, not two vector systems) |
| `k8ooW1WFhtS34vuI_Lead_Scraper.json.b64` | **Retired** — function replaced by Crawl4AI pipeline; the LinkedIn-scraping approach is dropped by design |
| `kZv8sqTUGw4ERYCr_Quick_Reply_Ruby.json.b64` | **Retired** — replaced by Warmbly reply triage + one small n8n playbook |
| `YXPHJYZKhkFpzG49_Quick_Reply_Sally.json.b64` | **Retired** — the two reply handler copies finally merge into one playbook |
| `Ekb6pF1IpqZ82oUT_AI_Appointmet_Settler.json.b64` | **Retired** — replaced by Cal.com self-hosted + an n8n internal booking flow |
| `DysRSTKrn5GLcOZV_Meeting_Reminder_AI_Agent.json` | Survives as smaller n8n internal flow, simplified |
| `xjOl2igBRidvu4vm_Meeting_Confirmation.json` | Survives as smaller n8n internal flow, simplified |
| `FjiGKp5XWpBLFMIG_Meeting_preparation_AI_Agent.json` | Survives as smaller n8n internal flow, triggered by Cal.com webhooks |

The migration deletes more than it rewrites, which is the best possible sign that the new architecture fits the problem.

## 7. Cost model and unit economics

All figures are monthly totals for the whole platform, in EUR, based on Hetzner-class VPS pricing, Google Workspace mailboxes at roughly EUR 7 each, LLM usage through provider APIs, and Reacher running on existing capacity. Software licensing cost is zero everywhere: every component is Apache 2.0, MIT, BSD or AGPL, with AGPL components (Cal.com, NocoDB, the Reacher backend — whose core library is MIT — and Grafana) used only over networks, never relicensed. Consult counsel before distributing any of them as part of a packaged offering.

| Stage | VPS | Mailboxes | LLM | Verification | Total | Per tenant |
|-------|-----|-----------|-----|--------------|-------|------------|
| 1 — Pilot (1–3 tenants) | 26 | 15 | 20 | 0 | **61** | ~20 |
| 2 — Early (10 tenants) | 75 | 60 | 80 | 20 | **235** | ~24 |
| 3 — Growth (50 tenants) | 260 | 300 | 350 | 100 | **1,010** | ~20 |
| 4 — Scale (200+ tenants) | 900 | 1,200 | 1,400 | 400 | **3,900** | ~20 |

The striking property of this model is linearity: per-tenant platform cost stays near EUR 20 across all four stages, because the dominant costs (mailboxes owned by tenants, LLM calls per draft) scale with usage rather than with fixed infrastructure. At a plausible price point of EUR 99–299 per tenant per month, gross margin remains above 75% even at pilot scale. The previous brief estimated EUR 5,000–12,000 per month at target scale; v3 reaches the same scale at about one third of that.

## 8. Implementation roadmap: four phases, eight weeks

| Phase | Weeks | Deliverables | Exit criteria |
|-------|-------|--------------|---------------|
| 1. Foundation | 1–2 | Coolify on one 2vCPU/4GB VPS; Postgres+RLS, Valkey, LiteLLM deployed; n8n re-deployed as internal-only; repo cleanup (retire the 4 `.b64` exports per Table in Chapter 6) | All services green in Uptime Kuma; n8n runs one internal flow end-to-end |
| 2. Engine | 3–4 | Warmbly self-hosted; first tenant's mailboxes connected and warming; Reacher verification gate wired before sequence entry; suppression import | Mailbox warm for 2 weeks; first test campaign delivered with zero spam-folder placement |
| 3. Intelligence | 5–6 | Crawl4AI research pipeline; SQL six-dimension scoring in Postgres; drafting service via LiteLLM with JSON schema, dry-run default, human approval gate | First 100 leads researched, scored, drafted, approved and sent through Warmbly |
| 4. Productization | 7–8 | Cal.com + NocoDB per tenant; Warmbly REST API integration for tenant provisioning; Grafana per-tenant dashboards; runbook and backup/restore drill | Second tenant onboarded end-to-end in under one day without engineering help |

Sequencing matters: the engine (phase 2) lands before intelligence (phase 3) because mailbox warmup takes wall-clock time regardless of code readiness, so starting it early costs nothing and saves two weeks. No existing sequence is stopped during migration; the current n8n emails keep running until the Warmbly engine proves itself in phase 2, then traffic is cut over domain by domain.

## 9. Risk register and mitigations

| Risk | Likelihood | Impact | Mitigation |
|------|------------|--------|------------|
| Warmbly project stalls or changes license | Low | High | Apache 2.0 is irrevocable for existing versions; pin versions; the REST API surface is small enough to replace if ever needed |
| Self-hosted warmup pool underperforms vendor networks | Medium | Medium | Warmup starts 2 weeks before first send; inbox placement monitored per mailbox; volume auto-lowered on degradation |
| AGPL components (Cal.com, NocoDB, Reacher backend) create licensing questions | Low | Medium | Used over network only, never relicensed or distributed; counsel review before any packaged distribution |
| LLM cost overrun per tenant | Medium | Medium | LiteLLM per-tenant budgets and rate limits; deterministic SQL scoring removes the largest LLM cost |
| Coolify operational immaturity | Low | Medium | Panel behind VPN; monthly restore-tested backups; services are standard Docker images recoverable without Coolify |
| Growth beyond single VPS | Certain, eventually | Low | Coolify multi-server mode; Warmbly workers scale horizontally by design; Postgres read replicas when needed |

## 10. Decision record

All five decisions were confirmed by the human on 2026-12-03 and are recorded in `BUILD_LOG.md`.

1. **ADOPTED — Hybrid architecture (Design F):** Warmbly as delivery engine, Postgres+RLS as data plane, LiteLLM as AI gateway, n8n internal-only, everything on Coolify.
2. **ADOPTED — Mailbox strategy:** tenants connect their own Google/M365 mailboxes (warmed in the Warmbly pool) instead of the platform building its own MTA on dedicated servers with port 25. This avoids the Hetzner IP-reputation business entirely. Amazon SES remains as overflow fallback.
3. **ADOPTED — Compliance red lines:** LinkedIn is never scraped or automated; every send checks the suppression list; RFC 8058 one-click unsubscribe; first send to any lead requires human approval.
4. **ADOPTED — Tenant-facing surfaces:** Warmbly UI for campaigns, Cal.com for booking, NocoDB for data views, Grafana for metrics. A custom marketing/portal site is deferred until after phase 4.
5. **ADOPTED — Repository changes:** add `docs/REDESIGN_BRIEF_V3.md` (this document), `coolify/` deployment blueprints with `.env.example` and a deployment manual, `docs/PATTERNS.md`, `scripts/tournament.py` + `scripts/tournament_results.json`; retire the 4 `.b64` workflow exports per Chapter 6; update both READMEs; execute on a branch and deliver as a pull request. (Note: the 12 `_diag_*.json` files from the earlier analysis no longer exist in the tree; nothing to delete there.)

Once this pull request is merged, phase 1 can begin: the repository cleanup and Coolify foundation carry no risk to current operations, and every subsequent phase has a defined exit criterion that must be met before the next begins.

## Appendix A — Reproducing the tournament

```bash
python3 scripts/tournament.py
# prints the full ranking, the decision matrix and per-architecture
# failure penalties; writes scripts/tournament_results.json
```

The simulation is deterministic (seed 42): 200 trials per architecture, weighted 8-criterion base score, five failure modes with randomized per-incident severity (0.4x–1.6x), Gaussian execution noise (sigma 0.4), head-to-head win rate vs all other designs.
