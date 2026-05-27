"""
Upload a video file to YouTube via the YouTube Data API v3.
Uses OAuth2 refresh token (no browser flow required — service-to-service pattern).

Usage:
  python youtube_upload.py \
    --video-file ../../.tmp/final.mp4 \
    --title "7 AI Tools Every Real Estate Agent Needs in 2026" \
    --description "$(cat ../../.tmp/description.txt)" \
    --tags "real estate ai,ai for agents,proptech" \
    --privacy private \
    --publish-at 2026-05-15T18:00:00Z

Returns JSON to stdout: {"videoId": "...", "url": "...", "status": "..."}
"""
import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

YOUTUBE_CLIENT_ID = os.getenv("YOUTUBE_CLIENT_ID")
YOUTUBE_CLIENT_SECRET = os.getenv("YOUTUBE_CLIENT_SECRET")
YOUTUBE_REFRESH_TOKEN = os.getenv("YOUTUBE_REFRESH_TOKEN")

YOUTUBE_BASE_URL = "https://www.youtube.com/watch?v={video_id}"
CHUNK_SIZE = 10 * 1024 * 1024  # 10 MB


def build_credentials():
    try:
        from google.oauth2.credentials import Credentials
    except ImportError:
        sys.exit("Error: Missing dependency. Run: pip install google-auth google-auth-oauthlib")

    required = {
        "YOUTUBE_CLIENT_ID": YOUTUBE_CLIENT_ID,
        "YOUTUBE_CLIENT_SECRET": YOUTUBE_CLIENT_SECRET,
        "YOUTUBE_REFRESH_TOKEN": YOUTUBE_REFRESH_TOKEN,
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        sys.exit(f"Error: Missing environment variables: {', '.join(missing)}")

    return Credentials(
        token=None,
        refresh_token=YOUTUBE_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YOUTUBE_CLIENT_ID,
        client_secret=YOUTUBE_CLIENT_SECRET,
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )


def upload_video(
    video_file: Path,
    title: str,
    description: str,
    tags: list[str],
    category_id: str,
    privacy: str,
    publish_at: str | None,
) -> dict:
    try:
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        sys.exit("Error: Missing dependency. Run: pip install google-api-python-client")

    credentials = build_credentials()
    youtube = build("youtube", "v3", credentials=credentials)

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category_id,
            "defaultLanguage": "en",
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": False,
            "embeddable": True,
            "license": "youtube",
        },
    }

    # publishAt is only valid when privacyStatus is "private"
    if publish_at and privacy == "private":
        body["status"]["publishAt"] = publish_at

    media = MediaFileUpload(
        str(video_file),
        mimetype="video/mp4",
        chunksize=CHUNK_SIZE,
        resumable=True,
    )

    print(f"Uploading: {video_file.name} ({video_file.stat().st_size / 1024 / 1024:.1f} MB)")

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            pct = int(status.progress() * 100)
            print(f"\r  Progress: {pct}%", end="", flush=True)

    print()  # newline after progress

    video_id = response["id"]
    return {
        "videoId": video_id,
        "url": YOUTUBE_BASE_URL.format(video_id=video_id),
        "status": response.get("status", {}).get("privacyStatus", privacy),
        "publishAt": publish_at,
    }


def main():
    parser = argparse.ArgumentParser(description="Upload a video to YouTube")
    parser.add_argument("--video-file", required=True, help="Path to the MP4 file")
    parser.add_argument("--title", required=True, help="Video title (under 100 chars)")
    parser.add_argument("--description", default="", help="Video description")
    parser.add_argument(
        "--tags",
        default="",
        help="Comma-separated tag string (e.g. 'real estate ai,proptech')",
    )
    parser.add_argument(
        "--category-id",
        default="27",
        help="YouTube category ID (default: 27 = Education)",
    )
    parser.add_argument(
        "--privacy",
        choices=["public", "unlisted", "private"],
        default="private",
        help="Privacy status (default: private)",
    )
    parser.add_argument(
        "--publish-at",
        default=None,
        help="Scheduled publish time in ISO 8601 UTC format (e.g. 2026-05-15T18:00:00Z). Only valid with --privacy private.",
    )
    args = parser.parse_args()

    video_file = Path(args.video_file)
    if not video_file.exists():
        sys.exit(f"Error: Video file not found: {video_file}")

    tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else []

    try:
        result = upload_video(
            video_file=video_file,
            title=args.title,
            description=args.description,
            tags=tags,
            category_id=args.category_id,
            privacy=args.privacy,
            publish_at=args.publish_at,
        )
        print(json.dumps(result))

    except Exception as e:
        sys.exit(f"Error: Upload failed — {e}")


if __name__ == "__main__":
    main()
