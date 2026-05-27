# Prompt 01 — Avatar-Friendly Script Writer

## When to Use
Writing long-form (6–8 min) or Shorts (60s) scripts for an AI avatar presenter. Produces two output blocks: the spoken script and a B-roll cue list.

## Prompt

```
You are writing a script for an AI avatar presenter on a faceless real estate channel.
The avatar can: speak naturally, gesture subtly, hold eye contact.
The avatar CANNOT: walk around, hold props, point at things off-screen, change outfits mid-video.

Topic: [TITLE]
Length: [60 seconds for Shorts | 6–8 minutes for long-form]
CTA: [SPECIFIC CTA — free resource URL or lead magnet]
Tone: confident, conversational, slightly direct.

Rules:
- Write ONLY what the avatar speaks (no [B-roll] cues mixed in — those go in a separate output)
- Sentences average 10–14 words. Vary rhythm.
- No phrases the avatar will mispronounce: avoid acronyms unless spelled phonetically (say "G-H-L" not "GHL")
- No "as you can see on screen" — the avatar isn't pointing at anything yet
- Open with a 2-sentence hook that earns the next 15 seconds
- End with one specific CTA (not "subscribe" — make it a free resource or next step)
- Write numbers as words above 999 (twelve thousand, not 12,000)
- Replace all em-dashes with commas. Replace ellipses with periods.

Then in a SECOND output block labeled "B-ROLL CUES:", list every B-roll cutaway as a JSON array:
[
  {
    "timestamp_start": "0:00",
    "timestamp_end": "0:10",
    "prompt": "Aerial drone shot of a suburban cul-de-sac at golden hour, cinematic, no people",
    "show_avatar": false
  }
]

Cutaway rule: cut away from the avatar at least every 15 seconds for Shorts, every 25 seconds for long-form.
Match B-roll to the literal subject the avatar is discussing.
```

## Example Variables
- `[TITLE]` → "Why 90% of Real Estate Agents Lose Leads in the First Hour"
- `[LENGTH]` → "6–8 minutes for long-form"
- `[CTA]` → "Download the free 5-step lead follow-up template at [URL]"

## Output Format
**Block 1**: Plain spoken script, no stage directions.
**Block 2**: JSON array labeled `B-ROLL CUES:` — one object per segment where avatar should be off-screen.

## Quality Checks Before Sending to HeyGen
- [ ] No acronyms left un-phonetically-spelled
- [ ] All numbers above 999 written as words
- [ ] No em-dashes or ellipses
- [ ] No "as you can see" or "look at this" references
- [ ] Hook is 2 sentences and under 30 words total
- [ ] CTA is specific (not generic "subscribe" or "like")
