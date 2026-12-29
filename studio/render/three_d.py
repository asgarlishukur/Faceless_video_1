"""Bridge to the 3D cartoon renderer (render3d/, three.js in headless Chromium).

An episode uses it when scenes.json has `"style": "3d"`. Input and output are the same as for the 2D renderer: one scene ->
one silent MP4 segment, cached by content hash, so voice, mix, captions, Shorts and resume work unchanged.
"""
from __future__ import annotations

import hashlib
import json
import os
import signal
import subprocess
import tempfile
import threading
from functools import lru_cache
from pathlib import Path

import numpy as np

from .engine import FPS, SceneTiming, resolve_actions

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "render3d"
VERSION = "3d-1"
WORKERS = 2  # scenes at once on a machine: one frame already uses several cores, 4 at once were slower (measured 2026-12-29)
STOP = threading.Event()  # set while studio/farm.py throws away renders that nobody needs any more: no retry
DROPPED: set[str] = set()  # the same for single output files
RUNNING: dict[str, subprocess.Popen] = {}
DRAWING = threading.Lock()
AMP_RATE, AMP_N = 12000, 400  # 30 loudness values per second


@lru_cache(maxsize=1)
def catalog() -> dict:
    return json.loads((CODE / "catalog.json").read_text(encoding="utf-8"))


def is_3d(doc: dict) -> bool:
    return doc.get("style") == "3d"


def check(doc: dict) -> list[str]:
    """Everything in scenes.json the 3D renderer cannot draw (the 2D-only checks are skipped for 3D episodes)."""
    c, err = catalog(), []

    def must(where, what, value, allowed):
        if value not in allowed:
            err.append(f"{where}: {what} {value!r} does not exist in the 3D style; use one of {list(allowed)}")

    for cid, person in doc["cast"].items():
        look = person["look"]
        for key, allowed in c["look"].items():
            v = look.get(key)
            if v is None or v is False or (key == "mustache" and v is True):
                continue
            if key == "accessories":
                for a in v:
                    must(f"cast/{cid}", "accessory", a if isinstance(a, str) else a.get("item"), allowed)
                continue
            v = v.get("style") if isinstance(v, dict) else v
            if v is not None:
                must(f"cast/{cid}", key, v, allowed)
    for s in doc["scenes"]:
        sid = s["id"]
        must(sid, "background", s["background"]["type"], c["places"])
        time = (s["background"].get("params") or {}).get("time")
        if time is not None:
            must(sid, "background time", time, c["times"])
        for el in s["elements"]:
            where, p = f"{sid}/{el['id']}", el.get("params") or {}
            if el["kind"] == "prop":
                must(where, "prop", el.get("ref"), c["props"])
            for key, what in (("pose", "poses"), ("expression", "expressions")):
                if el.get(key):
                    must(where, key, el[key], c[what])
            if p.get("hold"):
                must(where, "prop to hold", p["hold"], c["props"])
            if p.get("ride"):
                must(where, "animal to ride", p["ride"], c["mounts"])
        for i, a in enumerate(s["actions"]):
            p = a.get("params") or {}
            if a["do"] == "pose":
                must(f"{sid}/actions[{i}]", "pose", p.get("pose"), c["poses"])
            elif a["do"] == "expression":
                must(f"{sid}/actions[{i}]", "expression", p.get("expression"), c["expressions"])
            elif a["do"] == "set_state":
                err.append(f"{sid}/actions[{i}]: set_state is 2D only; swap two props with pop_out / pop_in instead")
    return err


def heroes(doc: dict) -> list[str]:
    """Everyone who tells the story (all life eras of the hero): they wear the channel's yellow scarf."""
    return sorted({e["ref"] for s in doc["scenes"] for e in s["elements"] if e.get("speaker") and e.get("ref")})


@lru_cache(maxsize=1)
def code_hash() -> str:
    h = hashlib.sha256(VERSION.encode())
    for f in sorted([*CODE.glob("*.js"), CODE / "play.html", *(ROOT / "assets" / "fonts").glob("*Slab*")]):
        if f.name not in ("film.js", "render.js", "look.js"):  # the hand-made sample does not affect episodes
            h.update(f.name.encode() + f.read_bytes())
    return h.hexdigest()


def job(doc: dict, scene: dict, timing: SceneTiming, burn: bool) -> dict:
    acts = [{"do": a.do, "target": a.target, "t0": round(a.t0, 4), "dur": a.dur, "params": dict(a.params)} for a in resolve_actions(scene, timing)]
    cast = {e["ref"]: doc["cast"][e["ref"]] for e in scene["elements"] if e["kind"] == "character"}
    return {"fps": FPS, "scene": scene, "index": next(i for i, s in enumerate(doc["scenes"]) if s["id"] == scene["id"]), "cast": cast,
            "heroes": [h for h in heroes(doc) if h in cast], "actions": acts, "words": timing.words, "duration": timing.duration,
            "lead": timing.lead, "burn": burn}


def segment_hash(doc: dict, scene: dict, timing: SceneTiming, burn: bool) -> str:
    return hashlib.sha256((code_hash() + json.dumps(job(doc, scene, timing, burn), sort_keys=True, default=str)).encode()).hexdigest()[:16]


