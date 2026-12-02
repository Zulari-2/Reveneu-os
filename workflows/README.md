# Workflow exports

The 17 n8n workflow JSONs of the current Revenue OS pipeline. Exported 2026-12-02 from the production instance. See docs/WORKFLOW_ANALYSIS.md for descriptions and docs/REDESIGN_BRIEF.md for the redesign plan.

## Encoding note

Four exports are stored base64-encoded (`.json.b64`) because the publishing pipeline corrupted direct pushes of those files:

- `k8ooW1WFhtS34vuI_Lead_Scraper.json.b64`
- `kZv8sqTUGw4ERYCr_Quick_Reply_Ruby.json.b64`
- `YXPHJYZKhkFpzG49_Quick_Reply_Sally.json.b64`
- `Ekb6pF1IpqZ82oUT_AI_Appointmet_Settler.json.b64`

Decode with:

```bash
base64 -d k8ooW1WFhtS34vuI_Lead_Scraper.json.b64 > k8ooW1WFhtS34vuI_Lead_Scraper.json
```

or `certutil -decode file.b64 file.json` on Windows. The decoded file is standard n8n workflow JSON, importable via n8n (Workflows > Import from File).
