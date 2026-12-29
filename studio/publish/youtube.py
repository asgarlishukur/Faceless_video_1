"""YouTube Data API v3 upload + scheduling with double-upload protection.

Auth: a refresh token for the channel owner. Created once from the browser with the "youtube-auth" GitHub
workflow (tools/youtube_auth.py), which stores it in the private S3/R2 bucket under secrets/. A YT_REFRESH_TOKEN
env var, when set, takes precedence.
env: YT_CLIENT_ID, YT_CLIENT_SECRET, optional YT_REFRESH_TOKEN

Scheduling: upload as private with status.publishAt (UTC) -> YouTube publishes it by itself at that time,
so no machine needs to be online at publish time.

Idempotency (no double upload on retries / re-runs / network drops):
 1. state has youtube_video_id -> never upload again
 2. before uploading, an upload_token is saved to state (and synced to storage)
 3. if a previous run died mid-upload, the channel's recent uploads are searched for the tag `ep-<episode id>`;
    a found video is adopted instead of uploading a second copy.
"""
from __future__ import annotations

import os
import time
import uuid
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.force-ssl",
          "https://www.googleapis.com/auth/yt-analytics.readonly", "https://www.googleapis.com/auth/yt-analytics-monetary.readonly"]


TOKEN_KEY = "secrets/youtube_refresh_token"  # outside the synced studio/ prefix, never mirrored into ./data
_token_cache: list[str | None] = []


def _s3():
    import boto3

    return boto3.client("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL"), aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                        aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name=os.environ.get("S3_REGION", "auto"))


def store_refresh_token(token: str):
    _s3().put_object(Bucket=os.environ["S3_BUCKET"], Key=TOKEN_KEY, Body=token.encode())
    _token_cache[:] = [token]


def refresh_token() -> str | None:
    if os.environ.get("YT_REFRESH_TOKEN"):
        return os.environ["YT_REFRESH_TOKEN"]
    if not _token_cache:
        tok = None
        if all(os.environ.get(k) for k in ("S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY")):
            try:
                tok = _s3().get_object(Bucket=os.environ["S3_BUCKET"], Key=TOKEN_KEY)["Body"].read().decode().strip() or None
            except Exception:
                tok = None
        _token_cache[:] = [tok]
    return _token_cache[0]


def available() -> bool:
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET")) and bool(refresh_token())


def credentials():
    from google.oauth2.credentials import Credentials

    return Credentials(None, refresh_token=refresh_token(), token_uri="https://oauth2.googleapis.com/token",
                       client_id=os.environ["YT_CLIENT_ID"], client_secret=os.environ["YT_CLIENT_SECRET"], scopes=SCOPES)


def client():
    from googleapiclient.discovery import build

    return build("youtube", "v3", credentials=credentials(), cache_discovery=False)


def find_existing(yt, episode_id: str, max_items: int = 50) -> str | None:
    ch = yt.channels().list(part="contentDetails", mine=True).execute()
    uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    items = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=max_items).execute().get("items", [])
    ids = [i["contentDetails"]["videoId"] for i in items]
    if not ids:
        return None
    for v in yt.videos().list(part="snippet", id=",".join(ids)).execute().get("items", []):
        if f"ep-{episode_id}" in (v["snippet"].get("tags") or []):
            return v["id"]
    return None


CUSTOM_THUMBS = Path(__file__).resolve().parents[2] / "assets" / "custom_thumbnails"


def custom_thumbnail(text: str) -> Path | None:
    """Owner-made thumbnail whose keywords (assets/custom_thumbnails/map.json) appear in `text`, else None."""
    import json

    try:
        mapping = json.loads((CUSTOM_THUMBS / "map.json").read_text())
    except (OSError, ValueError):
        return None
    low = (text or "").lower()
    for name, words in mapping.items():
        if not name.startswith("_") and "-short" not in name and any(w in low for w in words) and (CUSTOM_THUMBS / name).exists():
            return CUSTOM_THUMBS / name
    return None


