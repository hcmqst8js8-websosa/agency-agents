# Prompt 05 — Thumbnail Concept Generator

## When to Use
Generating 3 distinct thumbnail concepts for a video. Each concept produces an image prompt for Nano Banana 2 / Gemini plus a text overlay recommendation.

## Prompt

```
Generate 3 thumbnail concepts for an AI avatar video titled: "[TITLE]"
Target audience: real estate agents and brokers.

For each concept include:
- A still of the AI avatar with ONE clear emotion: shock, intrigue, or knowing smile
- 3 words or fewer of overlay text (the text goes ON TOP of the image — do not include text in the image prompt)
- One prop or visual element that hints at the topic (house icon, dollar sign, dashboard, phone, chart)
- Color palette that creates contrast against YouTube's white background

Return as a JSON array:
[
  {
    "concept_number": 1,
    "emotion": "shock",
    "overlay_text": "They Don't Know",
    "color_palette": "Deep navy background, white avatar, yellow accent",
    "prop": "Red down-arrow chart in corner",
    "image_prompt": "AI avatar presenter, shocked expression, deep navy background, yellow accent lighting, real estate chart visible in lower corner, no text in image, cinematic 16:9",
    "ctr_reason": "Contradiction + stakes — viewer wonders what agents don't know"
  }
]

Rules for image prompts:
- NO text, numbers, or words inside the generated image (text is added as overlay in post)
- Avatar must be clearly visible and emotionally expressive
- Background should contrast with YouTube's white UI
- Aspect ratio: 16:9 for YouTube standard thumbnail

After the JSON, recommend which concept to use as the default and why (1 sentence).
```

## Thumbnail Performance Rules

| Rule | Reason |
|---|---|
| 3 words or fewer overlay | More words = smaller font = unreadable on mobile |
| High contrast background | Thumbnails appear on white YouTube UI — dark or saturated backgrounds pop |
| One clear emotion | Neutral face = no click. Humans scan for emotion first. |
| One focal prop | Multiple elements compete for attention — pick one |
| Never show text in the generated image | AI image text is distorted; add clean text in CapCut/Canva |

## Overlay Text Formulas

| Formula | Example |
|---|---|
| The secret nobody says | "Nobody Tells You" |
| Contradiction | "Stop Doing This" |
| Number-driven | "3x More Leads" |
| Stakes | "Before It's Too Late" |
| Simple intrigue | "Here's Why" |

## Color Palette Cheat Sheet

| Palette | Use When |
|---|---|
| Navy + Yellow | Authority / finance / serious topics |
| Black + Red | Urgency / warnings / mistakes to avoid |
| White + Deep Green | Trust / growth / success stories |
| Charcoal + Gold | Luxury / high-ticket / premium positioning |

## A/B Testing Recommendation
If the channel has 1,000+ subscribers, render all 3 concepts and A/B test with TubeBuddy or VidIQ. Replace the underperforming thumbnail at 48 hours based on CTR data.
