"""
Claude-powered newsletter content generator.
Usage: python tools/content_gen.py --positioning deliverables/positioning.md
"""

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import anthropic
import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

MODEL = "claude-sonnet-4-6"
TARGET_MIN_WORDS = 800
TARGET_MAX_WORDS = 1200

SYSTEM_PROMPT = (
    "You are an expert newsletter content strategist and ghostwriter. "
    "Your job is to write compelling, substantive newsletter content based on "
    "the positioning document provided. Every post must earn its place — no filler, "
    "no generic advice. Each post requires: a strong hook that demands to be read, "
    "a well-structured body with clear takeaways, a concrete CTA, and 3 subject line variants."
)


# ─── Data model ───────────────────────────────────────────────────────────────

@dataclass
class PositioningDoc:
    name: str
    tagline: str
    reader_promise: str
    content_pillars: list[str]
    raw_text: str


# ─── Positioning parser ───────────────────────────────────────────────────────

def parse_positioning(path: Path) -> PositioningDoc:
    text = path.read_text(encoding="utf-8")

    def extract_field(patterns: list[str]) -> str:
        for pattern in patterns:
            m = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
            if m:
                return m.group(1).strip()
        return "Unknown"

    name = extract_field([
        r"^##\s*Name\s*\n+(.+)$",
        r"\*\*Name\*\*[:\s]+(.+)$",
        r"^Name[:\s]+(.+)$",
        r"^#\s+(.+)$",
    ])
    tagline = extract_field([
        r"^##\s*Tagline\s*\n+(.+)$",
        r"\*\*Tagline\*\*[:\s]+(.+)$",
        r"^Tagline[:\s]+(.+)$",
    ])
    reader_promise = extract_field([
        r"^##\s*Reader Promise\s*\n+(.*?)(?=^##|\Z)",
        r"\*\*Reader Promise\*\*[:\s]+(.+)$",
        r"^Reader Promise[:\s]+(.+)$",
    ])

    pillars_m = re.search(
        r"(?:^##\s*Content Pillars.*?)$\s*(.*?)(?=^##|\Z)",
        text, re.IGNORECASE | re.MULTILINE | re.DOTALL,
    )
    pillars: list[str] = []
    if pillars_m:
        for line in pillars_m.group(1).splitlines():
            line = line.strip().lstrip("-*•123456789.").strip()
            if line and not line.startswith("#"):
                pillars.append(line)

    if not pillars:
        pillars = ["Core Industry Insights", "Practical How-Tos", "Success Stories", "Tools & Resources"]

    return PositioningDoc(
        name=name,
        tagline=tagline,
        reader_promise=reader_promise,
        content_pillars=pillars,
        raw_text=text,
    )


# ─── Claude client ────────────────────────────────────────────────────────────

def make_client() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def call_claude(
    client: anthropic.Anthropic,
    messages: list[dict],
    max_tokens: int = 4096,
) -> str:
    for attempt in range(2):
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=max_tokens,
                system=SYSTEM_PROMPT,
                messages=messages,
            )
            return response.content[0].text
        except anthropic.RateLimitError:
            if attempt == 0:
                print("  Rate limit hit — waiting 60 seconds before retry...")
                time.sleep(60)
            else:
                print("ERROR: Rate limit persists after retry. Aborting.")
                sys.exit(1)
        except (anthropic.APIConnectionError, anthropic.APIError) as exc:
            print(f"ERROR: Anthropic API error: {exc}")
            sys.exit(1)
    return ""


# ─── Prompt builders ──────────────────────────────────────────────────────────

def positioning_cache_block(positioning: PositioningDoc) -> dict:
    return {
        "type": "text",
        "text": (
            "POSITIONING DOCUMENT (use as the authoritative brief for all content):\n\n"
            f"{positioning.raw_text}"
        ),
        "cache_control": {"type": "ephemeral"},
    }


