"""Vertical Shorts (1080x1920) cut from a finished episode: no new script, voice or render, only ffmpeg (free).

Picks the N non-overlapping runs of whole scenes (25-58 s): the writer's "how is that possible?!" picks first, else the
most energetic runs. Owner rule 2026-12-11: every Short is one self-contained moment (whole scenes, never cut mid-thought,
never "part 1 / part 2"), it ends where the viewer still wants the payoff, and it closes with a "the rest is in the full
video" teaser (banner over the last seconds + a short end card). Crops the 16:9 video to 4:3 in the middle of a
paper-textured vertical frame, puts the hook on top and the hero's name below. Files are cached in <episode>/shorts/,
so a re-run never redoes finished work.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from .text_norm import upper_az

SW, SH = 1080, 1920
ENERGY = re.compile(r"!!!|!|ahaha|ayda+|bla+|bl[əe]t+|pox|skim|siktir|sikdiyim|göt|gijd[ıi]llax|dalbayob|pətənəy|"
                    r"şəlpəqulaq|cındır|zibil|bəhməz|gül düzüm", re.I)
# a scene that ends on an open question / "but..." is a good place to stop: the payoff is in the full video
CLIFF = re.compile(r"(\?|\.\.\.|…|:)\s*$|\b(amma|ancaq|lakin|sonra nə oldu|bilirsiz nə oldu|təsəvvür edin)\b[^.!?]*[.!?…]*\s*$", re.I)
TEASER = "DAVAMI TAM VİDEODA!"
TEASER_SUB = "KANALDA İZLƏ"
BANNER_S = 3.0   # teaser banner over the last seconds of the clip
TAIL_S = 1.6     # frozen end card after the clip


def _cliff(text: str) -> bool:
    return bool(CLIFF.search(text.strip()))


def pick_windows(doc: dict, report: dict, n: int = 3, min_s: float = 25, max_s: float = 58) -> list[tuple[int, int]]:
    tl = report["timeline"]
    ids = [t["id"] for t in tl]
    texts = {s["id"]: s["narration"]["text"] for s in doc["scenes"]}
    last = len(tl) - 1

    def best_end(i: int, fixed: int | None = None) -> int | None:
        """Whole scenes from i; among the lengths that fit, end on a cliffhanger, never on the episode's last scene."""
        if fixed is not None and fixed >= i and sum(t["duration"] for t in tl[i:fixed + 1]) <= max_s:
            return fixed
        dur, ends = 0.0, []
        for j in range(i, len(tl)):
            dur += tl[j]["duration"]
            if dur > max_s:
                break
            if dur >= min_s and j < last:
                ends.append((_cliff(texts.get(ids[j], "")), -abs(dur - 40), j))
        return max(ends)[2] if ends else None

    picked: list[tuple[int, int]] = []
    for sh in doc.get("shorts") or []:  # the writer's "how is that possible?!" picks come first
        if sh.get("start_scene") not in ids:
            continue
        i = ids.index(sh["start_scene"])
        j = best_end(i, ids.index(sh["end_scene"]) if sh.get("end_scene") in ids else None)
        if j is not None and all(j < a or i > b for a, b in picked):
            picked.append((i, j))
    if len(picked) >= n:
        return sorted(picked[:n])
    score = [len(ENERGY.findall(texts.get(t["id"], ""))) for t in tl]
    cands = []
    for i in range(len(tl)):
        dur = sc = 0.0
        for j in range(i, len(tl)):
            dur += tl[j]["duration"]
            sc += score[j]
            if dur > max_s:
                break
            if dur >= min_s and j < last:
                cands.append((sc / dur + (0.05 if _cliff(texts.get(ids[j], "")) else 0), i, j))
    cands.sort(reverse=True)
    out: list[tuple[int, int]] = list(picked)
    for _, i, j in cands:
        if all(j < a or i > b for a, b in out):
            out.append((i, j))
        if len(out) == n:
            break
    return sorted(out)


def _headline_of(doc: dict, ids: list[str]) -> str:
    by = {s["id"]: s for s in doc["scenes"]}
    for sid in ids:
        for el in by[sid].get("elements", []):
            if el.get("kind") == "text" and el.get("style") == "headline" and el.get("text"):
                return el["text"]
    for sid in ids:
        for el in by[sid].get("elements", []):
            if el.get("kind") == "text" and el.get("style") in ("year", "fact", "title") and el.get("text"):
                return el["text"]
    return ""


