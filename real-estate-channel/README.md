# Faceless Real Estate AI Channel — Content Pipeline

A complete AI-powered pipeline for a faceless YouTube real estate channel. YouTube-primary with automatic repurposing to Shorts, Reels, and TikTok. Designed to double as a lead-gen flywheel for an AI automation agency.

**Default sub-niche:** AI Tools for Real Estate Agents (configurable via `[NICHE]` placeholder in prompts).

---

## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Python 3.11+ | For local script execution |
| N8N (self-hosted or cloud) | Workflow orchestration; v1.x required |
| Anthropic account | Claude API for all AI writing tasks |
| ElevenLabs account | Starter plan ($22/mo) or higher |
| Google Cloud project | Gemini API + YouTube Data API v3 + Drive API + Sheets API enabled |
| Pictory.ai account | Video assembly automation |
| Opus Clip account | Long-form → Shorts clipping |
| Buffer account | Multi-platform social scheduling |

---

## Quickstart

```bash
# 1. Copy and fill in your credentials
cp real-estate-channel/.env.example real-estate-channel/.env
# Edit .env with your API keys

# 2. Create runtime directories (gitignored)
mkdir -p real-estate-channel/.tmp real-estate-channel/deliverables

# 3. Install Python dependencies
pip install -r real-estate-channel/tools/python/requirements.txt

# 4. Import N8N workflows
#    In N8N: Settings > Import from file > select each JSON in tools/n8n-flows/
#    Then substitute PLACEHOLDER credential IDs with your real N8N credential IDs

# 5. Trigger Phase 1 manually in N8N to verify the pipeline end-to-end
```

---

## Pipeline Overview

| Phase | Workflow Doc | N8N Flow | Manual Steps |
|-------|-------------|----------|--------------|
| 1. Idea Generation | `workflows/01-idea-generation.md` | `tools/n8n-flows/phase1-ideas.json` | Approve ideas in Slack |
| 2. Script Writing | `workflows/02-script-writing.md` | (Claude nodes in phase1) | Review script in Drive |
| 3. Asset Generation | `workflows/03-asset-generation.md` | `tools/n8n-flows/phase2-assets.json` | QA voice + images |
| 4. Assembly & Upload | `workflows/04-assembly.md` | `tools/n8n-flows/phase3-publish.json` | Verify video in Pictory |
| 5. Repurposing | `workflows/05-repurposing.md` | (phase3 continued) | Approve Shorts, Buffer schedule |

---

## Prompt Library

| Prompt | Purpose |
|--------|---------|
| `prompts/5.1-idea-generation.md` | Generate 10 video ideas from niche + context |
| `prompts/5.2-idea-scoring.md` | Score and rank 10 ideas; output top 5 |
| `prompts/5.3-script-writing.md` | Write full 8-min video script with B-roll cues |
| `prompts/5.4-script-review.md` | Self-review checklist: PASS/FAIL with flags |
| `prompts/5.5-broll-prompts.md` | Extract B-roll cues → Gemini image prompts |
| `prompts/5.6-thumbnail-concepts.md` | Generate 3 thumbnail concepts for A/B testing |
| `prompts/5.7-video-title.md` | 5 SEO-optimized title variants |
| `prompts/5.8-video-description.md` | Full YouTube description with timestamps + CTAs |
| `prompts/5.9-tags.md` | YouTube tags array (15–20 mixed broad/long-tail) |
| `prompts/5.10-shorts-captions.md` | Platform-specific captions for each Short clip |
| `prompts/5.11-hashtag-sets.md` | Per-platform hashtag sets for repurposed clips |

---

## Python CLI Scripts

All scripts load `.env` automatically via python-dotenv. Run from the repo root.

```bash
# Generate voiceover MP3 from script text
python real-estate-channel/tools/python/elevenlabs_tts.py \
  --text-file path/to/script.txt --output real-estate-channel/.tmp/vo-slug.mp3

# Generate B-roll images from prompt JSON (output of prompt 5.5)
python real-estate-channel/tools/python/nanobanana_image.py \
  --prompt-file real-estate-channel/.tmp/broll-prompts.json \
  --output-dir real-estate-channel/.tmp/ --prefix broll-slug

# Upload video to YouTube (scheduled 72h out)
python real-estate-channel/tools/python/youtube_upload.py \
  --video-file real-estate-channel/.tmp/final.mp4 \
  --title "Your Title" --description "..." --tags "tag1,tag2" \
  --privacy private --publish-at 2026-05-11T18:00:00Z
```

---

## Directory Layout

```
real-estate-channel/
├── .gitignore               ← ignores .tmp/, deliverables/, .env
├── .env.example             ← template for all required credentials
├── README.md                ← this file
├── workflows/               ← human-readable SOPs for each pipeline stage
├── prompts/                 ← 11 Claude prompt files with [PLACEHOLDER] syntax
├── tools/
│   ├── python/              ← CLI scripts for TTS, image gen, YouTube upload
│   └── n8n-flows/           ← importable N8N workflow JSON files
├── .tmp/                    ← gitignored; intermediate audio/image assets
└── deliverables/            ← gitignored; final MP4s, thumbnails, descriptions
```

---

## Monetization Layers (in order of speed)

1. **Agency lead gen** — pin a free lead magnet in every video description → GHL nurture → discovery call
2. **Affiliate** — link ElevenLabs, GHL, N8N cloud, and other tools you demo
3. **Digital product** — sell a Real Estate AI Toolkit on Whop ($47–$197)
4. **Sponsorships** — proptech CRM brands pay $500–$3k/integration at 5k+ subs
5. **AdSense** — real estate CPM is $15–$40; active at 1k subs / 4k watch hours
