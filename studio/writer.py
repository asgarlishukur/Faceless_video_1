"""Claude: research -> script (beats + claims) -> scenes.json, with automatic validation + repair rounds."""
from __future__ import annotations

import json
from pathlib import Path

from . import llm
from .config import ROOT
from .costs import CostLedger
from .render.catalog import catalog_for_prompt
from .schema import SCHEMA, validate


def _p(name: str) -> str:
    return (ROOT / "prompts" / name).read_text()


def target_words(minutes: float, lang: str) -> int:
    wpm = {"az": 135, "en": 150, "tr": 135, "ru": 130}.get(lang, 140)
    return int(minutes * wpm)


def write_script(research: dict, ep, cfg: dict, ledger: CostLedger, out: Path) -> dict:
    lang = cfg["channel"]["language"]
    minutes = sum(cfg["channel"]["target_minutes"]) / 2
    sources = [{k: s[k] for k in ("id", "title", "url", "text")} for s in research["sources"]]
    user = json.dumps({
        "channel_language": lang, "target_words": target_words(minutes, lang), "hero": ep.person,
        "story_angle": ep.angle, "question": ep.question, "sources": sources,
        "tone": cfg.get("tone", {}),
    }, ensure_ascii=False)
    script = llm.ask_json(_p("script_system.md"), user, model=cfg["llm"]["model"], effort=cfg["llm"].get("effort", "high"),
                          ledger=ledger, purpose="script", est_usd=0.6)
    out.write_text(json.dumps(script, ensure_ascii=False, indent=1))
    return script


def write_scenes(script: dict, research: dict, ep, cfg: dict, ledger: CostLedger, out: Path, on_piece=None) -> dict:
    example = json.loads((ROOT / "episodes" / "pele-pilot" / "scenes.json").read_text())
    system = _p("scenes_system.md") + "\n\nCATALOG:\n" + json.dumps(catalog_for_prompt(), ensure_ascii=False) + \
        "\n\nJSON SCHEMA:\n" + json.dumps(SCHEMA, ensure_ascii=False) + \
        "\n\nEXAMPLE (a short pilot; real episodes are 5–7 minutes):\n" + json.dumps(example, ensure_ascii=False)
    srcs = [{k: s[k] for k in ("id", "title", "url") if k in s} | {"license": s.get("license", "")} for s in research["sources"]]
    user = json.dumps({"episode_id": ep.id, "language": cfg["channel"]["language"], "script": script, "sources": srcs,
                       "tone": cfg.get("tone", {})},
                      ensure_ascii=False)
    chunk = int(cfg["llm"].get("scenes_beats_per_piece", 10))  # 0 = old single reply
    beats = script.get("beats") or []
    if chunk and len(beats) > chunk:
        doc = _scenes_in_parts(system, script, srcs, ep, cfg, ledger, chunk, out.parent / "scenes_partial.json", on_piece)
    else:
        doc = llm.ask_json(system, user, model=cfg["llm"]["model"], effort=cfg["llm"].get("effort", "high"), ledger=ledger,
                           purpose="scenes_json", est_usd=0.8)
    for rnd in range(cfg["llm"].get("max_repair_rounds", 3) + 1):
        doc["episode_id"] = ep.id
        rep = validate(doc)
        if rep.ok:
            break
        if rnd == cfg["llm"].get("max_repair_rounds", 3):
            raise llm.LLMError("scenes.json still invalid after repair rounds:\n" + "\n".join(rep.errors[:30]))
        doc = llm.ask_json(system, json.dumps({"task": "Fix ONLY the listed validation errors. Return the full corrected scenes.json.",
                                               "errors": rep.errors, "scenes_json": doc}, ensure_ascii=False),
                           model=cfg["llm"]["model"], effort="medium", ledger=ledger, purpose=f"scenes_repair_{rnd + 1}", est_usd=0.6)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2))
    return doc