def _frame_png(doc: dict, headline: str, hero: str, out: Path, teaser: bool = False):
    """Background frame. teaser=True: same frame, but the bottom name tag becomes the 'DAVAMI TAM VİDEODA' banner."""
    from .render.draw import paper_sheet
    from .render.style import P, set_palette_override
    from .render.widgets import text_label

    set_palette_override(doc.get("palette"), doc.get("theme"))
    base = np.zeros((SH, SW, 3), np.float32) + np.array(P("cream")[:3], np.float32)
    bg = Image.fromarray((base * paper_sheet(SW, SH, seed=5)).clip(0, 255).astype(np.uint8), "RGB").convert("RGBA")

    def put(im, cy, maxw=SW - 100):
        if im.width > maxw:
            im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
        bg.alpha_composite(im, (int((SW - im.width) / 2), int(cy - im.height / 2)))

    if headline:
        put(text_label(headline, "headline"), 330)
    if teaser:
        put(text_label(TEASER, "headline"), 1540, SW - 80)
        put(text_label(TEASER_SUB, "tag"), 1720)
    elif hero:
        put(text_label(hero.upper(), "tag"), 1560)
    bg.save(out)


def _end_card_png(doc: dict, hero: str, out: Path):
    """Transparent overlay for the frozen last frame: dark veil + big teaser in the middle."""
    from .render.style import set_palette_override
    from .render.widgets import text_label

    set_palette_override(doc.get("palette"), doc.get("theme"))
    im = Image.new("RGBA", (SW, SH), (0, 0, 0, 150))
    for txt, style_name, cy in (("DAVAMI", "headline", 820), ("TAM VİDEODA!", "headline", 980), (TEASER_SUB, "tag", 1160)):
        lab = text_label(txt, style_name)
        if lab.width > SW - 80:
            lab = lab.resize((SW - 80, int(lab.height * (SW - 80) / lab.width)), Image.LANCZOS)
        im.alpha_composite(lab, (int((SW - lab.width) / 2), int(cy - lab.height / 2)))
    im.save(out)


