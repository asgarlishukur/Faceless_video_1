"""One-time TikTok authorization from a browser (run by .github/workflows/tiktok-auth.yml).

Step 1  python tools/tiktok_auth.py url
        prints a TikTok sign-in link. Open it, sign in with the CHANNEL's TikTok account, allow access.
        TikTok then opens https://funhistory-45r.pages.dev/tiktok-callback, which shows the code with a Copy button.
Step 2  python tools/tiktok_auth.py exchange "<code or the whole address>"
        exchanges the code for tokens and stores the refresh token in the private bucket (secrets/tiktok_token.json).

env: TIKTOK_CLIENT_KEY, TIKTOK_CLIENT_SECRET, S3_ENDPOINT_URL, S3_BUCKET, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY
"""
from __future__ import annotations

import base64
import os
import secrets
import sys
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlencode, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.publish import tiktok  # noqa: E402


def summary(text: str):
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(text + "\n")


def auth_url() -> str:
    key = os.environ.get("TIKTOK_CLIENT_KEY", "").strip().strip('"')
    if not key:
        raise SystemExit("TIKTOK_CLIENT_KEY is missing: add it as a repository secret")
    # The client key is public (it is in every sign-in link), but GitHub masks secret values as *** in logs and
    # summaries, and TikTok rejected a percent-encoded key. So the link goes to our callback page with the key
    # base64-encoded (reversed), and the page builds the real TikTok address (scopes and redirect are fixed there).
    start = base64.b64encode(key[::-1].encode()).decode()
    return tiktok.REDIRECT + "?" + urlencode({"start": start, "state": secrets.token_urlsafe(12)})


def extract_code(text: str) -> str:
    text = text.strip()
    if "code=" in text:
        qs = parse_qs(urlparse(text if "://" in text else "http://x/?" + text.split("?", 1)[-1]).query)
        if qs.get("error"):
            raise SystemExit(f"TikTok returned an error: {qs['error'][0]}")
        return qs["code"][0]
    return unquote(text) if "%" in text else text


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "url":
        url = auth_url()
        key = os.environ.get("TIKTOK_CLIENT_KEY", "").strip().strip('"')
        diag = (f"Key check: {len(key)} characters, starts with `{key[:2]}`, "
                f"{'only letters/digits' if key.isalnum() else 'CONTAINS OTHER CHARACTERS (dots/spaces?)'}, "
                f"{'Sandbox key (sb...)' if key.startswith('sb') else 'NOT a Sandbox key'}.\n\n")
        summary(diag + "### Step 1: open this link and sign in with the channel's TikTok account\n\n"
                f"[Sign in with TikTok]({url})\n\nPress **Allow**. The next page shows a code with a **Copy** button. "
                "Then run this workflow again and paste the code.")
    elif len(sys.argv) >= 3 and sys.argv[1] == "exchange":
        tok = tiktok.exchange_code(extract_code(sys.argv[2]))
        user = tiktok.user_info(tok["access_token"])
        summary(f"TikTok connected: **{user.get('display_name', '?')}**. Scopes: {tok.get('scope')}. Token stored in the bucket.")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