def _scenes_in_parts(system: str, script: dict, srcs: list, ep, cfg: dict, ledger: CostLedger, chunk: int,
                     partial: Path | None = None, on_piece=None) -> dict:
    """scenes.json written piece by piece (owner rule 2026-12-16: a long answer must never depend on fitting in ONE reply).
    Each Claude reply covers the next few beats and ends with an explicit marker: {"status": "continue", "last_beat": id}
    or {"status": "done"} after the final beat. The code keeps asking from the next unwritten beat until "done", and only
    then assembles + validates. A reply cut off at the output cap is not thrown away as a whole episode: that piece is asked
    again with half as many beats (2026-12-16: Napoleon lost $5.4 on two cut-off single replies)."""
    beats = script["beats"]
    ids = [b.get("id") for b in beats]
    lang = cfg["channel"]["language"]
    model, effort = cfg["llm"]["model"], cfg["llm"].get("effort", "high")
    doc, pos, size, k = None, 0, max(2, chunk), 0
    import hashlib

    sha = hashlib.sha256(json.dumps(beats, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    if partial and partial.exists():  # owner 2026-12-16: every finished piece is kept; a new run continues after it
        try:
            saved = json.loads(partial.read_text())
            if saved.get("script_sha") == sha and saved.get("doc", {}).get("scenes"):
                doc, pos, k = saved["doc"], int(saved["next_pos"]), int(saved["pieces"])
                print(f"   scenes: continuing after {k} saved piece(s), from beat {ids[pos] if pos < len(ids) else 'end'}", flush=True)
        except Exception as e:
            print(f"   scenes: saved pieces unreadable ({e}), starting over", flush=True)
    while pos < len(beats):
        part = beats[pos:pos + size]
        pid = [b.get("id") for b in part]
        is_last = pos + len(part) >= len(beats)
        marker = ('end with "status": "done"' if is_last else
                  f'end with "status": "continue", "last_beat": "{pid[-1]}"')
        if doc is None:
            task = ("Write scenes.json PIECE BY PIECE. This reply covers ONLY beats " f"{pid[0]}..{pid[-1]}" " (the full script is given "
                    "for context). Return the full document shape (title, question, palette, thumbnail, sources, claims for these "
                    "scenes, scenes) and define `cast` for the WHOLE script: every person and every life era in ANY beat, so later "
                    f"pieces reuse the ids. Add the top-level keys \"status\" and \"last_beat\": {marker}.")
            user = json.dumps({"task": task, "episode_id": ep.id, "language": lang, "script": script, "sources": srcs,
                               "tone": cfg.get("tone", {})}, ensure_ascii=False)
        else:
            task = ("Continue the scenes.json that is being written piece by piece. Return ONLY a JSON object "
                    "{\"scenes\": [...], \"claims\": [...], \"cast\": {}, \"status\": ..., \"last_beat\": ...} with scenes for beats "
                    f"{pid[0]}..{pid[-1]} and nothing else. Continue the scene id numbering after {doc['scenes'][-1]['id']}; prefix new "
                    f"claim ids with \"p{k + 1}_\". Reuse the existing cast ids, palette and source ids; put a person in `cast` only if "
                    f"new. Same style, pacing and era-wardrobe rules. {marker[0].upper() + marker[1:]}.")
            user = json.dumps({"task": task, "episode_id": ep.id, "language": lang, "beats": part,
                               "script_title": script.get("title"), "question": script.get("question"),
                               "all_beat_ids": ids,
                               "existing": {"cast": doc.get("cast"), "palette": doc.get("palette"), "sources": doc.get("sources"),
                                            "last_scenes": doc["scenes"][-2:]},
                               "tone": cfg.get("tone", {})}, ensure_ascii=False)
        try:
            out = llm.ask_json(system, user, model=model, effort=effort, ledger=ledger, purpose=f"scenes_json_p{k + 1}",
                               est_usd=0.5, _retry=False)
        except llm.LLMError as e:
            if "truncated" in str(e) and size > 2:
                size = max(2, size // 2)  # that piece was too long for one reply: ask the same beats again in a smaller piece
                print(f"   scenes piece cut off at the cap: retrying from {pid[0]} with {size} beats", flush=True)
                continue
            raise
        if doc is None:
            doc = out
        else:
            doc["scenes"].extend(out.get("scenes") or [])
            doc.setdefault("claims", []).extend(out.get("claims") or [])
            if isinstance(out.get("cast"), dict):
                for key, v in out["cast"].items():
                    doc.setdefault("cast", {}).setdefault(key, v)
        status = out.get("status")
        k += 1
        if is_last and status != "done":
            raise llm.LLMError(f"scenes piece {k}: final piece did not end with status done ({status!r})")
        pos += len(part)
        if partial:
            partial.write_text(json.dumps({"script_sha": sha, "next_pos": pos, "pieces": k, "doc": doc}, ensure_ascii=False))
            if on_piece:
                try:
                    on_piece(partial)
                except Exception as e:
                    print(f"   scenes: could not upload saved piece ({e})", flush=True)
        print(f"   scenes piece {k}: up to {pid[-1]} ({len(doc['scenes'])} scenes), status {status}", flush=True)
    for key in ("status", "last_beat"):
        doc.pop(key, None)
    return doc

def fix_scenes(doc: dict, issues: list[dict], cfg: dict, ledger: CostLedger) -> dict:
    """Auto-fix after QA: Claude edits only the scenes named in the issues; result is re-validated."""
    ids = sorted({i["scene"] for i in issues if i.get("scene")})
    system = _p("scenes_system.md") + "\n\nCATALOG:\n" + json.dumps(catalog_for_prompt(), ensure_ascii=False)
    user = json.dumps({"task": "QA found problems in the rendered video. Return a JSON object {\"scenes\": [...]} containing ONLY the corrected "
                               "versions of these scene ids, and optionally {\"lexicon\": {word: pronunciation}} for mispronounced names. "
                               "Do not change facts; if a factual problem is reported, remove or rephrase the sentence so it matches the claims.",
                       "scene_ids": ids, "issues": issues, "scenes_json": doc}, ensure_ascii=False)
    patch = llm.ask_json(system, user, model=cfg["llm"]["model"], effort="medium", ledger=ledger, purpose="qa_fix", est_usd=0.5)
    new = json.loads(json.dumps(doc))
    by_id = {s["id"]: i for i, s in enumerate(new["scenes"])}
    for s in patch.get("scenes", []):
        if s.get("id") in by_id:
            new["scenes"][by_id[s["id"]]] = s
    if patch.get("lexicon"):
        new.setdefault("lexicon", {}).update(patch["lexicon"])
    rep = validate(new)
    if not rep.ok:
        raise llm.LLMError("QA fix produced invalid scenes: " + "; ".join(rep.errors[:10]))
    return new
