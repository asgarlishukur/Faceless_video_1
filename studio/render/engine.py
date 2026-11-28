"""Scene timeline evaluation + frame compositing + per-scene segment encoding.

One scene -> one silent MP4 segment (cached by content hash). The episode is the
concatenation of segments, so fixing one scene only re-renders that scene.
"""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from ..schema import find_anchor_token
from ..text_norm import tokenize
from . import catalog as C
from .backgrounds import background
from .characters import sprite as char_sprite
from .draw import H, W, back_out, clamp01, ease_in, ease_in_out, ease_out, lerp
from .mapview import Projection, base_map, draw_pin, draw_route, route_points
from .props import prop_sprite
from .style import P, cel_shade
from .widgets import caption_image, chunk_words, scoreboard, text_label, timeline

RENDER_VERSION = "r1"  # bump to invalidate segment caches after renderer changes
FPS = 30

DEFAULT_DUR = {"enter": 0.6, "exit": 0.5, "pop_in": 0.45, "pop_out": 0.35, "fade_in": 0.4, "fade_out": 0.4, "move_to": 0.8,
               "jump": 0.5, "pose": 0.01, "expression": 0.01, "set_state": 0.5, "score_set": 0.5, "map_pin": 0.7,
               "map_route": 1.4, "timeline_mark": 0.5, "camera_zoom": 1.2, "shake": 0.4, "sfx": 0.01}
AUTO_SFX = {"enter": "whoosh", "exit": "whoosh", "pop_in": "pop", "score_set": "ding", "map_pin": "pop", "map_route": "whoosh",
            "timeline_mark": "tick", "set_state": "suitcase", "jump": None}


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

    def camera(self, t: float) -> tuple[float, float, float]:
        cam = self.scene.get("camera") or {}
        z0, z1 = cam.get("zoom", [1.0, 1.04])
        fx, fy = cam.get("focus", [W / 2, H / 2])
        z = lerp(z0, z1, ease_in_out(clamp01(t / max(self.timing.duration, 0.1))))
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
        return z, fx + sx, fy + sy

    def speaking(self, t: float) -> bool:
        return any(w["start"] <= t <= w["end"] for w in self.timing.words)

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
            blink = ((t + phase) % 3.7) < 0.12
            mouth = 0
            if el.get("speaker") and self.speaking(t):
                mouth = (1, 2, 1, 0)[int(t * 12) % 4]
            im = char_sprite(cast["look"], st["pose"], st["expression"], mouth, blink, el.get("facing", "right"))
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
        world = self.bg.copy()
        ui = []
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
            im = with_opacity(scaled(im, st["scale"]), st["opacity"])
            bob = math.sin(t * 2.4 + hash(el["id"]) % 7) * 3 if el["kind"] == "character" else 0
            anchor_bottom = el["kind"] in ("character", "prop")
            x = st["x"] + st["dx"] - im.width / 2
            y = (st["y"] + st["dy"] + bob - im.height) if anchor_bottom else (st["y"] + st["dy"] - im.height / 2)
            layer = el.get("layer") or ("ui" if el["kind"] in ("text", "scoreboard", "timeline") else "world")
            target = ui if layer == "ui" else None
            if target is not None:
                target.append((im, x, y))
            else:
                paste(world, im, x, y)
            tag = (el.get("params") or {}).get("tag") if el["kind"] == "character" else None
            if tag:
                tim = with_opacity(scaled(text_label(tag, "tag"), st["scale"]), st["opacity"])
                paste(world, tim, st["x"] + st["dx"] - tim.width / 2, y - tim.height - 18)
        z, fx, fy = self.camera(t)
        if abs(z - 1) > 0.002 or fx != W / 2 or fy != H / 2:
            cw, ch = W / z, H / z
            x0 = min(max(fx - cw / 2, 0), W - cw)
            y0 = min(max(fy - ch / 2, 0), H - ch)
            world = world.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
        for im, x, y in ui:
            paste(world, im, x, y)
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
                x, y = W / 2 - im.width / 2, H - 64 - im.height
                if im.width > W - 192:
                    self.layout_issues.append(f"caption wider than title-safe area at {t:.2f}s")
                paste(world, im, x, y)
                return

    def _transition(self, world: Image.Image, t: float):
        kind = self.scene.get("transition_in", "cut")
        dur = 0.4
        if kind == "cut" or t >= dur:
            return
        p = ease_in_out(t / dur)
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


def segment_hash(doc: dict, scene: dict, timing: SceneTiming, burn: bool) -> str:
    from .style import style

    blob = json.dumps({"v": RENDER_VERSION, "scene": scene, "cast": doc["cast"], "palette": doc.get("palette"), "timing": timing.__dict__, "burn": burn,
                       "style": style()}, sort_keys=True, default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def render_segment(doc: dict, scene: dict, timing: SceneTiming, out: Path, burn_captions=True, preview=False) -> dict:
    """Render one scene to a silent H.264 segment. Returns render report."""
    from .style import set_palette_override

    set_palette_override(doc.get("palette"))
    r = SceneRenderer(doc, scene, timing, burn_captions)
    n = max(1, int(round(timing.duration * FPS)))
    out.parent.mkdir(parents=True, exist_ok=True)
    size = (W // 2, H // 2) if preview else (W, H)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "veryfast" if not preview else "ultrafast", "-crf", "19",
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