def build_post_messages(
    post_number: int,
    pillar: str,
    positioning: PositioningDoc,
) -> list[dict]:
    return [
        {
            "role": "user",
            "content": [
                positioning_cache_block(positioning),
                {
                    "type": "text",
                    "text": (
                        f"Write Post #{post_number} for the '{positioning.name}' newsletter.\n\n"
                        f"Content Pillar: {pillar}\n\n"
                        f"Requirements:\n"
                        f"- Length: {TARGET_MIN_WORDS}–{TARGET_MAX_WORDS} words (body only, not counting subject lines)\n"
                        f"- Structure:\n"
                        f"  ## Hook  (first 2–3 sentences — make the reader need to keep reading)\n"
                        f"  ## [Body with 2–4 subheadings] (substantive, specific, actionable)\n"
                        f"  ## What To Do Next  (one clear CTA)\n"
                        f"  ## Subject Lines  (3 variants — curiosity, benefit, direct)\n"
                        f"- Voice must match the reader promise: {positioning.reader_promise}\n"
                        f"- Every paragraph must earn its place. No filler, no generic advice.\n"
                        f"- Write as {positioning.name} — maintain the newsletter's voice throughout.\n"
                    ),
                },
            ],
        }
    ]


def build_calendar_messages(positioning: PositioningDoc) -> list[dict]:
    return [
        {
            "role": "user",
            "content": [
                positioning_cache_block(positioning),
                {
                    "type": "text",
                    "text": (
                        f"Generate a 12-week content calendar for the '{positioning.name}' newsletter.\n\n"
                        f"Content pillars: {', '.join(positioning.content_pillars)}\n\n"
                        "Output a JSON array of exactly 12 objects. Each object must have:\n"
                        '  "week": integer 1–12\n'
                        '  "pillar": string (one of the content pillars)\n'
                        '  "topic": string (specific and actionable, not generic)\n'
                        '  "format": string (e.g. "deep dive", "list post", "case study", "interview", "roundup")\n'
                        '  "hook_idea": string (one compelling sentence)\n'
                        '  "cta": string (specific next step for the reader)\n\n'
                        "Distribute pillars evenly across the 12 weeks. "
                        "Make each topic specific and differentiated.\n\n"
                        "Output ONLY the JSON array — no markdown fencing, no preamble, no explanation."
                    ),
                },
            ],
        }
    ]


# ─── Word count utilities ─────────────────────────────────────────────────────

def word_count(text: str) -> int:
    return len(re.findall(r"\b\w+\b", text))


def fix_word_count(
    client: anthropic.Anthropic,
    post_text: str,
    post_number: int,
) -> str:
    wc = word_count(post_text)
    if TARGET_MIN_WORDS <= wc <= TARGET_MAX_WORDS:
        return post_text
    direction = "expand" if wc < TARGET_MIN_WORDS else "condense"
    target = TARGET_MIN_WORDS if wc < TARGET_MIN_WORDS else TARGET_MAX_WORDS
    print(f"  Post {post_number}: {wc} words — {direction}ing to ~{target} words...")
    messages = [
        {
            "role": "user",
            "content": (
                f"The following newsletter post is {wc} words. "
                f"Please {direction} it to be between {TARGET_MIN_WORDS} and {TARGET_MAX_WORDS} words "
                f"without weakening the substance. Keep the same structure, voice, and subject lines.\n\n"
                f"{post_text}"
            ),
        }
    ]
    return call_claude(client, messages)


# ─── Checkpoint ───────────────────────────────────────────────────────────────

def checkpoint(stage_name: str, preview_text: str) -> None:
    sep = "=" * 70
    print(f"\n{sep}")
    print(f"CHECKPOINT: {stage_name}")
    print(sep)
    print(preview_text[:3000])
    if len(preview_text) > 3000:
        print("\n... [truncated — full text saved to disk] ...")
    wc = word_count(preview_text)
    print(f"\n[Word count: {wc}]")
    print(f"\n{sep}")
    print("Review the content above.")
    answer = input('Type "yes" to continue, or anything else to stop: ').strip().lower()
    if answer != "yes":
        print("\nStopped at checkpoint. Re-run with the same inputs to resume from this stage.")
        sys.exit(0)
    print("Checkpoint approved. Continuing...\n")


# ─── Calendar XLSX writer ─────────────────────────────────────────────────────

