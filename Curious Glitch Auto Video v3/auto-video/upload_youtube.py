"""Uploads out/video.mp4 (and thumbnail for long videos) to YouTube using a stored refresh token.

Needs env vars: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN
Optional: YT_PRIVACY = private | unlisted | public   (default: private)
"""
import json, os, sys
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")


def need(name):
    v = os.environ.get(name, "").strip()
    if not v:
        sys.exit(f"Missing secret/env var: {name}")
    return v


def main():
    with open(os.path.join(OUT, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)
    if not meta.get("has_voice"):
        print("Warning: this video has no voiceover (TTS failed). Uploading anyway.")

    creds = Credentials(
        None,
        refresh_token=need("YT_REFRESH_TOKEN"),
        token_uri="https://oauth2.googleapis.com/token",
        client_id=need("YT_CLIENT_ID"),
        client_secret=need("YT_CLIENT_SECRET"),
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)

    privacy = os.environ.get("YT_PRIVACY", "private").strip() or "private"
    body = {
        "snippet": {
            "title": meta["title"],
            "description": meta["description"],
            "tags": meta["tags"],
            "categoryId": "27",  # Education
            "defaultLanguage": "en",
            "defaultAudioLanguage": meta.get("audio_lang", "hi"),
        },
        "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False},
    }
    media = MediaFileUpload(os.path.join(OUT, "video.mp4"), mimetype="video/mp4", chunksize=-1, resumable=True)
    try:
        req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
        resp = None
        while resp is None:
            status, resp = req.next_chunk()
            if status:
                print(f"Uploaded {int(status.progress() * 100)}%")
    except HttpError as e:
        sys.exit(f"YouTube API error: {e}")
    vid = resp["id"]
    if meta.get("kind") == "long":
        thumb = os.path.join(OUT, "thumbnail.jpg")
        if os.path.exists(thumb):
            try:
                yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(thumb, mimetype="image/jpeg")).execute()
                print("Thumbnail set.")
            except HttpError as e:
                print(f"Thumbnail not set (channel may need phone verification): {e}")
        print(f"Done. https://youtube.com/watch?v={vid}  (privacy: {privacy})")
    else:
        print(f"Done. https://youtube.com/shorts/{vid}  (privacy: {privacy})")


if __name__ == "__main__":
    main()
