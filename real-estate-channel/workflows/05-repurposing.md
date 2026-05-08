# Workflow 05 — Repurposing

Triggered automatically when the YouTube upload succeeds (Phase 3). Submits the uploaded video to Opus Clip to generate 3–5 Shorts clips, notifies Slack for clip approval, then schedules approved clips to YouTube Shorts, Instagram Reels, TikTok, and LinkedIn via Buffer with platform-native captions and hashtags.

**N8N flow:** `tools/n8n-flows/phase3-publish.json` (continuation nodes after upload)
**Prompts used:** 5.10 (short-form captions), 5.11 (hashtag sets)

---

## Step-by-Step

| Step | Tool | Input | Output | Human Required? |
|------|------|-------|--------|-----------------|
| 1. YouTube upload success event | N8N (from step 10 of phase3) | Video ID | Trigger signal | No |
| 2. Submit to Opus Clip | Opus Clip API | YouTube video URL | `job_id` | No |
| 3. Poll clip status | HTTP Request (polling loop) | `job_id` | Status + clip preview URLs when done | No |
| 4. Format Slack approval | N8N Code node | Clip preview URLs | Block Kit message with clip thumbnails | No |
| 5. Slack clip review | Slack webhook | Clip preview URLs | Notification sent | No |
| 6. **Human approves clips** | Slack | Notification | Approved clip IDs POSTed to webhook | **YES** |
| 7. Generate captions | Claude API (Prompt 5.10) | Clip topic + platform | JSON with caption per platform | No |
| 8. Generate hashtags | Claude API (Prompt 5.11) | Clip topic + platform | JSON with hashtag array per platform | No |
| 9. Schedule to Buffer | Buffer API (per platform) | Clip URL + caption + hashtags | Scheduled post IDs | No |
| 10. Update Sheets status | Google Sheets node | slug | `Videos` row updated to "repurposed" | No |

---

## Platform Distribution Schedule

Stagger posts over 7 days to maximize each platform's algorithm window:

| Platform | Post Timing | Caption Style | Hashtag Count |
|----------|------------|---------------|---------------|
| YouTube Shorts | Day 1 (same day as long-form) | Keyword-first, descriptive | 3 tags |
| Instagram Reels | Day 2 | Aesthetic, aspirational, location tags optional | 10–15 tags |
| TikTok | Day 3 | Conversational, trending hooks, lowercase | 3–5 tags |
| LinkedIn | Day 5 | Professional framing, insight-led | 3–5 tags |

---

## Opus Clip Settings

When submitting to Opus Clip, configure:
- **Clip duration:** 30–60 seconds (optimal for all four platforms)
- **Clip count:** 5 (Opus selects the highest-scoring moments automatically)
- **Captions:** Enable auto-captions (Opus Clip's built-in)
- **Virality score threshold:** Filter clips below 70 virality score

---

## Caption Guidelines per Platform

**YouTube Shorts:** Start with the primary keyword. Keep it under 100 characters. Add a question to drive comments.
```
AI tools for real estate agents are changing the game 🏡 Which tool are YOU using?
```

**Instagram Reels:** Lead with a hook, add lifestyle context, use line breaks for scannability.
```
The AI workflow that's closing 3 extra deals a month 👇

Real estate agents are sleeping on this.

Drop a 🏠 if you want the full tutorial link.
```

**TikTok:** Sound like a real person. Lowercase. Energy in the first 3 words.
```
okay but this ai tool just saved me 6 hours this week 😭 watch till the end
```

**LinkedIn:** Professional tone, lead with the insight, end with a question for engagement.
```
I built an AI workflow that handles real estate lead follow-up automatically.

Here's what I learned after testing it with 47 agents:

What's the biggest time sink in your agency right now?
```

---

## Approving Clips (Manual Step)

When the Slack notification arrives with clip previews:
1. Watch each clip preview (links in the Slack message)
2. Select 2–3 clips that have strong hooks and standalone value
3. POST approved clip IDs to the clips-approved webhook:
   ```
   POST https://your-n8n-instance/webhook/clips-approved
   Content-Type: application/json
   {"slug": "ai-tools-2026-05-12", "approved_clip_ids": ["clip_abc123", "clip_def456"]}
   ```
4. Buffer scheduling proceeds automatically for approved clips only.

---

## Reporting

A separate weekly N8N cron (not included in these phase flows) pulls clip performance from Buffer and YouTube analytics and appends a `shorts_views_7d` column to the `Videos` Sheets tab.

Track:
- Shorts view count vs. long-form view count (Shorts should drive 3–5× the raw view volume)
- Profile visits from Shorts (leading indicator of subscriber growth)
- Link clicks in bio (leading indicator of lead gen from Reels/TikTok)

---

## Troubleshooting

| Issue | Likely Cause | Fix |
|-------|-------------|-----|
| Opus Clip takes over 30 minutes | Long video or server queue | Poll interval is 2 minutes; increase timeout to 60 minutes for videos over 15 minutes |
| Buffer rejects TikTok posts | TikTok requires direct video upload, not a URL | Download the clip MP3 and upload the binary to Buffer instead of passing the Opus Clip URL |
| Clips have wrong aspect ratio | Opus Clip defaulted to 16:9 output | Set `aspect_ratio: "9:16"` in the Opus Clip API request body |
| LinkedIn posts show no preview | LinkedIn doesn't auto-generate previews for uploaded video | Always include a thumbnail image when scheduling LinkedIn video via Buffer |
