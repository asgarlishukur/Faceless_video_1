"""The 5-minute watchdog: healing a hung command in place, judging a run, replacing a dead machine."""
import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import guard  # noqa: E402
import watchdog  # noqa: E402

NOW = 1_800_000_000.0


def iso(age):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - age))


def job(name, status="in_progress", conclusion=None, step="work [guard]", age=1200):
    return {"name": name, "status": status, "conclusion": conclusion, "created_at": iso(age),
            "steps": [{"name": step, "status": "in_progress", "started_at": iso(age)}] if status == "in_progress" else []}


def beat(name, silent=10, idle=10, **k):
    return {name: {"name": name, "ts": NOW - silent, "active": NOW - idle, "frames": 100, **k}}


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """The run executes these tests on its real machine: they must not write life signs into that run (rehearsal 2026-12-29)."""
    for k in ("S3_BUCKET", "TELEGRAM_BOT_TOKEN", "GUARD_DRILL", "GUARD_IDLE_S"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def sent(monkeypatch, tmp_path):
    out = []
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(guard.notify, "send", lambda text, **k: out.append(text) or True)
    return out


def test_hung_command_is_restarted_and_goes_on(sent, monkeypatch, tmp_path):
    monkeypatch.setattr(guard, "IDLE_S", 2)
    code = "import pathlib,time\np=pathlib.Path('half')\nprint('try',flush=True)\nif not p.exists():\n p.write_text('x'); time.sleep(99)\nprint('finished')"
    assert guard.Guard("voice", [sys.executable, "-c", code], "run.log").run() == 0
    assert len(sent) == 1 and "Düzəldildi" in sent[0] and "(1/2)" in sent[0]
    assert (tmp_path / "run.log").read_text().split() == ["try", "try", "finished"]


def test_hopeless_hang_ends_with_a_cause_for_the_auto_resume(sent, monkeypatch, tmp_path):
    monkeypatch.setattr(guard, "IDLE_S", 1)
    assert guard.Guard("produce", ["sleep", "99"]).run() == 1
    assert len(sent) == 2 and "3 dəfə ilişdi" in (tmp_path / "last_error.txt").read_text()


def test_an_error_is_not_retried_here(sent):
    assert guard.Guard("voice", [sys.executable, "-c", "raise SystemExit(7)"]).run() == 7
    assert not sent


def test_new_frames_count_as_work(sent, monkeypatch):
    monkeypatch.setattr(guard, "IDLE_S", 3)
    code = "import os,time,pathlib\nf=pathlib.Path(os.environ['STUDIO_WATCH_DIR'])/'frames-1'\nfor i in range(6): f.write_text(str(i+1)); time.sleep(1)"
    g = guard.Guard("render (0)", [sys.executable, "-c", code])
    assert g.run() == 0 and not sent and g.frames() == 6


def test_kill_reaches_children_in_their_own_session(sent, monkeypatch, tmp_path):
    monkeypatch.setattr(guard, "IDLE_S", 1)
    monkeypatch.setattr(guard, "MAX_RESTARTS", 0)
    code = "import subprocess,time,pathlib\np=subprocess.Popen(['sleep','98'],start_new_session=True)\npathlib.Path('pid').write_text(str(p.pid))\ntime.sleep(99)"
    guard.Guard("x", [sys.executable, "-c", code]).run()
    time.sleep(0.3)
    stat = Path(f"/proc/{(tmp_path / 'pid').read_text()}/stat")
    assert not stat.exists() or stat.read_text().rsplit(")", 1)[1].split()[0] == "Z"


def test_check_of_a_healthy_render():
    jobs = [job("voice", "completed", "success"), job("render (0)", "completed", "success"), job("render (1)"), job("watchdog"), job("produce", "completed", "skipped")]
    r = watchdog.look(jobs, beat("render (1)"), NOW, scenes={"done": 40, "total": 64})
    assert (r["stage"], r["dead"], r["healthy"], r["notes"]) == ("Animasiya 40/64 səhnə hazırdır", [], ["render (1)"], [])
    m = watchdog.message("15:40", "A & B", r, 35, 412)
    assert m == "🔎 15:40 yoxlandı — A &amp; B: Animasiya 40/64 səhnə hazırdır, son 5 dəqiqədə 412 kadr, 35 dəq. ✅ işləyir"


def test_dead_machine_is_seen_but_a_silent_bucket_is_not_a_dead_machine():
    jobs = [job("render (1)")]
    assert watchdog.look(jobs, beat("render (1)", silent=900), NOW)["dead"] == ["render (1)"]
    assert watchdog.look(jobs, {}, NOW)["dead"] == ["render (1)"]
    assert watchdog.look(jobs, beat("render (1)", silent=1300, done=True), NOW)["dead"] == ["render (1)"]  # a sign from before this step
    r = watchdog.look(jobs, None, NOW)
    assert r["dead"] == [] and "siqnalı" in r["notes"][0]
    assert watchdog.look([job("voice", step="pytest", age=200)], {}, NOW)["dead"] == []
    assert watchdog.look([job("voice", step="pytest", age=1600)], {}, NOW)["dead"] == ["voice"]


def test_idle_and_waiting_machines_are_told():
    jobs = [job("render (1)"), job("render (2)", "queued"), job("render (3)", "completed", "failure")]
    notes = " ".join(watchdog.look(jobs, beat("render (1)", idle=500), NOW)["notes"])
    assert "8 dəqiqədir hərəkətsizdir" in notes and "növbəsində" in notes and "maşın söndü" in notes


def test_when_the_run_is_over():
    v, p = job("voice", "completed", "success"), job("produce", "completed", "success")
    bad = job("produce", "completed", "failure")
    assert watchdog.finished([v]) is None
    assert watchdog.finished([v, p]) == "success"
    assert watchdog.finished([v, bad, job("resume", "queued")]) is None
    assert watchdog.finished([v, bad, job("resume", "completed", "success")]) == "failure"
    assert watchdog.finished([job("voice", "completed", "failure"), job("resume", "completed", "failure")]) == "not resumed"


@pytest.mark.parametrize("attempt,replaced", [("1", True), ("3", False)])
def test_dead_machine_is_replaced_once_and_never_past_the_limit(sent, monkeypatch, attempt, replaced):
    calls, clock = [], [NOW]
    for k, val in {"GITHUB_REPOSITORY": "o/r", "GITHUB_RUN_ID": "42", "GITHUB_REF_NAME": "b", "EP_DIR": "d", "EP_PERSON": "P", "ATTEMPT": attempt,
                   "IGNORE_WAIT": "true", "SHORTS": "3"}.items():
        monkeypatch.setenv(k, val)
    monkeypatch.setattr(watchdog.time, "time", lambda: clock[0])
    monkeypatch.setattr(watchdog.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s))
    monkeypatch.setattr(watchdog.watch, "beats", lambda: {})
    monkeypatch.setattr(watchdog, "MAX_S", 1900)
    monkeypatch.setattr(watchdog.Run, "jobs", lambda self: [job("voice", "completed", "success"), job("produce")])
    monkeypatch.setattr(watchdog.turn, "clear", lambda call: 0)
    monkeypatch.setattr(watchdog.Run, "api", lambda self, m, path, body=None: calls.append((path, body)))
    watchdog.main()
    if replaced:
        assert [c[0] for c in calls] == ["workflows/chat-episode.yml/dispatches", "runs/42/cancel"]  # the continuation is queued before the stop
        assert calls[0][1] == {"ref": "b", "inputs": {"dir": "d", "ignore_wait": "true", "shorts": "3", "attempt": "2"}}
        assert "Düzəldildi" in sent[-1] and len([s for s in sent if "yoxlandı" in s]) == 2
    else:
        assert not calls and len([s for s in sent if "cəhd bitib" in s]) == 1


