# Prompt 03 — B-Roll + Cutaway Prompt List

## When to Use
After a script is written. Takes the final spoken script and generates a per-timestamp B-roll cue list for Nano Banana 2 / Gemini image generation.

## Prompt

```
Take this avatar script and generate a B-roll cutaway schedule.

Script:
[PASTE SCRIPT]

Rules:
- For every 8–12 seconds of script, give one B-roll cue
- Cut away from the avatar at least every 15 seconds for Shorts, every 25 seconds for long-form
- When the avatar is ON SCREEN, set show_avatar: true. When cutting away, set show_avatar: false.
- B-roll prompts must be:
  - Cinematic and photorealistic
  - 16:9 aspect ratio
  - No human faces (AI content guidelines)
  - Matched to the LITERAL subject being discussed (if script mentions Zillow → show a listing interface; if it mentions a CRM → show a dashboard mockup; if it mentions a house tour → show an empty living room)

Return a JSON array with this exact structure:
[
  {
    "timestamp_start": "0:00",
    "timestamp_end": "0:12",
    "show_avatar": true,
    "prompt": null,
    "note": "Hook — avatar on screen for emotional connection"
  },
  {
    "timestamp_start": "0:12",
    "timestamp_end": "0:25",
    "show_avatar": false,
    "prompt": "Aerial view of a suburban neighborhood at golden hour, cinematic, no faces, 16:9",
    "note": "Establishing shot while avatar describes the market"
  }
]

Return ONLY the JSON array. No preamble, no explanation.
```

## B-Roll Subject Reference for Real Estate

| Script Topic | B-Roll Visual |
|---|---|
| Lead generation | CRM dashboard with incoming leads, no faces |
| Market data / stats | Clean data visualization or chart on a monitor |
| Zillow / listing portals | Modern property listing UI on a laptop screen |
| Follow-up / email | Email inbox or automated message thread on screen |
| Home tours | Empty luxury living room, natural light, no people |
| Closing / contracts | Documents on a desk, pen, no faces |
| Agents / brokers | Empty modern real estate office interior |
| Mortgage / financing | Calculator, financial documents, no faces |
| Open house | Empty staged home interior, afternoon light |
| Commission / revenue | Abstract upward chart, clean design |
| Automation / AI tools | Code on a screen, futuristic dashboard mockup |
| Social media | Phone showing a social feed (no real profiles), no face |

## Style Modifiers to Add to Every Prompt
Append to every image prompt: `Cinematic, photorealistic, 16:9 aspect ratio, no human faces, professional real estate photography style.`

## Quality Check
- [ ] Avatar is ON screen for the first 3–5 seconds (hook needs face)
- [ ] No avatar hold exceeds 25 seconds
- [ ] Every cutaway prompt is specific, not generic ("luxury home exterior at dusk" beats "a house")
- [ ] JSON is valid and parseable
