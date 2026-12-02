
### 1. Mission

Apex Revenue sells AI revenue infrastructure: a managed system that scrapes and qualifies leads, writes personalized outreach, responds to replies, books meetings, joins calls, transcribes, coaches, and reports. The redesign turns the current single-tenant n8n pipeline into a platform where many clients (target: thousands) run simultaneously, each with their own specifications.

Constraints, non-negotiable:

1. Open-source first. No recurring SaaS subscriptions in the core path.
2. n8n is the orchestrator, not the application. Specialized services do the heavy lifting.
3. Compliance is code: suppression, daily caps, idempotency, RFC 8058 unsubscribe, warmup. LLMs draft; they never decide to send.
4. LinkedIn is never automated. LinkedIn data enters only through client-uploaded exports. WhatsApp is out of scope.
5. Self-hosted. Everything runs on rented infrastructure the company controls.
6. No invented facts in outbound copy. Drafts cite only client-provided offer data and verified lead data.

### 2. What exists today

17 n8n workflows (see Workflow Analysis). Working behaviors worth porting: agent decomposition for inbox triage, reply taxonomy, per-client RAG, tracking webhooks, meeting booking via calendar tools. The storage layer (Google Sheets), the sending layer (single Gmail), and the sourcing layer (Apify/Apollo, Relevance AI, Perplexity) get replaced, not refactored.

### 3. Target architecture

```mermaid
flowchart TD
  subgraph SOURCES["Lead sources"]
    registries["Public registries and directories"]
    maps["OpenStreetMap and Overpass"]
    jobs["Job boards and marketplaces"]
    csvin["Client CSV uploads"]
  end

  subgraph LEAD["Lead engine"]
    scrapers["Crawlee and Playwright scrapers"]
    cleaner["Cleaner: DuckDB plus dedupe"]
    enrich["Enrichment: firmographics"]
    verify["Reacher: email verification"]
    score["ICP scorer"]
  end

  subgraph SEND["Outreach engine"]
    gate["Compliance gate"]
    drafts["Draft generator with RAG voice"]
    approve["Human approval queue"]
    mta["Sending MTA pool"]
    warmup["Warmup engine"]
  end

  subgraph INBOX["Inbound and meetings"]
    imap["IMAP pollers"]
    replyai["Reply classifier and responder"]
    cal["Cal.com booking"]
    bots["Meeting bots"]
    whisper["faster-whisper transcription"]
    coach["Call coaching"]
  end

  subgraph PLATFORM["Platform"]
    n8n["n8n queue mode plus workers"]
    pg["Postgres 16 plus pgvector"]
    valkey["Valkey queues and cache"]
    dash["Client dashboard"]
    monitor["Uptime Kuma, Grafana, Sentry"]
  end

  registries --> scrapers
  maps --> scrapers
  jobs --> scrapers
  csvin --> cleaner
  scrapers --> cleaner
  cleaner --> enrich
  enrich --> verify
  verify --> score
  score --> gate
  gate --> drafts
  drafts --> approve
  approve --> mta
  mta --> warmup
  mta --> imap
  imap --> replyai
  replyai --> cal
  cal --> bots
  bots --> whisper
  whisper --> coach
  n8n --> scrapers
  n8n --> gate
  n8n --> replyai
  pg --> n8n
  valkey --> n8n
  dash --> pg
  monitor --> n8n
```

### 4. Open-source stack per stage

#### Lead sourcing and scraping

| Stage | Tool | License | Notes |
|---|---|---|---|
| Web scraping framework | Crawlee + Playwright | Apache-2.0 | Node-based, pairs naturally with n8n. Headless Chromium workers. |
| Heavy structured scraping | Scrapy | BSD-3 | Python. Registry-scale crawls. |
| LLM-ready page extraction | Firecrawl (self-hosted) | AGPL-3.0 | Optional. Crawlee covers most needs at lower cost. |
| Maps and local business data | Overpass API + OpenStreetMap | ODbL | Free, unlimited, legal. No Google Places ToS risk. |
| Company registries | OpenCorporates free tier, national registries | Varies | Slow but high-quality firmographics. |
| Proxies | External rotating proxy pool | Paid | The one sourcing cost that cannot be avoided for volume scraping. Budget EUR 15-50/month at pilot scale. |

Hard rule: LinkedIn is never automated. It burns accounts and creates legal exposure.

#### Cleaning, dedupe, scoring

| Stage | Tool | License | Notes |
|---|---|---|---|
| Transforms and dedupe at scale | DuckDB | MIT | SQL over CSVs and Parquet, millions of rows per second on a small box. |
| Fuzzy dedupe | dedupe (Python library) | MIT | Trained record linkage. |
| Manual cleaning sessions | OpenRefine | BSD-3 | Good for building golden test sets. |
| ICP scoring | Own scorer in Postgres SQL | - | Keyword + firmographic weighted score. Deterministic, auditable. |