def write_calendar_xlsx(calendar_data: list[dict], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "12-Week Calendar"

    headers = ["Week", "Pillar", "Topic", "Format", "Hook Idea", "CTA"]
    header_fill = PatternFill("solid", fgColor="1A1A2E")
    header_font = Font(bold=True, color="FFFFFF", size=11)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    pillar_colors = ["E8F4FD", "FDF2E9", "E9F7EF", "FEF9E7", "F4ECF7", "FDEDEC"]
    pillar_color_map: dict[str, str] = {}

    for row_idx, week in enumerate(calendar_data, 2):
        pillar = week.get("pillar", "")
        if pillar not in pillar_color_map:
            color = pillar_colors[len(pillar_color_map) % len(pillar_colors)]
            pillar_color_map[pillar] = color
        row_fill = PatternFill("solid", fgColor=pillar_color_map[pillar])

        values = [
            week.get("week"),
            pillar,
            week.get("topic", ""),
            week.get("format", ""),
            week.get("hook_idea", ""),
            week.get("cta", ""),
        ]
        for col, value in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col, value=value)
            cell.fill = row_fill
            cell.alignment = Alignment(wrap_text=True, vertical="top")

    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 42
    ws.column_dimensions["D"].width = 14
    ws.column_dimensions["E"].width = 52
    ws.column_dimensions["F"].width = 38
    ws.row_dimensions[1].height = 24

    wb.save(output_path)
    print(f"  Calendar written: {output_path}")


# ─── Post writer ──────────────────────────────────────────────────────────────

def write_post(post_text: str, post_number: int, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"{post_number:02d}.md"
    path.write_text(post_text, encoding="utf-8")
    wc = word_count(post_text)
    print(f"  Post {post_number:02d} written: {path}  ({wc} words)")
    return path


# ─── Generation flows ─────────────────────────────────────────────────────────

def generate_calendar(
    client: anthropic.Anthropic,
    positioning: PositioningDoc,
    output_path: Path,
) -> None:
    print("Generating 12-week content calendar...")
    messages = build_calendar_messages(positioning)
    raw = call_claude(client, messages, max_tokens=2048)
    try:
        calendar_data = json.loads(raw)
    except json.JSONDecodeError:
        m = re.search(r"\[.*\]", raw, re.DOTALL)
        if m:
            try:
                calendar_data = json.loads(m.group(0))
            except json.JSONDecodeError:
                print("WARNING: Could not parse calendar JSON. Writing raw output.")
                output_path.with_suffix(".md").write_text(raw, encoding="utf-8")
                return
        else:
            print("WARNING: Calendar response was not valid JSON. Writing as markdown.")
            output_path.with_suffix(".md").write_text(raw, encoding="utf-8")
            return
    write_calendar_xlsx(calendar_data, output_path)


def generate_posts(
    client: anthropic.Anthropic,
    positioning: PositioningDoc,
    posts_dir: Path,
) -> None:
    pillars = positioning.content_pillars

    print("Generating Post 1 (seed post for voice/tone review)...")
    messages = build_post_messages(1, pillars[0 % len(pillars)], positioning)
    post1 = call_claude(client, messages, max_tokens=3500)
    post1 = fix_word_count(client, post1, 1)
    write_post(post1, 1, posts_dir)

    checkpoint("Post 1 — Voice & Tone Review", post1)

    for post_num in range(2, 6):
        pillar = pillars[(post_num - 1) % len(pillars)]
        print(f"Generating Post {post_num} (pillar: {pillar})...")
        messages = build_post_messages(post_num, pillar, positioning)
        post_text = call_claude(client, messages, max_tokens=3500)
        post_text = fix_word_count(client, post_text, post_num)
        write_post(post_text, post_num, posts_dir)


# ─── Entry point ──────────────────────────────────────────────────────────────

def main() -> None:
    from dotenv import load_dotenv
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Generate newsletter content from a positioning document",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example: python tools/content_gen.py --positioning deliverables/positioning.md",
    )
    parser.add_argument("--positioning", default="deliverables/positioning.md")
    parser.add_argument("--posts-dir", default="deliverables/posts")
    parser.add_argument("--calendar", default="deliverables/calendar.xlsx")
    parser.add_argument("--skip-calendar", action="store_true",
                        help="Skip calendar generation and go straight to posts")
    args = parser.parse_args()

    positioning_path = Path(args.positioning)
    if not positioning_path.exists():
        print(f"ERROR: Positioning file not found: {positioning_path}")
        print("Complete Stage 2 (positioning) before running content generation.")
        sys.exit(1)

    client = make_client()
    positioning = parse_positioning(positioning_path)

    print(f"\nNewsletter: {positioning.name}")
    print(f"Tagline:    {positioning.tagline}")
    print(f"Pillars:    {', '.join(positioning.content_pillars)}\n")

    if not args.skip_calendar:
        generate_calendar(client, positioning, Path(args.calendar))

    generate_posts(client, positioning, Path(args.posts_dir))

    print("\nContent generation complete.")
    print(f"  Calendar: {args.calendar}")
    print(f"  Posts:    {args.posts_dir}/01.md – 05.md")


if __name__ == "__main__":
    main()
