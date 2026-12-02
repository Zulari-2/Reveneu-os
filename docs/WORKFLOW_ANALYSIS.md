
Analyzed 2026-12-02 from the production n8n instance (17 workflows, all inactive at export time). Sub-workflow IDs referenced below are internal n8n IDs.

### Architecture overview

```mermaid
flowchart LR
  subgraph SOURCING["Lead sourcing"]
    apify["Apify: Apollo scraper actor"]
    relevance["Relevance AI: LinkedIn profiles and posts"]
  end

  subgraph RESEARCH["Research and scoring"]
    perplexity["Perplexity API"]
    apileague["Apileague web search"]
    trustpilot["TrustPilot reviews"]
    agents1["Groq and OpenAI agents: ICP, pain points, similarities"]
  end

  subgraph SEQUENCE["Email sequence"]
    prep["Email Preparation: writes emails 1 to 3"]
    e1["Email_1"]
    e2["Email_2"]
    e3["Email_3"]
    gmail["Gmail: OAuth and REST API"]
    tracking["Webhooks: opened, clicked, unsubscribe"]
  end

  subgraph INBOX["Inbound handling"]
    inbox["Inbox AI Agent: triage, categorize, importance"]
    ghl["GoHighLevel: contacts, notes"]
    ruby["Ruby: sales reply agent"]
    sally["Sally: support reply agent"]
    telegram["Telegram: human-in-the-loop escalation"]
  end

  subgraph MEETINGS["Meetings"]
    settler["AI Appointment Settler: voice webhook, Groq STT, Gemini agent"]
    confirmation["Meeting Confirmation"]
    reminder["Meeting Reminder AI Agent"]
    meetgeek["MeetGeek API"]
    vixa["Vixa AI sub-workflow"]
    gcal["Google Calendar"]
  end

  subgraph KNOWLEDGE["Knowledge"]
    rag["QDRANT RAG: Google Drive to Qdrant Cloud"]
    qdrant["Qdrant Cloud: managed"]
    dash["Lovable dashboard"]
  end

  sheets[("Google Sheets: leads, replies, events, bookings")]

  apify --> sheets
  relevance --> agents1
  sheets --> prep --> e1 --> e2 --> e3
  e1 --> gmail
  e2 --> gmail
  e3 --> gmail
  gmail --> tracking --> sheets
  tracking --> inbox --> ruby
  inbox --> sally
  ruby --> gcal
  ruby --> telegram
  sally --> telegram
  inbox --> ghl
  settler --> gcal --> sheets
  reminder --> vixa
  meetgeek --> vixa
  rag --> qdrant
  qdrant --> ruby
  qdrant --> sally
  sheets --> dash
```

### Per-workflow descriptions

**1. Lead Scraper (`k8ooW1WFhtS34vuI`, 10 nodes).** Sub-workflow trigger. Builds an Apify search URL, runs the Apollo scraper actor (`nikita-sviridenko` Apollo), fetches results from the Apify dataset API, removes duplicates, applies a limit, extracts fields, upserts into Google Sheets.

**2. Lead Research (`bcBePPvedN9pR65L`, about 35 nodes).** Sub-workflow trigger plus manual trigger. Loops over leads with a limit. Research per lead: Perplexity (company research), Relevance AI (LinkedIn profiles and posts), TrustPilot (1-3 star reviews), Apileague web search. Five LangChain agents (Web Research, Similarities, Person + Company Profile, Pain Points + Solutions, ICP identifier) run on Groq and OpenAI models. Results embed into Qdrant and an in-memory vector store. Generates an HTML report, emails it via Gmail, and writes back to Sheets.

**3. Email Preparation (`jTvbB5ysgjmsqUdI`, about 28 nodes).** Schedule trigger. Reads leads from Sheets, re-runs the Perplexity / Relevance AI / TrustPilot enrichment, then generates a 3-email sequence with the OpenAI message node plus an Email Designer agent and an Analysis agent. Computes timezone, sender email, and an opt-out token per lead in Code nodes. Writes the sequence to Sheets. One Gmail send node.

