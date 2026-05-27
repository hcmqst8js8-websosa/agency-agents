# Workflow 04 — Publishing

## Purpose
Generate metadata, create a thumbnail, and schedule the final MP4 to YouTube with full SEO optimization.

## Trigger
Final MP4 exists in `/asset-bundles/[slug]/final/[slug]-final.mp4`.

## Inputs
| Field | Source | Notes |
|---|---|---|
| `final_mp4_url` | Google Sheet column L | Drive URL of assembled final video |
| `script_doc_url` | Google Sheet column F | Used to generate description and timestamps |
| `topic` | Google Sheet column B | Video title basis |
| `publish_date` | Google Sheet column M | Scheduled publish datetime (ISO 8601) |

## Steps

### Step 1 — Generate YouTube metadata
Send script to Claude API:

```
Given this real estate video script, generate:
1. Title (under 60 chars, includes primary keyword, curiosity-gap format)
2. Description (first 150 chars must hook without needing "Show more", include CTA link at top)
3. Tags (15 tags, mix of broad and long-tail real estate keywords)
4. Chapters (timestamp + chapter title every 60-90 seconds)
5. Pinned comment (first comment to post immediately after upload — drives engagement signal)

Script: {script}
CTA URL: {cta_url}
```

### Step 2 — Generate thumbnail concepts
Send topic to Claude using `prompts/05-thumbnail-prompt.md`.

Output: 3 concepts, each with:
- Nano Banana 2 image prompt
- Text overlay (3 words max)
- Predicted CTR reason

### Step 3 — Generate thumbnail images
Run each concept prompt through Gemini API (same call structure as B-roll generation).

Save as `thumbnails/[slug]-v1.jpg`, `v2.jpg`, `v3.jpg`.

### Step 4 — Select and finalize thumbnail
Default: use `v1.jpg` (first concept). Can be overridden in Google Sheet column N.

Add text overlay via Canvas API or CapCut export. Upload to Drive as `thumbnails/[slug]-final.jpg`.

### Step 5 — Upload to YouTube
Use YouTube Data API v3:

```
POST https://www.googleapis.com/upload/youtube/v3/videos?part=snippet,status
```

Payload:
- `title` — from Step 1
- `description` — from Step 1
- `tags` — from Step 1
- `categoryId` — `22` (People & Blogs) or `28` (Science & Technology)
- `privacyStatus` — `private` (schedule sets it to public)
- `publishAt` — ISO 8601 datetime from Sheet column M
- `madeForKids` — `false`
- `selfDeclaredMadeForKids` — `false`

**AI disclosure**: Set `containsSyntheticMedia: true` in upload settings if using avatar.

After upload, set thumbnail via:
```
POST https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={video_id}
```

### Step 6 — Post pinned comment
Immediately after upload, post the pinned comment from Step 1 via:
```
POST https://www.googleapis.com/youtube/v3/commentThreads
```
Then pin it via YouTube Studio (manual step — YouTube API does not support pinning).

### Step 7 — Update tracking
- Google Sheet column O = `youtube_video_id`
- Google Sheet status = `SCHEDULED`
- Slack notify: `"Scheduled: [title] → publishes [date] at [time]"`

## Error Handling
| Error | Action |
|---|---|
| YouTube upload quota exceeded (10,000 units/day) | Defer to next day, update Sheet publish_date |
| Thumbnail upload fails | Log warning, YouTube will use auto-generated thumbnail |
| Metadata generation incomplete | Re-run Claude call with explicit field requirements |

## Output Artifacts
- `thumbnails/[slug]-v1/v2/v3.jpg` — 3 thumbnail variants
- `thumbnails/[slug]-final.jpg` — selected thumbnail with text overlay
- YouTube video ID stored in Google Sheet

## Notes
- Always schedule 24+ hours out to allow YouTube processing
- Include AI disclosure per YouTube 2024+ policy or risk demonetization
- Title A/B testing: run 2 title variants if the channel has >1,000 subscribers (use TubeBuddy or VidIQ)

## Next Workflow
→ `05-repurposing.md` (trigger: SCHEDULED status in Sheet)