#### Email discovery and verification

| Stage | Tool | License | Notes |
|---|---|---|---|
| Pattern guessing | Own generator (first.last@domain permutations) | - | Cheap, then verify everything. |
| Verification | Reacher / check-if-email-exists | MIT | Self-hosted. SMTP-level check needs port 25 access and IP rotation. |
| MX and disposable checks | Reacher built-ins | - | Included. |

#### Sending infrastructure (the hard part)

| Stage | Tool | License | Notes |
|---|---|---|---|
| MTA | Postal | MIT | Purpose-built for application sending, per-tenant sending domains, DKIM automation. Best fit. |
| Alternative MTA | Stalwart | AGPL-3.0 | Modern all-in-one mail server (IMAP + SMTP). Good for client inboxes too. |
| Warmup engine | Build it in n8n | - | No credible open-source warmup product exists. It is an n8n workflow: mailbox pool, scheduled inter-mailbox sends, auto-open and auto-reply, ramp schedules per mailbox, tracked in Postgres. |
| Deliverability monitoring | Postal analytics + own Postgres queries | - | Bounce, complaint, and inbox-placement rates per domain. |

Honest warning: self-hosted SMTP deliverability is the single biggest technical risk in this product. Hetzner and OVH block port 25 on VPS by default (unblock requires a request; VPS reputation is poor). A dedicated server gets port 25 with proper rDNS. Plan on: dedicated server for the MTA pool, 10-20 sending domains per 100 clients, 3 mailboxes per domain, 2-3 weeks warmup before real volume. If deliverability stalls in phase 3, the pragmatic exception is Amazon SES at USD 0.10 per 1,000 emails (pay-per-use, not a subscription). That decision belongs to the owner; it is the only paid exception to raise.

#### Inbound, replies, meetings

| Stage | Tool | License | Notes |
|---|---|---|---|
| Inbox ingestion | Stalwart IMAP or client mailboxes via OAuth/IMAP | - | n8n polls. Never auto-sends first-touch without approval. |
| Reply classification and drafting | Mistral API or self-hosted Qwen via vLLM | - | vLLM on an ARM box runs Qwen3-8B fine. Start with the API; migrate when volume justifies. |
| Client voice RAG | pgvector + LlamaIndex | MIT | One embedding namespace per client. Replaces Qdrant Cloud. |
| Meeting scheduling | Cal.com self-hosted | AGPL-3.0 | Per-client booking pages, round-robin. Replaces Calendly + raw Google Calendar. |
| Meeting bots | Vexa | Open source | Meeting-recorder bots for Google Meet and Teams. The most fragile part of the stack; treat as phase 6, not phase 1. |
| Transcription | faster-whisper via Speaches | MIT | CPU-sufficient for batch; one GPU box later if needed. Replaces MeetGeek and Groq Whisper. |
| Coaching | LLM pass over transcripts + Metabase reports | - | Simplest version: weekly summary per rep. |

#### Platform

| Stage | Tool | License | Notes |
|---|---|---|---|
| Orchestration | n8n self-hosted, queue mode + worker containers | Sustainable Use (fair-code) | Free self-hosted. See Instance Notes for authoring constraints. |
| Database | Postgres 16 + pgvector | PostgreSQL | Row-level security for multi-tenancy. |
| Cache and queue broker | Valkey | BSD-3 | Redis-compatible. Redis's license deviation is why. |
| Dashboard v1 | NocoDB + Metabase | AGPL / AGPL | Ship in week 2. Replace with a custom app later. |
| Product app (later) | Next.js + Supabase self-hosted (Auth + RLS) | Apache-2.0 | Supabase Auth supports multi-tenant out of the box. |
| Billing | Lago | AGPL-3.0 | Self-hosted metering and billing. |
| Monitoring | Uptime Kuma, Prometheus + Grafana, Sentry self-hosted | MIT / Apache / BUSL | Sentry's license is fine for internal use. |
| Secrets | n8n credentials + OpenBao (Vault fork) | MPL-2.0 | OpenBao once there are more than 20 secrets. |

### 5. Hosting: cheapest effective

Verified pricing, December 2026. Hetzner raised prices 30-40 percent on cheap lines in June 2026; Netcup and OVH are competitive at the low end.

| Provider | Best for | Reference price | Verdict |
|---|---|---|---|
| Hetzner (DE/FI) | Dedicated servers, Postgres, heavy workers | CX23 2 vCPU/4 GB at EUR 5.99/mo; dedicated AX41-class from about EUR 46/mo | Best performance per euro, port 25 available on dedicated. Default choice. |
| Netcup (DE) | Cheap VPS fleet | VPS Lite 2 vCPU/4 GB at EUR 4.92/mo | Slightly cheaper than Hetzner VPS. Good for workers and scrapers. |
| OVHcloud | VPS, EU/CA locations | VPS-1 2 vCPU/4 GB at EUR 4.49/mo | Cheapest entry. Port 25 blocked by default. |
| Hetzner Robot dedicated | MTA pool, meeting bots, GPU transcription | EUR 46-90/mo | Only reliable path to port 25 + clean IP reputation. |

