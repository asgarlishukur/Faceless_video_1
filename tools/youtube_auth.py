"""One-time YouTube authorization from a browser, no local install needed (run by .github/workflows/youtube-auth.yml).

Step 1  python tools/youtube_auth.py url
        prints a Google sign-in link. Open it, sign in with the CHANNEL account, allow access.
        Google then redirects to http://localhost/?code=... (the page does not load; that is expected).
Step 2  python tools/youtube_auth.py exchange "<the full http://localhost/... address>"
        exchanges the one-time code for a refresh token, checks which channel it belongs to,
        and stores the token in the private bucket (secrets/youtube_refresh_token).

env: YT_CLIENT_ID, YT_CLIENT_SECRET, S3_ENDPOINT_URL, S3_BUCKET, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests  # noqa: E402

from studio.publish import youtube  # noqa: E402

REDIRECT = "http://localhost"


def client_id() -> str:
    cid = os.environ.get("YT_CLIENT_ID", "").strip().strip('"')
    if not cid.endswith(".apps.googleusercontent.com") or "*" in cid or " " in cid:
        raise SystemExit(f"YT_CLIENT_ID looks wrong (length {len(cid)}); it must end with .apps.googleusercontent.com")
    return cid


def auth_url() -> str:
    q = {"client_id": client_id(), "redirect_uri": REDIRECT, "response_type": "code",
         "scope": " ".join(youtube.SCOPES), "access_type": "offline", "prompt": "consent select_account",
         "include_granted_scopes": "true"}
    return "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(q)


def extract_code(text: str) -> str:
    text = text.strip()
    if "code=" in text:
        qs = parse_qs(urlparse(text if "://" in text else "http://x/?" + text.split("?", 1)[-1]).query)
        if qs.get("error"):
            raise SystemExit(f"Google returned an error: {qs['error'][0]}")
        return qs["code"][0]
    return text  # the bare code was pasted


def exchange(text: str) -> None:
    code = extract_code(text)
    print(f"::add-mask::{code}")
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "code": code, "client_id": client_id(), "client_secret": os.environ["YT_CLIENT_SECRET"].strip().strip('"'),
        "redirect_uri": REDIRECT, "grant_type": "authorization_code"})
    if r.status_code != 200:
        raise SystemExit(f"Token exchange failed ({r.status_code}): {r.json().get('error_description') or r.text[:200]}\n"
                         "The code is single-use and expires in a few minutes: run step 1 again and paste the new address quickly.")
    tok = r.json()
    if not tok.get("refresh_token"):
        raise SystemExit("Google did not return a refresh token. Run step 1 again (the link forces the consent screen).")
    print(f"::add-mask::{tok['refresh_token']}")
    ch = requests.get("https://www.googleapis.com/youtube/v3/channels", params={"part": "snippet", "mine": "true"},
                      headers={"Authorization": f"Bearer {tok['access_token']}"}, timeout=30).json()
    if ch.get("error"):
        raise SystemExit(f"YouTube API error: {ch['error'].get('message')}\n"
                         "Check that YouTube Data API v3 is enabled in the same Google Cloud project as the OAuth client.")
    items = ch.get("items") or []
    if not items:
        raise SystemExit("This Google account has no YouTube channel. Sign in with the channel account and try again.")
    youtube.store_refresh_token(tok["refresh_token"])
    msg = f"YouTube connected. Channel: **{items[0]['snippet']['title']}** (id {items[0]['id']}). Token stored in the bucket."
    print(msg)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(msg + "\n")


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "url":
        url = auth_url()
        print(url)
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(
                "### Step 1: open this link and sign in with the CHANNEL account (not your personal Gmail)\n\n"
                f"[Sign in with Google]({url})\n\nAfter allowing access the page will not load. Copy the whole address "
                "(it starts with http://localhost/?...) and run this workflow again with it.\n")
    elif len(sys.argv) >= 3 and sys.argv[1] == "exchange":
        exchange(sys.argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
