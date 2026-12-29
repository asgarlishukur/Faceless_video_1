"""Build one episode from scenes.json: validate -> voice -> render segments -> mix -> mux -> QA.

Every step writes into episodes/<id>/build and is cached, so a re-run after a failure
continues from what is already done, and `--scene/--revoice` touch only one scene.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import config
from .audio import mix_episode
from .costs import CostLedger
from .qa.technical import run_technical_qa
from .render import three_d
from .render.engine import SceneTiming, keep_sfx, render_segment, resolve_actions, segment_hash
from .schema import validate
from .subtitles import write_srt
from .thumbnail import make_thumbnail
from .voiceover import voice_scene


def _render_job(args):
    doc, scene, timing_d, out, burn, preview, voice_wav = args
    timing = SceneTiming(**timing_d)
    t0 = time.time()
    if three_d.is_3d(doc):
        rep = three_d.render_segment(doc, scene, timing, Path(out), burn, preview, voice_wav)
    else:
        rep = render_segment(doc, scene, timing, Path(out), burn, preview)
    rep["render_seconds"] = round(time.time() - t0, 1)
    Path(out).with_suffix(".json").write_text(json.dumps(rep, indent=1))
    return rep


def scenes_sha(scenes_path: Path) -> str:
    return hashlib.sha256(Path(scenes_path).read_bytes()).hexdigest()


def finished_report(ep_dir: Path, doc: dict, sha: str) -> dict | None:
    """The final video of an earlier run, if it was built from exactly this scenes.json."""
    rp = ep_dir / "build_report.json"
    if not rp.exists():
        return None
    try:
        rep = json.loads(rp.read_text(encoding="utf-8"))
    except Exception:
        return None
    mp4 = ep_dir / f"{doc['episode_id']}.mp4"
    if rep.get("preview") or not mp4.exists() or mp4.stat().st_size < 1_000_000:
        return None
    if rep.get("scenes_sha"):
        ok = rep["scenes_sha"] == sha
    else:  # reports written before scenes_sha existed: same scene ids in the same order
        ok = [t.get("id") for t in rep.get("timeline", [])] == [s["id"] for s in doc["scenes"]]
        if ok:
            rep["scenes_sha"] = sha
    if not ok:
        return None
    rep["mp4"], rep["srt"], rep["thumbnail"] = str(mp4), str(ep_dir / f"{doc['episode_id']}.az.srt"), str(ep_dir / "thumbnail.jpg")
    return rep


def build_episode(scenes_path: Path, out_dir: Path | None = None, *, preview: bool = False, revoice: list[str] | None = None,
                  only_scenes: list[str] | None = None, workers: int | None = None, log=print,
                  voice_only: bool = False, shard: tuple[int, int] | None = None) -> dict:
    """voice_only: stop after the voice-over. shard (i, n): voice from the cache, then render only every n-th scene (parallel 3D render)."""
    cfg = config.channel()
    doc = json.loads(Path(scenes_path).read_text(encoding="utf-8"))
    rep = validate(doc)
    for w in rep.warnings:
        log(f"  warning: {w}")
    if not rep.ok:
        raise SystemExit("scenes.json invalid:\n  " + "\n  ".join(rep.errors))
    if cfg["render"].get("theme") and not doc.get("theme"):  # channel look (render.theme), unless the episode picks one
        doc["theme"] = cfg["render"]["theme"]
    ep_dir = Path(out_dir or Path(scenes_path).parent)
    sha = scenes_sha(scenes_path)
    if not (preview or revoice or only_scenes):
        cached = finished_report(ep_dir, doc, sha)
        if cached:
            log(f"   already built: reusing {Path(cached['mp4']).name} (no re-render)")
            if cached.get("qa_round") is None:  # re-check with the current QA rules (seconds, no AI)
                cached["qa_issues"] = run_technical_qa(Path(cached["mp4"]), cached, cfg.get("qa", {}))
                cached["qa_passed"] = not any(i["severity"] == "error" for i in cached["qa_issues"])
            return cached
    build = ep_dir / "build"
    (build / "voice").mkdir(parents=True, exist_ok=True)
    (build / "segments").mkdir(parents=True, exist_ok=True)
    ledger = CostLedger(ep_dir / "costs.json", doc["episode_id"], cfg["budget"]["per_episode_usd"])
    lex = config.lexicon(doc.get("language", "az"))

    # 1. voice (per scene, cached)
    log("1/5 voice-over")
    timeline, start = [], 0.0
    for sc in doc["scenes"]:
        timing, wav, vqa = voice_scene(doc, sc, cfg["voice"], lex, build / "voice", ledger, force=sc["id"] in (revoice or []))
        timeline.append({"id": sc["id"], "start": round(start, 3), "duration": timing.duration, "voice_wav": str(wav),
                         "timing": timing.__dict__, "voice_qa": vqa})
        log(f"   {sc['id']}: {timing.duration:.2f}s ({vqa['engine']})")
        start += timing.duration

    if voice_only:
        return {"timeline": timeline}

    # 2. render segments (parallel, cached by content hash)
    log(f"2/5 render scenes ({doc.get('style', '2d')})")
    hash_of = three_d.segment_hash if three_d.is_3d(doc) else segment_hash
    burn = cfg["render"].get("burn_captions", True)
    jobs, seg_paths = [], []
    for sc, tl in zip(doc["scenes"], timeline):
        timing = SceneTiming(**tl["timing"])
        h = hash_of(doc, sc, timing, burn) + ("p" if preview else "")
        seg = build / "segments" / f"{sc['id']}_{h}.mp4"
        seg_paths.append(seg)
        tl["segment"] = str(seg)
        if seg.exists() and seg.with_suffix(".json").exists() and not (only_scenes and sc["id"] in only_scenes):
            continue
        jobs.append((doc, sc, tl["timing"], str(seg), burn, preview, tl["voice_wav"]))
    t0 = time.time()
    if shard:  # one of n machines: longest scenes are dealt out first, one bad scene does not stop the others
        mine, bad = sorted(jobs, key=lambda j: (-j[2]["duration"], j[1]["id"]))[shard[0]::shard[1]], []
        with ProcessPoolExecutor(max_workers=workers or cfg["render"].get("workers", 4)) as ex:
            for fut, j in [(ex.submit(_render_job, j), j) for j in mine]:
                try:
                    r = fut.result()
                    log(f"   rendered {r['scene']} ({r['frames']} frames, {r['render_seconds']}s)")
                except Exception as e:
                    bad.append(j[1]["id"])
                    log(f"   ! {j[1]['id']}: {e}")
        return {"rendered": len(mine) - len(bad), "failed": bad, "minutes": round((time.time() - t0) / 60, 1)}
    if jobs:
        with ProcessPoolExecutor(max_workers=workers or cfg["render"].get("workers", 4)) as ex:
            for r in ex.map(_render_job, jobs):
                log(f"   rendered {r['scene']} ({r['frames']} frames, {r['render_seconds']}s)")
    render_minutes = (time.time() - t0) / 60
    if jobs:
        ledger.record_render(render_minutes)
    for tl, seg in zip(timeline, seg_paths):
        tl["render"] = json.loads(seg.with_suffix(".json").read_text())

    # 3. audio mix
    log("3/5 audio mix")
    sfx_tracks = []
    sfx_mode = cfg["render"].get("sfx", "story")
    for sc, tl in zip(doc["scenes"], timeline):
        acts = resolve_actions(sc, SceneTiming(**tl["timing"]))
        sfx_tracks.append({"start": tl["start"], "duration": tl["duration"], "voice_wav": tl["voice_wav"], "lead": tl["timing"]["lead"],
                           "sfx": [(a.t0, a.sfx) for a in acts if keep_sfx(a, sfx_mode)],
                           "ambience": "crowd" if sc["background"]["type"] == "stadium" else None})
    mix_wav = build / "mix.wav"
    mix_episode(sfx_tracks, mix_wav, music=cfg["render"].get("music", True))

    # 4. concat + mux + loudness normalise
    log("4/5 mux")
    lst = build / "segments.txt"
    lst.write_text("".join(f"file '{Path(p).resolve()}'\n" for p in seg_paths))
    final = ep_dir / f"{doc['episode_id']}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-i", str(mix_wav),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-shortest", "-movflags", "+faststart", str(final)], check=True)
    srt = ep_dir / f"{doc['episode_id']}.az.srt"
    write_srt([(tl["start"], tl["timing"]["words"]) for tl in timeline], srt)
    thumb = ep_dir / "thumbnail.jpg"
    if three_d.is_3d(doc):  # a frame of the video; the owner's own thumbnail replaces it on YouTube
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{timeline[0]['duration'] * 0.6:.2f}", "-i", str(final), "-frames:v", "1",
                        "-vf", "scale=1280:720", "-q:v", "3", str(thumb)], check=True)
    else:
        make_thumbnail(doc, thumb)

    # 5. technical QA
    log("5/5 technical QA")
    report = {"episode_id": doc["episode_id"], "mp4": str(final), "srt": str(srt), "thumbnail": str(thumb),
              "timeline": [{k: v for k, v in tl.items() if k not in ("timing",)} | {"words": tl["timing"]["words"]} for tl in timeline],
              "cost_usd": ledger.total(), "render_minutes": round(render_minutes, 2), "preview": preview,
              "scenes_sha": sha}
    issues = run_technical_qa(final, report, cfg.get("qa", {}))
    report["qa_issues"] = issues
    report["qa_passed"] = not any(i["severity"] == "error" for i in issues)
    (ep_dir / "build_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    _write_traceability(doc, report, ep_dir)
    return report


def _write_traceability(doc: dict, report: dict, ep_dir: Path):
    """claims.md: every claim -> sources -> scene + timecode where it is used."""
    starts = {t["id"]: t["start"] for t in report["timeline"]}
    src = {s["id"]: s for s in doc.get("sources", [])}
    lines = [f"# Sources and claims — {doc.get('title', doc['episode_id'])}", ""]
    for c in doc.get("claims", []):
        where = ", ".join(f"{s} @ {int(starts.get(s, 0) // 60):02d}:{starts.get(s, 0) % 60:05.2f}" for s in c["scenes"])
        refs = "; ".join(f"[{src[s]['title']}]({src[s]['url']})" for s in c["sources"] if s in src)
        lines.append(f"- **{c['id']}** {c['text']}  \n  used in: {where}  \n  sources: {refs}")
    (ep_dir / "claims.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
