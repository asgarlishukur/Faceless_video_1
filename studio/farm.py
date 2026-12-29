"""The scenes of one 3D episode, shared by all machines of a run through the bucket (prefix farm/<episode>/, outside the synced studio/).

Owner 2026-12-29 (Mata Hari): one dead and one slow machine held up the whole video. So nobody owns a scene any more: every machine takes
the next free one, the longest first, and saves it at once. When none is free, idle machines also render the scenes that others have been
busy with for longest; the first finished copy wins. A dead machine therefore costs minutes and nothing else.
A scene's name contains the hash of its content, so scenes of an earlier try of the same episode are simply already there."""
from __future__ import annotations

import datetime as dt
import os
import threading
import time
import uuid
from pathlib import Path

from . import watch
from .render import three_d

BACKUP_S, POLL_S, MAX_COPIES, MAX_ROW, KEEP_DAYS = 240, 15, 3, 4, 3


class Bucket:
    """The few bucket calls the farm needs (the tests use a fake)."""

    def __init__(self, episode: str):
        self.s3, self.b, self.root = watch._s3(), os.environ["S3_BUCKET"], f"farm/{episode}/"

    def list(self, prefix: str = "") -> dict[str, float]:
        out = {}
        for page in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.b, Prefix=self.root + prefix):
            for o in page.get("Contents", []):
                out[o["Key"][len(self.root):]] = o["LastModified"].timestamp()
        return out

    def create(self, name: str) -> bool:
        """False = somebody else was first."""
        from botocore.exceptions import ClientError

        try:
            self.s3.put_object(Bucket=self.b, Key=self.root + name, Body=b"", IfNoneMatch="*")
            return True
        except ClientError as e:
            if e.response.get("ResponseMetadata", {}).get("HTTPStatusCode") in (409, 412):
                return False
            raise

    def put(self, name: str, f: Path):
        self.s3.upload_file(str(f), self.b, self.root + name)

    def get(self, name: str, f: Path):
        tmp = f.with_name(f.name + ".dl")
        self.s3.download_file(self.b, self.root + name, str(tmp))
        tmp.replace(f)

    def delete(self, name: str):
        self.s3.delete_object(Bucket=self.b, Key=self.root + name)

    def purge(self):
        """Scenes of finished episodes: gone after a few days."""
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=KEEP_DAYS)
        for page in self.s3.get_paginator("list_objects_v2").paginate(Bucket=self.b, Prefix="farm/"):
            for o in page.get("Contents", []):
                if o["LastModified"] < old:
                    self.s3.delete_object(Bucket=self.b, Key=o["Key"])


def pick(order: list[str], done: set[str], claims: dict[str, list[float]], mine: set[str], now: float, backup_s: float = BACKUP_S) -> tuple[str, int] | None:
    """(scene, number of the copy) to render next, or None. claims: scene -> when each copy was begun; mine: scenes this machine must not take (again)."""
    left = [n for n in order if n not in done and n not in mine]
    for n in left:
        if not claims.get(n):
            return n, 0
    late = [(len(claims[n]), max(claims[n]), n) for n in left if len(claims[n]) < MAX_COPIES and now - max(claims[n]) > backup_s]
    return (min(late)[2], min(late)[0]) if late else None


