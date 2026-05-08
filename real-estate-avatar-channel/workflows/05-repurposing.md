# Workflow 05 — Repurposing

## Purpose
Convert each long-form video into 5 Shorts clips, schedule them across YouTube Shorts / Instagram Reels / TikTok, and automate daily comment replies.

## Trigger
Google Sheet row status = `SCHEDULED` (set by Workflow 04).

## Inputs
| Field | Source | Notes |
|---|---|---|
| `final_mp4_url` | Google Sheet column L | Source video for clipping |
| `youtube_video_id` | Google Sheet column O | Used for comment monitoring |
| `topic` | Google Sheet column B | Context for comment reply drafting |

## Steps

### Step 1 — Generate Shorts with Opus Clip
Submit the final MP4 to Opus Clip API for auto-clipping:

```
POST https://api.opus.pro/v1/clips
{
  "video_url": "{{final_mp4_url}}",
  "num_clips": 5,
  "min_duration": 30,
  "max_duration": 59,
  "aspect_ratio": "9:16",
  "add_captions": true
}
```

Poll for completion. Download 5 `.mp4` clips to `/repurposed/[slug]/shorts/`.

### Step 2 — Generate Shorts-specific titles and descriptions
For each clip, send clip transcript to Claude:

```
This is a 45-second clip from a real estate video about [topic].
Write:
1. YouTube Shorts title (under 50 chars, no hashtags in title)
2. Instagram caption (2-3 lines + 5 relevant hashtags)
3. TikTok caption (conversational, 1-2 lines + 3 hashtags)
Clip transcript: {transcript}
```

### Step 3 — Generate Shorts thumbnails
For each clip, generate a thumbnail using Gemini API. Use the same style as long-form thumbnails but vertically cropped (9:16).

### Step 4 — Schedule via Buffer
For each Short, create 3 posts in Buffer (one per platform):

```
POST https://api.bufferapp.com/1/updates/create.json
{
  "profile_ids": ["{{youtube_shorts_id}}", "{{instagram_id}}", "{{tiktok_id}}"],
  "media": { "video": "{{short_url}}", "thumbnail": "{{thumbnail_url}}" },
  "text": "{{platform_specific_caption}}",
  "scheduled_at": "{{staggered_publish_time}}"
}
```

Stagger schedule: 1 Short per day, starting 48 hours after the long-form video publishes.

### Step 5 — Daily comment reply automation (cron)
Runs every day at 9am UTC:

1. Fetch new comments on the YouTube video:
   ```
   GET https://www.googleapis.com/youtube/v3/commentThreads?videoId={{video_id}}&order=time
   ```

2. For each unanswered comment, send to Claude:
   ```
   Draft a reply to this YouTube comment on a real estate AI automation video.
   Be helpful, brief (1-2 sentences), end with a question or the lead magnet CTA.
   Channel tone: confident, practical, direct.
   Comment: {comment_text}
   ```

3. Post all draft replies to Slack `#comment-queue` for human approval.

4. After approval, post replies via YouTube API.

### Step 6 — Update tracking
- Google Sheet status = `LIVE`
- Slack weekly digest: shorts performance, comment engagement rate, top-performing clip

## Shorts Performance Targets
| Metric | Target |
|---|---|
| Views (first 7 days) | 1,000+ |
| Completion rate | 60%+ |
| Follow/subscribe rate | 0.5%+ |
| Click-through to long-form | 3%+ |

## Kill Rule
If a Short is below 500 views after 14 days, retire the format it used. Do not repurpose more content from that segment type until the hook formula is improved.

## Error Handling
| Error | Action |
|---|---|
| Opus Clip API failure | Fall back to manual: use timestamps from assembly manifest to cut clips |
| Buffer scheduling failure | Try direct API upload for each platform |
| Comment fetch returns 0 | Normal if video is new — retry after 24 hours |

## Output Artifacts
- `/repurposed/[slug]/shorts/*.mp4` — 5 Shorts clips
- `/repurposed/[slug]/shorts/thumbnails/*.jpg` — per-clip thumbnails
- Buffer scheduled posts (3 platforms × 5 clips = 15 scheduled posts)
- Daily comment queue in Slack `#comment-queue`
