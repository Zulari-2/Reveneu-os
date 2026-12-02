# Workflow exports

The current Revenue OS pipeline exports. Originally 17 n8n workflow JSONs,
exported 2026-12-02 from the production instance. See
`docs/WORKFLOW_ANALYSIS.md` for descriptions of the legacy behavior and
`docs/REDESIGN_BRIEF_V3.md` (Chapter 6) for the approved migration map.

## Status on this branch (redesign-v3)

The 4 base64-encoded exports (`.json.b64`) that were corrupted by the
publishing pipeline were **retired on 2026-12-02** as part of the approved
v3 plan (Decision 5, `docs/REDESIGN_BRIEF_V3.md` Chapter 6). They remain
recoverable from git history on this branch. Their functions are replaced:

- `k8ooW1WFhtS34vuI_Lead_Scraper` → Crawl4AI research pipeline (the
  LinkedIn-scraping approach is dropped by design)
- `kZv8sqTUGw4ERYCr_Quick_Reply_Ruby` → Warmbly unified-inbox reply triage
  + one small n8n escalation playbook
- `YXPHJYZKhkFpzG49_Quick_Reply_Sally` → merged into the same playbook (the
  duplicate reply-handler copies finally become one)
- `Ekb6pF1IpqZ82oUT_AI_Appointmet_Settler` → Cal.com self-hosted + one n8n
  internal booking flow

## The remaining 13 exports

These stay as **reference behavior only** — they document what the legacy
pipeline does while it keeps running during the migration. They are not the
foundation for the new architecture:

- Sequence senders (`Email_1_T_2`, `Email_2_T_2`, `Email_3_T2`) → replaced by
  Warmbly sequences
- Engagement webhooks (`Email_opened`, `Link_Clicked`, `opted_out`) →
  replaced by Warmbly native engagement tracking and enforced suppression
  lists
- `Inbox_AI_Agent`, `Lead_Research`, `Email_Preparation`, `QDRANT_RAG` →
  replaced by Warmbly triage, Crawl4AI + pgvector, the LiteLLM drafting
  service, and one Postgres instead of two vector stores
- The 3 meeting workflows (`Meeting_Reminder_AI_Agent`,
  `Meeting_Confirmation`, `Meeting_preparation_AI_Agent`) → survive as
  smaller internal n8n flows, triggered by Cal.com webhooks

Once a replacement is live and proven (per the exit criteria in
`docs/REDESIGN_BRIEF_V3.md` Chapter 8), the corresponding export is retired
the same way: deleted, recoverable in git history.
