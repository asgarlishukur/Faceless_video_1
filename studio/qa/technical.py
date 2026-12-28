"""Technical QA on the final MP4 + build report. Returns issues with scene id and timecode."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path


def ffprobe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def _scene_at(t: float, timeline: list[dict]) -> str | None:
    for s in timeline:
        if s["start"] <= t < s["start"] + s["duration"]:
            return s["id"]
    return None


def run_technical_qa(mp4: Path, report: dict, cfg: dict | None = None) -> list[dict]:
    cfg = cfg or {}
    issues: list[dict] = []
    timeline = report["timeline"]
    expected = sum(s["duration"] for s in timeline)

    def add(kind, msg, t=None, scene=None, severity="error"):
        issues.append({"kind": kind, "severity": severity, "message": msg, "time": None if t is None else round(t, 2),
                       "scene": scene or (None if t is None else _scene_at(t, timeline))})

    info = ffprobe(mp4)
    v = [s for s in info["streams"] if s["codec_type"] == "video"]
    a = [s for s in info["streams"] if s["codec_type"] == "audio"]
    if not v:
        add("integrity", "no video stream")
    else:
        want = (960, 540) if report.get("preview") else (1920, 1080)
        if (v[0]["width"], v[0]["height"]) != want:
            add("integrity", f"resolution {v[0]['width']}x{v[0]['height']} != {want[0]}x{want[1]}")
        if v[0].get("pix_fmt") != "yuv420p":
            add("integrity", f"pix_fmt {v[0].get('pix_fmt')}")
    if not a:
        add("integrity", "no audio stream")
    dur = float(info["format"]["duration"])
    if abs(dur - expected) > 0.6:
        add("integrity", f"duration {dur:.2f}s differs from plan {expected:.2f}s")
    vdur = float(v[0].get("duration", dur)) if v else 0
    adur = float(a[0].get("duration", dur)) if a else 0
    if a and v and abs(vdur - adur) > 0.3:
        add("integrity", f"audio/video length mismatch v={vdur:.2f} a={adur:.2f}")

    # silences (longer than allowed gap) -> dead air
    max_sil = cfg.get("max_silence_s", 2.0)
    se = subprocess.run(["ffmpeg", "-v", "info", "-i", str(mp4), "-af", f"silencedetect=noise=-45dB:d={max_sil}", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    for m in re.finditer(r"silence_start: ([\d.]+)", se):
        add("silence", f"silence longer than {max_sil}s", float(m.group(1)))
    # black / frozen frames
    bd = subprocess.run(["ffmpeg", "-v", "info", "-i", str(mp4), "-vf", "blackdetect=d=0.5:pix_th=0.08", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    for m in re.finditer(r"black_start:([\d.]+)", bd):
        add("black", "black frames ≥0.5s", float(m.group(1)))
    fz = subprocess.run(["ffmpeg", "-v", "info", "-i", str(mp4), "-vf", f"freezedetect=n=0.001:d={cfg.get('max_freeze_s', 6)}", "-an", "-f", "null", "-"],
                        capture_output=True, text=True).stderr
    for m in re.finditer(r"freeze_start: ([\d.]+)", fz):
        add("freeze", f"no motion for ≥{cfg.get('max_freeze_s', 6)}s", float(m.group(1)), severity="warning")
    # loudness
    lo = subprocess.run(["ffmpeg", "-v", "info", "-i", str(mp4), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", lo)
    if m:
        lufs = float(m[-1])
        report["loudness_lufs"] = lufs
        if not -17 <= lufs <= -11:
            add("loudness", f"integrated loudness {lufs} LUFS outside -17..-11", severity="warning")

    # per-scene checks from the build report
    for s in timeline:
        vq = s["voice_qa"]
        if vq["engine_words"] < vq["display_tokens"] * 0.8:
            add("cut_sentence", f"TTS returned {vq['engine_words']} words for {vq['display_tokens']} — sentence may be cut", s["start"], s["id"])
        over = vq["last_word_end"] - vq["audio_duration"]
        if over > 0.05:  # a few hundred ms is the codec's end padding in the timestamps, not a cut word
            add("cut_sentence", f"last word ends {over:.2f}s after audio end", s["start"], s["id"], "error" if over > 0.4 else "warning")
        if s["duration"] < 1.5:
            add("pacing", "scene shorter than 1.5s", s["start"], s["id"], "warning")
        for li in s["render"]["layout_issues"]:
            add("text_layout", li, s["start"], s["id"])
        for note in s["render"].get("layout_notes", []):  # 3D camera: worth a look, never worth stopping a finished video
            add("framing", note, s["start"], s["id"], "warning")
        acts = s["render"]["actions"]
        if not acts:
            add("motion", "scene has no word-synced action", s["start"], s["id"], "warning")
        elif s["duration"] > 12 and len(acts) < 3:
            add("motion", "long scene with fewer than 3 actions (visual rhythm)", s["start"], s["id"], "warning")
        for act in acts:
            if act["t"] > s["duration"] - 0.2:
                # the cut simply hides it: worth a note, never worth throwing away a finished video
                add("sync", f"action {act['do']} on {act['target']} starts after scene end", s["start"] + act["t"], s["id"], "warning")
    return issues
