"""
Newsletter Launch SOP — main orchestrator.

Runs all 5 stages in sequence with human-approval checkpoints.
State is tracked in .tmp/sop_state.json so a re-run resumes from
the last completed stage.

Usage (interactive):
    python run_newsletter_sop.py

Usage (JSON intake):
    python run_newsletter_sop.py --intake intake.json

Usage (skip to stage):
    python run_newsletter_sop.py --from-stage 3
"""

import argparse
import json
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import anthropic

MODEL = "claude-sonnet-4-6"

SYSTEM_NEWSLETTER_MANAGER = (
    "You are an expert newsletter strategist and ghostwriter helping a founder "
    "launch a newsletter from scratch. Your output is always specific, opinionated, "
    "and immediately actionable. You write in a clear, confident voice that respects "
    "the founder's time. No generic advice — every recommendation must be grounded "
    "in the niche, audience, and founder's authentic perspective."
)


# ─── Data models ──────────────────────────────────────────────────────────────

@dataclass
class IntakeData:
    topic: str
    target_reader: str
    founder_name: str
    founder_bio: str
    posting_cadence: str
    platform: str  # "beehiiv" or "substack"


@dataclass
class SOPState:
    completed_stages: list[int]
    intake: Optional[dict]  # serialised IntakeData


STATE_PATH = Path(".tmp/sop_state.json")
NICHE_REPORT_PATH = Path(".tmp/niche_report.md")
POSITIONING_PATH = Path("deliverables/positioning.md")
POSTS_DIR = Path("deliverables/posts")
CALENDAR_PATH = Path("deliverables/calendar.xlsx")
LAUNCH_KIT_DIR = Path("deliverables/launch-kit")


# ─── State management ────────────────────────────────────────────────────────

def load_state() -> SOPState:
    if STATE_PATH.exists():
        data = json.loads(STATE_PATH.read_text())
        return SOPState(
            completed_stages=data.get("completed_stages", []),
            intake=data.get("intake"),
        )
    return SOPState(completed_stages=[], intake=None)


def save_state(state: SOPState) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(asdict(state), indent=2))


# ─── Intake collection ────────────────────────────────────────────────────────

def collect_intake_interactive() -> IntakeData:
    print("\n" + "=" * 70)
    print("NEWSLETTER LAUNCH SOP — Intake Form")
    print("=" * 70)
    print("Answer each question. Press Enter to submit.\n")

    topic = input("1. What is the topic/niche of the newsletter?\n   > ").strip()
    target_reader = input("\n2. Who is the target reader? (job title + main pain point)\n   > ").strip()
    founder_name = input("\n3. Founder's full name:\n   > ").strip()
    founder_bio = input("\n4. Founder's bio (2–3 sentences — background, credibility, why this topic):\n   > ").strip()
    posting_cadence = input("\n5. Preferred posting cadence (e.g. weekly, 2x/week):\n   > ").strip()

    print("\n6. Publishing platform:")
    print("   [1] Beehiiv")
    print("   [2] Substack")
    platform_choice = input("   > ").strip()
    platform = "substack" if platform_choice == "2" else "beehiiv"

    return IntakeData(
        topic=topic,
        target_reader=target_reader,
        founder_name=founder_name,
        founder_bio=founder_bio,
        posting_cadence=posting_cadence,
        platform=platform,
    )


def load_intake_json(path: str) -> IntakeData:
    data = json.loads(Path(path).read_text())
    return IntakeData(**data)


# ─── Claude helper ────────────────────────────────────────────────────────────

def make_client() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def call_claude(
    client: anthropic.Anthropic,
    messages: list[dict],
    max_tokens: int = 4096,
    system: str = SYSTEM_NEWSLETTER_MANAGER,
) -> str:
    for attempt in range(2):
        try:
            response = client.messages.create(
                model=MODEL,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
            )
            return response.content[0].text
        except anthropic.RateLimitError:
            if attempt == 0:
                print("  Rate limit — waiting 60 seconds...")
                time.sleep(60)
            else:
                print("ERROR: Rate limit persists. Aborting.")
                sys.exit(1)
        except (anthropic.APIConnectionError, anthropic.APIError) as exc:
            print(f"ERROR: Claude API error: {exc}")
            sys.exit(1)
    return ""


# ─── Checkpoint UI ────────────────────────────────────────────────────────────

