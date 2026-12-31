"""The watchdog of one chat-episode run (its job "watchdog"): every 5 minutes one check and one Telegram message with the result.

Why a job inside the run and not a cron workflow: GitHub starts scheduled workflows of this repo hours late, so "every 5 minutes" is impossible there.

Hung commands are healed on their own machine by tools/guard.py. This file handles what a machine cannot do for itself:
- a machine without life signs, or a setup step that never ends -> a new run is queued that reuses every finished step (voice in the bucket,
  finished scenes too, see studio/farm.py), then this run is cancelled. Same limit as the auto-resume: 3 attempts per episode. Nothing new is paid for.
- the pinned Telegram status (sent by `studio.notify --start` right before this file starts) is edited at every look, every 20 seconds.
A step that FAILS is not touched here: the job "resume" does that; the watchdog only checks that it worked.
env: GH_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID, GITHUB_REF_NAME, EP_PERSON, EP_DIR, ATTEMPT, IGNORE_WAIT, SHORTS"""
import datetime as dt
import os
import sys
import time
from html import escape
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify, watch  # noqa: E402
from tools import turn  # noqa: E402

EVERY_S = float(os.environ.get("WATCH_EVERY_S") or 300)
DEAD_S = float(os.environ.get("WATCH_DEAD_S") or 600)     # guard.py writes every 30 s
STEP_S = 1500                                              # setup, tests, downloads: normally below 4 minutes, own limits up to 12
QUEUE_S = 900
MAX_S, POLL_S, MAX_ATTEMPTS = 345 * 60, 20, 3
GUARDED = "[guard]"                                        # in the names of the steps that run under tools/guard.py
MINE = ("watchdog", "resume")


def _age(iso: str | None, now: float) -> float:
    return now - dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp() if iso else 0.0


def look(jobs: list[dict], beats: dict | None, now: float, status: dict | None = None, scenes: dict | None = None) -> dict:
    """One check. stage: what is happening now; dead: machines that must be replaced; notes: worth telling."""
    work = [j for j in jobs if j["name"] not in MINE and j.get("conclusion") != "skipped"]
    active = [j for j in work if j["status"] == "in_progress"]
    render = [j for j in work if j["name"].startswith("render")]
    dead, healthy, notes, idle = [], [], [], []
    for j in active:
        step = next((s for s in j.get("steps") or [] if s["status"] == "in_progress"), None)
        age = _age(step.get("started_at"), now) if step else 0.0
        if step and GUARDED in step["name"]:
            b = (beats or {}).get(j["name"])
            if b and now - b["ts"] > age:  # written before this step began: says nothing about it
                b = None
            silent = now - b["ts"] if b else age
            bad = beats is not None and age > DEAD_S and silent > DEAD_S
            if b and not bad and not b.get("done") and now - b["active"] > 300:
                idle.append(f"{j['name']} {int((now - b['active']) / 60)} dəqiqədir hərəkətsizdir (15-ə çatsa, özü yenidən başladılacaq)")
        else:
            bad = age > STEP_S
        (dead if bad else healthy).append(j["name"])
    notes += idle[:3]
    if beats is None:
        notes.append("maşınların siqnalı oxunmadı, növbəti yoxlamada təkrar baxılacaq")
    waiting = [j for j in work if j["status"] in ("queued", "waiting", "pending") and _age(j.get("created_at"), now) > QUEUE_S]
    if waiting:
        notes.append(f"{len(waiting)} maşın GitHub növbəsində gözləyir")
    lost = [j for j in render if j["status"] == "completed" and j["conclusion"] not in ("success", None)]
    if lost:
        notes.append(f"{len(lost)} maşın söndü, onun səhnələrini digər maşınlar çəkir")
    if render and scenes and scenes["done"] < scenes["total"]:
        stage = f"Animasiya {scenes['done']}/{scenes['total']} səhnə hazırdır"
    elif render and not scenes and any(j["status"] != "completed" for j in render):
        stage = "Animasiya başlayır"
    else:
        cur = next((k for k, _ in notify.STEPS if ((status or {}).get("state") or {}).get(k) == "run"), None)
        producing = any(j["name"] == "produce" for j in active)
        stage = dict(notify.STEPS)[cur] if cur and not (producing and "paralel" in str(status.get("notes", {}).get(cur))) else "Hazırlıq"
        if cur and status.get("notes", {}).get(cur) and stage != "Hazırlıq":
            stage += f" ({status['notes'][cur]})"
    return {"stage": stage, "dead": dead, "healthy": healthy, "notes": notes, "frames": sum(b.get("frames", 0) for b in (beats or {}).values())}