def loudness(wav: Path | str | None) -> list[float]:
    """Voice loudness, 30 values per second (0..1), so the lips follow the real voice."""
    if not wav or not Path(wav).exists():
        return []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-af", "highpass=f=250,lowpass=f=3500", "-ac", "1", "-ar", str(AMP_RATE), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32)
    a = a[:len(a) // AMP_N * AMP_N].reshape(-1, AMP_N)
    if not len(a):
        return []
    rms = np.sqrt((a ** 2).mean(axis=1))
    return [round(float(v), 3) for v in np.clip(rms / max(1.0, float(np.quantile(rms, 0.95))), 0, 1)]


def _map(doc: dict, data: dict, folder: Path):
    """Draw the real map once and turn the pins' coordinates into picture coordinates."""
    el = next((e for e in data["scene"]["elements"] if e["kind"] == "map"), None)
    if not el:
        return
    from .mapview import Projection, base_map
    from .style import set_palette_override

    p = el.get("params") or {}
    bbox = tuple(p.get("bbox", [-75, -34, -33, 6]))
    proj, pins = Projection(bbox), {}
    with DRAWING:  # the palette is global
        set_palette_override(doc.get("palette"), "paper")
        base_map(bbox, tuple(p.get("focus", [])), p.get("title")).convert("RGB").save(folder / "map.png")
    for a in data["actions"]:
        if a["do"] == "map_pin":
            x, y = proj(a["params"]["lon"], a["params"]["lat"])
            a["at2"] = pins[a["params"]["pin"]] = {"x": x, "y": y}
        elif a["do"] == "map_route":
            a["from2"], a["to2"] = pins[a["params"]["from"]], pins[a["params"]["to"]]
    data["map"] = True


def drop(out: str):
    """Another machine has finished this file: stop the render of it here."""
    DROPPED.add(out)
    p = RUNNING.get(out)
    if p and p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def _node(args: list[str], timeout: float) -> str:
    if not (CODE / "node_modules" / "three").exists() and not os.environ.get("THREE_DIR"):
        raise RuntimeError("the 3D renderer is not installed: run `npm ci && npx playwright install --with-deps chromium` in render3d/")
    error, out = "stopped", args[2] if len(args) > 2 else ""  # "names" writes no file
    for attempt in range(3):  # Chromium can hang or crash once in a long run: retry only this scene
        if STOP.is_set() or out in DROPPED:
            break
        try:
            p = subprocess.Popen(["node", "-r", str(CODE / "watch.cjs"), str(CODE / "render_scene.js"), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                 start_new_session=True)
            RUNNING[out] = p
            if out in DROPPED:
                drop(out)
            so, se = p.communicate(timeout=timeout)
            if p.returncode == 0:
                return so
            error = (se or so)[-1500:]
        except subprocess.TimeoutExpired:
            error = f"no answer after {timeout:.0f}s"
        try:  # with its browser: a left-over Chromium slows down everything after it
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    raise RuntimeError(f"3D render failed: {error}")


def render_segment(doc: dict, scene: dict, timing: SceneTiming, out: Path, burn_captions=True, preview=False, voice_wav=None) -> dict:
    out.parent.mkdir(parents=True, exist_ok=True)
    data = job(doc, scene, timing, burn_captions)
    n = max(1, int(round(timing.duration * FPS)))
    with tempfile.TemporaryDirectory(prefix="k3d-") as d:
        folder = Path(d)
        _map(doc, data, folder)
        data["amp"] = loudness(voice_wav)
        (folder / "job.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        res = json.loads(_node(["video", d, str(out.resolve()), "0.5" if preview else "1"], timeout=600 + n * 40).strip().splitlines()[-1])
    return {"scene": scene["id"], "frames": n, "duration": n / FPS, "layout_issues": [], "layout_notes": res["layout"],
            "actions": [{"do": a.do, "target": a.target, "t": round(a.t0, 3), "sfx": a.sfx} for a in resolve_actions(scene, timing)]}


def stills(doc: dict, scene: dict, timing: SceneTiming, times: list[float], out_dir: Path, scale: float = 0.5) -> list[Path]:
    """A few frames of a scene, without encoding a video."""
    data = job(doc, scene, timing, True)
    with tempfile.TemporaryDirectory(prefix="k3d-") as d:
        _map(doc, data, Path(d))
        (Path(d) / "job.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        _node(["stills", d, str(out_dir), ",".join(f"{t:.3f}" for t in times), str(scale)], timeout=300)
    return sorted(Path(out_dir).glob("*.jpg"))


def cast_sheet(doc: dict, out: Path, cols: int = 7):
    with tempfile.TemporaryDirectory(prefix="k3d-") as d:
        data = {"cast": doc["cast"], "heroes": heroes(doc), "sheet": {"mode": "cast", "items": list(doc["cast"]), "cols": min(cols, max(3, len(doc["cast"])))}}
        (Path(d) / "job.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        _node(["sheet", d, str(out.resolve())], timeout=300)
