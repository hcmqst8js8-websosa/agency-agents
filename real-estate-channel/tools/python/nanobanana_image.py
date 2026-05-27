"""
Generate images via Google Gemini Flash image generation API.
Supports single prompt mode and batch mode (JSON file from Prompt 5.5 or 5.6 output).

Usage:
  # Single image
  python nanobanana_image.py --prompt "cinematic aerial view of luxury real estate..." --prefix thumb-slug-1

  # Batch B-roll from Prompt 5.5 JSON output
  python nanobanana_image.py --prompt-file ../../.tmp/broll-prompts.json --output-dir ../../.tmp/ --prefix broll-slug
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
MAX_RETRIES = 3
RETRY_BASE_DELAY = 2


def generate_image(prompt: str, output_path: Path, fmt: str = "png") -> bool:
    if not GOOGLE_API_KEY:
        sys.exit("Error: GOOGLE_API_KEY not set in environment or .env file")

    try:
        import google.generativeai as genai
        from PIL import Image
    except ImportError:
        sys.exit("Error: Missing dependencies. Run: pip install google-generativeai Pillow")

    genai.configure(api_key=GOOGLE_API_KEY)

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            model = genai.GenerativeModel("gemini-2.0-flash-exp")
            response = model.generate_content(
                contents=prompt,
                generation_config=genai.GenerationConfig(
                    response_modalities=["IMAGE"],
                ),
            )

            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.mime_type.startswith("image/"):
                    import io
                    image_bytes = part.inline_data.data
                    img = Image.open(io.BytesIO(image_bytes))

                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    if fmt == "jpg":
                        img = img.convert("RGB")
                        img.save(output_path, "JPEG", quality=95)
                    else:
                        img.save(output_path, "PNG")

                    print(f"  Saved: {output_path} ({img.size[0]}x{img.size[1]})")
                    return True

            print(f"  Warning: No image in response for prompt (attempt {attempt})")

        except Exception as e:
            if attempt == MAX_RETRIES:
                print(f"  Failed after {MAX_RETRIES} attempts: {e}")
                return False
            delay = RETRY_BASE_DELAY * (2 ** (attempt - 1))
            print(f"  Attempt {attempt} failed: {e}. Retrying in {delay}s...")
            time.sleep(delay)

    return False


def main():
    parser = argparse.ArgumentParser(
        description="Generate images via Gemini Flash image generation"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--prompt", help="Single image prompt string")
    group.add_argument(
        "--prompt-file",
        help="Path to JSON file (array of {cue_number, image_prompt} objects from Prompt 5.5 or 5.6)",
    )
    parser.add_argument(
        "--output-dir",
        default="../../.tmp/",
        help="Directory for output images (default: ../../.tmp/)",
    )
    parser.add_argument(
        "--prefix",
        default="image",
        help="Filename prefix for batch output (default: image)",
    )
    parser.add_argument(
        "--format",
        choices=["png", "jpg"],
        default="png",
        help="Output image format (default: png)",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    failed = []

    if args.prompt:
        output_path = output_dir / f"{args.prefix}.{args.format}"
        print(f"Generating: {output_path}")
        if not generate_image(args.prompt, output_path, args.format):
            sys.exit("Error: Image generation failed")

    else:
        prompt_data = json.loads(Path(args.prompt_file).read_text(encoding="utf-8"))

        if not isinstance(prompt_data, list):
            sys.exit("Error: --prompt-file must contain a JSON array")

        print(f"Batch generating {len(prompt_data)} images...")

        for item in prompt_data:
            cue_num = item.get("cue_number", 0)
            prompt_text = item.get("image_prompt", item.get("prompt", ""))

            if not prompt_text:
                print(f"  Skipping cue {cue_num}: no image_prompt field")
                failed.append({"cue_number": cue_num, "reason": "missing image_prompt"})
                continue

            output_path = output_dir / f"{args.prefix}-{cue_num:02d}.{args.format}"
            print(f"  [{cue_num}] Generating {output_path.name}...", end=" ", flush=True)

            success = generate_image(prompt_text, output_path, args.format)
            if not success:
                failed.append({"cue_number": cue_num, "image_prompt": prompt_text})

        if failed:
            failures_path = output_dir / "failed_prompts.json"
            failures_path.write_text(json.dumps(failed, indent=2), encoding="utf-8")
            print(f"\n{len(failed)} failed prompt(s) logged to {failures_path}")

        success_count = len(prompt_data) - len(failed)
        print(f"\nComplete: {success_count}/{len(prompt_data)} images generated successfully")


if __name__ == "__main__":
    main()