**4-6. Email_1 T_2 (`vj0hK0s7f2IvXuLa`), Email_2 T_2 (`FGUgXfwLhgzU8jvO`, about 40 nodes), Email_3 T2 (`LewibqX6hVD6wWU2`, about 35 nodes).** Three near-identical sequence-step workflows. Schedule trigger, loop over leads with a limit, Wait nodes for pacing, reply checks (Gmail REST "Replied?" searches plus Gmail nodes), conditional sending of step N via Gmail REST API, update Sheets (`Replied = Yes`), merges for loop continuation. Email_2 and Email_3 additionally check earlier replies to decide whether to continue the sequence.

**7. Inbox AI Agent (`ZCc0tV0d9nex4rqP`, about 70 nodes).** Three schedule triggers. Lists unread Gmail messages via REST, fetches full message details and threads, parses email data, checks whether the sender exists in Google Sheets and in GoHighLevel (LeadConnector contacts API), creates contacts and notes in GoHighLevel if missing. A Categorisation chain and Importance Scoring chain (Groq) plus a Name Finder agent classify the message. Routes to two sub-workflows: Sales Agent (`sKOdI1101ltZR10Y`, Ruby) and CSR Agent (`mqRbXbjHD1XGWnV1`, Sally). Marks messages read, applies limits at several stages.

**8. Quick Reply Ruby (`kZv8sqTUGw4ERYCr`, about 120 nodes).** Sales reply agent, executed by another workflow. Contains an Email Agent, two Calendar Agents, three Revision Agents, five Name Finders, 11 structured output parsers, 10 OpenAI model nodes, one Groq model, three buffer-window memories, two think tools, and a Qdrant tool (`kamexa_information1`). Decides "Calendar or Email" with a chain. Books calls via Google Calendar (get_events tools plus Book in Call), sends availability and confirmation emails, escalates to Telegram for human-in-the-loop approval, and logs to at least 8 Sheets append-or-update nodes.

**9. Quick Reply Sally (`YXPHJYZKhkFpzG49`, about 45 nodes).** Customer-support reply agent, executed by another workflow. CSR Agent plus Revision Agent plus two Name Finders, Qdrant tool (`kamexa_information`), Gemini and HuggingFace embeddings, Gmail sends, Telegram HITL escalation, Sheets logging, an events HTTP node.

**10. QDRANT RAG (`pJpTO0wz9clvYi5l`, 52 nodes).** Webhook trigger `upsert`. Finds file IDs in a Google Drive folder, downloads, extracts text per file type (PDF, Word converted to Docs, TXT, Docs), extracts metadata with an information extractor, token-splits, embeds with HuggingFace inference and Gemini embeddings, upserts into a Qdrant Cloud collection, and deletes old chunks first. Notifies completion via Telegram and Gmail. Manages a collection-name list.

**11. Email opened (`nVBH28XdSMV1Zqob`, 6 nodes).** Webhook `Email_opened`. Sets fields, updates the lead row in Sheets. A Gmail node and manual trigger provide a test path.

**12. Link_Clicked (`nn9CyZ0wxRiEogMN`, 4 nodes).** Webhook `linked-clicked`. Sets fields, updates Sheets.

**13. opted out (`LTJGIsAeI8mQ61Go`, 4 nodes).** Webhook `unsubscribe`. Sets fields, updates the lead row in Sheets. Note: this marks the row but nothing in the send paths re-checks suppression before sending.

**14. Meeting Confirmation (`xjOl2igBRidvu4vm`, 10 nodes).** Scheduled/manual confirmation messaging around booked meetings, Gmail sends, Sheets reads and writes.

**15. Meeting preparation AI Agent (`FjiGKp5XWpBLFMIG`, 5 nodes).** Executed by another workflow. Pulls meetings from the MeetGeek API (`api-eu.meetgeek.ai/v1/meetings`), one HTTP request, a placeholder no-op node. This workflow is a stub: the "Replace me with your logic" node was never built out.

**16. Meeting Reminder AI Agent (`DysRSTKrn5GLcOZV`, 25 nodes).** Schedule trigger. Reads bookings from Sheets, computes time remaining, loops with If nodes, sends Gmail reminders through 10 copy-pasted send nodes, and calls the `Vixa AI` sub-workflow (`KDDXdRb26b3X8Lr0`, not included in this export) for meeting joining/transcription.

