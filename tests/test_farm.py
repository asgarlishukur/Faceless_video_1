"""Machines share the scenes of a 3D episode: a dead or slow machine must not hold up the video."""
import json
import sys
import threading
import time
from pathlib import Path

import pytest

from studio import farm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import turn  # noqa: E402


class FakeBucket:
    def __init__(self):
        self.f, self.lock = {}, threading.Lock()

    def list(self, prefix=""):
        with self.lock:
            return {k: v[0] for k, v in self.f.items() if k.startswith(prefix)}

    def create(self, name):
        with self.lock:
            return self.f.setdefault(name, (time.time(), b"")) and list(self.f).count(name) == 1 and self._new(name)

    def _new(self, name):
        self.seen = getattr(self, "seen", set())
        fresh = name not in self.seen
        self.seen.add(name)
        return fresh

    def put(self, name, f):
        with self.lock:
            self.f[name] = (time.time(), Path(f).read_bytes())

    def get(self, name, f):
        Path(f).write_bytes(self.f[name][1])

    def delete(self, name):
        with self.lock:
            self.f.pop(name, None)
            self.seen.discard(name)


def test_longest_free_scene_first_then_a_copy_of_the_one_that_hangs_longest():
    order = ["a", "b", "c"]
    assert farm.pick(order, set(), {}, set(), 1000) == ("a", 0)
    assert farm.pick(order, {"a"}, {"b": [990]}, set(), 1000) == ("c", 0)
    assert farm.pick(order, {"a"}, {"b": [990], "c": [995]}, set(), 1000) is None  # others are still busy with them, not for long
    assert farm.pick(order, {"a"}, {"b": [500], "c": [100]}, set(), 1000) == ("c", 1)
    assert farm.pick(order, {"a"}, {"b": [500], "c": [100, 200]}, set(), 1000) == ("b", 1)  # fewest copies first
    assert farm.pick(order, {"a"}, {"b": [500], "c": [1, 2, 3]}, {"b"}, 1000) is None


def test_a_dead_machine_costs_a_backup_copy_and_nothing_else(monkeypatch, tmp_path):
    monkeypatch.setattr(farm, "BACKUP_S", 0.3)
    monkeypatch.setattr(farm.pick, "__defaults__", (0.3,))
    monkeypatch.setattr(farm, "POLL_S", 0.05)
    b, over, count = FakeBucket(), threading.Event(), []

    def machine(name, dead=False):
        def render(j):
            if dead:
                over.wait(20)
                raise RuntimeError("dead")
            time.sleep(0.02)
            count.append(j["id"])
            Path(j["out"]).write_bytes(j["id"].encode())
            Path(j["out"]).with_suffix(".json").write_text(json.dumps({"scene": j["id"], "frames": 1, "render_seconds": 0}))
            return {"scene": j["id"], "frames": 1, "render_seconds": 0}

        d = tmp_path / name
        d.mkdir()
        return farm.Farm(b, "7", render, 2, lambda *_: None), [{"out": str(d / f"s{i:02d}_x.mp4"), "id": f"s{i:02d}", "duration": i} for i in range(12)]

    dead, jobs = machine("dead", dead=True)
    threading.Thread(target=dead.work, args=(jobs,), daemon=True).start()
    time.sleep(0.2)
    worker, jobs = machine("worker")
    threading.Thread(target=worker.work, args=(jobs,), daemon=True).start()
    producer, jobs = machine("producer")
    t0 = time.time()
    producer.work(jobs, fetch=True)
    over.set()
    assert time.time() - t0 < 12
    assert all(Path(j["out"]).read_bytes() == j["id"].encode() for j in jobs)  # all scenes are here, also those of the others
    assert set(count) == {j["id"] for j in jobs}


def test_a_scene_that_cannot_be_rendered_is_an_error(monkeypatch, tmp_path):
    monkeypatch.setattr(farm, "POLL_S", 0.02)

    def render(j):
        raise RuntimeError("bad scene")

    with pytest.raises(RuntimeError, match="s1"):
        farm.Farm(FakeBucket(), "7", render, 1, lambda *_: None).work([{"out": str(tmp_path / "x.mp4"), "id": "s1", "duration": 1}], limit_s=0.5)


