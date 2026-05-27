# Prompt 04 — Pronunciation Cleanup

## When to Use
Mandatory step before sending any script to HeyGen or ElevenLabs. Fixes TTS failure points that cause unnatural rendering. Run after script generation, before render submission.

## Prompt

```
Review this avatar script for words or phrases the AI voice may mispronounce or render unnaturally.

Flag and rewrite:
1. Acronyms — spell phonetically with hyphens (GHL → G-H-L, MLS → M-L-S, CRM → C-R-M, ROI → R-O-I, CTR → C-T-R, AVD → A-V-D, SEO → S-E-O, TikTok → Tick Tock)
2. Numbers above 1,000 — write as words (12,000 → twelve thousand, $500k → five hundred thousand dollars)
3. Symbols — replace all ($ → dollars, % → percent, & → and, # → number, @ → at)
4. Em-dashes (—) — replace with a comma or period
5. Ellipses (...) — replace with a period
6. Homographs — rewrite ambiguous words (lead/lead → use "sales lead" or "to lead someone"; read/read → "to read" or "already read")
7. Brand names commonly butchered by TTS: HeyGen → Hey Gen, ElevenLabs → Eleven Labs, GoHighLevel → Go High Level, ClickFunnels → Click Funnels, Zapier → Zap-ee-ay
8. URLs — remove or rewrite as spoken (https://example.com → "example dot com")
9. Parenthetical asides — remove or integrate into sentence flow; TTS pauses awkwardly around them

Return ONLY the cleaned script. No preamble, no list of changes, no commentary.

Script:
[PASTE SCRIPT]
```

## Common Real Estate Tech Brand Fixes

| Written | TTS-Safe Version |
|---|---|
| GHL | G-H-L |
| GoHighLevel | Go High Level |
| HeyGen | Hey Gen |
| ElevenLabs | Eleven Labs |
| FollowUpBoss | Follow Up Boss |
| KvCore | K-V Core |
| BoomTown | Boom Town |
| Chime CRM | Chime C-R-M |
| Lofty (formerly Chime) | Lofty |
| Liondesk | Lion Desk |
| Sierra Interactive | Sierra Interactive |
| Ylopo | Why-lopo |
| Zurple | Zurple |

## Number Rewrite Reference

| Written | TTS-Safe |
|---|---|
| $1,200 | twelve hundred dollars |
| $12,000 | twelve thousand dollars |
| $1.2M | one point two million dollars |
| 3.5% | three point five percent |
| #1 | number one |
| 10x | ten times |
| 5-7 | five to seven |

## What NOT to Change
- Normal conversational words (don't over-correct)
- Brand names that are already phonetically obvious
- Proper nouns where there's only one reasonable pronunciation

## After Running This Prompt
- [ ] No symbols remain ($, %, &, #, @)
- [ ] All acronyms have hyphens between letters
- [ ] All numbers above 999 are written as words
- [ ] No em-dashes or ellipses
- [ ] No parenthetical asides
- [ ] No raw URLs
