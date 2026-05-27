# Workflow 02 — Script Writing

Scripts are generated automatically by N8N (Phase 1, step 10) using Prompt 5.3 after you approve an idea. This document covers the script format spec, how to review a generated script, and the handoff format to Phase 3 (Asset Generation).

**Prompts used:** 5.3 (script writing), 5.4 (script review)
**Feeds into:** `workflows/03-asset-generation.md`

---

## Script Anatomy

| Section | Timing | Word Count | Purpose |
|---------|--------|-----------|---------|
| Hook | 0–15s | ~40 words | Earn the next 30 seconds. No "Hey guys, welcome back." |
| Promise | 15–30s | ~30 words | Tell viewers exactly what they'll learn |
| Body — Section 1 | 30s–2m | ~200 words | First core point |
| Body — Section 2 | 2m–4m | ~200 words | Second core point |
| Body — Section 3 | 4m–6m | ~200 words | Third core point |
| Pattern interrupt | ~5m | ~20 words | Re-engage retention; change energy, ask a question |
| Body — Section 4 | 6m–8m | ~200 words | Fourth core point or case study with numbers |
| CTA | Final 30s | ~60 words | One clear next step: subscribe + lead magnet |

**Target:** 1,200–1,500 words at 150 wpm = 8–10 minutes

---

## Script Format Spec

Generated scripts must follow this formatting contract so the asset generation workflow can parse them reliably:

```
[HOOK]
...hook text...

[PROMISE]
...promise text...

[SECTION: Section Name]
...body text...

[B-ROLL: description of visual that should appear here]

...more body text...

[PATTERN_INTERRUPT]
...re-engagement text...

[CTA]
...call to action text...
```

**B-roll cue rules:**
- Minimum 8, maximum 20 cues per script
- Description must be image-generatable: no specific celebrity faces, no trademarked logos, no copyrighted artwork
- Written in present tense: "aerial drone shot of..." not "show a drone flying..."
- Include lighting and mood: "warm golden-hour light", "cool blue corporate office lighting"

---

## Script Review Checklist

Before marking a script approved, verify:

- [ ] Hook does not start with "Hey guys" or "Welcome back"
- [ ] Promise appears within first 30 seconds of read-time
- [ ] At least 3 distinct body sections with `[SECTION: Name]` headers
- [ ] B-roll cue count between 8 and 20
- [ ] All B-roll cues are faceless and licensable
- [ ] At least one real number or case study embedded in the body
- [ ] Pattern interrupt present between 4m–6m mark
- [ ] Single CTA at the end (not multiple competing asks)
- [ ] Word count 1,200–1,500 (use a word counter on the voiceover text, minus cue lines)
- [ ] No "in conclusion", "moreover", "as we discussed" filler phrases

You can run Prompt 5.4 to get an automated PASS/FAIL review from Claude before manual review.

---

## Running the Optional Auto-Review (Prompt 5.4)

Paste the generated script into Claude with Prompt 5.4 to get a structured review report:

```
python -c "
import anthropic, os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv('real-estate-channel/.env')
client = anthropic.Anthropic()
prompt_template = Path('real-estate-channel/prompts/5.4-script-review.md').read_text()
script = Path('path/to/script.md').read_text()
prompt = prompt_template.replace('[SCRIPT_TEXT]', script)
response = client.messages.create(model='claude-opus-4-5', max_tokens=1024, messages=[{'role': 'user', 'content': prompt}])
print(response.content[0].text)
"
```

---

## Handoff Format

Approved scripts are saved to Google Drive as:

```
{GOOGLE_DRIVE_FOLDER_ID}/scripts/script-{YYYY-MM-DD}-{slug}.md
```

To trigger Phase 3 (Asset Generation), POST to the Phase 2 N8N webhook:

```
POST https://your-n8n-instance/webhook/script-approved
Content-Type: application/json
{
  "script_drive_url": "https://drive.google.com/...",
  "slug": "ai-tools-for-agents-2026-05-12",
  "title": "7 AI Tools Every Real Estate Agent Needs in 2026"
}
```

N8N Phase 2 (`phase2-assets.json`) picks this up and begins asset generation automatically.