def test_paid_voices_and_their_cost_reach_the_bucket(monkeypatch, tmp_path):
    from studio import config, storage

    put = []

    class Fake:
        bucket, prefix = "b", "studio/"

        def __init__(self):
            self.s3 = self

        def _remote(self):
            return {}

        def put_object(self, Bucket, Key, Body):
            put.append(Key.split("/build/")[-1].split("/ep/")[-1])

    monkeypatch.setattr(config, "data_root", lambda: tmp_path)
    monkeypatch.setattr(storage, "S3Storage", Fake)
    d = tmp_path / "episodes/ep/build/voice"
    d.mkdir(parents=True)
    for n in ("s1_a.wav", "s1_a.json", "s1_a.pace0.wav", "s2_b.wav"):  # s2 is still being written
        (d / n).write_text("{}")
    (tmp_path / "episodes/ep/costs.json").write_text(json.dumps([{"usd": 1}]))
    v = guard.Voices("ep")
    v.save()
    assert put == ["voice/s1_a.wav", "voice/s1_a.json", "costs.json"]
    v.save()
    assert len(put) == 3


def test_workflow_uses_the_guard_where_the_watchdog_expects_it():
    import yaml

    jobs = yaml.safe_load((ROOT / ".github/workflows/chat-episode.yml").read_text())["jobs"]
    assert jobs["produce"]["needs"] == "voice"  # a dead render machine must not hold up the video
    for name in ("voice", "render", "produce"):
        g = [s for s in jobs[name]["steps"] if watchdog.GUARDED in s.get("name", "")]
        assert len(g) == 1 and "tools/guard.py" in g[0]["run"] and g[0]["timeout-minutes"] < jobs[name]["timeout-minutes"], name
    assert "needs" not in jobs["watchdog"]