Placement plan:

| Component | Host | Why |
|---|---|---|
| n8n main + workers | Netcup/Hetzner VPS | CPU-bound, restartable, stateless workers scale horizontally. |
| Postgres + pgvector | Hetzner VPS with nightly snapshots | State lives here. Back up before anything else. |
| Scrapers | Same VPS fleet, scaled per phase | CPU-bound. |
| Reacher | Worker VPS | Needs port 25 for SMTP checks: dedicated server from phase 3. |
| MTA pool (Postal) | Hetzner dedicated | Port 25, rDNS, IP reputation. Non-negotiable. |
| Whisper / meeting bots | Hetzner dedicated (CPU first, GPU later) | Batch transcription; bots need stable Chrome sessions. |
| Dashboards | Same VPS as Postgres | Low traffic until hundreds of clients. |

Cost model:

| Phase | Clients | Infrastructure | Monthly cost |
|---|---|---|---|
| 0-1: repair and pilot | 1-3 | 2 VPS (EUR 5-12 each) | EUR 15-25 |
| 2-3: lead + send engine | up to 10 | 3 VPS + 1 dedicated (MTA) | EUR 80-120 |
| 4-5: reply AI + multi-tenant | up to 100 | 1 k3s cluster (3-4 nodes) + 1 dedicated | EUR 250-400 |
| 6: meeting intelligence + scale | 100-1,000 | Dedicated fleet + GPU box | EUR 1,000-2,500 |
| 7: thousands of clients | 1,000+ | 10-20 dedicated + HA Postgres | EUR 5,000-12,000 |

Cost per client at scale: EUR 1-3/month. Mid-market SDR-replacement pricing carries it easily.

### 6. Multi-tenancy: 1,000 clients on this stack

1. One n8n instance, not one per client. Every workflow takes a `client_id` from the trigger payload. Client config lives in Postgres (clients, offers, ICP keywords, daily caps, sending flags, timezone, unsubscribe base URL).
2. Postgres row-level security. Every table gets `tenant_id`. App and n8n connect with a role that filters by tenant. This is the difference between 1 database and 1,000.
3. Per-tenant sending isolation: each client gets their own sending domains and mailboxes. Never share reputation across clients. Postal supports per-tenant domains natively.
4. Workers scale horizontally. n8n queue mode with 2-20 worker containers on Valkey. Scrapers and senders are the variable-load parts; add workers, not servers.
5. Rate limits per tenant enforced in the gate (daily caps per client, per domain, per mailbox).
6. The gate is code, not prompts. Suppression, caps, idempotency keys, and unsubscribe (RFC 8058) are deterministic.
7. Tenant onboarding is a workflow: create tenant row, provision domains, generate DKIM, start warmup, assign templates. Target: 15 minutes from signup to warming mailboxes.

Core table set (port of the proven mini-OS schema): `clients`, `leads`, `drafts`, `suppression`, `events`, plus `send_accounts` (mailboxes and domains), `messages`, `replies`, `meetings`, `transcripts`. Every table carries `tenant_id`.

### 7. Roadmap with exit gates

No plan guarantees a working product. Gates and evidence do. Do not start the next phase until the gate passes.

```mermaid
gantt
  title Revenue OS build plan
  dateFormat YYYY-MM-DD
  section Phase 0 Repair
  Fix broken n8n pipeline :p0, 2026-12-02, 7d
  section Phase 1 Core
  VPS infra plus pilot :p1, after p0, 21d
  section Phase 2 Leads
  Scrapers and cleaner :p2, after p1, 28d
  section Phase 3 Send
  MTA and warmup :p3, after p2, 42d
  section Phase 4 Replies
  Reply AI and booking :p4, after p3, 28d
  section Phase 5 Tenancy
  Multi-tenant hardening :p5, after p4, 28d
  section Phase 6 Intelligence
  Meeting bots and coaching :p6, after p5, 56d
```

**Phase 0: repair the pipeline (week 1).** Rebuild the broken workflows using patterns proven on this instance: Code-node branching (never If/Switch, see Instance Notes), chained 2-input merges, rowExists/rowNotExists fan-out. Gate: one lead flows end to end; 20 consecutive green executions.

**Phase 1: core infrastructure (weeks 2-4).** 2 VPS: n8n queue mode + Postgres 16/pgvector + Valkey. Nightly backups tested by restore, not by hope. Migrate data tables into Postgres. Keep the schema: clients, leads, drafts, suppression, events. Onboard 1 real client (Apex Revenue itself). Run 20 leads/day through verify-and-draft. Sending disabled. Gate: 14 days of clean executions, backup restore proven.

