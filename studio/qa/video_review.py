"""Video-understanding QA with Gemini: watches the final MP4 and compares it with scenes.json.

Returns issues with scene id + timecode, e.g. "s07 @ 01:12.4: label 'BAURU' overlaps the caption".
Needs GEMINI_API_KEY. pip: google-genai
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

PROMPT = """You are the quality reviewer of an animated, first-person biographical YouTube video.
You get the final video and the production plan (scenes with their start time, narration text, on-screen elements and
word-anchored actions). Watch and listen to the whole video and report only REAL problems a viewer would notice:

- audio: missing/cut/garbled narration, a mispronounced name (say how it should sound), music too loud, silence
- sync: an action clearly happening on the wrong word, elements appearing too late/early
- visual: text cut off, overlapping or unreadable on a phone, characters clipped, empty/boring frames > 4 s, glitches
- script: narration that does not match the plan, an invented quote or claim not in the plan
- continuity: a character's look changing inside the episode

Return JSON: {"overall": "pass" | "fail", "summary": "...", "issues": [{"scene": "scene id", "time": seconds_from_start,
"severity": "error" | "warning", "category": "audio|sync|visual|script|continuity", "description": "...",
"suggested_fix": "..."}]}
Only use "fail" when at least one error would embarrass the channel."""


def available(cfg: dict | None = None) -> bool:
    if cfg is not None and str(cfg.get("video_qa", {}).get("provider", "gemini")).lower() in ("none", "off", ""):
        return False
    return bool(os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"))


def plan_summary(doc: dict, report: dict) -> list[dict]:
    starts = {t["id"]: t["start"] for t in report["timeline"]}
    out = []
    for s in doc["scenes"]:
        out.append({"scene": s["id"], "start": round(starts.get(s["id"], 0), 2), "narration": s["narration"]["text"],
                    "background": s["background"]["type"], "elements": [{k: e.get(k) for k in ("id", "kind", "ref", "text")} for e in s["elements"]],
                    "actions": [{"do": a["do"], "target": a["target"], "at": a["at"]} for a in s["actions"]]})
    return out


def review(mp4: Path, doc: dict, report: dict, model: str = "gemini-3.5-flash-lite", ledger=None) -> dict:
    from google import genai
    from google.genai import types

    duration = sum(t["duration"] for t in report["timeline"])
    if ledger:
        from ..costs import pricing

        p = pricing()["video_qa"].get(model) or pricing()["video_qa"]["default"]
        ledger.check(duration * p["tokens_per_second"] * p["input_per_1m"] / 1e6 + 0.02, "video QA")
    client = genai.Client()
    f = client.files.upload(file=str(mp4))
    while f.state and f.state.name == "PROCESSING":
        time.sleep(5)
        f = client.files.get(name=f.name)
    try:
        resp = client.models.generate_content(
            model=model,
            contents=[f, PROMPT + "\n\nPRODUCTION PLAN:\n" + json.dumps(plan_summary(doc, report), ensure_ascii=False)],
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.1),
        )
    finally:
        try:
            client.files.delete(name=f.name)
        except Exception:
            pass
    result = json.loads(resp.text)
    if ledger:
        um = resp.usage_metadata
        ledger.add("video_qa", ((um.prompt_token_count or 0) * 0.30 + (um.candidates_token_count or 0) * 2.50) / 1e6,
                   {"model": model, "in": um.prompt_token_count, "out": um.candidates_token_count, "seconds": duration}, estimated=False)
    return result
