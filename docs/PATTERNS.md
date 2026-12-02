# Revenue OS — Engineering Patterns (v3)

The non-negotiable patterns that make the v3 architecture safe to run for thousands of tenants. Every pattern exists because a specific failure mode was observed in the current system or priced into the architecture tournament (`docs/REDESIGN_BRIEF_V3.md`, Chapter 4). New components and workflows must comply; violations are build-breaking.

## Pattern index

| # | Pattern | One-line rule | Lives in |
|---|---------|---------------|----------|
| 1 | Tenants never see n8n | n8n is internal ops only; tenant surfaces are Warmbly UI, Cal.com, NocoDB | Deployment + docs |
| 2 | Suppression gate | Every send passes the suppression + verification gate; no exceptions | Warmbly (enforced) + n8n glue |
| 3 | Warmup before volume | No campaign send from a mailbox with < 2 weeks warmup; ramp is automatic | Warmbly warmup pool |
| 4 | Dry-run by default | Every new draft, sequence and integration starts in dry-run | Drafting service |
| 5 | Human approval on first contact | The first send to any new lead requires human approval | Drafting service + n8n playbook |
| 6 | Schema-constrained LLM output | Drafts and classifications return JSON matching a schema; free text is rejected | LiteLLM + drafting service |
| 7 | Deterministic scoring | ICP scoring is SQL over six dimensions; never LLM-scored | Postgres |
| 8 | Idempotent events | Every external event carries an idempotency key; duplicates are no-ops | Postgres `events` table |
| 9 | One database, RLS tenancy | Postgres 16 + `tenant_id` + RLS on every platform table; no per-tenant instances | Postgres |
| 10 | Compliance red lines | LinkedIn never scraped/automated; RFC 8058 one-click unsubscribe honored | Pipeline-wide |
| 11 | Budget tiering | Per-tenant LLM budget caps and rate limits at the gateway | LiteLLM |
| 12 | Instance rules carry over | n8n authoring constraints from `docs/INSTANCE_NOTES.md` apply to all new workflows | n8n internal flows |

## Details

### 1. Tenants never see n8n
The Sustainable Use License permits internal business use only. Offering n8n itself to tenants (hosted workflows, white-label editor, per-tenant access) requires the paid Embed license and is out of scope. Any feature request that implies tenant access to n8n is redesigned around the Warmbly API or a tenant-facing surface.

### 2. Suppression gate
The current system stores an unsubscribe list that is never checked on the send path. In v3 the suppression list is enforced by the engine: bounce, complaint and opt-out webhooks feed it, and sequence enrollment checks it. The n8n escalation playbooks re-check before any manual send. A send that bypasses the gate is a production incident.

### 3. Warmup before volume
Mailbox reputation cannot be rushed. Warmbly ramps each mailbox from ~10 warmup emails per day and monitors inbox placement at Gmail/Outlook/Yahoo; a mailbox whose spam rate climbs is throttled automatically. Campaign enrollment only accepts mailboxes with a healthy ramp history. This is why phase 2 (engine) starts before phase 3 (intelligence) in the roadmap — warmup takes wall-clock time.

### 4. Dry-run by default
Every new drafting model, sequence template and integration ships with dry-run enabled: outputs are produced, logged and reviewed, but nothing is sent. Dry-run is only disabled per tenant, deliberately, after the exit criteria of the relevant phase pass.

### 5. Human approval on first contact
The first email to any new lead requires human approval regardless of confidence score. Approvals happen in the Warmbly inbox/NocoDB review queue; the n8n playbook notifies the operator on Slack. After a lead has replied positively, follow-ups within the approved sequence run without per-email approval.

### 6. Schema-constrained LLM output
All LLM calls return JSON validated against a schema (subject, body, personalization evidence, confidence for drafts; category, sentiment, urgency, suggested reply for triage). Non-conforming output is retried once, then routed to the human queue. This is the pattern that keeps reply routing and drafting predictable.

### 7. Deterministic scoring
The six-dimension ICP score (industry fit, company size, hiring signals, tech-stack match, trigger events, geography) is computed in SQL. It is auditable, reproducible, costs zero marginal tokens, and makes score regressions debuggable with `EXPLAIN`, not vibes. LLMs may *enrich* evidence, never produce the score.

### 8. Idempotent events
Every webhook (Warmbly, Cal.com, SES, postal) and every outbound side effect carries an idempotency key stored in Postgres. Replays are no-ops. This kills the double-send class of bugs that plagued the current three copies of sequence logic.

### 9. One database, RLS tenancy
Platform tables carry `tenant_id` with row-level security policies; connections for tenant-facing surfaces always set the tenant context. No instance-per-tenant for platform data. (Warmbly's own control-store Postgres is separate, by its own design.)

### 10. Compliance red lines
LinkedIn is never scraped or automated (platform ToS violation — the current Relevance AI dependency is removed, not migrated). Unsubscribe handling follows RFC 8058 one-click semantics. Cold outreach targets business addresses with lawful-interest basis per tenant jurisdiction; tenants own their lists and their compliance.

### 11. Budget tiering
LiteLLM enforces per-tenant monthly LLM budgets, per-request rate limits and spend tracking. A tenant exceeding budget degrades to the cheaper model tier and queues drafts, never silently overspends. The deterministic scorer (pattern 7) keeps the largest cost out of the LLM entirely.

### 12. Instance rules carry over
All new n8n workflows follow `docs/INSTANCE_NOTES.md`: no If/Switch nodes (use chained two-input merges), seed rows in Postgres memory tables, concurrency 0 on queue-adjacent flows, and explicit `outcome` fields. These rules exist because the instance demonstrably breaks otherwise.
