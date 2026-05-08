"""
YouTube Data API v3 uploader — schedule videos, set thumbnails, post comments.
Requires: YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, YOUTUBE_REFRESH_TOKEN in environment.

Auth setup (one-time):
    1. Create OAuth 2.0 credentials in Google Cloud Console
    2. Enable YouTube Data API v3
    3. Run: python youtube_upload.py auth
    4. Complete browser flow → saves refresh token
"""

import os
import json
import pathlib
import datetime
import requests

TOKEN_URL = "https://oauth2.googleapis.com/token"
YOUTUBE_API_BASE = "https://www.googleapis.com/youtube/v3"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
THUMBNAIL_URL = "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"

CLIENT_ID = os.environ.get("YOUTUBE_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("YOUTUBE_CLIENT_SECRET", "")
REFRESH_TOKEN = os.environ.get("YOUTUBE_REFRESH_TOKEN", "")


def get_access_token() -> str:
    """Exchange refresh token for a short-lived access token."""
    resp = requests.post(
        TOKEN_URL,
        data={
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
            "refresh_token": REFRESH_TOKEN,
            "grant_type": "refresh_token",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def upload_video(
    mp4_path: str | pathlib.Path,
    title: str,
    description: str,
    tags: list[str],
    publish_at: datetime.datetime | None = None,
    category_id: str = "22",
    contains_synthetic_media: bool = True,
) -> str:
    """
    Upload a video to YouTube. Returns video_id.

    publish_at: if None, video uploads as private immediately.
                If set, video is scheduled (privacyStatus = 'private' + publishAt).
    category_id: "22" = People & Blogs, "28" = Science & Technology
    contains_synthetic_media: set True for AI avatar content (YouTube 2024+ policy)
    """
    access_token = get_access_token()
    auth_header = {"Authorization": f"Bearer {access_token}"}

    snippet = {
        "title": title,
        "description": description,
        "tags": tags,
        "categoryId": category_id,
        "defaultLanguage": "en",
    }

    status = {
        "privacyStatus": "private",
        "selfDeclaredMadeForKids": False,
        "madeForKids": False,
    }
    if publish_at:
        status["publishAt"] = publish_at.strftime("%Y-%m-%dT%H:%M:%SZ")

    if contains_synthetic_media:
        status["containsSyntheticMedia"] = True

    metadata = {"snippet": snippet, "status": status}

    mp4_path = pathlib.Path(mp4_path)
    file_size = mp4_path.stat().st_size

    # Initiate resumable upload
    init_resp = requests.post(
        UPLOAD_URL,
        params={"part": "snippet,status", "uploadType": "resumable"},
        headers={
            **auth_header,
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(file_size),
        },
        json=metadata,
        timeout=30,
    )
    init_resp.raise_for_status()
    upload_uri = init_resp.headers["Location"]

    # Stream file to upload URI
    with open(mp4_path, "rb") as f:
        upload_resp = requests.put(
            upload_uri,
            headers={
                "Content-Type": "video/mp4",
                "Content-Length": str(file_size),
            },
            data=f,
            timeout=600,
        )
    upload_resp.raise_for_status()
    return upload_resp.json()["id"]


def set_thumbnail(video_id: str, thumbnail_path: str | pathlib.Path) -> None:
    """Upload a custom thumbnail for a video."""
    access_token = get_access_token()
    thumbnail_path = pathlib.Path(thumbnail_path)

    with open(thumbnail_path, "rb") as f:
        resp = requests.post(
            THUMBNAIL_URL,
            params={"videoId": video_id},
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "image/jpeg",
            },
            data=f,
            timeout=60,
        )
    resp.raise_for_status()


def post_comment(video_id: str, comment_text: str) -> str:
    """Post a top-level comment on a video. Returns comment_id."""
    access_token = get_access_token()

    resp = requests.post(
        f"{YOUTUBE_API_BASE}/commentThreads",
        params={"part": "snippet"},
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json={
            "snippet": {
                "videoId": video_id,
                "topLevelComment": {
                    "snippet": {"textOriginal": comment_text}
                },
            }
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def get_comments(video_id: str, max_results: int = 100, order: str = "time") -> list[dict]:
    """Fetch top-level comments for a video."""
    access_token = get_access_token()

    resp = requests.get(
        f"{YOUTUBE_API_BASE}/commentThreads",
        params={
            "part": "snippet",
            "videoId": video_id,
            "maxResults": max_results,
            "order": order,
        },
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("items", [])


def reply_to_comment(parent_id: str, reply_text: str) -> str:
    """Reply to an existing comment. Returns new comment_id."""
    access_token = get_access_token()

    resp = requests.post(
        f"{YOUTUBE_API_BASE}/comments",
        params={"part": "snippet"},
        headers={
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        json={
            "snippet": {
                "parentId": parent_id,
                "textOriginal": reply_text,
            }
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["id"]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="YouTube upload CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    up = subparsers.add_parser("upload", help="Upload a video")
    up.add_argument("--file", required=True)
    up.add_argument("--title", required=True)
    up.add_argument("--description", required=True)
    up.add_argument("--tags", nargs="+", default=[])
    up.add_argument("--publish-at", help="ISO 8601 datetime, e.g. 2026-05-10T14:00:00Z")
    up.add_argument("--thumbnail")
    up.add_argument("--no-synthetic-disclosure", action="store_true")

    comments = subparsers.add_parser("comments", help="Fetch comments for a video")
    comments.add_argument("--video-id", required=True)

    args = parser.parse_args()

    if args.command == "upload":
        publish_at = None
        if args.publish_at:
            publish_at = datetime.datetime.fromisoformat(args.publish_at.replace("Z", "+00:00"))

        video_id = upload_video(
            mp4_path=args.file,
            title=args.title,
            description=args.description,
            tags=args.tags,
            publish_at=publish_at,
            contains_synthetic_media=not args.no_synthetic_disclosure,
        )
        print(f"Uploaded. video_id: {video_id}")

        if args.thumbnail:
            set_thumbnail(video_id, args.thumbnail)
            print("Thumbnail set.")

    elif args.command == "comments":
        items = get_comments(args.video_id)
        for item in items:
            snippet = item["snippet"]["topLevelComment"]["snippet"]
            print(f"[{item['id']}] {snippet['authorDisplayName']}: {snippet['textOriginal'][:120]}")
