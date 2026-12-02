"""Telegram notifications (video ready / failed). Silent no-op when not configured.

env: TELEGRAM_BOT_TOKEN, optional TELEGRAM_CHAT_ID.
Without TELEGRAM_CHAT_ID the chat is found automatically: the owner sends any message to the bot once,
the first notification reads it via getUpdates and caches the chat id in the bucket (secrets/telegram_chat_id),
because Telegram keeps getUpdates history only ~24 h.
"""
from __future__ import annotations

import os
from pathlib import Path

import requests

CHAT_KEY = "secrets/telegram_chat_id"
_chat: list[str | None] = []


def _api(method: str) -> str:
    return f"https://api.telegram.org/bot{os.environ['TELEGRAM_BOT_TOKEN'].strip()}/{method}"


def _bucket():
    if not all(os.environ.get(k) for k in ("S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY")):
        return None
    from .publish.youtube import _s3

    return _s3()


def chat_id() -> str | None:
    if os.environ.get("TELEGRAM_CHAT_ID"):
        return os.environ["TELEGRAM_CHAT_ID"].strip()
    if _chat:
        return _chat[0]
    cid = None
    s3 = _bucket()
    if s3:
        try:
            cid = s3.get_object(Bucket=os.environ["S3_BUCKET"], Key=CHAT_KEY)["Body"].read().decode().strip() or None
        except Exception:
            cid = None
    if not cid:
        try:
            ups = requests.get(_api("getUpdates"), timeout=20).json().get("result", [])
            chats = [(u.get("message") or u.get("my_chat_member") or {}).get("chat", {}) for u in ups]
            chats = [c for c in chats if c.get("type") == "private"]
            if chats:
                cid = str(chats[-1]["id"])
                if s3:
                    s3.put_object(Bucket=os.environ["S3_BUCKET"], Key=CHAT_KEY, Body=cid.encode())
        except Exception:
            cid = None
    _chat[:] = [cid]
    return cid


def enabled() -> bool:
    return bool(os.environ.get("TELEGRAM_BOT_TOKEN"))


def send(text: str, photo: Path | None = None, log=print) -> bool:
    """Never raises: a notification problem must not break production."""
    if not enabled():
        return False
    try:
        cid = chat_id()
        if not cid:
            log("   telegram: no chat yet (send any message to the bot once)")
            return False
        if photo and Path(photo).exists() and len(text) <= 1024:
            with open(photo, "rb") as f:
                r = requests.post(_api("sendPhoto"), data={"chat_id": cid, "caption": text, "parse_mode": "HTML"},
                                  files={"photo": f}, timeout=60)
        else:
            r = requests.post(_api("sendMessage"), data={"chat_id": cid, "text": text, "parse_mode": "HTML",
                                                         "disable_web_page_preview": "true"}, timeout=30)
        if not r.ok:
            log(f"   telegram: {r.status_code} {r.text[:150]}")
        return r.ok
    except Exception as e:
        log(f"   telegram: {type(e).__name__}: {e}")
        return False


def run_url() -> str | None:
    if os.environ.get("GITHUB_RUN_ID"):
        return f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY')}/actions/runs/{os.environ['GITHUB_RUN_ID']}"
    return None


def main():
    """python -m studio.notify "text"  (used by workflows for test / crash messages)"""
    import sys

    ok = send(" ".join(sys.argv[1:]) or "✅ Telegram bildirişləri işləyir.")
    print("sent" if ok else "not sent")
    if not ok and "--strict" in sys.argv:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