class Answer:
    def __init__(self, runs):
        self.runs = runs

    def json(self):
        return {"workflow_runs": self.runs}


def test_daily_check_steps_aside_and_other_productions_are_waited_for(monkeypatch):
    monkeypatch.setenv("GITHUB_RUN_ID", "5")
    calls = []
    active = [{"id": 5, "name": "chat-episode"}, {"id": 6, "name": "daily-maintenance"}, {"id": 7, "name": "extra-shorts"}, {"id": 8, "name": "ci"}]

    def call(method, path, body=None):
        calls.append((method, path))
        return Answer(active if "in_progress" in path else [])

    assert turn.clear(call) == 1 and ("POST", "runs/6/cancel") in calls and len([c for c in calls if c[0] == "POST"]) == 1
    assert turn.busy(call) == ["daily-maintenance 6", "extra-shorts 7"]


def test_a_copy_nobody_needs_any_more_is_stopped(monkeypatch, tmp_path):
    monkeypatch.setattr(farm, "POLL_S", 0.05)
    b, stopped = FakeBucket(), threading.Event()

    def render(j):
        if j["id"] == "slow":
            assert stopped.wait(10)
            raise RuntimeError("killed")
        time.sleep(0.3)
        for s in (".mp4", ".json"):
            Path(j["out"]).with_suffix(s).write_text(j["id"])
        return {"scene": j["id"], "frames": 1, "render_seconds": 0}

    other = tmp_path / "other"
    other.write_text("made elsewhere")
    threading.Timer(0.15, lambda: (b.put("slow_1.mp4", other), b.put("slow_1.json", other))).start()
    f = farm.Farm(b, "7", render, 1, lambda *_: None, lambda j: stopped.set())
    f.work([{"out": str(tmp_path / f"{n}_1.mp4"), "id": n, "duration": d} for n, d in (("slow", 9), ("next", 1))], fetch=True)
    assert stopped.is_set() and not f.bad and (tmp_path / "slow_1.mp4").read_text() == "made elsewhere" and (tmp_path / "next_1.mp4").read_text() == "next"


def _write(j):
    for s in (".mp4", ".json"):
        Path(j["out"]).with_suffix(s).write_text(j["id"])
    return {"scene": j["id"], "frames": 1, "render_seconds": 0}


def _fleet(monkeypatch, tmp_path, renders, n):
    monkeypatch.setattr(farm, "POLL_S", 0.02)
    b, res = FakeBucket(), {}

    def machine(k, render):
        d = tmp_path / str(k)
        d.mkdir()
        try:
            res[k] = farm.Farm(b, "7", render, 1, lambda *_: None).work([{"out": str(d / f"s{i}_x.mp4"), "id": f"s{i}", "duration": i} for i in range(n)], limit_s=8)
        except RuntimeError as e:
            res[k] = e
    ts = [threading.Thread(target=machine, args=x) for x in enumerate(renders)]
    for t in ts:
        t.start()
        time.sleep(0.05)
    for t in ts:
        t.join(15)
    return res


def broken(j):
    raise RuntimeError("no browser")


def test_a_machine_without_a_browser_does_not_block_the_scenes(monkeypatch, tmp_path):
    t0 = time.time()
    res = _fleet(monkeypatch, tmp_path, [broken, _write], 10)  # (a claim it kept would block a scene for BACKUP_S = 4 minutes)
    assert time.time() - t0 < 7 and res[1]["rendered"] == 10 and res[0]["rendered"] == 0


def test_a_scene_that_fails_everywhere_ends_the_run(monkeypatch, tmp_path):
    def render(j):
        return broken(j) if j["id"] == "s1" else _write(j)

    res = _fleet(monkeypatch, tmp_path, [render] * 3, 4)
    assert all(isinstance(r, RuntimeError) and "s1" in str(r) and "s0" not in str(r) for r in res.values())