def finished(jobs: list[dict]) -> str | None:
    """success | failure once the run's own work is over (and, after a failure, the job "resume" has done its part)."""
    by = {j["name"]: j for j in jobs}
    voice, produce, resume = by.get("voice"), by.get("produce"), by.get("resume")
    if produce and produce["status"] == "completed" and produce["conclusion"] == "success":
        return "success"
    broken = any(j and j["status"] == "completed" and j["conclusion"] not in ("success", "skipped") for j in (voice, produce))
    if broken and resume and resume["status"] == "completed":
        return "failure" if resume["conclusion"] == "success" else "not resumed"
    return None


def message(clock: str, person: str, r: dict, mins: int, frames: int | None) -> str:
    more = f", son 5 dəqiqədə {frames} kadr" if frames and r["stage"].startswith("Animasiya") else ""
    ok = f"⚠️ cavab verməyən maşın: {', '.join(r['dead'])}" if r["dead"] else "✅ işləyir"
    return f"🔎 {clock} yoxlandı — {escape(person[:50])}: {escape(r['stage'])}{more}, {mins} dəq. {ok}" + "".join(f"\nℹ️ {n}" for n in r["notes"])


class Run:
    def __init__(self):
        self.repo, self.id = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_RUN_ID"]

    def api(self, method: str, path: str, body: dict | None = None):
        r = requests.request(method, f"https://api.github.com/repos/{self.repo}/actions/{path}", json=body, timeout=30,
                             headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
        r.raise_for_status()
        return r

    def jobs(self) -> list[dict]:
        return self.api("GET", f"runs/{self.id}/jobs?per_page=100").json()["jobs"]

    def replace(self, tell):
        """Queue the continuation FIRST (it waits in the concurrency group), tell the owner, then stop this run, which includes this job."""
        e = os.environ
        self.api("POST", "workflows/chat-episode.yml/dispatches", {"ref": e["GITHUB_REF_NAME"], "inputs": {
            "dir": e["EP_DIR"], "ignore_wait": e.get("IGNORE_WAIT") or "false", "shorts": e.get("SHORTS", ""),
            "attempt": str(int(e.get("ATTEMPT") or 1) + 1),
            **({"drill": "stall"} if e.get("DRILL") == "dead" else {})}})
        tell()
        for _ in range(5):  # without the stop the continuation would wait for hours
            try:
                return self.api("POST", f"runs/{self.id}/cancel")
            except requests.RequestException as e:
                print(f"cancel: {e}", flush=True)
                time.sleep(10)


SETUP = {"my turn": "növbə yoxlanılır", "install the 3D": "3D proqram quraşdırılır", "install ffmpeg": "proqramlar quraşdırılır", "Run pip": "proqramlar quraşdırılır",
         "tests": "testlər", "check scenes": "ssenari yoxlanılır", "preflight": "xidmətlər yoxlanılır", "voice-over": "səs başlayır"}


def live_note(jobs: list[dict], state: dict, scenes: dict | None) -> str | None:
    """What the running step is doing right now, for the pinned message; None = its own process says it."""
    if state.get("setup") == "run":
        voice = next((j for j in jobs if j["name"] == "voice"), None)
        step = next((s["name"] for s in (voice or {}).get("steps") or [] if s["status"] == "in_progress"), "")
        return next((v for k, v in SETUP.items() if step.startswith(k)), "maşın hazırlanır")
    if state.get("render") == "run" and any(j["name"].startswith("render") and j.get("conclusion") != "skipped" for j in jobs):
        if scenes and scenes["total"]:
            return f"{scenes['done']}/{scenes['total']} səhnə {notify.bar(scenes['done'] / scenes['total'])}"
        return "18 maşın işə düşür"
    return None


def refresh_status(status: dict | None, stage: str | None = None, stopped: str | None = None):
    """The pinned message, edited at every look (20 s), also while no producing process is alive. Only a stop is saved:
    the producing process owns the state, an older copy must never overwrite it."""
    if not status or not status.get("msg_id"):
        return
    os.environ["STUDIO_HEARTBEAT_S"] = "0"
    p = notify.Progress(status["title"])
    p.msg_id, p.state, p.notes = status["msg_id"], {**p.state, **status["state"]}, dict(status["notes"])
    p.started, p.head = status.get("t0") or p.started, status.get("head") or ""
    cur = next((k for k, _ in notify.STEPS if p.state[k] == "run"), None)
    if not cur:
        return
    if stopped:
        p.state[cur], p.notes[cur] = "fail", stopped
    elif stage:
        p.notes[cur] = stage
    p._push(True, save=bool(stopped))


def main() -> None:
    run, person, start = Run(), os.environ["EP_PERSON"], time.time()
    attempt, due, frames, suspects, gave_up = int(os.environ.get("ATTEMPT") or 1), start + EVERY_S, None, set(), False
    while time.time() - start < MAX_S:
        now = time.time()
        watch.put("watchdog", {"ts": now})
        try:
            turn.clear(run.api)  # daily-maintenance may start by its clock in the middle of an episode
        except (requests.RequestException, KeyError, ValueError) as e:
            print(f"turn: {type(e).__name__}: {e}", flush=True)
        try:
            jobs = run.jobs()
        except (requests.RequestException, KeyError, ValueError) as e:  # one bad answer must not silence the rest
            print(f"jobs: {type(e).__name__}: {e}", flush=True)
            jobs = None
        clock = dt.datetime.now(dt.timezone(dt.timedelta(hours=4))).strftime("%H:%M")  # Baku
        end = finished(jobs) if jobs else None
        if end:
            status = watch.get("status")
            if end == "success":
                notify.send(f"🔎 {clock} son yoxlama — {escape(person)}: ✅ iş tamamlandı, nəzarət bitdi ({int((now - start) / 60)} dəq).")
            else:
                refresh_status(status, stopped="dayandı")
                if end == "not resumed":
                    notify.send(f"❌ {clock} — {escape(person)}: iş dayandı və avtomatik davam da başlamadı. Claude-a yazın. {notify.run_url()}")
            return print(f"run over: {end}", flush=True)
        if jobs:
            status = watch.get("status")
            refresh_status(status, stage=live_note(jobs, (status or {}).get("state") or {}, watch.get("scenes")))
        if now >= due:
            due += EVERY_S * (1 + int((now - due) // EVERY_S))
            if jobs is None:
                notify.send(f"🔎 {clock} — {escape(person)}: GitHub cavab vermədi, növbəti yoxlama 5 dəqiqəyə.")
            else:
                status = watch.get("status")
                r = look(jobs, watch.beats(), now, status, watch.get("scenes"))
                new = None if frames is None else max(0, r["frames"] - frames)
                frames = r["frames"]
                msg = message(clock, person, r, int((now - start) / 60), new)
                print(msg, notify.send(msg), flush=True)
                sure = suspects & set(r["dead"])  # silent in two checks in a row
                suspects = set(r["dead"])
                if sure and not r["healthy"] and not gave_up:  # healthy machines finish their scenes first
                    if attempt >= MAX_ATTEMPTS:
                        gave_up = True
                        notify.send(f"❌ {escape(person)}: {', '.join(sorted(sure))} cavab vermir, {MAX_ATTEMPTS} cəhd bitib. Claude-a yazın. {notify.run_url()}")
                    else:
                        def tell():
                            print("replaced:", notify.send(f"🔧 Düzəldildi — {escape(person)}: {', '.join(sorted(sure))} donmuşdu. İş yeni maşında, yarıda qaldığı yerdən davam edir "
                                        f"(cəhd {attempt + 1}/{MAX_ATTEMPTS})."), flush=True)
                            refresh_status(status, stopped="yeni maşında davam edir")

                        try:
                            return run.replace(tell)
                        except requests.RequestException as e:
                            print(f"replace: {e}", flush=True)
                            notify.send(f"⚠️ {escape(person)}: donmuş maşını əvəz etmək alınmadı, növbəti yoxlamada təkrar cəhd ediləcək.")
        time.sleep(POLL_S)
    notify.send(f"⚠️ {escape(person)}: iş 5 saat 45 dəqiqədən çox çəkir, nəzarətçinin vaxtı bitdi. {notify.run_url()}")


if __name__ == "__main__":
    main()