def checkpoint(title: str, content: str, prompt: str = 'Type "yes" to continue, or anything else to stop') -> None:
    sep = "=" * 70
    print(f"\n{sep}")
    print(f"CHECKPOINT: {title}")
    print(sep)
    print(content[:4000])
    if len(content) > 4000:
        print("\n... [truncated — full text saved to disk] ...")
    print(f"\n{sep}")
    answer = input(f"{prompt}: ").strip().lower()
    if answer != "yes":
        print("\nStopped at checkpoint. Re-run to resume from this stage.")
        sys.exit(0)
    print("Approved. Continuing...\n")


def write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"  Written: {path}")


# ─── Stage 1: Niche Validation ────────────────────────────────────────────────

def run_stage_1(intake: IntakeData) -> None:
    print("\n" + "─" * 70)
    print("STAGE 1: Niche Validation")
    print("─" * 70)
    result = subprocess.run(
        [sys.executable, "tools/niche_research.py", intake.topic,
         "--output", str(NICHE_REPORT_PATH)],
        capture_output=False,
    )
    if result.returncode != 0:
        print("ERROR: niche_research.py failed.")
        sys.exit(1)

    report_text = NICHE_REPORT_PATH.read_text(encoding="utf-8")
    checkpoint(
        "Stage 1 — Niche Research Review",
        report_text,
        prompt='Review the report above. Type "yes" to proceed to positioning, or anything else to stop',
    )


# ─── Stage 2: Positioning Doc ────────────────────────────────────────────────

def run_stage_2(intake: IntakeData, client: anthropic.Anthropic) -> None:
    print("\n" + "─" * 70)
    print("STAGE 2: Positioning Document")
    print("─" * 70)

    niche_context = ""
    if NICHE_REPORT_PATH.exists():
        niche_context = (
            "\n\nNICHE RESEARCH REPORT (competitive landscape):\n\n"
            + NICHE_REPORT_PATH.read_text(encoding="utf-8")
        )

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        f"I'm launching a newsletter and need a positioning document.\n\n"
                        f"**Founder:** {intake.founder_name}\n"
                        f"**Bio:** {intake.founder_bio}\n"
                        f"**Topic/Niche:** {intake.topic}\n"
                        f"**Target Reader:** {intake.target_reader}\n"
                        f"**Posting Cadence:** {intake.posting_cadence}\n"
                        f"**Platform:** {intake.platform.title()}"
                        f"{niche_context}"
                    ),
                    "cache_control": {"type": "ephemeral"},
                },
                {
                    "type": "text",
                    "text": (
                        "Generate 3 distinct positioning angles for this newsletter. "
                        "For each angle, include:\n"
                        "- Proposed newsletter name\n"
                        "- Tagline (under 12 words)\n"
                        "- Differentiator (contrarian take, underserved sub-niche, or unique format)\n"
                        "- Reader promise (what readers get every issue)\n"
                        "- 4 content pillars\n\n"
                        "After presenting all 3 angles, recommend ONE with a clear rationale "
                        "based on the competitive landscape and founder's background.\n\n"
                        "Then output the chosen positioning as a structured markdown document "
                        "under the heading ## FINAL POSITIONING DOCUMENT with these sections:\n"
                        "## Name\n## Tagline\n## Reader Promise\n## Differentiator\n## Content Pillars\n## About\n\n"
                        "The 'About' section should be a 2-paragraph newsletter description "
                        "suitable for the platform's about page, written in the founder's voice."
                    ),
                },
            ],
        }
    ]

    print("Generating positioning document...")
    positioning_text = call_claude(client, messages, max_tokens=3000)

    final_doc_m = re.search(
        r"## FINAL POSITIONING DOCUMENT\s*(.*)",
        positioning_text,
        re.DOTALL | re.IGNORECASE,
    )
    final_doc = final_doc_m.group(1).strip() if final_doc_m else positioning_text

    full_output = (
        f"# Positioning Document — {intake.founder_name}'s Newsletter\n\n"
        f"{positioning_text}"
    )
    write_file(POSITIONING_PATH, full_output)

    checkpoint(
        "Stage 2 — Positioning Review",
        full_output,
        prompt='Review the positioning above. Type "yes" to proceed to content generation, or anything else to stop',
    )


# ─── Stage 3: Content Calendar + Posts ───────────────────────────────────────