class Farm:
    def __init__(self, bucket, run: str, render, workers: int, log=print, drop=lambda j: None):
        """render(job) makes job["out"] (.mp4 + .json) and returns its report; drop(job) stops it."""
        self.b, self.run, self.render, self.workers, self.log = bucket, run, render, workers, log
        self.lock, self.over, self.mine, self.bad = threading.Lock(), threading.Event(), set(), {}
        self.me, self.row, self.look = uuid.uuid4().hex[:8], 0, 0.0
        self.rendered, self.threads, self.drop, self.active, self.dropped = 0, [], drop, set(), set()

    def state(self) -> tuple[set[str], dict[str, list[float]]]:
        done, claims = set(), {}
        for k, ts in self.b.list().items():
            if k.startswith(f"claims/{self.run}/"):
                claims.setdefault(k.split("/")[2], []).append(ts)
            elif k.endswith(".json"):  # uploaded after its video
                done.add(k[:-5])
        return done, claims

    def _next(self, order) -> tuple[str, int] | None:
        with self.lock:
            done, claims = self.state()
            tried = set()
            while (p := pick(order, done, claims, self.mine | tried, time.time())):
                for k in range(MAX_COPIES) if p[1] else (0,):  # (a failed copy gives its number back, so any of them may be free)
                    if self.b.create(f"claims/{self.run}/{p[0]}/{k}"):
                        self.mine.add(p[0])
                        return p[0], k
                tried.add(p[0])
            return None

    def _loop(self, jobs: dict[str, dict]):
        while not self.over.is_set():
            try:
                p = self._next(list(jobs))
            except Exception as e:  # noqa: BLE001  (the bucket did not answer: try again)
                self.log(f"   farm: {type(e).__name__}: {str(e)[:150]}")
                p = None
            if not p:
                self.over.wait(POLL_S)
                continue
            name, copy = p
            out = Path(jobs[name]["out"])
            self.active.add(name)
            try:
                r = self.render(jobs[name])
                if self.over.is_set():
                    return
                self.row = 0
                if name in self.dropped:
                    continue
                self.b.put(name + ".mp4", out)
                self.b.put(name + ".json", out.with_suffix(".json"))
                self.rendered += 1
                self.log(f"   rendered {r['scene']} ({r['frames']} frames, {r['render_seconds']}s{', backup copy' if copy else ''})")
            except Exception as e:  # noqa: BLE001
                if self.over.is_set():
                    return
                if name in self.dropped:
                    continue
                self.log(f"   ! {jobs[name]['id']}: {str(e)[:300]}")
                with self.lock:
                    self.bad[name] = self.bad.get(name, 0) + 1
                    self.row += 1
                    if self.bad[name] < 2:
                        self.mine.discard(name)  # once more here
                try:
                    if self.bad[name] >= 2:
                        self.b.create(f"failed/{self.run}/{name}/{self.me}")
                    self.b.delete(f"claims/{self.run}/{name}/{copy}")  # at once free for the others
                except Exception:  # noqa: BLE001
                    pass
                if self.row >= MAX_ROW:  # not the scenes, this machine is broken (2026-12-29: one had no browser): leave them to the others
                    self.log("   farm: this machine cannot render, it only waits for the others")
                    return
            finally:
                self.active.discard(name)

    def work(self, jobs: list[dict], fetch: bool = False, limit_s: float = 7200) -> dict:
        """Returns when every scene is in the bucket (whoever rendered it). fetch: also bring all of them here."""
        ready, t0, order = set(), time.time(), {Path(j["out"]).stem: j for j in sorted(jobs, key=lambda j: (-j["duration"], j["id"]))}
        for name, j in order.items():  # a scene that is already here is a gift to the others
            f = Path(j["out"])
            if f.exists() and f.with_suffix(".json").exists() and name not in self.state()[0]:
                self.b.put(name + ".mp4", f)
                self.b.put(name + ".json", f.with_suffix(".json"))
        self.threads = [threading.Thread(target=self._loop, args=(order,), daemon=True) for _ in range(self.workers)]
        for t in self.threads:
            t.start()
        said = -1
        while True:
            try:
                ready = self.state()[0] & set(order)
                done = len(ready)
                for name in ready & set(self.active) - self.dropped:  # somebody else was faster: this machine is free for the next scene
                    self.dropped.add(name)
                    self.drop(order[name])
            except Exception as e:  # noqa: BLE001
                self.log(f"   farm: {type(e).__name__}: {str(e)[:150]}")
                done = said
                hopeless = False
            else:
                hopeless = done < len(order) and self._hopeless(order)
            if done != said:
                said = done
                self.log(f"   scenes ready: {done}/{len(order)}")
                if fetch:
                    watch.put("scenes", {"done": done, "total": len(order)})
            if done == len(order):
                break
            if time.time() - t0 > limit_s or hopeless:
                self.over.set()
                raise RuntimeError(f"{len(order) - done} scenes could not be rendered: {', '.join(order[n]['id'] for n in order if n not in ready)[:200]}")
            time.sleep(min(POLL_S, 10))
        self.over.set()
        if fetch:
            for name, j in order.items():
                out = Path(j["out"])
                if not (out.exists() and out.with_suffix(".json").exists() and name in self.mine and name not in self.bad and name not in self.dropped):
                    self.b.get(name + ".mp4", out)
                    self.b.get(name + ".json", out.with_suffix(".json"))
        return {"rendered": self.rendered, "failed": [], "minutes": round((time.time() - t0) / 60, 1)}

    def _hopeless(self, order) -> bool:
        """A scene that failed twice on each of three machines."""
        if time.time() < self.look:
            return False
        self.look = time.time() + 60
        n: dict[str, int] = {}
        try:
            for k in self.b.list(f"failed/{self.run}/"):
                n[k.split("/")[2]] = n.get(k.split("/")[2], 0) + 1
            done = self.state()[0]
        except Exception:  # noqa: BLE001  (the bucket did not answer: look again later)
            return False
        return any(c >= 3 and k in order and k not in done for k, c in n.items())


def run(episode: str, jobs: list[tuple], render_job, workers: int, fetch: bool, log=print) -> dict:
    """jobs: the tuples of studio/build.py (doc, scene, timing, out, burn, preview, voice)."""
    b = Bucket(episode)
    if fetch:
        try:
            b.purge()
        except Exception as e:  # noqa: BLE001
            log(f"   farm: old scenes not removed: {str(e)[:100]}")
    three_d.STOP.clear()
    farm = Farm(b, os.environ.get("GITHUB_RUN_ID", "local"), lambda j: render_job(j["args"]), workers, log, lambda j: three_d.drop(str(Path(j["out"]).resolve())))
    try:
        return farm.work([{"out": j[3], "id": j[1]["id"], "duration": j[2]["duration"], "args": j} for j in jobs], fetch)
    finally:  # copies that are no longer needed, with their browsers
        three_d.STOP.set()
        watch.kill_tree(os.getpid(), itself=False)
        for t in farm.threads:
            t.join(20)
        three_d.STOP.clear()
        three_d.DROPPED.clear()
