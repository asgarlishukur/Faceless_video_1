"""TikTok Content Posting API (https://developers.tiktok.com/doc/content-posting-api-get-started).

Login is a one-time browser step (tools/tiktok_auth.py, workflow tiktok-auth.yml). The refresh token (valid ~1 year)
is kept in the private bucket under secrets/, never in the repo. Uploads use FILE_UPLOAD (no domain verification).

Until TikTok audits the app, every Direct Post must be SELF_ONLY (private); the owner makes it public in the app.
mode="draft" sends the video to the TikTok inbox instead (owner finishes the post in the app; needs video.upload).

env: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, S3_ENDPOINT_URL, S3_BUCKET, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import requests

API = "https://open.tiktokapis.com/v2"
AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
SCOPES = ["user.info.basic", "video.publish", "video.upload"]
REDIRECT = "https://funhistory-45r.pages.dev/tiktok-callback"  # must equal the Redirect URI registered in the TikTok app
TOKEN_KEY = "secrets/tiktok_token.json"  # outside the synced studio/ prefix
CHUNK = 20 * 1024 * 1024  # TikTok: chunks 5-64 MB, the last one may be up to 128 MB


def _env(k: str) -> str:
    v = os.environ.get(k, "").strip().strip('"')
    if not v:
        raise SystemExit(f"{k} is missing: add it as a repository secret")
    return v


def _s3():
    import boto3

    return boto3.client("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL"), aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                        aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name=os.environ.get("S3_REGION", "auto"))


def store_token(tok: dict):
    keep = {k: tok.get(k) for k in ("refresh_token", "open_id", "scope", "refresh_expires_in")}
    keep["saved_at"] = int(time.time())
    _s3().put_object(Bucket=os.environ["S3_BUCKET"], Key=TOKEN_KEY, Body=json.dumps(keep).encode())


def load_token() -> dict | None:
    try:
        return json.loads(_s3().get_object(Bucket=os.environ["S3_BUCKET"], Key=TOKEN_KEY)["Body"].read())
    except Exception:
        return None


def _token_call(data: dict) -> dict:
    r = requests.post(f"{API}/oauth/token/", timeout=30, headers={"Content-Type": "application/x-www-form-urlencoded"},
                      data={"client_key": _env("TIKTOK_CLIENT_KEY"), "client_secret": _env("TIKTOK_CLIENT_SECRET"), **data})
    tok = r.json()
    if r.status_code != 200 or not tok.get("access_token"):
        raise SystemExit(f"TikTok token error ({r.status_code}): {tok.get('error_description') or tok.get('error') or r.text[:300]}")
    for k in ("access_token", "refresh_token"):
        print(f"::add-mask::{tok[k]}")
    return tok


def exchange_code(code: str) -> dict:
    tok = _token_call({"code": code, "grant_type": "authorization_code", "redirect_uri": REDIRECT})
    store_token(tok)
    return tok


def access_token() -> str:
    saved = load_token()
    if not saved or not saved.get("refresh_token"):
        raise SystemExit("TikTok is not connected yet: run the tiktok-auth workflow first")
    tok = _token_call({"grant_type": "refresh_token", "refresh_token": saved["refresh_token"]})
    if tok.get("refresh_token") and tok["refresh_token"] != saved["refresh_token"]:
        store_token(tok)  # TikTok may rotate the refresh token
    return tok["access_token"]


def _post(path: str, token: str, body: dict | None = None) -> dict:
    r = requests.post(f"{API}{path}", timeout=60, json=body or {},
                      headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"})
    j = r.json()
    err = j.get("error") or {}
    if r.status_code != 200 or err.get("code") not in (None, "ok"):
        raise SystemExit(f"TikTok API {path} failed ({r.status_code}): {err.get('code')} {err.get('message')}")
    return j.get("data") or {}


def user_info(token: str) -> dict:
    r = requests.get(f"{API}/user/info/", params={"fields": "open_id,display_name,avatar_url"}, timeout=30,
                     headers={"Authorization": f"Bearer {token}"})
    return (r.json().get("data") or {}).get("user") or {}


def creator_info(token: str) -> dict:
    return _post("/post/publish/creator_info/query/", token)


def _upload(upload_url: str, mp4: Path, size: int, chunk: int, count: int, log=print):
    with mp4.open("rb") as f:
        for i in range(count):
            start = i * chunk
            end = size - 1 if i == count - 1 else start + chunk - 1
            f.seek(start)
            data = f.read(end - start + 1)
            for attempt in range(4):
                try:
                    r = requests.put(upload_url, data=data, timeout=300, headers={
                        "Content-Type": "video/mp4", "Content-Length": str(len(data)),
                        "Content-Range": f"bytes {start}-{end}/{size}"})
                    if r.status_code in (200, 201, 206):
                        break
                    log(f"   chunk {i + 1}/{count}: HTTP {r.status_code} {r.text[:200]}")
                except requests.RequestException as e:
                    log(f"   chunk {i + 1}/{count}: {type(e).__name__}")
                time.sleep(5 * (attempt + 1))
            else:
                raise SystemExit(f"Upload of chunk {i + 1}/{count} failed")
            log(f"   uploaded chunk {i + 1}/{count}")


def post_video(mp4: Path, caption: str, mode: str = "private", log=print) -> str:
    """mode: 'private' = Direct Post as SELF_ONLY; 'draft' = send to the TikTok inbox. Returns publish_id."""
    token = access_token()
    size = mp4.stat().st_size
    chunk, count = chunks_for(size)
    source = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": count}
    if mode == "draft":
        data = _post("/post/publish/inbox/video/init/", token, {"source_info": source})
    else:
        ci = creator_info(token)
        if "SELF_ONLY" not in (ci.get("privacy_level_options") or ["SELF_ONLY"]):
            raise SystemExit(f"TikTok does not offer private posting for this account: {ci.get('privacy_level_options')}")
        data = _post("/post/publish/video/init/", token, {
            "post_info": {"title": caption[:2200], "privacy_level": "SELF_ONLY", "disable_duet": False,
                          "disable_comment": False, "disable_stitch": False, "video_cover_timestamp_ms": 1000},
            "source_info": source})
    log(f"   TikTok {mode}: {size / 1e6:.1f} MB in {count} chunk(s)")
    _upload(data["upload_url"], mp4, size, chunk, count, log)
    return data["publish_id"]


def wait_status(publish_id: str, log=print, timeout_s: int = 600) -> dict:
    token = access_token()
    t0, last = time.time(), None
    while time.time() - t0 < timeout_s:
        st = _post("/post/publish/status/fetch/", token, {"publish_id": publish_id})
        if st.get("status") != last:
            last = st.get("status")
            log(f"   TikTok status: {last} {st.get('fail_reason') or ''}")
        if last in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX", "FAILED"):
            return st
        time.sleep(10)
    return st


def chunks_for(size: int) -> tuple[int, int]:
    """TikTok: the remainder after the last full chunk is merged into the last chunk."""
    chunk = size if size <= 64 * 1024 * 1024 else CHUNK  # up to 64 MB: one piece
    return chunk, max(1, size // chunk)

