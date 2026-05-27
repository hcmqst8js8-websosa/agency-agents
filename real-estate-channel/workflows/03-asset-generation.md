# Workflow 03 — Asset Generation

Triggered by the script-approved webhook. Downloads the approved script from Drive, generates a voiceover MP3 via ElevenLabs, generates B-roll images and 3 thumbnail variants via Gemini, and uploads everything to a structured Google Drive folder. Sends a Slack notification with the asset folder URL for QA review.

**N8N flow:** `tools/n8n-flows/phase2-assets.json`
**Prompts used:** 5.5 (B-roll prompts), 5.6 (thumbnail concepts)
**Python scripts:** `tools/python/elevenlabs_tts.py`, `tools/python/nanobanana_image.py`
**Feeds into:** `workflows/04-assembly.md`

---

## Asset Inventory

Every video requires these assets before assembly can begin:

| Asset | Count | Format | Location |
|-------|-------|--------|----------|
| Voiceover | 1 | MP3 | `assets/{slug}/vo-{slug}.mp3` |
| B-roll images | 8–20 | PNG, 1920×1080 | `assets/{slug}/broll-{slug}-{n}.png` |
| Thumbnail variants | 3 | PNG, 1280×720 | `assets/{slug}/thumb-{slug}-{1-3}.png` |

All paths are relative to `GOOGLE_DRIVE_FOLDER_ID`.

---

## Step-by-Step

| Step | Tool | Input | Output | Human Required? |
|------|------|-------|--------|-----------------|
| 1. Webhook trigger | N8N Webhook | `{script_drive_url, slug, title}` | Trigger signal | No |
| 2. Download script | Google Drive node | Drive URL | Script markdown text | No |
| 3. Extract voiceover text | N8N Code node | Script markdown | Text with `[B-ROLL:...]` cues stripped | No |
| 4. Generate voiceover | ElevenLabs API | Clean script text | Binary MP3 stream | No |
| 5. Upload voiceover | Google Drive node | MP3 binary | `vo-{slug}.mp3` Drive URL | No |
| 6. Generate B-roll prompts | Claude API (Prompt 5.5) | Full script markdown | JSON array of image prompt objects | No |
| 7. Generate thumbnail concepts | Claude API (Prompt 5.6) | Title + hook | JSON array of 3 concept objects | No |
| 8. Loop: generate B-roll images | Gemini API (per prompt) | Image prompt string | PNG bytes | No |
| 9. Upload B-roll images | Google Drive node | PNG binary | `broll-{slug}-{n}.png` Drive URLs | No |
| 10. Loop: generate thumbnails | Gemini API (per concept) | Image prompt string | PNG bytes | No |
| 11. Upload thumbnails | Google Drive node | PNG binary | `thumb-{slug}-{1-3}.png` Drive URLs | No |
| 12. Update Sheets status | Google Sheets node | slug + asset URLs | Row updated to "assets_ready" | No |
| 13. Slack QA notification | Slack webhook | Asset folder URL | Slack message with Drive link | No |
| 14. **Human QA review** | Manual | Slack notification | POST to assets-ready webhook | **YES** |

---

## Running Scripts Locally (Alternative to N8N)

If you prefer to run asset generation outside of N8N:

```bash
# Step 1: Strip B-roll cues and generate voiceover
python real-estate-channel/tools/python/elevenlabs_tts.py \
  --text-file real-estate-channel/.tmp/vo-text.txt \
  --voice-id 21m00Tcm4TlvDq8ikWAM \
  --speed 1.0 \
  --output real-estate-channel/.tmp/vo-{slug}.mp3

# Step 2: Generate B-roll image prompts via Claude (Prompt 5.5),
#         save output JSON to .tmp/broll-prompts.json

# Step 3: Generate all B-roll images in batch
python real-estate-channel/tools/python/nanobanana_image.py \
  --prompt-file real-estate-channel/.tmp/broll-prompts.json \
  --output-dir real-estate-channel/.tmp/ \
  --prefix broll-{slug}

# Step 4: Generate thumbnail images (3 prompts from Prompt 5.6 output)
python real-estate-channel/tools/python/nanobanana_image.py \
  --prompt "cinematic aerial view of luxury real estate, golden hour lighting..." \
  --output-dir real-estate-channel/.tmp/ \
  --prefix thumb-{slug}-1
```

---

## Quality Gates

Before sending the assets-ready webhook, verify:

- [ ] Voiceover plays start to finish without gaps or robotic artifacts
- [ ] Voiceover duration 7–11 minutes (too short → script was truncated; too long → script ran over)
- [ ] All B-roll images are 1920×1080 minimum
- [ ] No faces clearly visible in B-roll (faceless channel requirement)
- [ ] No NSFW flags triggered (check Gemini safety filter output)
- [ ] 3 distinct thumbnail variants saved
- [ ] Thumbnails are legible at 320×180px (YouTube mobile thumbnail size)

---

## Triggering Assembly (Handoff)

Once QA passes, POST to the Phase 3 N8N webhook:

```
POST https://your-n8n-instance/webhook/assets-ready
Content-Type: application/json
{
  "slug": "ai-tools-for-agents-2026-05-12",
  "asset_folder_url": "https://drive.google.com/drive/folders/...",
  "script_drive_url": "https://drive.google.com/...",
  "title": "7 AI Tools Every Real Estate Agent Needs in 2026"
}
```

---

## Troubleshooting

| Issue | Likely Cause | Fix |
|-------|-------------|-----|
| ElevenLabs returns 400 | Text over 5,000 chars sent in one request | Script auto-splits at sentence boundaries; check that voiceover text extraction removed all `[B-ROLL:...]` and `[SECTION:...]` markers |
| Gemini image generation fails | Rate limit or safety filter triggered | Script retries 3× with exponential backoff; check `failed_prompts.json` in `.tmp/` for skipped prompts |
| Images are 1024×1024 instead of 1920×1080 | Gemini Flash returns square by default | Add aspect ratio instruction to each image prompt: "16:9 widescreen aspect ratio, landscape orientation" |
| Voiceover sounds robotic | Wrong model selected | Ensure `model_id` is `eleven_multilingual_v2`, not `eleven_monolingual_v1` |