@pytest.fixture
def telegram(monkeypatch):
    """A fake Telegram and a fake bucket: what the owner sees in the one pinned message."""
    from studio import notify

    calls, box = [], {}

    class Answer:
        ok, text = True, ""

        def json(self):
            return {"result": {"message_id": 7}}

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.setenv("STUDIO_HEARTBEAT_S", "0")
    for k in ("ATTEMPT", "DRILL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(notify.requests, "post", lambda url, data=None, **k: calls.append((url.rsplit("/", 1)[1], data)) or Answer())
    monkeypatch.setattr(watchdog.watch, "put", lambda name, data, **k: box.__setitem__(name, json.loads(json.dumps(data))))
    monkeypatch.setattr(watchdog.watch, "get", box.get)
    return notify, calls, box


def test_the_run_tells_telegram_at_once_and_one_message_shows_everything(telegram):
    notify, calls, box = telegram
    assert notify.start("Mən Napoleon")
    assert [c[0] for c in calls] == ["sendMessage", "pinChatMessage"]
    assert calls[0][1]["text"].startswith("▶️ Başladı") and "⏳ Hazırlıq" in calls[0][1]["text"]
    voice = dict(job("voice"), steps=[{"name": "install the 3D renderer", "status": "in_progress"}])
    note = watchdog.live_note([voice], box["status"]["state"], None)
    watchdog.refresh_status(box["status"], stage=note)
    assert calls[-1][0] == "editMessageText" and "Hazırlıq — 3D proqram quraşdırılır" in calls[-1][1]["text"]

    p = notify.Progress("Mən Napoleon", log=lambda *a: None, min_interval=0)  # the voice step, another process
    p.render_total = 4
    p.done_until("voice")
    log = p.wrap_log(lambda *a: None)
    log("1/5 voice-over")
    log("   s01: 4.20s (elevenlabs)")
    shown = [c[1]["text"] for c in calls if c[0] == "editMessageText"]
    assert "⏳ Səsləndirmə — 1/4 səhnə" in shown[-1] and "✅ Hazırlıq" in shown[-1] and shown[-1].startswith("▶️ Başladı")
    p.set("render", "run", "paralel maşınlarda")
    assert len([c for c in calls if c[0] == "pinChatMessage"]) == 1  # still the same message

    before = json.dumps(box["status"])
    jobs = [job("voice", "completed", "success"), job("render (0)")]
    watchdog.refresh_status(box["status"], stage=watchdog.live_note(jobs, box["status"]["state"], {"done": 2, "total": 4}))
    assert "⏳ Animasiya — 2/4 səhnə ▓▓▓▓▓░░░░░" in calls[-1][1]["text"]
    assert json.dumps(box["status"]) == before  # the watchdog shows, it does not overwrite the state of the producing process


def test_start_of_a_continuation_says_so(telegram, monkeypatch):
    notify, calls, _ = telegram
    monkeypatch.setenv("ATTEMPT", "2")
    assert notify.start("P") and calls[0][1]["text"].startswith("🔁 Davam edir")


def test_a_dead_spare_voice_does_not_stop_the_video(monkeypatch, tmp_path):
    from studio import preflight

    cfg = {"voice": {"engine": "elevenlabs", "roles": {"reporter": {"engine": "azure"}}}}
    monkeypatch.chdir(tmp_path)
    (tmp_path / "episodes/x").mkdir(parents=True)
    f = tmp_path / "episodes/x/scenes.json"
    monkeypatch.setenv("EP_DIR", "x")
    f.write_text('{"scenes": [{"narration": {"text": "a"}}]}')
    assert not preflight.needs_azure(cfg)
    f.write_text('{"scenes": [{"narration": {"text": "a", "voice": "reporter"}}]}')
    assert preflight.needs_azure(cfg) and preflight.needs_azure({"voice": {"engine": "azure"}})