**17. AI Appointmet Settler (`Ekb6pF1IpqZ82oUT`, 23 nodes).** Webhook trigger `AI_Appointment` (voice-call pipeline). Groq speech-to-text node, file extraction, an "Atlas" agent on Gemini 2.5 Flash with buffer memory and a think tool, Google Calendar tools (get_availability, create_appointment), several HTTP requests, Sheets booking logs, and two webhook responses.

### External dependencies (all current, all recurring SaaS)

| Dependency | Used by | Role |
|---|---|---|
| Apify | Lead Scraper | Apollo.io data via scraper actor |
| Relevance AI | Lead Research, Email Preparation | LinkedIn profile and post scraping |
| Perplexity API | Lead Research, Email Preparation | Company research |
| Apileague (prod.api.market) | Lead Research | Web search |
| TrustPilot (public pages) | Lead Research, Email Preparation | Review mining |
| OpenAI API | Most agents | Drafting, extraction, parsers |
| Groq API | Inbox, Ruby, Sally, research chains | Fast classification and STT |
| Google Gemini | Sally, Settler | Agent reasoning |
| HuggingFace Inference | Lead Research, RAG | Embeddings and one chat model |
| Qdrant Cloud (managed) | RAG, Ruby, Sally | Vector store |
| GoHighLevel (LeadConnector) | Inbox AI Agent | CRM contacts and notes |
| MeetGeek | Meeting preparation | Meeting recordings |
| Vixa AI sub-workflow | Meeting Reminder | Meeting joining (not exported) |
| Calendly | Meeting flows | Booking links |
| Google Workspace | everywhere | Sheets (database), Gmail (sender), Calendar, Drive |
| Telegram | Ruby, Sally, RAG | Human-in-the-loop escalation |
| Lovable (zulari-ai-growth-hub) | dashboard | Client-facing UI |
| Sub-n8n clouds | cross-calls | kiaghasem, lead-geen-os, reveneu-os instances |

### Structural weaknesses

1. **Google Sheets is the database.** No transactions, no unique constraints, no concurrent-run safety. Dedupe relies on a Remove Duplicates node inside one run, not on the store.
2. **Suppression is not enforced.** The unsubscribe webhook marks a row. No workflow checks suppression before sending. This is a compliance defect, not a style choice.
3. **Sequence logic is copy-pasted.** Email_1/2/3 are near-identical graphs; Meeting Reminder repeats one send node 10 times; Ruby contains 11 output parsers and 10 model nodes. Every change must be made N times.
4. **No idempotency.** Re-running a sequence step can double-send. Nothing keys a send to (lead, step, run).
5. **Hard-coded single tenant.** One Gmail account, one Sheets spreadsheet, one Qdrant collection per client workflow cloned by hand.
6. **LinkedIn automation via Relevance AI** violates platform terms and the company's own stated rule that LinkedIn is never automated.
7. **Paid stack everywhere.** Apollo/Apify, Relevance AI, Perplexity, Apileague, MeetGeek, GoHighLevel, Qdrant Cloud, OpenAI: 9+ recurring SaaS dependencies before sending a single email.
8. **Fragile sub-workflow web.** Inbox routes by hard-coded workflow IDs; two referenced sub-workflows are not in this export (Sales/CSR were identified by ID only; `Vixa AI` missing).
9. **No warmup, no caps, no per-domain reputation management.** Gmail sending with shared reputation and no ramp logic.
10. **Meeting preparation is a stub.** The no-op node is still in place.

### What to keep from this pipeline

- The agent decomposition is sound: triage, categorize, score importance, extract names, revise drafts, HITL escalation.
- RAG-per-client (Qdrant from Drive docs) is the right pattern for "learns the client's voice"; port it to self-hosted pgvector.
- The reply taxonomy and importance scoring are worth preserving as prompts.
- The tracking webhooks (opened, clicked, unsubscribe) have the right shape; they just need enforcement and a real store.

---