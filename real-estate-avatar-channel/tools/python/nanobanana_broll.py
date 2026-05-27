"""
Nano Banana 2 B-roll generator — wraps Gemini 2.0 Flash image generation.
Requires: GEMINI_API_KEY in environment.

Usage:
    python nanobanana_broll.py --prompts broll-cues.json --output-dir ./broll/
"""

import os
import json
import time
import base64
import pathlib
import argparse
import requests

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
MODEL = "gemini-2.0-flash-exp"
API_KEY = os.environ["GEMINI_API_KEY"]

STYLE_SUFFIX = (
    "Cinematic, photorealistic, 16:9 aspect ratio, no human faces, "
    "professional real estate photography style, warm golden hour light."
)

# Free tier: 10 requests/min — keep requests at least 6s apart
DEFAULT_REQUEST_DELAY = 6.5


def generate_image(prompt: str, style_suffix: str = STYLE_SUFFIX) -> bytes:
    """Generate one image from a text prompt. Returns raw JPEG bytes."""
    full_prompt = f"{prompt} {style_suffix}"

    payload = {
        "contents": [{"parts": [{"text": full_prompt}]}],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }

    resp = requests.post(
        f"{GEMINI_API_BASE}/models/{MODEL}:generateContent",
        params={"key": API_KEY},
        json=payload,
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()

    parts = data["candidates"][0]["content"]["parts"]
    for part in parts:
        if "inlineData" in part:
            return base64.b64decode(part["inlineData"]["data"])

    raise ValueError("No image in Gemini response")


def generate_broll_from_cues(
    cues: list[dict],
    output_dir: str | pathlib.Path,
    request_delay: float = DEFAULT_REQUEST_DELAY,
) -> list[dict]:
    """
    Generate B-roll images for all cues where show_avatar == False.

    cues format:
        [{"timestamp_start": "0:00", "timestamp_end": "0:10",
          "prompt": "...", "show_avatar": false}, ...]

    Returns list of cues with added "image_path" field.
    """
    output_dir = pathlib.Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for i, cue in enumerate(cues):
        if cue.get("show_avatar", True):
            cue["image_path"] = None
            results.append(cue)
            continue

        slug = cue["timestamp_start"].replace(":", "-")
        output_path = output_dir / f"{slug}.jpg"

        print(f"[{i + 1}/{len(cues)}] Generating B-roll for {cue['timestamp_start']}–{cue['timestamp_end']}")

        try:
            image_bytes = generate_image(cue["prompt"])
            output_path.write_bytes(image_bytes)
            cue["image_path"] = str(output_path)
            print(f"  Saved: {output_path}")
        except requests.HTTPError as e:
            if e.response.status_code == 429:
                print("  Rate limited — waiting 30s")
                time.sleep(30)
                image_bytes = generate_image(cue["prompt"])
                output_path.write_bytes(image_bytes)
                cue["image_path"] = str(output_path)
            else:
                print(f"  Error: {e} — skipping")
                cue["image_path"] = None

        results.append(cue)

        if i < len(cues) - 1:
            time.sleep(request_delay)

    return results


def load_cues(cues_path: str | pathlib.Path) -> list[dict]:
    return json.loads(pathlib.Path(cues_path).read_text(encoding="utf-8"))


def save_manifest(cues: list[dict], manifest_path: str | pathlib.Path) -> None:
    pathlib.Path(manifest_path).write_text(
        json.dumps(cues, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate B-roll images from cue list")
    parser.add_argument("--prompts", required=True, help="JSON file of B-roll cues")
    parser.add_argument("--output-dir", required=True, help="Directory to save images")
    parser.add_argument("--manifest", help="Path to save updated cues manifest (optional)")
    parser.add_argument(
        "--delay",
        type=float,
        default=DEFAULT_REQUEST_DELAY,
        help="Seconds between API requests (default: 6.5)",
    )
    args = parser.parse_args()

    cues = load_cues(args.prompts)
    results = generate_broll_from_cues(cues, args.output_dir, request_delay=args.delay)

    if args.manifest:
        save_manifest(results, args.manifest)
        print(f"Manifest saved to: {args.manifest}")

    generated = sum(1 for c in results if c.get("image_path"))
    print(f"\nDone: {generated}/{len(results)} images generated")
