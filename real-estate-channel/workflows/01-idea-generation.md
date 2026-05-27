# Workflow 01 — Idea Generation

Runs automatically every Monday at 8 AM UTC via N8N. Generates 10 video ideas, scores them, logs the top 5 to Google Sheets, and notifies Slack for human approval. Once you approve an idea, the workflow generates the full script and saves it to Google Drive.

**N8N flow:** `tools/n8n-flows/phase1-ideas.json`
**Prompts used:** 5.1 (idea generation), 5.2 (scoring), 5.3 (script writing)
**Output:** Script `.md` file in Google Drive `scripts/` subfolder

---

## Step-by-Step

| Step | Tool | Input | Output | Human Required? |
|------|------|-------|--------|-----------------|
| 1. Weekly cron trigger | N8N Schedule Trigger | — | Trigger signal | No |
| 2. Set context variables | N8N Set node | Niche, date | Context JSON | No |
| 3. Generate 10 ideas | Claude API (Prompt 5.1) | Context + niche | JSON array of 10 ideas | No |
| 4. Score all 10 ideas | Claude API (Prompt 5.2) | Ideas JSON | Scored + ranked list | No |
| 5. Filter top 5 | N8N Code node | Scored list | Top 5 array | No |
| 6. Log to Google Sheets | Google Sheets node | Top 5 array | Row entries in `Ideas` tab | No |
| 7. Send Slack notification | Slack webhook | Top 5 formatted | Block Kit message with idea list | No |
| 8. **Human approves idea** | Slack → Webhook | Notification | `{"idea_id": "..."}` POST | **YES** |
| 9. Fetch approved idea | Google Sheets node | idea_id | Idea row data | No |
| 10. Generate full script | Claude API (Prompt 5.3) | Approved idea details | Full script markdown | No |
| 11. Generate URL slug | N8N Code node | Video title | `slug` string | No |
| 12. Save to Google Drive | Google Drive node | Script markdown | Drive file URL | No |
| 13. Update Sheets status | Google Sheets node | idea_id + Drive URL | Row updated to "scripted" | No |
| 14. Notify script ready | Slack webhook | Drive URL | Slack message with review link | No |

---

## Google Sheets Structure

**Tab: `Ideas`**

| Column | Value |
|--------|-------|
| A: `date` | ISO date string (YYYY-MM-DD) |
| B: `idea_id` | Unique ID (e.g., `idea-2026-05-12-03`) |
| C: `title` | Video title from Claude |
| D: `hook_angle` | One-sentence hook description |
| E: `search_volume` | low / medium / high |
| F: `monetization` | ad / lead-gen / affiliate / product |
| G: `score` | Overall score 1–10 from Prompt 5.2 |
| H: `status` | pending → approved → scripted |
| I: `script_url` | Google Drive link (populated after script generation) |

---

## Approving an Idea (Manual Step)

When you receive the Slack notification:
1. Review the top 5 ideas in the message
2. Send a POST to the N8N approval webhook URL (pinned in Slack channel description):
   ```
   POST https://your-n8n-instance/webhook/idea-approval
   Content-Type: application/json
   {"idea_id": "idea-2026-05-12-03"}
   ```
   Or use the Slack action buttons if configured (requires Slack app setup with interactive payloads).
3. The workflow resumes automatically within seconds.

---

## Troubleshooting

| Issue | Likely Cause | Fix |
|-------|-------------|-----|
| Claude returns non-JSON text | Model added prose around the JSON block | The Code node strips markdown fences; check if Claude prefixed with extra explanation text |
| Sheets write fails | Drive/Sheets API quota exceeded or wrong Sheet ID | Check `GOOGLE_SHEETS_ID` in `.env`; verify Sheets API is enabled in Google Cloud Console |
| Slack notification not received | Webhook URL rotated or channel archived | Regenerate Slack Incoming Webhook; update `SLACK_WEBHOOK_URL` in `.env` |
| Webhook timeout waiting for approval | You didn't approve within N8N's execution timeout | Re-trigger manually by POSTing to the webhook URL with the idea_id from the Sheets row |
| Script too short | Claude returned under 1,200 words | Increase `max_tokens` in the Claude HTTP node from 2048 to 4096 |