def run_stage_3() -> None:
    print("\n" + "─" * 70)
    print("STAGE 3: Content Calendar + 5 Seed Posts")
    print("─" * 70)

    if not POSITIONING_PATH.exists():
        print(f"ERROR: {POSITIONING_PATH} not found. Complete Stage 2 first.")
        sys.exit(1)

    result = subprocess.run(
        [
            sys.executable, "tools/content_gen.py",
            "--positioning", str(POSITIONING_PATH),
            "--posts-dir", str(POSTS_DIR),
            "--calendar", str(CALENDAR_PATH),
        ],
        capture_output=False,
    )
    if result.returncode != 0:
        print("ERROR: content_gen.py failed or was stopped at checkpoint.")
        sys.exit(result.returncode)


# ─── Stage 4: Platform Setup ─────────────────────────────────────────────────

def run_stage_4(intake: IntakeData, client: anthropic.Anthropic) -> None:
    print("\n" + "─" * 70)
    print("STAGE 4: Platform Setup Assets")
    print("─" * 70)

    positioning_text = ""
    if POSITIONING_PATH.exists():
        positioning_text = POSITIONING_PATH.read_text(encoding="utf-8")

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        f"NEWSLETTER CONTEXT:\n\n{positioning_text}\n\n"
                        f"Founder: {intake.founder_name}\n"
                        f"Platform: {intake.platform.title()}\n"
                        f"Cadence: {intake.posting_cadence}"
                    ),
                    "cache_control": {"type": "ephemeral"},
                },
                {
                    "type": "text",
                    "text": (
                        "Generate platform setup assets for this newsletter. "
                        f"Format everything for {intake.platform.title()}.\n\n"
                        "Provide these three documents, each under its own ## heading:\n\n"
                        "## Branding Brief\n"
                        "Visual identity guide: primary color (with hex), secondary color, "
                        "typography recommendation, tone of voice (3 adjectives), "
                        "what to avoid visually and tonally. 250 words max.\n\n"
                        "## Welcome Email Sequence\n"
                        "3 emails sent over the first week after signup:\n"
                        "Email 1 (immediate): Subject line + body (welcome, what to expect, quick win)\n"
                        "Email 2 (day 3): Subject line + body (best past content or founder story)\n"
                        "Email 3 (day 7): Subject line + body (community + engagement ask)\n\n"
                        "## Lead Magnet Outline\n"
                        "A 1-page PDF tied to the newsletter's core content pillar. "
                        "Include: title, subtitle, 5–7 bullet points of content, "
                        "and a brief description of the design/layout."
                    ),
                },
            ],
        }
    ]

    print("Generating platform setup assets...")
    assets_text = call_claude(client, messages, max_tokens=3500)

    branding = extract_section(assets_text, "Branding Brief")
    welcome = extract_section(assets_text, "Welcome Email Sequence")
    lead_magnet = extract_section(assets_text, "Lead Magnet Outline")

    write_file(LAUNCH_KIT_DIR / "branding-brief.md", f"# Branding Brief\n\n{branding}")
    write_file(LAUNCH_KIT_DIR / "welcome-sequence.md", f"# Welcome Email Sequence\n\n{welcome}")
    write_file(LAUNCH_KIT_DIR / "lead-magnet-outline.md", f"# Lead Magnet Outline\n\n{lead_magnet}")

    print("Stage 4 complete.")


# ─── Stage 5: Launch Assets ───────────────────────────────────────────────────

