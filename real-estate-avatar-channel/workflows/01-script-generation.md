# Workflow 01 — Script Generation

## Purpose
Transform a raw topic idea into a production-ready avatar script with pronunciation cleanup and B-roll cue list.

## Trigger
A new row marked `APPROVED` in the `ideas` tab of the Google Sheet content calendar.

## Inputs
| Field | Source | Notes |
|---|---|---|
| `topic` | Google Sheet column B | Free-text topic or working title |
| `format` | Google Sheet column C | `long-form` or `shorts` |
| `avatar_id` | Google Sheet column D | HeyGen avatar ID to use for render |
| `cta` | Google Sheet column E | Specific CTA (lead magnet URL, etc.) |

## Steps

### Step 1 — Fetch approved ideas
N8N Google Sheets node polls for rows where `status == APPROVED` every 15 minutes.

### Step 2 — Generate avatar script
Send to Claude API using prompt `prompts/01-avatar-script-writer.md`.

**Variables injected:**
- `{TITLE}` ← topic
- `{LENGTH}` ← `60 seconds for Shorts` or `6–8 minutes for long-form`
- `{CTA}` ← cta field

**Output:** Two blocks — spoken script + B-roll cue list.

### Step 3 — Pronunciation cleanup
Pass script block through Claude using prompt `prompts/04-pronunciation-cleanup.md`.

**What gets fixed:**
- Acronyms spelled phonetically (GHL → G-H-L)
- Numbers written as words (12,000 → twelve thousand)
- Em-dashes and ellipses replaced with commas or periods
- Brand names verified for TTS rendering

### Step 4 — Save outputs
- Final script → Google Doc in `/scripts/[YYYY-MM-DD]-[slug].doc`
- B-roll cue list → Google Doc in `/broll-cues/[YYYY-MM-DD]-[slug].doc`
- Row status updated to `SCRIPTED` in Google Sheet

### Step 5 — Notify
Slack message to `#content-pipeline`: `"Script ready: [title] — review before render"`

## Error Handling
| Error | Action |
|---|---|
| Claude API timeout | Retry once after 10s, then alert Slack `#errors` |
| Google Sheet write failure | Log to N8N error log, retry 3x |
| Script output missing B-roll block | Re-run Claude with explicit B-roll instruction appended |

## Output Artifacts
- `scripts/[date]-[slug].doc` — clean spoken script
- `broll-cues/[date]-[slug].doc` — timestamp-matched cutaway prompts

## Next Workflow
→ `02-avatar-render.md` (trigger: script saved to Drive)
