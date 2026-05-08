"""
Generate voiceover MP3 from script text via ElevenLabs API v2.

Usage:
  python elevenlabs_tts.py --text-file script.txt --output ../../.tmp/vo-slug.mp3
  python elevenlabs_tts.py --text "Hello world" --voice-id 21m00Tcm4TlvDq8ikWAM --speed 1.0
"""
import argparse
import os
import re
import sys
from io import BytesIO
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_TTS_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
DEFAULT_VOICE_ID = "21m00Tcm4TlvDq8ikWAM"  # Rachel
MAX_CHARS_PER_REQUEST = 4900
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


def split_text(text: str, max_chars: int = MAX_CHARS_PER_REQUEST) -> list[str]:
    if len(text) <= max_chars:
        return [text]
    sentences = SENTENCE_SPLIT_RE.split(text)
    chunks, current = [], ""
    for sentence in sentences:
        if len(current) + len(sentence) + 1 > max_chars:
            if current:
                chunks.append(current.strip())
            current = sentence
        else:
            current = (current + " " + sentence).strip()
    if current:
        chunks.append(current.strip())
    return chunks


def generate_audio_chunk(text: str, voice_id: str, speed: float) -> bytes:
    if not ELEVENLABS_API_KEY:
        sys.exit("Error: ELEVENLABS_API_KEY not set in environment or .env file")

    url = ELEVENLABS_TTS_URL.format(voice_id=voice_id)
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
            "speed": speed,
        },
    }

    response = requests.post(url, json=payload, headers=headers, timeout=120)

    if response.status_code != 200:
        sys.exit(
            f"Error: ElevenLabs API returned {response.status_code}\n{response.text}"
        )

    return response.content


def strip_script_markers(text: str) -> str:
    text = re.sub(r"\[B-ROLL:[^\]]*\]", "", text)
    text = re.sub(r"\[SECTION:[^\]]*\]", "", text)
    text = re.sub(r"\[(HOOK|PROMISE|PATTERN_INTERRUPT|CTA)\]", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def main():
    parser = argparse.ArgumentParser(description="Generate MP3 voiceover via ElevenLabs")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--text", help="Script text as a string")
    group.add_argument("--text-file", help="Path to a .txt or .md script file")
    parser.add_argument(
        "--voice-id",
        default=DEFAULT_VOICE_ID,
        help=f"ElevenLabs voice ID (default: Rachel {DEFAULT_VOICE_ID})",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Playback speed multiplier (default: 1.0, max: 1.05)",
    )
    parser.add_argument(
        "--output",
        default="../../.tmp/voiceover.mp3",
        help="Output MP3 file path (default: ../../.tmp/voiceover.mp3)",
    )
    parser.add_argument(
        "--strip-markers",
        action="store_true",
        default=True,
        help="Strip [B-ROLL:], [SECTION:], etc. markers before sending to TTS (default: True)",
    )
    args = parser.parse_args()

    if args.speed > 1.05:
        print(f"Warning: speed {args.speed} exceeds recommended max of 1.05, capping at 1.05")
        args.speed = 1.05

    if args.text_file:
        text = Path(args.text_file).read_text(encoding="utf-8")
    else:
        text = args.text

    if args.strip_markers:
        text = strip_script_markers(text)

    chunks = split_text(text)
    print(f"Generating voiceover: {len(text)} chars split into {len(chunks)} chunk(s)")

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    audio_parts = []
    for i, chunk in enumerate(chunks, 1):
        print(f"  Chunk {i}/{len(chunks)} ({len(chunk)} chars)...", end=" ", flush=True)
        audio_parts.append(generate_audio_chunk(chunk, args.voice_id, args.speed))
        print("done")

    combined_audio = b"".join(audio_parts)
    output_path.write_bytes(combined_audio)
    print(f"Saved: {output_path} ({len(combined_audio) / 1024:.0f} KB)")


if __name__ == "__main__":
    main()