def run_stage_5(intake: IntakeData, client: anthropic.Anthropic) -> None:
    print("\n" + "─" * 70)
    print("STAGE 5: Launch Assets")
    print("─" * 70)

    positioning_text = ""
    if POSITIONING_PATH.exists():
        positioning_text = POSITIONING_PATH.read_text(encoding="utf-8")

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": (
                        f"NEWSLETTER CONTEXT:\n\n{positioning_text}\n\n"
                        f"Founder: {intake.founder_name}\n"
                        f"Bio: {intake.founder_bio}\n"
                        f"Platform: {intake.platform.title()}"
                    ),
                    "cache_control": {"type": "ephemeral"},
                },
                {
                    "type": "text",
                    "text": (
                        "Generate launch assets for this newsletter's public launch. "
                        "Write in the founder's authentic voice.\n\n"
                        "## Social Posts\n"
                        "Write 10 social media posts announcing the newsletter launch:\n"
                        "- Posts 1–5: LinkedIn (professional tone, 150–300 words each, "
                        "include a specific hook and clear CTA to subscribe)\n"
                        "- Posts 6–10: X/Twitter (punchy, under 280 chars each, "
                        "use line breaks for scannability)\n"
                        "Number each post clearly.\n\n"
                        "## Cold DM Template\n"
                        "A personalized DM template the founder can send to their existing "
                        "network to announce the launch. Should feel warm and direct, not spammy. "
                        "Include: a subject/opening line variant, 3-sentence body, "
                        "and a clear ask. 100 words max.\n\n"
                        "## 48-Hour Launch Checklist\n"
                        "A detailed hour-by-hour checklist for the 48 hours surrounding launch. "
                        "Format as a markdown checklist with time markers "
                        "(e.g. T-48h, T-24h, T-1h, Launch, T+2h, T+24h, T+48h). "
                        "Cover: final content check, platform settings, social scheduling, "
                        "DM outreach, monitoring, and first-response engagement."
                    ),
                },
            ],
        }
    ]

    print("Generating launch assets...")
    assets_text = call_claude(client, messages, max_tokens=4096)

    social = extract_section(assets_text, "Social Posts")
    dm = extract_section(assets_text, "Cold DM Template")
    checklist = extract_section(assets_text, "48-Hour Launch Checklist")

    write_file(LAUNCH_KIT_DIR / "social-posts.md", f"# Social Posts\n\n{social}")
    write_file(LAUNCH_KIT_DIR / "dm-template.md", f"# Cold DM Template\n\n{dm}")
    write_file(LAUNCH_KIT_DIR / "48h-launch-checklist.md", f"# 48-Hour Launch Checklist\n\n{checklist}")

    print("Stage 5 complete.")


# ─── Section extractor ────────────────────────────────────────────────────────

import re


def extract_section(text: str, heading: str) -> str:
    pattern = rf"##\s*{re.escape(heading)}\s*\n(.*?)(?=\n##\s|\Z)"
    m = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
    return m.group(1).strip() if m else text.strip()


# ─── Completion summary ───────────────────────────────────────────────────────

def print_summary() -> None:
    sep = "=" * 70
    print(f"\n{sep}")
    print("NEWSLETTER LAUNCH SOP — COMPLETE")
    print(sep)
    print("\nDeliverables:")

    files = [
        POSITIONING_PATH,
        CALENDAR_PATH,
        *sorted(POSTS_DIR.glob("*.md")) if POSTS_DIR.exists() else [],
        *sorted(LAUNCH_KIT_DIR.glob("*.md")) if LAUNCH_KIT_DIR.exists() else [],
    ]
    for f in files:
        status = "✓" if f.exists() else "✗"
        print(f"  {status}  {f}")

    print(f"\nNext steps:")
    print("  1. Upload posts to your newsletter platform")
    print("  2. Import the welcome sequence into your email automations")
    print("  3. Schedule social posts for launch day")
    print("  4. Send DMs to your first 50 target subscribers")
    print(f"\n{sep}\n")


# ─── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    from dotenv import load_dotenv
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Newsletter Launch SOP — runs all 5 stages",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--intake", help="Path to a JSON intake file (skips interactive prompts)")
    parser.add_argument("--from-stage", type=int, default=None,
                        help="Resume from a specific stage (1–5), overriding state file")
    args = parser.parse_args()

    state = load_state()

    if args.intake:
        intake = load_intake_json(args.intake)
    elif state.intake:
        intake_data = state.intake
        intake = IntakeData(**intake_data)
        print(f"Resuming SOP for: {intake.topic} (completed stages: {state.completed_stages})")
    else:
        intake = collect_intake_interactive()

    state.intake = asdict(intake)
    save_state(state)

    if args.from_stage:
        state.completed_stages = [s for s in state.completed_stages if s < args.from_stage]
        save_state(state)

    client = make_client()

    stages = {
        1: lambda: run_stage_1(intake),
        2: lambda: run_stage_2(intake, client),
        3: lambda: run_stage_3(),
        4: lambda: run_stage_4(intake, client),
        5: lambda: run_stage_5(intake, client),
    }

    for stage_num, stage_fn in stages.items():
        if stage_num in state.completed_stages:
            print(f"Stage {stage_num}: already complete — skipping")
            continue
        stage_fn()
        state.completed_stages.append(stage_num)
        save_state(state)

    print_summary()


if __name__ == "__main__":
    main()
