# Workflow 03 — B-Roll Assembly

## Purpose
Generate B-roll images for each script segment using Nano Banana 2 (Gemini API), then compile all assets into a structured bundle for final video assembly.

## Trigger
Google Sheet row status = `RENDERED` (set by Workflow 02).

## Inputs
| Field | Source | Notes |
|---|---|---|
| `broll_doc_url` | Google Sheet column I | Drive URL of B-roll cue list |
| `render_mp4_url` | Google Sheet column J | Drive URL of avatar MP4 |
| `video_slug` | Google Sheet column K | URL-safe slug for folder naming |

## Steps

### Step 1 — Read B-roll cue list
Fetch the B-roll doc from Drive. Parse into array of objects:

```json
[
  {
    "timestamp_start": "0:00",
    "timestamp_end": "0:10",
    "prompt": "Aerial view of suburban neighborhood at golden hour, cinematic, no faces, 16:9",
    "show_avatar": false
  },
  ...
]
```

### Step 2 — Create asset bundle folder
Create folder in Drive: `/asset-bundles/[date]-[slug]/`

Sub-folders:
- `broll/` — generated images
- `audio/` — any extra audio assets
- `final/` — assembly output

### Step 3 — Generate B-roll images (loop)
For each cue where `show_avatar == false`:

`POST https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash-exp:generateContent`

```json
{
  "contents": [{
    "parts": [{
      "text": "{{prompt}} Cinematic, photorealistic, 16:9 aspect ratio, no human faces, professional real estate photography style."
    }]
  }],
  "generationConfig": {
    "responseModalities": ["IMAGE"]
  }
}
```

Save each image as `broll/[timestamp_start].jpg` in the asset bundle folder.

**Rate limit**: 10 req/min on free tier — add 6-second delay between requests.

### Step 4 — Fetch supplemental Pexels B-roll (optional)
For segments that need video clips instead of stills, query Pexels API:

`GET https://api.pexels.com/videos/search?query={{keyword}}&per_page=3`

Download top result clip to `broll/[timestamp_start]-video.mp4`.

### Step 5 — Drop avatar MP4 into bundle
Copy the render MP4 from `/renders/` into `/asset-bundles/[slug]/avatar.mp4`.

### Step 6 — Generate assembly manifest
Create `assembly-manifest.json` in the asset bundle:

```json
{
  "slug": "{{video_slug}}",
  "avatar_mp4": "avatar.mp4",
  "segments": [
    {
      "start": "0:00",
      "end": "0:10",
      "type": "broll",
      "asset": "broll/0:00.jpg"
    },
    {
      "start": "0:10",
      "end": "0:25",
      "type": "avatar",
      "asset": "avatar.mp4"
    }
  ]
}
```

### Step 7 — Update tracking and notify
- Google Sheet status = `BROLL_READY`
- Slack notify `#content-pipeline`: `"Asset bundle ready: [title] — open CapCut or trigger Submagic assembly"`

## Manual Assembly Path (CapCut)
If auto-assembly is not configured:
1. Open CapCut
2. Import `avatar.mp4` as base timeline
3. Use `assembly-manifest.json` timestamps to overlay B-roll at correct positions
4. Add auto-captions (CapCut built-in)
5. Export final MP4 to `final/[slug]-final.mp4`

## Automated Assembly Path (Submagic)
If Submagic API is configured, submit the asset bundle for automated cut-to-timing assembly with auto-captions.

## Error Handling
| Error | Action |
|---|---|
| Gemini API quota exceeded | Switch to Pexels fallback for remaining cues |
| Image generation fails for a cue | Log warning, use generic real-estate B-roll from Pexels |
| Asset bundle folder creation fails | Retry 3x, alert Slack |

## Output Artifacts
- `/asset-bundles/[slug]/` — complete asset bundle
- `/asset-bundles/[slug]/assembly-manifest.json` — timestamped cut sheet
- `/asset-bundles/[slug]/broll/*.jpg` — generated B-roll images
- `/asset-bundles/[slug]/avatar.mp4` — source avatar render

## Next Workflow
→ `04-publishing.md` (trigger: final MP4 in `final/` folder)
