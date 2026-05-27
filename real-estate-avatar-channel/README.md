# Real Estate Avatar Channel

End-to-end AI avatar content system for a faceless real estate channel targeting agency lead generation.

## Quick Start

1. Copy `.env.example` to `.env` and fill in API keys
2. Record your 2-minute avatar training clip (see `workflows/02-avatar-render.md`)
3. Train your HeyGen avatar and note the `avatar_id` and `voice_id`
4. Import the three N8N flows from `tools/n8n-flows/`
5. Add your first topic to the Google Sheet content calendar
6. Mark its status as `APPROVED` — automation handles the rest

## Folder Structure

```
real-estate-avatar-channel/
├── workflows/               Phase-by-phase production documentation
│   ├── 01-script-generation.md
│   ├── 02-avatar-render.md
│   ├── 03-broll-assembly.md
│   ├── 04-publishing.md
│   └── 05-repurposing.md
├── tools/
│   ├── python/              Standalone scripts for each API integration
│   │   ├── heygen_render.py
│   │   ├── nanobanana_broll.py
│   │   ├── elevenlabs_voice.py
│   │   └── youtube_upload.py
│   └── n8n-flows/           Import these into N8N
│       ├── phase1-script-render.json
│       ├── phase2-broll-assembly.json
│       └── phase3-publish-repurpose.json
├── prompts/                 Copy-paste prompts for Claude API
│   ├── 01-avatar-script-writer.md
│   ├── 02-hook-generator.md
│   ├── 03-broll-cutaway.md
│   ├── 04-pronunciation-cleanup.md
│   ├── 05-thumbnail-prompt.md
│   └── 06-shorts-script.md
├── assets/
│   ├── avatars/
│   │   ├── authority/       Training clips for formal avatar
│   │   └── teacher/         Training clips for casual avatar
│   └── brand/               Logos, lower-thirds, music
├── deliverables/            Final MP4s ready to publish
├── .tmp/                    Intermediate files (not committed)
└── .env.example             Environment variable template
```

## Pipeline Status Flow

```
APPROVED → SCRIPTED → RENDERING → RENDERED → BROLL_READY → FINAL_READY → SCHEDULED → LIVE
```

Each status is tracked in the Google Sheet content calendar. N8N flows trigger on status changes.

## Cost: ~$130–$180/mo

Minimum viable (HeyGen + Claude only): **$35/mo**

See `marketing/marketing-ai-avatar-real-estate.md` for full tool stack and cost breakdown.

## Agent

The AI agent for this system lives at:
`../marketing/marketing-ai-avatar-real-estate.md`
