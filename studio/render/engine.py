"""Scene timeline evaluation + frame compositing + per-scene segment encoding.

One scene -> one silent MP4 segment (cached by content hash). The episode is the
concatenation of segments, so fixing one scene only re-renders that scene.
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
from functools import lru_cache
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image

from ..schema import find_anchor_token
from ..text_norm import tokenize
from . import catalog as C
from .backgrounds import background
from .characters import sprite as char_sprite
from .draw import H, W, back_out, clamp01, ease_in, ease_in_out, ease_out, lerp
from .mapview import Projection, base_map, draw_pin, draw_route, route_points
from .props import prop_sprite
from .style import P, cel_shade, theme
from .widgets import caption_image, chunk_words, scoreboard, text_label, timeline

RENDER_VERSION = "r10"  # bump to invalidate segment caches after renderer changes
FPS = 30
SAFE_X, SAFE_Y = 60, 40  # text elements are kept inside this margin
SAFE_W = W - 2 * SAFE_X
BIG_TEXT = ("headline", "year", "title")

DEFAULT_DUR = {"enter": 0.6, "exit": 0.5, "pop_in": 0.45, "pop_out": 0.35, "fade_in": 0.4, "fade_out": 0.4, "move_to": 0.8,
               "jump": 0.5, "pose": 0.01, "expression": 0.01, "set_state": 0.5, "score_set": 0.5, "map_pin": 0.7,
               "map_route": 1.4, "timeline_mark": 0.5, "camera_zoom": 1.2, "shake": 0.4, "sfx": 0.01}
AUTO_SFX = {"enter": "whoosh", "exit": "whoosh", "pop_in": "pop", "score_set": "ding", "map_pin": "pop", "map_route": "whoosh",
            "timeline_mark": "tick", "set_state": "suitcase", "jump": None}


# Sounds that play on every movement/cut ("fış fış"). Owner disliked them (2026-12-08): reference Shorts use none.
TRANSITION_SFX = {"whoosh", "pop", "ding", "tick", "click", "suitcase", "paper"}


def keep_sfx(action, mode: str = "story") -> bool:
    """render.sfx in channel.yaml: all = every sound, story = only deliberate story sounds (whistle, cheer, thud...)
    from explicit `sfx` actions, never transition sounds; none = silence apart from voice/music."""
    if not action.sfx or mode == "none":
        return False
    if mode == "all":
        return True
    return action.do == "sfx" and action.sfx not in TRANSITION_SFX


@dataclass
class ResolvedAction:
    do: str
    target: str
    t0: float
    dur: float
    params: dict
    sfx: str | None


@dataclass
class SceneTiming:
    """Scene-relative timings. `words` = display tokens with start/end seconds (already offset by lead)."""
    duration: float
    words: list[dict] = field(default_factory=list)
    lead: float = 0.35


def resolve_actions(scene: dict, timing: SceneTiming) -> list[ResolvedAction]:
    tokens = tokenize(scene["narration"]["text"])
    out = []
    for a in scene["actions"]:
        at = a["at"]
        if "time" in at:
            t = 0.0 if at["time"] == "start" else timing.duration if at["time"] == "end" else float(at["time"])
        else:
            idx = find_anchor_token(tokens, at)
            if idx is None:
                raise ValueError(f"{scene['id']}: anchor {at} not found")
            w = timing.words[idx[1] if at.get("edge") == "end" else idx[0]]
            t = w["end"] if at.get("edge") == "end" else w["start"]
        t = max(0.0, min(timing.duration - 0.05, t + float(at.get("offset", -0.08))))
        params = a.get("params") or {}
        dur = float(params.get("duration", DEFAULT_DUR[a["do"]]))
        sfx = a.get("sfx", True)
        if a["do"] == "sfx":
            sfx_name = params.get("name")
        elif sfx is True:
            sfx_name = AUTO_SFX.get(a["do"])
        else:
            sfx_name = sfx or None
        out.append(ResolvedAction(a["do"], a["target"], t, max(dur, 0.01), params, sfx_name))
    return sorted(out, key=lambda r: r.t0)


def paste(dst: Image.Image, src: Image.Image, x: float, y: float):
    x, y = int(round(x)), int(round(y))
    sx0, sy0 = max(0, -x), max(0, -y)
    sx1, sy1 = min(src.width, dst.width - x), min(src.height, dst.height - y)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    dst.alpha_composite(src, (x + sx0, y + sy0), (sx0, sy0, sx1, sy1))


def with_opacity(im: Image.Image, o: float) -> Image.Image:
    if o >= 0.999:
        return im
    im = im.copy()
    a = im.getchannel("A").point(lambda v: int(v * o))
    im.putalpha(a)
    return im


_scale_cache: dict = {}


def scaled(im: Image.Image, s: float) -> Image.Image:
    if abs(s - 1) < 0.01:
        return im
    q = round(s * 50) / 50
    key = (id(im), q)
    if key not in _scale_cache:
        if len(_scale_cache) > 600:
            _scale_cache.clear()
        _scale_cache[key] = (im, im.resize((max(1, int(im.width * q)), max(1, int(im.height * q))), Image.BILINEAR))
    return _scale_cache[key][1]


class SceneRenderer:
    def __init__(self, doc: dict, scene: dict, timing: SceneTiming, burn_captions: bool = True):
        self.doc, self.scene, self.timing = doc, scene, timing
        self.actions = resolve_actions(scene, timing)
        self.burn_captions = burn_captions
        self.bg = background(scene["background"])
        self.els = scene["elements"]
        self.map_el = next((e for e in self.els if e["kind"] == "map"), None)
        if self.map_el:
            mp = self.map_el.get("params", {})
            bbox = tuple(mp.get("bbox", [-75, -34, -33, 6]))
            self.proj = Projection(bbox)
            self.bg = base_map(bbox, tuple(mp.get("focus", [])), mp.get("title"))
        self.chunks = chunk_words(timing.words) if timing.words else []
        self.layout_issues: list[str] = []
        self._cel_cache: dict = {}
        self.pace = scene.get("pace") or style_pace()
        self.impacts = [a.t0 for a in self.actions if a.sfx in ("pop", "ding", "whoosh", "kick", "crowd") or a.do in ("enter", "pop_in", "score_set", "map_pin", "jump")]
        self.shots = self._build_shots()
        hl = {e["id"] for e in self.els if e["kind"] == "text" and e.get("style") == "headline"}
        ts = [a.t0 for a in self.actions if a.target in hl and a.do in ("pop_in", "fade_in", "enter")]
        ts += [0.0 for e in self.els if e["id"] in hl and e.get("visible", True)]
        self._headline_t = min(ts) if ts else None

    # ------------------------------------------------------------ state
    def element_state(self, el: dict, t: float) -> dict:
        st = {"x": el.get("x", W / 2), "y": el.get("y", H * 0.9), "scale": el.get("scale", 1.0),
              "opacity": 1.0 if el.get("visible", True) else 0.0, "dx": 0.0, "dy": 0.0,
              "pose": el.get("pose", "stand"), "expression": el.get("expression", "neutral"),
              "state": el.get("state"), "state_p": 1.0, "pins": [], "routes": [], "marks": [],
              "score": tuple((el.get("params") or {}).get("score", [0, 0])), "prev": None, "flip": 1.0}
        st["prev"] = st["score"]
        for a in self.actions:
            if a.target != el["id"] or t < a.t0:
                continue
            p = clamp01((t - a.t0) / a.dur)
            pr = a.params
            if a.do == "enter":
                e = 1 - ease_out(p)
                frm = pr.get("from", "left")
                if frm == "left":
                    st["dx"] = -(st["x"] + 500) * e
                elif frm == "right":
                    st["dx"] = (W - st["x"] + 500) * e
                elif frm == "bottom":
                    st["dy"] = 900 * e
                else:
                    st["dy"] = -(st["y"] + 200) * e
                st["opacity"] = 1.0
            elif a.do == "exit":
                e = ease_in(p)
                to = pr.get("to", "right")
                st["dx"] = {"left": -(st["x"] + 500), "right": W - st["x"] + 500}.get(to, 0) * e
                st["dy"] = {"bottom": 900, "top": -(st["y"] + 200)}.get(to, 0) * e
                if p >= 1:
                    st["opacity"] = 0.0
            elif a.do == "pop_in":
                st["scale"] = el.get("scale", 1.0) * max(0.01, back_out(p))
                st["opacity"] = 1.0
            elif a.do == "pop_out":
                st["scale"] = el.get("scale", 1.0) * max(0.01, 1 - ease_in(p))
                if p >= 1:
                    st["opacity"] = 0.0
            elif a.do == "fade_in":
                st["opacity"] = p
            elif a.do == "fade_out":
                st["opacity"] *= 1 - p
            elif a.do == "move_to":
                e = ease_in_out(p)
                st["x"] = lerp(st["x"], pr.get("x", st["x"]), e)
                st["y"] = lerp(st["y"], pr.get("y", st["y"]), e)
            elif a.do == "jump":
                st["dy"] -= math.sin(math.pi * p) * pr.get("height", 80)
            elif a.do == "pose":
                st["pose"] = pr["pose"]
            elif a.do == "expression":
                st["expression"] = pr["expression"]
            elif a.do == "set_state":
                st["state"], st["state_p"] = pr["state"], p
            elif a.do == "score_set":
                st["prev"], st["score"], st["flip"] = st["score"], tuple(pr["score"]), p
            elif a.do == "map_pin":
                st["pins"].append((pr["pin"], pr["lon"], pr["lat"], pr.get("label", ""), p))
            elif a.do == "map_route":
                st["routes"].append((pr["from"], pr["to"], p, pr.get("icon", "suitcase")))
            elif a.do == "timeline_mark":
                st["marks"].append((int(pr["year"]), pr.get("label", ""), p))
        return st

    # ------------------------------------------------------------ camera
    def _focus_of(self, tgt: str, t: float):
        """Framing point for an element: for characters the upper body (head always in frame)."""
        el = next((e for e in self.els if e["id"] == tgt), None)
        if el is None or el["kind"] == "map":
            return None
        st = self.element_state(el, t + 0.6)
        sc = st["scale"] or 1.0
        x, y = st["x"] + st["dx"], st["y"] + st["dy"]
        if el["kind"] in ("character", "prop"):
            im = self.sprite_for(el, st, t)
            h = (im.height if im is not None else 600) * sc
            top = y - h - (90 if el["kind"] == "character" and (el.get("params") or {}).get("tag") else 30)
            # put the top of the head ~12% below the top of a 1.42x frame
            return (x, top + H / 1.42 * 0.5 - H / 1.42 * 0.12, el["kind"])
        return (x, y, el["kind"])

    def _build_shots(self) -> list[dict]:
        """Auto 'editor': cut the scene into short shots that frame whatever just happened.

        Fast pace = a new framing every ~1.6-2.8 s, chosen at action times (enter, pop, score, pin),
        alternating hard cuts and snap zooms, with a wide shot between close framings."""
        cam = self.scene.get("camera") or {}
        z0 = cam.get("zoom", [1.0, 1.04])[0]
        fx, fy = cam.get("focus", [W / 2, H / 2])
        shots = [{"t": 0.0, "z": z0, "x": fx, "y": fy, "snap": False}]
        if self.pace != "fast" or any(a.do == "camera_zoom" for a in self.actions) or self.scene.get("auto_shots") is False:
            return shots
        dur = self.timing.duration
        min_len, max_len = 1.3, 2.6
        cand = []
        for a in self.actions:
            if a.do in ("enter", "pop_in", "score_set", "jump", "set_state", "move_to", "pose", "expression"):
                f = self._focus_of(a.target, a.t0)
                if f:
                    cand.append((a.t0 + (0.25 if a.do == "enter" else 0.0), f))
            elif a.do in ("map_pin", "map_route") and self.map_el:
                pr = a.params
                if a.do == "map_pin":
                    x, y = self.proj(pr["lon"], pr["lat"])
                    cand.append((a.t0, (x, y, "pin")))
        cand.sort(key=lambda c: c[0])
        last = 0.0
        close = False
        k = 0
        for tc, (x, y, kind) in cand:
            if tc - last < min_len or tc > dur - 0.8:
                continue
            k += 1
            z = {"character": 1.22, "prop": 1.25, "text": 1.15, "scoreboard": 1.0, "pin": 1.2, "timeline": 1.0}.get(kind, 1.2)  # was up to 1.5: blurry
            if kind == "prop":
                # never crop a nearby character's head to show a prop on the ground: frame them together
                near = [e for e in self.els if e["kind"] == "character" and abs(e.get("x", W / 2) - x) < 520
                        and self.element_state(e, tc + 0.3)["opacity"] > 0.5]
                if near:
                    f = self._focus_of(near[0]["id"], tc)
                    x, y, z = (f[0] + x) / 2, f[1] + 40, 1.15
            if z <= 1.0:  # big info widgets read best in a wide shot with everyone else
                x, y = W / 2, H / 2
            shots.append({"t": tc, "z": z, "x": x, "y": y, "snap": k % 2 == 1})
            last, close = tc, True
        # fill long gaps: alternate wide <-> medium on the speaker / centre
        speaker = next((e for e in self.els if e.get("speaker")), None)
        filled = [shots[0]]
        for i, sh in enumerate(shots[1:] + [{"t": dur}]):
            prev = filled[-1]
            gap_t = prev["t"] + max_len
            while sh["t"] - gap_t > min_len and gap_t < dur - 1.0:
                wide = prev["z"] > 1.1
                if wide:
                    nz, nx, ny = 1.0, W / 2, H / 2
                else:
                    f = self._focus_of(speaker["id"], gap_t) if speaker else None
                    nx, ny = (f[0], f[1]) if f else (W / 2 + (180 if len(filled) % 2 else -180), H / 2)
                    nz = 1.18
                prev = {"t": gap_t, "z": nz, "x": nx, "y": ny, "snap": not wide}
                filled.append(prev)
                gap_t = prev["t"] + max_len
            if "z" in sh:
                filled.append(sh)
        return filled

    def camera(self, t: float) -> tuple[float, float, float]:
        cam = self.scene.get("camera") or {}
        z0, z1 = cam.get("zoom", [1.0, 1.04])
        fx, fy = cam.get("focus", [W / 2, H / 2])
        if len(self.shots) <= 1:
            z = lerp(z0, z1, ease_in_out(clamp01(t / max(self.timing.duration, 0.1))))
        else:
            i = max(k for k, sh in enumerate(self.shots) if sh["t"] <= t)
            sh = self.shots[i]
            z, fx, fy = sh["z"], sh["x"], sh["y"]
            if sh["snap"] and i > 0:
                pv = self.shots[i - 1]
                e = ease_out(clamp01((t - sh["t"]) / 0.16))
                z, fx, fy = lerp(pv["z"], z, e), lerp(pv["x"], fx, e), lerp(pv["y"], fy, e)
            z *= 1.0 + 0.022 * (t - sh["t"])  # continuous push-in inside every shot
        if self.pace == "fast":
            # never-still camera: slow hand-held style drift + a small bump on every impact
            fx += math.sin(t * 0.9 + 1.3) * 16
            fy += math.cos(t * 0.7) * 9
            for ti in self.impacts:
                if 0 <= t - ti < 0.28:
                    z *= 1.0 + 0.035 * (1 - (t - ti) / 0.28)
        sx = sy = 0.0
        for a in self.actions:
            if a.target != "camera" or t < a.t0:
                continue
            p = clamp01((t - a.t0) / a.dur)
            if a.do == "camera_zoom":
                e = ease_in_out(p)
                z = lerp(z, a.params.get("zoom", 1.3), e)
                fx = lerp(fx, a.params.get("x", fx), e)
                fy = lerp(fy, a.params.get("y", fy), e)
            elif a.do == "shake" and p < 1:
                amp = a.params.get("amplitude", 14) * (1 - p)
                sx += math.sin(t * 83) * amp
                sy += math.cos(t * 67) * amp
        return max(1.0, z), fx + sx, fy + sy

    def speaking(self, t: float) -> bool:
        return any(w["start"] <= t <= w["end"] for w in self.timing.words)

    def _word_at(self, t: float):
        for i, w in enumerate(self.timing.words):
            if w["start"] <= t <= w["end"]:
                return {"start": w["start"], "end": w["end"], "i": i}
        return None

    def speaking_window(self, t: float) -> bool:
        """True from the first word to the last word (pauses between words included)."""
        ws = self.timing.words
        return bool(ws) and ws[0]["start"] - 0.1 <= t <= ws[-1]["end"] + 0.2

    def _explicit_pose_recent(self, eid: str, t: float) -> bool:
        return any(a.target == eid and a.do in ("pose", "jump", "enter") and a.t0 - 0.2 <= t <= a.t0 + 1.6 for a in self.actions)

    # ------------------------------------------------------------ sprites
    def _cel(self, im: Image.Image) -> Image.Image:
        k = id(im)
        if k not in self._cel_cache:
            self._cel_cache[k] = (im, cel_shade(im))
        return self._cel_cache[k][1]

    def sprite_for(self, el: dict, st: dict, t: float) -> Image.Image | None:
        kind = el["kind"]
        if kind == "character":
            cast = self.doc["cast"][el["ref"]]
            phase = (hash(el["id"]) % 100) / 100 * 3.7
            blink = ((t + phase) % 3.1) < 0.11
            mouth = 0
            pose, expr = st["pose"], st["expression"]
            talking = el.get("speaker") and self._word_at(t) is not None
            if talking:
                w = self._word_at(t)
                # syllable-ish mouth cycle inside each word, shape picked per word so it does not loop mechanically
                k = int((t - w["start"]) * 11) + w["i"]
                mouth = (1, 2, 1, 3, 2, 1)[k % 6]
                if t > w["end"] - 0.04:
                    mouth = 0
            if el.get("speaker") and self.pace == "fast" and pose == "stand" and not self._explicit_pose_recent(el["id"], t):
                # auto gestures while the hero talks: change every ~1.3 s while speaking
                if self.speaking_window(t):
                    pose = ("talk_a", "stand", "talk_b", "talk_c", "talk_a", "talk_b")[int((t + phase) / 1.3) % 6]
            look = 0
            if not el.get("speaker"):
                sp = next((e for e in self.els if e.get("speaker") and e["id"] != el["id"]), None)
                if sp:
                    look = 1 if sp.get("x", W / 2) > el.get("x", W / 2) else -1
            elif self.pace == "fast":
                look = (0, 0, 1, 0, -1, 0)[int((t + phase) / 0.9) % 6] if not talking else 0
            im = char_sprite(cast["look"], pose, expr, mouth, blink, el.get("facing", "right"), look)
            return self._cel(im)
        if kind == "prop":
            return self._cel(prop_sprite(el["ref"], st["state"], st["state_p"]))
        if kind == "text":
            return text_label(el["text"], el.get("style", "label"))
        if kind == "scoreboard":
            pr = el.get("params") or {}
            return scoreboard(pr.get("left", "A"), pr.get("right", "B"), st["score"], st["prev"], st["flip"], pr.get("label"))
        if kind == "timeline":
            pr = el.get("params") or {}
            return timeline(int(pr.get("start", 1900)), int(pr.get("end", 2000)), st["marks"])
        return None

    # ------------------------------------------------------------ frame
    def frame(self, t: float) -> Image.Image:
        parallax = self.pace == "fast" and self.map_el is None
        world = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if parallax else self.bg.copy()
        ui = []
        placed = []
        for el in self.els:
            st = self.element_state(el, t)
            if el["kind"] == "map":
                self._draw_map_overlays(world, st)
                continue
            if st["opacity"] <= 0.01:
                continue
            im = self.sprite_for(el, st, t)
            if im is None:
                continue
            if el["kind"] == "character" and self.pace == "fast" and el.get("speaker") and self.speaking(t):
                sq = 1.0 + 0.018 * math.sin(t * 17)
                im = im.resize((im.width, max(1, int(im.height * sq))), Image.BILINEAR)
            im = with_opacity(scaled(im, st["scale"]), st["opacity"])
            amp = 6 if self.pace == "fast" else 3
            bob = math.sin(t * 2.6 + hash(el["id"]) % 7) * amp if el["kind"] == "character" else 0
            anchor_bottom = el["kind"] in ("character", "prop")
            if el["kind"] == "text" and im.width > SAFE_W:  # long headline/year: shrink to fit, never run off screen
                im = im.resize((SAFE_W, max(1, int(im.height * SAFE_W / im.width))), Image.LANCZOS)
            x = st["x"] + st["dx"] - im.width / 2
            y = (st["y"] + st["dy"] + bob - im.height) if anchor_bottom else (st["y"] + st["dy"] - im.height / 2)
            if el["kind"] == "text":
                x = min(max(x, SAFE_X), W - SAFE_X - im.width)
                y = min(max(y, SAFE_Y), H - SAFE_Y - im.height)
                if el.get("style") in BIG_TEXT:  # two big texts never sit on top of each other: stack the later one below
                    for (px, py, pw, ph) in placed:
                        if x < px + pw and px < x + im.width and y < py + ph and py < y + im.height:
                            y = py + ph + 10
                    placed.append((x, y, im.width, im.height))
            layer = el.get("layer") or ("ui" if el["kind"] in ("text", "scoreboard", "timeline") else "world")
            target = ui if layer == "ui" else None
            if target is not None:
                target.append((im, x, y))
            else:
                paste(world, im, x, y)
            tag = (el.get("params") or {}).get("tag") if el["kind"] == "character" else None
            if tag:
                # a big headline owns the top of the frame: name tags step aside while it is up
                fade = 1.0 - clamp01((t - self._headline_t) / 0.2) if self._headline_t is not None else 1.0
                tim = with_opacity(scaled(text_label(tag, "tag"), st["scale"]), st["opacity"] * fade) if fade > 0.01 else None
            if tag and tim is not None:
                paste(world, tim, st["x"] + st["dx"] - tim.width / 2, y - tim.height - 18)
        z, fx, fy = self.camera(t)
        if parallax:
            # background moves at ~half the camera's speed -> depth
            bz = 1.0 + (z - 1.0) * 0.5 + 0.03
            bfx, bfy = W / 2 + (fx - W / 2) * 0.5, H / 2 + (fy - H / 2) * 0.5
            out = _crop(self.bg, bz, bfx, bfy, hq=False)
            out.alpha_composite(_crop(world, z, fx, fy))
            world = out
        else:
            world = _crop(world, z, fx, fy)
        for im, x, y in ui:
            paste(world, im, x, y)
        if theme().get("paper"):
            world = paper_finish(world, float(theme().get("desaturate", 0)))
        if self.burn_captions:
            self._draw_caption(world, t)
        self._transition(world, t)
        return world

    def _draw_map_overlays(self, world: Image.Image, st: dict):
        from PIL import ImageDraw

        d = ImageDraw.Draw(world)
        pins = {p[0]: self.proj(p[1], p[2]) for p in st["pins"]}
        for frm, to, p, icon in st["routes"]:
            if frm in pins and to in pins:
                pts = route_points(pins[frm], pins[to])
                head = draw_route(d, pts, ease_in_out(p))
                if icon == "suitcase" and p < 1:
                    s = prop_sprite("suitcase", "closed", 1.0)
                    s = scaled(s, 0.32)
                    paste(world, s, head[0] - s.width / 2, head[1] - s.height - 6)
        xs = [self.proj(p[1], p[2])[0] for p in st["pins"]]
        mean_x = sum(xs) / len(xs) if xs else W / 2
        for i, (pid, lon, lat, label, p) in enumerate(st["pins"]):
            x, y = self.proj(lon, lat)
            d = ImageDraw.Draw(world)
            side = (1 if x < W * 0.6 else -1) if len(xs) < 2 else (-1 if x < mean_x else 1)
            draw_pin(d, x, y, label, p, side)

    def _draw_caption(self, world: Image.Image, t: float):
        words = self.timing.words
        for ci, ch in enumerate(self.chunks):
            start = words[ch[0]]["start"] - 0.05
            nxt = self.chunks[ci + 1] if ci + 1 < len(self.chunks) else None
            end = words[nxt[0]]["start"] - 0.05 if nxt else words[ch[-1]]["end"] + 0.5
            if start <= t < end:
                hi = next((k for k, wi in enumerate(ch) if words[wi]["start"] <= t <= words[wi]["end"] + 0.05), -1)
                im = caption_image(tuple(words[wi]["text"] for wi in ch), hi)
                if self.pace == "fast" and t - start < 0.14:
                    im = scaled(im, 0.82 + 0.18 * back_out((t - start) / 0.14))
                x, y = W / 2 - im.width / 2, H - 64 - im.height
                if im.width > W - 192:
                    self.layout_issues.append(f"caption wider than title-safe area at {t:.2f}s")
                paste(world, im, x, y)
                return

    def _transition(self, world: Image.Image, t: float):
        kind = "cut" if theme().get("cuts_only") else self.scene.get("transition_in", "cut")
        dur = 0.24 if kind in ("whip_left", "whip_right", "flash", "punch") else 0.4
        if kind == "cut" or t >= dur:
            return
        p = ease_in_out(t / dur)
        if kind in ("whip_left", "whip_right"):
            from PIL import ImageFilter

            q = ease_out(t / dur)
            sgn = 1 if kind == "whip_left" else -1
            r = int(60 * (1 - q)) + 1
            moved = Image.new("RGBA", (W, H), P("mustard"))
            blurred = world.filter(ImageFilter.BoxBlur(r)) if r > 2 else world
            # horizontal-only smear: blur a squashed copy
            if r > 2:
                sm = world.resize((W // 8, H), Image.BILINEAR).filter(ImageFilter.BoxBlur(r // 6 + 1)).resize((W, H), Image.BILINEAR)
                blurred = Image.blend(sm, world, q)
            paste(moved, blurred, sgn * W * 0.45 * (1 - q), 0)
            world.paste(moved)
            return
        if kind == "flash":
            world.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(235 * (1 - ease_out(t / dur))))))
            return
        if kind == "punch":
            z = 1.18 - 0.18 * ease_out(t / dur)
            world.paste(_crop(world.copy(), z, W / 2, H / 2))
            return
        if kind == "fade":
            world.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - p)))))
        elif kind in ("wipe_left", "wipe_right"):
            off = int(W * p) * (-1 if kind == "wipe_left" else 1)
            panel = Image.new("RGBA", (W, H), P("red"))
            paste(world, panel, off, 0)
        elif kind == "iris":
            from PIL import ImageDraw

            mask = Image.new("L", (W, H), 255)
            r = 1150 * p
            ImageDraw.Draw(mask).ellipse([W / 2 - r, H / 2 - r, W / 2 + r, H / 2 + r], fill=0)
            ov = Image.new("RGBA", (W, H), P("ink"))
            ov.putalpha(mask)
            world.alpha_composite(ov)


@lru_cache(maxsize=1)
def _paper_sheet():
    from .draw import paper_sheet

    return paper_sheet(W, H)


def paper_finish(world: Image.Image, desat: float = 0.0) -> Image.Image:
    """Multiply the finished frame (before captions) by a paper sheet; optional slight desaturation."""
    a = np.asarray(world.convert("RGB"), np.float32)
    if desat > 0:
        g = a.mean(axis=2, keepdims=True)
        a = a * (1 - desat) + g * desat
    a = a * _paper_sheet()
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")


def _crop(im: Image.Image, z: float, fx: float, fy: float, hq: bool = True) -> Image.Image:
    if abs(z - 1) <= 0.002 and abs(fx - W / 2) < 0.5 and abs(fy - H / 2) < 0.5:
        return im.copy()
    z = max(z, 1.0)
    cw, ch = W / z, H / z
    x0 = min(max(fx - cw / 2, 0), W - cw)
    y0 = min(max(fy - ch / 2, 0), H - ch)
    out = im.resize((W, H), Image.LANCZOS if hq else Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
    if hq and z > 1.06:  # owner 2026-12-09: zoomed shots looked blurry; Lanczos + light sharpening keeps outlines crisp
        from PIL import ImageFilter

        out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=int(min(110, 60 + (z - 1) * 200)), threshold=1))
    return out


def style_pace() -> str:
    from .style import style

    return style().get("pace", "calm")


def segment_hash(doc: dict, scene: dict, timing: SceneTiming, burn: bool) -> str:
    from .style import style

    blob = json.dumps({"v": RENDER_VERSION, "scene": scene, "cast": doc["cast"], "palette": doc.get("palette"), "theme": doc.get("theme"), "timing": timing.__dict__, "burn": burn,
                       "style": style()}, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


# VHS look: slight colour bleed, chroma offset, scanlines, film noise, soft glow
VHS = ("rgbashift=rh=4:bh=-4,eq=saturation=1.25:contrast=1.05,"
       "drawgrid=w=iw:h=4:t=1:c=black@0.18,noise=alls=7:allf=t,unsharp=5:5:-0.3")


def render_segment(doc: dict, scene: dict, timing: SceneTiming, out: Path, burn_captions=True, preview=False) -> dict:
    """Render one scene to a silent H.264 segment. Returns render report."""
    from .style import set_palette_override

    set_palette_override(doc.get("palette"), doc.get("theme"))
    from .style import theme
    r = SceneRenderer(doc, scene, timing, burn_captions)
    n = max(1, int(round(timing.duration * FPS)))
    out.parent.mkdir(parents=True, exist_ok=True)
    size = (W // 2, H // 2) if preview else (W, H)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS),
           "-i", "-"] + (["-vf", VHS] if theme().get("vhs") else []) + ["-c:v", "libx264", "-preset", "veryfast" if not preview else "ultrafast", "-crf", "19",
           "-pix_fmt", "yuv420p", "-g", "60", "-movflags", "+faststart", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    blank_frames = 0
    for i in range(n):
        fr = r.frame(i / FPS).convert("RGB")
        if preview:
            fr = fr.resize(size, Image.BILINEAR)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {scene['id']}")
    return {"scene": scene["id"], "frames": n, "duration": n / FPS, "layout_issues": sorted(set(r.layout_issues)),
            "actions": [{"do": a.do, "target": a.target, "t": round(a.t0, 3), "sfx": a.sfx} for a in r.actions]}
