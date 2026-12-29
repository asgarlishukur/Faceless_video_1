"""Telegram notifications (video ready / failed). Silent no-op when not configured.

env: TELEGRAM_BOT_TOKEN, optional TELEGRAM_CHAT_ID.
Without TELEGRAM_CHAT_ID the chat is found automatically: the owner sends any message to the bot once,
the first notification reads it via getUpdates and caches the chat id in the bucket (secrets/telegram_chat_id),
because Telegram keeps getUpdates history only ~24 h.
"""
from __future__ import annotations

import os
import time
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


def send(text: str, photo: Path | None = None, log=print, pin: bool = False) -> bool:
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
        elif pin:  # owner 2026-12-16: the message that opens an episode run stays pinned
            mid = r.json()["result"]["message_id"]
            pr = requests.post(_api("pinChatMessage"), data={"chat_id": cid, "message_id": mid, "disable_notification": "true"}, timeout=20)
            if not pr.ok:
                log(f"   telegram pin: {pr.status_code} {pr.text[:150]}")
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

    args = [x for x in sys.argv[1:] if x not in ("--pin", "--strict")]
    ok = send(" ".join(args) or "✅ Telegram bildirişləri işləyir.", pin="--pin" in sys.argv)
    print("sent" if ok else "not sent")
    if not ok and "--strict" in sys.argv:
        raise SystemExit(1)


if __name__ == "__main__":
    main()


# ---------------------------------------------------------------- live progress (one message per video, edited in place)
STEPS = [
    ("topic", "Mövzu seçimi"),
    ("research", "Məlumat toplama (Wikipedia)"),
    ("script", "Ssenari"),
    ("scenes", "Səhnə planı"),
    ("voice", "Səsləndirmə"),
    ("render", "Animasiya"),
    ("mix", "Səs miksi"),
    ("mux", "Video montaj"),
    ("qa", "Keyfiyyət yoxlanışı"),
    ("upload", "YouTube-a yükləmə"),
]
ICON = {"todo": "▫️", "run": "⏳", "done": "✅", "fail": "❌", "skip": "➖"}