def upload(ep, state, mp4: Path, thumb: Path, srt: Path | None, meta: dict, cfg: dict, publish_at_utc: str | None, log=print, saved=lambda: None) -> str:
    """saved(): called after every change of the state that must survive a killed process or machine (no second upload)."""
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    if ep.youtube_video_id:
        log(f"   already uploaded: {ep.youtube_video_id}")
        return ep.youtube_video_id
    yt = client()
    if ep.upload_token:  # a previous attempt may have succeeded without us recording it
        found = find_existing(yt, ep.id)
        if found:
            log(f"   adopted existing upload {found} (previous run was interrupted)")
            ep.youtube_video_id = found
            state.put(ep)
            return found
    ep.upload_token = uuid.uuid4().hex
    state.put(ep)  # persisted before the upload starts
    saved()

    production = cfg["mode"] == "production"
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": bool(cfg["youtube"].get("made_for_kids", False)),
              "containsSyntheticMedia": bool(cfg["youtube"].get("contains_synthetic_media", False)), "embeddable": True}
    if production and publish_at_utc:
        status["publishAt"] = publish_at_utc  # YouTube flips it to public at this time
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                        "categoryId": cfg["youtube"].get("category_id", "27"), "defaultLanguage": cfg["youtube"].get("default_language", "az"),
                        "defaultAudioLanguage": cfg["youtube"].get("default_language", "az")},
            "status": status}
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(mp4), chunksize=8 * 1024 * 1024, resumable=True))
    resp, retry = None, 0
    while resp is None:
        try:
            _, resp = req.next_chunk()
        except HttpError as e:
            if e.resp.status in (500, 502, 503, 504) and retry < 6:
                retry += 1
                time.sleep(2 ** retry)
                continue
            raise
        except (ConnectionError, TimeoutError, OSError):
            if retry >= 6:
                raise
            retry += 1
            time.sleep(2 ** retry)  # resumable upload continues from the last chunk
    vid = resp["id"]
    ep.youtube_video_id = vid
    state.put(ep)
    saved()
    log(f"   uploaded {vid} ({'scheduled ' + publish_at_utc if status.get('publishAt') else 'private'})")
    custom = custom_thumbnail(ep.person)
    if custom:
        log(f"   using owner-made thumbnail {custom.name}")
        thumb = custom
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb), mimetype="image/jpeg")).execute()
    except HttpError as e:  # custom thumbnails need a verified channel (phone verification)
        log(f"   thumbnail not set: {e}")
    if srt and srt.exists():
        try:
            yt.captions().insert(part="snippet", body={"snippet": {"videoId": vid, "language": cfg["youtube"].get("default_language", "az"),
                                                                   "name": "", "isDraft": False}},
                                 media_body=MediaFileUpload(str(srt), mimetype="application/octet-stream")).execute()
        except HttpError as e:
            log(f"   captions not uploaded: {e}")
    return vid


def upload_short(mp4: Path, meta: dict, cfg: dict, marker: str, log=print) -> str:
    """Upload one vertical Short (private, like the main video until the API audit allows public uploads).
    Idempotent: a video already tagged ep-<marker> is adopted instead of uploading twice."""
    from googleapiclient.http import MediaFileUpload

    yt = client()
    found = find_existing(yt, marker)
    if found:
        log(f"   short already on YouTube: {found}")
        return found
    status = {"privacyStatus": "private", "selfDeclaredMadeForKids": bool(cfg["youtube"].get("made_for_kids", False)),
              "containsSyntheticMedia": bool(cfg["youtube"].get("contains_synthetic_media", False)), "embeddable": True}
    body = {"snippet": {"title": meta["title"], "description": meta["description"], "tags": meta["tags"],
                        "categoryId": cfg["youtube"].get("category_id", "27"), "defaultLanguage": cfg["youtube"].get("default_language", "az"),
                        "defaultAudioLanguage": cfg["youtube"].get("default_language", "az")}, "status": status}
    req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(mp4), chunksize=8 * 1024 * 1024, resumable=True))
    resp, retry = None, 0
    while resp is None:
        try:
            _, resp = req.next_chunk()
        except (ConnectionError, TimeoutError, OSError):
            if retry >= 6:
                raise
            retry += 1
            time.sleep(2 ** retry)
    log(f"   uploaded short {resp['id']}")
    return resp["id"]


def comment_link(video_id: str, text: str, log=print) -> bool:
    """Best effort: a channel comment under the Short pointing to the full video. The API cannot pin it and cannot set
    the Shorts 'Related video' field (Data API v3 has no such property, checked 2026-12-11), so that link is set by hand
    in Studio. Private videos may refuse comments; never fails the run."""
    try:
        client().commentThreads().insert(part="snippet", body={"snippet": {"videoId": video_id, "topLevelComment": {
            "snippet": {"textOriginal": text}}}}).execute()
        log(f"   comment added under {video_id}")
        return True
    except Exception as e:  # noqa: BLE001
        log(f"   (comment not added under {video_id}: {type(e).__name__}: {str(e)[:120]})")
        return False


def video_status(video_ids: list[str]) -> dict:
    yt = client()
    out = {}
    for i in range(0, len(video_ids), 50):
        for v in yt.videos().list(part="status,statistics", id=",".join(video_ids[i:i + 50])).execute().get("items", []):
            out[v["id"]] = {"privacy": v["status"]["privacyStatus"], "publishAt": v["status"].get("publishAt"), **v.get("statistics", {})}
    return out


def auth_flow(client_secrets: str):
    """Run once on your own computer: opens a browser, prints the refresh token to store as a GitHub secret."""
    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(client_secrets, SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    print("YT_CLIENT_ID=", creds.client_id)
    print("YT_CLIENT_SECRET=", creds.client_secret)
    print("YT_REFRESH_TOKEN=", creds.refresh_token)
