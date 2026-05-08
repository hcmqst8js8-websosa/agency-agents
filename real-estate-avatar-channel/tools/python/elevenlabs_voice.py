"""
ElevenLabs voice client — clone voices, generate audio, export MP3.
Requires: ELEVENLABS_API_KEY in environment.
"""

import os
import pathlib
import requests

ELEVENLABS_API_BASE = "https://api.elevenlabs.io/v1"
API_KEY = os.environ["ELEVENLABS_API_KEY"]
HEADERS = {"xi-api-key": API_KEY}


def list_voices() -> list[dict]:
    """Return all voices available on the account."""
    resp = requests.get(f"{ELEVENLABS_API_BASE}/voices", headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json()["voices"]


def clone_voice(name: str, audio_paths: list[str | pathlib.Path], description: str = "") -> str:
    """
    Create a voice clone from one or more audio files.
    Returns the new voice_id.

    audio_paths: list of local file paths (WAV or MP3, 90+ seconds total recommended)
    """
    files = [
        ("files", (pathlib.Path(p).name, open(p, "rb"), "audio/mpeg"))
        for p in audio_paths
    ]
    data = {"name": name, "description": description}

    resp = requests.post(
        f"{ELEVENLABS_API_BASE}/voices/add",
        headers={"xi-api-key": API_KEY},
        data=data,
        files=files,
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["voice_id"]


def generate_speech(
    text: str,
    voice_id: str,
    output_path: str | pathlib.Path,
    model_id: str = "eleven_turbo_v2_5",
    stability: float = 0.5,
    similarity_boost: float = 0.75,
    style: float = 0.0,
    use_speaker_boost: bool = True,
) -> pathlib.Path:
    """
    Generate speech from text and save to output_path as MP3.

    model_id options:
        eleven_turbo_v2_5  — fastest, lowest latency (recommended for automation)
        eleven_multilingual_v2 — best quality, multilingual
        eleven_monolingual_v1  — English only, high quality
    """
    output_path = pathlib.Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "text": text,
        "model_id": model_id,
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
            "style": style,
            "use_speaker_boost": use_speaker_boost,
        },
    }

    resp = requests.post(
        f"{ELEVENLABS_API_BASE}/text-to-speech/{voice_id}",
        headers={**HEADERS, "Content-Type": "application/json"},
        json=payload,
        timeout=120,
    )
    resp.raise_for_status()
    output_path.write_bytes(resp.content)
    return output_path


def get_voice_settings(voice_id: str) -> dict:
    """Return current settings for a voice."""
    resp = requests.get(
        f"{ELEVENLABS_API_BASE}/voices/{voice_id}/settings",
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


def delete_voice(voice_id: str) -> None:
    """Permanently delete a cloned voice."""
    resp = requests.delete(
        f"{ELEVENLABS_API_BASE}/voices/{voice_id}",
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()


def get_usage() -> dict:
    """Return current subscription usage and limits."""
    resp = requests.get(
        f"{ELEVENLABS_API_BASE}/user/subscription",
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="ElevenLabs voice CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # tts command
    tts_parser = subparsers.add_parser("tts", help="Generate speech from text")
    tts_parser.add_argument("--text", help="Text to speak (or use --text-file)")
    tts_parser.add_argument("--text-file", help="Path to text file")
    tts_parser.add_argument("--voice-id", required=True)
    tts_parser.add_argument("--output", required=True)
    tts_parser.add_argument("--model", default="eleven_turbo_v2_5")

    # clone command
    clone_parser = subparsers.add_parser("clone", help="Clone a voice from audio files")
    clone_parser.add_argument("--name", required=True)
    clone_parser.add_argument("--audio", nargs="+", required=True, help="Audio file paths")
    clone_parser.add_argument("--description", default="")

    # list command
    subparsers.add_parser("list", help="List available voices")

    args = parser.parse_args()

    if args.command == "tts":
        text = args.text or pathlib.Path(args.text_file).read_text(encoding="utf-8")
        path = generate_speech(text, args.voice_id, args.output, model_id=args.model)
        print(f"Audio saved to: {path}")

    elif args.command == "clone":
        voice_id = clone_voice(args.name, args.audio, args.description)
        print(f"Voice cloned. voice_id: {voice_id}")

    elif args.command == "list":
        voices = list_voices()
        for v in voices:
            print(f"{v['voice_id']}  {v['name']}  [{v.get('category', 'custom')}]")