class Progress:
    """Live checklist for one episode. Edits one Telegram message (silent), throttled. Never raises."""

    def __init__(self, title: str, log=print, min_interval: float = 4.0):
        import time

        self._time = time
        self.title, self.log, self.min_interval = title, log, min_interval
        self.state = {k: "todo" for k, _ in STEPS}
        self.notes: dict[str, str] = {}
        self.msg_id: int | None = None
        self.adopted = False
        self.last = 0.0
        self.render_total = 0
        self.render_done = 0
        self.ok = enabled()
        self.started = time.time()
        hb = float(os.environ.get("STUDIO_HEARTBEAT_S", "300"))
        if self.ok and hb > 0:  # owner 2026-12-08: "every 5 minutes tell me it is still working"
            import threading

            threading.Thread(target=self._heartbeat, args=(hb,), daemon=True).start()

    def _heartbeat(self, every: float):
        while True:
            self._time.sleep(every)
            if any(v == "fail" for v in self.state.values()) or all(v in ("done", "skip") for v in self.state.values()):
                return
            cur = next((k for k, _ in STEPS if self.state[k] == "run"), None)
            label = dict(STEPS).get(cur, "hazırlıq") if cur else "hazırlıq"
            note = f" ({self.notes[cur]})" if cur and self.notes.get(cur) else ""
            mins = int((self._time.time() - self.started) / 60)
            send(f"💓 İşləyir — {self.title[:50]}: {label}{note}, {mins} dəq", log=self.log)

    def _text(self) -> str:
        from html import escape

        lines = [f"🎬 <b>{escape(self.title)}</b>"]
        for k, label in STEPS:
            note = f" — {escape(self.notes[k])}" if self.notes.get(k) else ""
            lines.append(f"{ICON[self.state[k]]} {label}{note}")
        if run_url():
            lines.append(f'<a href="{run_url()}">Run səhifəsi</a>')
        return "\n".join(lines)

    def _push(self, force: bool = False):
        if not self.ok:
            return
        now = self._time.time()
        if not force and now - self.last < self.min_interval:
            return
        self.last = now
        try:
            cid = chat_id()
            if not cid:
                return
            if self.msg_id is None and not self.adopted:  # a restarted step of the same run goes on with the same pinned message
                from . import watch

                self.adopted = True
                old = watch.get("status") or {}
                if old.get("title") == self.title:
                    self.msg_id = old.get("msg_id")
            data = {"chat_id": cid, "text": self._text(), "parse_mode": "HTML", "disable_web_page_preview": "true"}
            if self.msg_id is None:
                # first message rings (owner wants to see that a build started); later edits are silent
                r = requests.post(_api("sendMessage"), data=data, timeout=20)
                if r.ok:
                    self.msg_id = r.json()["result"]["message_id"]
                    # owner 2026-12-16: pin each episode's main message so the current person is always on top
                    try:
                        pr = requests.post(_api("pinChatMessage"), data={"chat_id": cid, "message_id": self.msg_id,
                                                                         "disable_notification": "true"}, timeout=20)
                        if not pr.ok:
                            self.log(f"   telegram pin: {pr.status_code} {pr.text[:120]}")
                    except Exception as e:
                        self.log(f"   telegram pin: {type(e).__name__}: {e}")
            else:
                r = requests.post(_api("editMessageText"), data={**data, "message_id": self.msg_id}, timeout=20)
            if not r.ok and "not modified" not in r.text:
                self.log(f"   telegram progress: {r.status_code} {r.text[:120]}")
            if force:  # the watchdog job shows this step and keeps the message fresh while no producing process is alive
                from . import watch

                watch.put("status", {"msg_id": self.msg_id, "title": self.title, "state": self.state, "notes": self.notes}, log=self.log)
        except Exception as e:
            self.log(f"   telegram progress: {type(e).__name__}: {e}")

    def set(self, key: str, st: str, note: str | None = None, force: bool = True):
        if key not in self.state:
            return
        if st == "run":  # starting a step closes every earlier running step
            for k, _ in STEPS:
                if k == key:
                    break
                if self.state[k] == "run":
                    self.state[k] = "done"
        announce = st in ("run", "fail") and self.state.get(key) != st
        self.state[key] = st
        if note is not None:
            self.notes[key] = note
        self._push(force)
        if announce and self.ok:  # owner 2026-12-08: a separate (ringing) message per stage, not only silent edits
            label = dict(STEPS).get(key, key)
            send(("❌ " if st == "fail" else "⏳ ") + f"{self.title[:60]}: {label}" + (f" — {note}" if note and st == "fail" else ""),
                 log=self.log)

    def done_until(self, key: str):
        """Mark every step before `key` done (resuming an episode that already passed them)."""
        for k, _ in STEPS:
            if k == key:
                break
            if self.state[k] in ("todo", "run"):
                self.state[k] = "done"

    def fail(self, reason: str):
        cur = next((k for k, _ in STEPS if self.state[k] == "run"), None) or next((k for k, _ in STEPS if self.state[k] == "todo"), "upload")
        self.set(cur, "fail", reason[:120])

    def wrap_log(self, log):
        """Turns build/QA log lines into progress updates."""

        def _log(msg: str = "", *a, **k):
            log(msg, *a, **k)
            s = str(msg).strip()
            if s.startswith("1/5 voice-over"):
                self.set("voice", "run", "")
            elif s.startswith("2/5 render"):
                self.render_done = 0
                self.set("render", "run", "")
            elif s.startswith("rendered "):
                self.render_done += 1
                tot = f"/{self.render_total}" if self.render_total else ""
                self.set("render", "run", f"{self.render_done}{tot} səhnə", force=False)
            elif s.startswith("3/5 audio"):
                self.set("mix", "run")
            elif s.startswith("4/5 mux"):
                self.set("mux", "run")
            elif s.startswith("5/5 technical QA"):
                self.set("qa", "run")
            elif s.startswith("QA round"):
                self.set("qa", "run", s.replace("QA round", "düzəliş").replace("blocking issue(s)", "problem tapıldı"))
            elif s.startswith("re-rendering"):
                self.set("render", "run", "düzəlişdən sonra yenidən")
            elif s.startswith("test mode: not uploading") or s.startswith("YouTube credentials missing"):
                self.set("upload", "skip", "test rejimi")

        return _log