def make_shorts(ep_dir: Path, n: int = 3, log=print, windows: list[tuple[int, int, str]] | None = None, first_k: int = 1,
                manifest: str = "shorts.json") -> list[dict]:
    """windows: explicit (first scene index, last scene index, title) runs chosen by the owner instead of the automatic pick;
    they are numbered from first_k (e.g. 4, 5 for extra Shorts after the 3 automatic ones)."""
    doc = json.loads((ep_dir / "scenes.json").read_text())
    report = json.loads((ep_dir / "build_report.json").read_text())
    if not doc.get("theme"):
        from .config import channel

        doc["theme"] = channel()["render"].get("theme")
    mp4 = Path(report["mp4"]) if Path(report["mp4"]).exists() else ep_dir / f"{doc['episode_id']}.mp4"
    out_dir = ep_dir / "shorts"
    out_dir.mkdir(exist_ok=True)
    hero = next(iter(doc["cast"].values()))["name"].split(" (")[0] if doc.get("cast") else ""
    tl = report["timeline"]
    shorts = []
    runs = windows if windows is not None else [(i, j, "") for i, j in pick_windows(doc, report, n)]
    for k, (i, j, forced_title) in enumerate(runs, first_k):
        ids = [t["id"] for t in tl[i:j + 1]]
        start, dur = tl[i]["start"], sum(t["duration"] for t in tl[i:j + 1])
        titles = {sh.get("start_scene"): sh.get("title") for sh in doc.get("shorts") or []}
        src_title = (forced_title or titles.get(ids[0]) or "").strip()
        headline = upper_az(src_title) if src_title else _headline_of(doc, ids)  # str.upper() turned i into dotless I
        dst = out_dir / f"short{k}-teaser.mp4"  # new name: Shorts cut before the 2026-12-11 teaser rule are not reused
        info = {"n": k, "mp4": str(dst), "start": round(start, 2), "duration": round(dur + TAIL_S, 2), "scenes": ids, "headline": headline, "title_src": src_title,
                "text": " ".join(s["narration"]["text"] for s in doc["scenes"] if s["id"] in ids)}
        if not (dst.exists() and dst.stat().st_size > 200_000):
            png, tpng, card = (out_dir / f"short{k}_{x}.png" for x in ("frame", "teaser", "card"))
            _frame_png(doc, headline, hero, png)
            _frame_png(doc, headline, hero, tpng, teaser=True)
            _end_card_png(doc, hero, card)
            fade, ban = max(0.0, dur - 0.35), max(0.0, dur - BANNER_S)
            # Two simple ffmpeg steps instead of one big graph: the single graph (looped stills + seek + tpad) deadlocked at random
            # on the runner's ffmpeg 8 (Lenin 2026-12-16: short 1 fine in one run, hung 10+ min in the next). Each step has a
            # timeout and is retried, so a hang costs minutes, never the whole run.
            T = f"{dur + TAIL_S + 0.5:.3f}"
            clip = out_dir / f"short{k}_clip.mp4"
            tmp = out_dir / f"short{k}-partial.mp4"  # a killed ffmpeg must never leave a half file under the final name (Lenin short 1 was uploaded broken)
            steps = [
                ["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{start:.3f}", "-i", str(mp4), "-t", f"{dur:.3f}",
                 "-vf", "crop=1440:1080:240:0,scale=1080:810,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                 "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(clip)],
                ["ffmpeg", "-nostdin", "-v", "error", "-y", "-loop", "1", "-t", T, "-i", str(png), "-loop", "1", "-t", T, "-i", str(tpng),
                 "-loop", "1", "-t", T, "-i", str(card), "-i", str(clip), "-filter_complex",
                 "[3:v]setpts=PTS-STARTPTS[v];"
                 f"[0:v][1:v]overlay=0:0:enable='gte(t,{ban:.2f})'[bg];"
                 "[bg][v]overlay=0:560:eof_action=repeat[c];"
                 f"[c][2:v]overlay=0:0:enable='gte(t,{dur:.2f})',format=yuv420p[o];"
                 f"[3:a]afade=t=out:st={fade:.2f}:d=0.35,apad=pad_dur={TAIL_S}[a]",
                 "-map", "[o]", "-map", "[a]", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                 "-c:a", "aac", "-b:a", "160k", "-t", f"{dur + TAIL_S:.3f}", "-movflags", "+faststart", str(tmp)],
            ]
            for cmd in steps:
                for attempt in range(3):
                    try:
                        subprocess.run(cmd, check=True, timeout=240, stdin=subprocess.DEVNULL)
                        break
                    except subprocess.TimeoutExpired:
                        log(f"   short {k}: ffmpeg timed out (attempt {attempt + 1}), retrying")
                        if attempt == 2:
                            raise
            tmp.replace(dst)
            log(f"   short {k}: {dur:.0f}s from {start:.0f}s ({ids[0]}..{ids[-1]}) {headline!r}")
        shorts.append(info)
    (out_dir / manifest).write_text(json.dumps(shorts, ensure_ascii=False, indent=1))
    return shorts


def short_metadata(doc: dict, info: dict, main_video_id: str | None, lang: str = "az") -> dict:
    from .publish.metadata import build_metadata

    hero = next(iter(doc["cast"].values()))["name"].split(" (")[0] if doc.get("cast") else ""
    head = (info.get("title_src") or info["headline"] or doc.get("title", "")).strip().rstrip("!") or hero
    if head.isupper():  # Azerbaijani-aware lower case: I -> ı, İ -> i (str.lower gave "qaçiş")
        low = head.replace("I", "ı").replace("İ", "i").lower()
        head = ("İ" if low[0] == "i" else "I" if low[0] == "ı" else low[0].upper()) + low[1:]
    title = f"{hero}: {head}"[:90] + " #shorts"
    base = build_metadata(doc, {"timeline": [{"id": s["id"], "start": 0.0} for s in doc["scenes"]]}, lang)
    lines = [doc.get("title", "")]
    if main_video_id:
        lines.append(f"👉 Davamı tam videoda: https://youtu.be/{main_video_id}")
    lines += ["", " ".join(["#shorts"] + base["hashtags"][:10])]
    tags = [t for t in base["tags"] if not t.startswith("ep-")][:12] + ["shorts", f"ep-{doc['episode_id']}-short{info['n']}"]
    return {"title": title, "description": "\n".join(lines), "tags": tags}
