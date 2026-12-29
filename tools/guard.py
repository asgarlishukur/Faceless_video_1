"""Runs one long command of an episode and heals it on the spot (owner 2026-12-29: "ilişibsə düzəldilsin və davam edilsin").

python -u tools/guard.py --name voice [--log run.log] [--save-voice EPISODE_ID] -- python -m studio episode ...

- Signs of work: a new output line, or a new 3D frame (render3d/watch.cjs writes counters into STUDIO_WATCH_DIR).
- No sign for GUARD_IDLE_S (15 min): the command and all its children are killed and started again. Everything it finished is cached
  (voice, scenes, final video, upload), so it goes on from there. At most 2 restarts, then the run fails and its own auto-resume takes over.
- Every 30 s: a life sign in the bucket for tools/watchdog.py. With --save-voice, voices already paid for are copied to the bucket within a
  minute, together with costs.json, so that a dead machine neither loses them nor hides their cost from the budget cap.
Restarts only a command that hangs. A command that ends with an error is left to the auto-resume job (which knows about budgets)."""
import argparse
import json
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify, watch  # noqa: E402

IDLE_S, MAX_RESTARTS, BEAT_S = float(os.environ.get("GUARD_IDLE_S") or 900), 2, 30


def kill_tree(pid: int):
    """The command with all descendants (the 3D renderer's browsers live in process groups of their own)."""
    kids: dict[int, list[int]] = {}
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                kids.setdefault(int((p / "stat").read_text().rsplit(")", 1)[1].split()[1]), []).append(int(p.name))
            except (OSError, IndexError, ValueError):
                pass
    todo = [pid]
    for x in todo:
        todo += kids.get(x, [])
    for x in todo:
        try:
            os.kill(x, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass


class Voices:
    """Copies finished voice files (wav + json) and costs.json of one episode to the bucket while the voice-over is still running."""

    def __init__(self, episode: str):
        from studio import config

        self.dir, self.ep, self.sent = config.data_root() / "episodes" / episode, episode, {}

    def save(self):
        from studio.storage import S3Storage, _md5

        todo = [f for j in sorted((self.dir / "build/voice").glob("*.json")) for f in (j.with_suffix(".wav"), j) if f.exists()]
        todo = [f for f in todo if self.sent.get(f) != f.stat().st_mtime]
        costs = self.dir / "costs.json"
        if not todo and (not costs.exists() or self.sent.get(costs) == costs.stat().st_mtime):
            return
        st = S3Storage()
        remote = st._remote()
        for f in [*todo, costs]:  # costs.json last: it is complete for every voice before it
            if not f.exists():
                continue
            at, body = f.stat().st_mtime, f.read_bytes()
            if f.suffix == ".json":
                json.loads(body)  # half written: try again next time
            rel = f"episodes/{self.ep}/{f.relative_to(self.dir).as_posix()}"
            if remote.get(rel) != _md5(f):
                st.s3.put_object(Bucket=st.bucket, Key=st.prefix + rel, Body=body)
            self.sent[f] = at


class Guard:
    def __init__(self, name: str, cmd: list[str], log_file: str | None = None, voices: Voices | None = None):
        self.name, self.cmd, self.log_file, self.voices = name, cmd, log_file, voices
        self.dir = Path(tempfile.mkdtemp(prefix="watch-"))
        self.active, self.last_line, self.restarts, self.started, self.over = time.time(), "", 0, time.time(), False
        self.person = escape(os.environ.get("EP_PERSON") or os.environ.get("EP_DIR") or "Video")

    def frames(self) -> int:
        n = 0
        for f in self.dir.glob("frames-*"):
            try:
                n += int(f.read_text() or 0)
            except (OSError, ValueError):
                pass
        return n

    def healed(self) -> int:
        """Browsers that hung and were replaced (render3d/watch.cjs)."""
        return len(list(self.dir.glob("hung-*")))

    def beat(self, done: bool = False):
        watch.put(f"beat-{self.name}", {"name": self.name, "ts": time.time(), "active": self.active, "frames": self.frames(), "hung": self.healed(),
                                        "restarts": self.restarts, "line": self.last_line[-160:], "done": done})

    def _side(self):
        """Bucket and Telegram work in a thread: a slow network must not delay the stall check."""
        n, said, healed = 0, time.time(), 0
        while not self.over:
            if os.environ.get("GUARD_DRILL") != "dead":
                self.beat()
            if self.healed() > healed:
                healed = self.healed()
                notify.send(f"🔧 Düzəldildi — {self.person} ({self.name}): kadr çəkilişi ilişmişdi, həmin səhnə yenidən çəkilir, qalanları davam edir.")
            if self.voices and n % 2 == 0:
                self._save_voices()
            # the watchdog itself went silent: the owner must still hear something every 5 minutes (one machine speaks for all)
            if self.name in ("voice", "render (0)", "produce") and time.time() - max(said, self.started) >= 300:
                said = time.time()
                w = watch.get("watchdog")
                if watch.enabled() and said - ((w or {}).get("ts") or self.started) > 660:
                    notify.send(f"💓 İşləyir — {self.person} ({self.name}), {int((said - self.started) / 60)} dəq. Nəzarətçi cavab vermir, ehtiyat bildiriş.")
            n += 1
            for _ in range(BEAT_S):
                if self.over:
                    return
                time.sleep(1)

    def _save_voices(self):
        try:
            self.voices.save()
        except Exception as e:  # noqa: BLE001
            print(f"   guard: voices not saved yet: {type(e).__name__}: {str(e)[:120]}", flush=True)

    def _read(self, p):
        with open(self.log_file or os.devnull, "ab") as f:
            for line in iter(p.stdout.readline, b""):
                self.active, self.last_line = time.time(), line.decode(errors="replace").strip() or self.last_line
                sys.stdout.buffer.write(line)
                sys.stdout.flush()
                f.write(line)
                f.flush()

    def once(self) -> int | None:
        """Exit code, or None when the command hung and was killed."""
        cmd = self.cmd
        if os.environ.get("GUARD_DRILL") and not self.restarts:  # a rehearsal: the first try only sleeps
            cmd = ["sleep", "7200"]
        self.active, seen = time.time(), self.frames()
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env={**os.environ, "STUDIO_WATCH_DIR": str(self.dir)})
        t = threading.Thread(target=self._read, args=(p,), daemon=True)
        t.start()
        try:
            while p.poll() is None:
                time.sleep(1)
                if self.frames() != seen:
                    self.active, seen = time.time(), self.frames()
                if time.time() - self.active > IDLE_S and os.environ.get("GUARD_DRILL") != "dead":
                    return None
            t.join(20)
            return p.returncode
        finally:
            if p.poll() is None:
                kill_tree(p.pid)
                p.wait()

    def run(self) -> int:
        side = threading.Thread(target=self._side, daemon=True)
        side.start()
        try:
            while True:
                code = self.once()
                if self.voices:
                    self._save_voices()  # before a restart: the next try reads costs.json back from the bucket
                if code is not None:
                    return code
                mins, what = max(1, int(IDLE_S / 60)), self.last_line[-120:]
                print(f"   guard: no sign of work for {mins} min, last line: {what}", flush=True)
                if self.restarts >= MAX_RESTARTS:
                    Path("last_error.txt").write_text(f"{self.name}: {self.restarts + 1} dəfə ilişdi, son sətir: {what}")
                    return 1
                self.restarts += 1
                notify.send(f"🔧 Düzəldildi — {self.person} ({self.name}): {mins} dəqiqə hərəkət yox idi, ilişən addım yarıda qaldığı yerdən yenidən başladıldı "
                            f"({self.restarts}/{MAX_RESTARTS}).")
        finally:
            self.over = True
            side.join(30)
            self.beat(done=True)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--name", required=True)
    a.add_argument("--log")
    a.add_argument("--save-voice", metavar="EPISODE_ID")
    a.add_argument("cmd", nargs=argparse.REMAINDER)
    o = a.parse_args()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    cmd = o.cmd[1:] if o.cmd[:1] == ["--"] else o.cmd
    return Guard(o.name, cmd, o.log, Voices(o.save_voice) if o.save_voice and watch.enabled() else None).run()


if __name__ == "__main__":
    raise SystemExit(main())
