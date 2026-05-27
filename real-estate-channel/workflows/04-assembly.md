# Workflow 04 — Assembly & Upload

Triggered by the assets-ready webhook. Assembles the final video in Pictory.ai using the voiceover and B-roll images, generates title/description/tags via Claude, uploads the rendered MP4 to YouTube (scheduled 72 hours out), and notifies Slack with the video URL and publish time.

**N8N flow:** `tools/n8n-flows/phase3-publish.json`
**Prompts used:** 5.7 (title), 5.8 (description), 5.9 (tags)
**Python scripts:** `tools/python/youtube_upload.py`
**Feeds into:** `workflows/05-repurposing.md`

---

## Step-by-Step

| Step | Tool | Input | Output | Human Required? |
|------|------|-------|--------|-----------------|
| 1. Webhook trigger | N8N Webhook | `{slug, asset_folder_url, script_drive_url, title}` | Trigger signal | No |
| 2. List asset files | Google Drive node | Asset folder URL | File list with download URLs | No |
| 3. Build Pictory request | N8N Code node | Voiceover URL + B-roll URL list | Pictory API request body | No |
| 4. Submit to Pictory | Pictory API | Request body | `job_id` | No |
| 5. Poll Pictory status | HTTP Request (polling loop) | `job_id` | Status: rendering / complete / failed | No |
| 6. Extract video URL | N8N Code node | Completed Pictory response | MP4 download URL | No |
| 7. Generate title variants | Claude API (Prompt 5.7) | Video topic + keywords | JSON array of 5 titles | No |
| 8. Generate description | Claude API (Prompt 5.8) | Title + script summary | Full YouTube description text | No |
| 9. Generate tags | Claude API (Prompt 5.9) | Topic + primary keyword | Comma-separated tag string | No |
| 10. Upload to YouTube | YouTube Data API v3 | MP4 + metadata | Video ID + scheduled URL | No |
| 11. Log to Sheets | Google Sheets node | Video ID + metadata | Row in `Videos` tab | No |
| 12. Slack notification | Slack webhook | YouTube URL + publish time | Slack message | No |

---

## Google Sheets Structure

**Tab: `Videos`**

| Column | Value |
|--------|-------|
| A: `date` | ISO date uploaded |
| B: `slug` | Video slug |
| C: `title` | Final title used |
| D: `youtube_url` | `https://youtube.com/watch?v={video_id}` |
| E: `publish_at` | Scheduled publish datetime (UTC) |
| F: `status` | uploaded → published → repurposed |
| G: `views_7d` | Populated by a separate weekly analytics job |

---

## Pictory API Request Structure

Pictory assembles video by mapping voiceover audio to a timeline of images with automatic subtitle captions. The N8N Code node builds this body:

```json
{
  "videoName": "{slug}",
  "videoDescription": "Auto-generated",
  "language": "en",
  "scenes": [
    {
      "text": "[voiceover segment 1]",
      "voiceOver": true,
      "splitTextOnNewLine": true,
      "splitTextOnPeriod": true,
      "background": {
        "type": "image",
        "src": "{b-roll image 1 URL}"
      }
    }
  ],
  "audio": {
    "aiVoiceOver": { "speaker": "Matthew", "speed": "100", "amplifyLevel": "1" },
    "autoBackgroundMusic": true,
    "backGroundMusicVolume": 0.5
  },
  "brandLogo": { "url": "", "verticalAlignment": "top", "horizontalAlignment": "right" }
}
```

Note: If using your own ElevenLabs voiceover (preferred), use the `voiceOver.mediaUrl` field pointing to your Drive-hosted MP3, rather than `audio.aiVoiceOver`.

---

## YouTube Upload Settings

| Field | Value |
|-------|-------|
| Category | `27` (Education) |
| Privacy | `private` initially; `publishAt` set to now+72h |
| License | `youtube` (standard) |
| Made for kids | `false` |
| Embeddable | `true` |

The 72-hour buffer gives time to QA the scheduled video in YouTube Studio before it goes live. Change to `public` immediately if you want to publish sooner.

---

## Running the Upload Script Locally

```bash
python real-estate-channel/tools/python/youtube_upload.py \
  --video-file real-estate-channel/.tmp/final.mp4 \
  --title "7 AI Tools Every Real Estate Agent Needs in 2026" \
  --description "$(cat real-estate-channel/.tmp/description.txt)" \
  --tags "real estate ai,ai tools for agents,real estate technology 2026,proptech" \
  --category-id 27 \
  --privacy private \
  --publish-at 2026-05-15T18:00:00Z
```

Output JSON:
```json
{"videoId": "dQw4w9WgXcQ", "url": "https://youtube.com/watch?v=dQw4w9WgXcQ", "status": "private"}
```

---

## Troubleshooting

| Issue | Likely Cause | Fix |
|-------|-------------|-----|
| Pictory job stuck in "rendering" | Large video or server queue | Poll interval is 60s; increase N8N Wait node timeout from 10m to 30m |
| YouTube upload returns 403 | OAuth token expired or wrong scopes | Re-run the OAuth2 flow to get a fresh `YOUTUBE_REFRESH_TOKEN`; ensure scope includes `https://www.googleapis.com/auth/youtube.upload` |
| Video renders without audio | Voiceover URL requires auth | Ensure Drive file sharing is set to "Anyone with link can view" before passing URL to Pictory |
| Description truncated at 5,000 chars | Prompt 5.8 generated too much text | Add a max-length instruction to Prompt 5.8: "Keep total description under 4,500 characters" |
