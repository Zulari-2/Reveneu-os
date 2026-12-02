# Revenue OS

AI revenue infrastructure by Apex Revenue. Multi-tenant B2B outbound sales platform: scrape and qualify leads, write personalized outreach, respond to replies, book meetings, run meeting intelligence. n8n orchestrates. Open-source services do the heavy lifting.

This repository is the handoff package. It contains:

- `workflows/` - the complete current Revenue OS pipeline, 17 n8n workflow JSONs, exported from the production instance on 2026-12-02.
- `docs/WORKFLOW_ANALYSIS.md` - per-workflow description, node inventory, external dependencies, and structural weaknesses.
- `docs/REDESIGN_BRIEF.md` - the redesign specification: target architecture, open-source stack with licenses, hosting plan with verified December 2026 prices, multi-tenancy design, and a 7-phase roadmap with exit gates.
- `docs/INSTANCE_NOTES.md` - known defects of the current n8n instance and workflow-authoring constraints discovered by an AI agent working through the n8n MCP connector.

## Current state in one paragraph

The pipeline works as a single-tenant system. Apify (Apollo data) and Relevance AI (LinkedIn scraping) source leads. Google Sheets is the database. Perplexity, Apileague, and TrustPilot research each lead. OpenAI, Groq, and Gemini agents write and score emails. Gmail sends them. Open, click, and unsubscribe webhooks update Sheets. An inbox agent triages replies and routes them to a sales agent (Ruby) or a customer-support agent (Sally). Calendar agents book meetings. MeetGeek and a Vixa AI sub-workflow handle meeting preparation and reminders. A Qdrant RAG workflow learns the client's knowledge base from Google Drive. A Lovable dashboard displays results.

## What the redesign changes

Single-tenant Google Sheets and Gmail become Postgres 16 with row-level security and a self-hosted MTA pool. Paid scrapers and research APIs become self-hosted Crawlee, DuckDB, and Reacher. Compliance (suppression, daily caps, idempotency, RFC 8058 unsubscribe, warmup) moves from conventions into an enforced gate. One n8n instance serves thousands of clients through a `client_id` on every payload and horizontal workers. Full detail: `docs/REDESIGN_BRIEF.md`.

## How to use this repo with an AI agent

1. Start with `docs/REDESIGN_BRIEF.md`. It states the mission, constraints, and phase gates.
2. Use `docs/WORKFLOW_ANALYSIS.md` to understand what the current pipeline does before replacing it.
3. Rebuild against `docs/INSTANCE_NOTES.md` constraints if authoring workflows through the n8n MCP connector.
4. Treat the JSONs in `workflows/` as reference behavior, not as the foundation. The redesign replaces the storage and sending layers; it reuses the AI agent logic patterns only.
