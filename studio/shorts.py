"""Vertical Shorts (1080x1920) cut from a finished episode: no new script, voice or render, only ffmpeg (free).

Picks the N non-overlapping runs of whole scenes (25-58 s) with the most energy (swearing, "!!!", laughter), crops the
16:9 video to 4:3 in the middle of a paper-textured vertical frame, puts the scene's headline on top and the hero's
name below. Files are cached in <episode>/shorts/, so a re-run never redoes finished work.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

SW, SH = 1080, 1920
ENERGY = re.compile(r"!!!|!|ahaha|ayda+|bla+|bl[əe]t+|pox|skim|siktir|sikdiyim|göt|gijd[ıi]llax|dalbayob|pətənəy|"
                    r"şəlpəqulaq|cındır|zibil|bəhməz|gül düzüm", re.I)


def pick_windows(doc: dict, report: dict, n: int = 3, min_s: float = 25, max_s: float = 58) -> list[tuple[int, int]]:
    tl = report["timeline"]
    ids = [t["id"] for t in tl]
    picked: list[tuple[int, int]] = []
    for sh in doc.get("shorts") or []:  # the writer's "how is that possible?!" picks come first
        if sh.get("start_scene") not in ids:
            continue
        i = ids.index(sh["start_scene"])
        j, dur = i, tl[i]["duration"]
        while j + 1 < len(tl) and dur + tl[j + 1]["duration"] <= max_s and (dur < min_s or dur + tl[j + 1]["duration"] <= 45):
            j += 1
            dur += tl[j]["duration"]
        if all(j < a or i > b for a, b in picked):
            picked.append((i, j))
    if len(picked) >= n:
        return sorted(picked[:n])
    texts = {s["id"]: s["narration"]["text"] for s in doc["scenes"]}
    score = [len(ENERGY.findall(texts.get(t["id"], ""))) for t in tl]
    cands = []
    for i in range(len(tl)):
        dur = sc = 0.0
        for j in range(i, len(tl)):
            dur += tl[j]["duration"]
            sc += score[j]
            if dur > max_s:
                break
            if dur >= min_s:
                cands.append((sc / dur, i, j))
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


def _frame_png(doc: dict, headline: str, hero: str, out: Path):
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
    if hero:
        put(text_label(hero.upper(), "tag"), 1560)
    bg.save(out)


def make_shorts(ep_dir: Path, n: int = 3, log=print) -> list[dict]:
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
    for k, (i, j) in enumerate(pick_windows(doc, report, n), 1):
        ids = [t["id"] for t in tl[i:j + 1]]
        start, dur = tl[i]["start"], sum(t["duration"] for t in tl[i:j + 1])
        titles = {sh.get("start_scene"): sh.get("title") for sh in doc.get("shorts") or []}
        headline = (titles.get(ids[0]) or "").upper() or _headline_of(doc, ids)
        dst = out_dir / f"short{k}.mp4"
        info = {"n": k, "mp4": str(dst), "start": round(start, 2), "duration": round(dur, 2), "scenes": ids, "headline": headline,
                "text": " ".join(s["narration"]["text"] for s in doc["scenes"] if s["id"] in ids)}
        if not (dst.exists() and dst.stat().st_size > 200_000):
            png = out_dir / f"short{k}_frame.png"
            _frame_png(doc, headline, hero, png)
            fade = max(0.0, dur - 0.35)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(png), "-ss", f"{start:.3f}", "-t", f"{dur:.3f}",
                            "-i", str(mp4), "-filter_complex",
                            "[1:v]crop=1440:1080:240:0,scale=1080:810[v];[0:v][v]overlay=0:560:shortest=1,format=yuv420p[o];"
                            f"[1:a]afade=t=out:st={fade:.2f}:d=0.35[a]",
                            "-map", "[o]", "-map", "[a]", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
                            "-c:a", "aac", "-b:a", "160k", "-t", f"{dur:.3f}", "-movflags", "+faststart", str(dst)], check=True)
            log(f"   short {k}: {dur:.0f}s from {start:.0f}s ({ids[0]}..{ids[-1]}) {headline!r}")
        shorts.append(info)
    (out_dir / "shorts.json").write_text(json.dumps(shorts, ensure_ascii=False, indent=1))
    return shorts


def short_metadata(doc: dict, info: dict, main_video_id: str | None, lang: str = "az") -> dict:
    from .publish.metadata import build_metadata

    hero = next(iter(doc["cast"].values()))["name"].split(" (")[0] if doc.get("cast") else ""
    head = (info["headline"] or doc.get("title", "")).strip().rstrip("!") or hero
    title = f"{hero}: {head.capitalize() if head.isupper() else head}"[:90] + " #shorts"
    base = build_metadata(doc, {"timeline": [{"id": s["id"], "start": 0.0} for s in doc["scenes"]]}, lang)
    lines = [doc.get("title", "")]
    if main_video_id:
        lines.append(f"Tam video: https://youtu.be/{main_video_id}")
    lines += ["", " ".join(["#shorts"] + base["hashtags"][:10])]
    tags = [t for t in base["tags"] if not t.startswith("ep-")][:12] + ["shorts", f"ep-{doc['episode_id']}-short{info['n']}"]
    return {"title": title, "description": "\n".join(lines), "tags": tags}
