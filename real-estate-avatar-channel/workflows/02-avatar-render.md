# Workflow 02 — Avatar Render

## Purpose
Submit the cleaned script to HeyGen, poll for render completion, and download the finished MP4 to Google Drive.

## Trigger
Google Sheet row status changes to `SCRIPTED` (set by Workflow 01).

## Inputs
| Field | Source | Notes |
|---|---|---|
| `script_doc_url` | Google Sheet column F | Drive URL of cleaned script |
| `avatar_id` | Google Sheet column D | HeyGen avatar ID |
| `voice_id` | Google Sheet column G | HeyGen voice ID (cloned voice) |
| `resolution` | Hardcoded | `1080p` |

## Steps

### Step 1 — Read script from Drive
N8N Google Drive node fetches the `.doc` content and extracts plain text.

### Step 2 — Submit render to HeyGen
`POST https://api.heygen.com/v2/video/generate`

```json
{
  "video_inputs": [{
    "character": {
      "type": "avatar",
      "avatar_id": "{{avatar_id}}",
      "avatar_style": "normal"
    },
    "voice": {
      "type": "text",
      "input_text": "{{script_text}}",
      "voice_id": "{{voice_id}}",
      "speed": 1.0
    },
    "background": {
      "type": "color",
      "value": "#f5f5f5"
    }
  }],
  "dimension": { "width": 1920, "height": 1080 },
  "aspect_ratio": "16:9"
}
```

Capture `video_id` from response.

### Step 3 — Poll render status
`GET https://api.heygen.com/v1/video_status.get?video_id={{video_id}}`

Poll every 60 seconds. Max 30 polls (30 minutes timeout).

Status values:
- `processing` → continue polling
- `completed` → proceed to Step 4
- `failed` → alert Slack `#errors`, update Sheet to `RENDER_FAILED`

### Step 4 — Download MP4
When status = `completed`, extract `video_url` from response and download to `/renders/[date]-[slug].mp4` in Google Drive.

### Step 5 — Update tracking
- Google Sheet column H = `video_id`
- Google Sheet status = `RENDERED`
- Slack notify `#content-pipeline`: `"Render complete: [title] — ready for B-roll assembly"`

## Error Handling
| Error | Action |
|---|---|
| HeyGen API 429 (rate limit) | Wait 60s, retry |
| Render `failed` status | Alert Slack, mark sheet `RENDER_FAILED`, stop |
| Poll timeout (30 min) | Alert Slack, mark sheet `RENDER_TIMEOUT` |
| Download failure | Retry 3x with exponential backoff, then alert |

## Output Artifacts
- `renders/[date]-[slug].mp4` — raw avatar render, 1080p

## Notes
- Average render time: 3–8 minutes for a 6-min video
- Do not submit renders for short clips that haven't been test-approved
- Always test a 30-second sample render before committing a full video's credits

## Next Workflow
→ `03-broll-assembly.md` (trigger: RENDERED status in Sheet)