**Phase 2: lead engine (weeks 5-8).** Crawlee scrapers for 3 lead sources (OSM/Overpass, one registry, one marketplace). DuckDB cleaner: normalize, dedupe, email-permutation plus Reacher verification. ICP scorer per client config. Gate: 1,000 leads/day capacity; verification accuracy within 5 percent of a hand-checked golden set of 200.

**Phase 3: sending engine (weeks 9-16).** Hetzner dedicated server, Postal, 5 domains, 15 mailboxes. Warmup engine in n8n: 2-3 week ramp per mailbox, tracked in Postgres. Draft-approval loop: LLM drafts, client approves in dashboard v1 (NocoDB), approved drafts send via Postal with per-domain caps. Unsubscribe webhook live, suppression instant, RFC 8058 honored. Gate: 40 percent inbox placement minimum on seed tests, zero complaints, 2 weeks stable. If placement stalls, invoke the SES decision point.

**Phase 4: reply AI (weeks 13-20, overlaps).** IMAP ingestion, reply classifier (interested / not now / objection / unsubscribe / support). RAG per client voice. Replies are drafted, not sent: human approval until 500 classified replies show the classifier above 95 percent precision on unsubscribe and hostile intent. Cal.com booking on interested replies. Gate: first booked meeting with zero human typing.

**Phase 5: multi-tenant hardening (weeks 21-24).** Row-level security everywhere, tenant onboarding workflow, Lago billing, Uptime Kuma + Sentry alerting. Load test: simulate 100 tenants at 20 leads/day. Gate: onboard a stranger's company without touching infrastructure. That is the moment it becomes a product.

**Phase 6: meeting intelligence (months 6-7).** Vexa bots on Google Meet first. Transcription with faster-whisper. Coaching summaries per call. Gate: bot joins 9 of 10 calls reliably. If it cannot, ship transcription from client-uploaded recordings instead and cut the loss.

**Phase 7: scale (month 8+).** Horizontal worker scaling, HA Postgres, custom Next.js dashboard replacing NocoDB, 1,000-client target. Cost per client under EUR 3/month.

### 8. Compliance guardrails (enforced in code, every phase)

1. No first-touch send without a verified email, a passed gate, and a human approval while the system is young.
2. Suppression is instant, unconditional, and checked before every send. Unsubscribe links honor RFC 8058.
3. Daily caps per client, per domain, per mailbox. Idempotency keys prevent double contact.
4. Warmup completes before real volume. No exceptions, because one burned domain costs 3 weeks.
5. Every send is logged in the events table. Every decision (drafted, blocked, suppressed) carries its reason as data.
6. LinkedIn and WhatsApp stay out of scope for automation. Web channel comes last.

### 9. First tasks for the next agent

1. Read the Workflow Analysis and map each current workflow to its redesign replacement (the table below is the starting mapping).
2. Stand up Phase 1 infrastructure (2 VPS, n8n queue mode, Postgres + pgvector + Valkey, backup restore test).
3. Port the mini-OS schema to Postgres with `tenant_id` and row-level security.
4. Rebuild the sequence workflows as one parameterized workflow (not three copies), reading client config from Postgres.
5. Build the compliance gate as a shared n8n Code/HTTP service before any sending workflow exists.

Current-to-target mapping:

| Current workflow | Target replacement |
|---|---|
| Lead Scraper (Apify/Apollo) | Crawlee/Overpass scrapers + DuckDB cleaner + Reacher verify |
| Lead Research (Perplexity, Relevance AI, Apileague) | Self-hosted enrichment: own scrapers + registry data + one LLM pass |
| Email Preparation | Draft generator with pgvector RAG voice, gate before drafting |
| Email_1/2/3 | One parameterized sequence engine reading a `sequence_steps` table |
| Inbox AI Agent | IMAP pollers + reply classifier (same taxonomy) + tenant router |
| Quick Reply Ruby / Sally | Reply agents per tenant voice, drafts to approval queue, HITL via dashboard |
| QDRANT RAG | pgvector ingestion from client uploads (Drive connector optional) |
| Email opened / Link_Clicked / opted out | Tracking webhooks into `events` + instant suppression in the gate |
| Meeting Confirmation / Reminder / preparation | Cal.com webhooks + reminder workflow per tenant |
| AI Appointment Settler | Cal.com + faster-whisper on call recordings; voice intake later |
| MeetGeek / Vixa AI | Vexa bots + Speaches transcription (phase 6) |
| GoHighLevel CRM | Postgres as source of truth; optional client CRM export |
| Lovable dashboard | NocoDB + Metabase, then Next.js |

---