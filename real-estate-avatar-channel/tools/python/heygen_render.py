"""
HeyGen render client — submit scripts, poll status, download MP4.
Requires: HEYGEN_API_KEY in environment.
"""

import os
import time
import pathlib
import requests

HEYGEN_API_BASE = "https://api.heygen.com"
API_KEY = os.environ["HEYGEN_API_KEY"]
HEADERS = {"X-Api-Key": API_KEY, "Content-Type": "application/json"}


def submit_render(
    script_text: str,
    avatar_id: str,
    voice_id: str,
    width: int = 1920,
    height: int = 1080,
    background_color: str = "#f5f5f5",
) -> str:
    """Submit a render job to HeyGen. Returns video_id."""
    payload = {
        "video_inputs": [
            {
                "character": {
                    "type": "avatar",
                    "avatar_id": avatar_id,
                    "avatar_style": "normal",
                },
                "voice": {
                    "type": "text",
                    "input_text": script_text,
                    "voice_id": voice_id,
                    "speed": 1.0,
                },
                "background": {
                    "type": "color",
                    "value": background_color,
                },
            }
        ],
        "dimension": {"width": width, "height": height},
        "aspect_ratio": None,
    }

    resp = requests.post(
        f"{HEYGEN_API_BASE}/v2/video/generate",
        headers=HEADERS,
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    return data["data"]["video_id"]


def poll_render(video_id: str, poll_interval: int = 60, max_polls: int = 30) -> dict:
    """Poll until render completes or fails. Returns status dict."""
    for attempt in range(max_polls):
        resp = requests.get(
            f"{HEYGEN_API_BASE}/v1/video_status.get",
            headers=HEADERS,
            params={"video_id": video_id},
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()["data"]
        status = data["status"]

        if status == "completed":
            return data
        if status == "failed":
            raise RuntimeError(f"HeyGen render failed: {data.get('error')}")

        print(f"[{attempt + 1}/{max_polls}] Status: {status} — waiting {poll_interval}s")
        time.sleep(poll_interval)

    raise TimeoutError(f"Render {video_id} did not complete after {max_polls} polls")


def download_mp4(video_url: str, output_path: str | pathlib.Path) -> pathlib.Path:
    """Download rendered MP4 to output_path. Returns resolved path."""
    output_path = pathlib.Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with requests.get(video_url, stream=True, timeout=120) as resp:
        resp.raise_for_status()
        with open(output_path, "wb") as f:
            for chunk in resp.iter_content(chunk_size=8192):
                f.write(chunk)

    return output_path


def render_and_download(
    script_text: str,
    avatar_id: str,
    voice_id: str,
    output_path: str | pathlib.Path,
    poll_interval: int = 60,
) -> pathlib.Path:
    """Full pipeline: submit → poll → download. Returns path to MP4."""
    print("Submitting render job...")
    video_id = submit_render(script_text, avatar_id, voice_id)
    print(f"Video ID: {video_id}")

    print("Polling render status...")
    result = poll_render(video_id, poll_interval=poll_interval)

    video_url = result["video_url"]
    print(f"Render complete. Downloading from {video_url}")
    return download_mp4(video_url, output_path)


def list_avatars() -> list[dict]:
    """Return all available avatars for the account."""
    resp = requests.get(
        f"{HEYGEN_API_BASE}/v2/avatars",
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["data"]["avatars"]


def list_voices() -> list[dict]:
    """Return all available voices for the account."""
    resp = requests.get(
        f"{HEYGEN_API_BASE}/v2/voices",
        headers=HEADERS,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["data"]["voices"]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="HeyGen render CLI")
    parser.add_argument("--script", required=True, help="Path to plain-text script file")
    parser.add_argument("--avatar-id", required=True, help="HeyGen avatar ID")
    parser.add_argument("--voice-id", required=True, help="HeyGen voice ID")
    parser.add_argument("--output", required=True, help="Output MP4 path")
    args = parser.parse_args()

    script_text = pathlib.Path(args.script).read_text(encoding="utf-8")
    path = render_and_download(script_text, args.avatar_id, args.voice_id, args.output)
    print(f"Downloaded to: {path}")
