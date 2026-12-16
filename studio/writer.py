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


def write_scenes(script: dict, research: dict, ep, cfg: dict, ledger: CostLedger, out: Path) -> dict:
    example = json.loads((ROOT / "episodes" / "pele-pilot" / "scenes.json").read_text())
    system = _p("scenes_system.md") + "\n\nCATALOG:\n" + json.dumps(catalog_for_prompt(), ensure_ascii=False) + \
        "\n\nJSON SCHEMA:\n" + json.dumps(SCHEMA, ensure_ascii=False) + \
        "\n\nEXAMPLE (a short pilot; real episodes are 5–7 minutes):\n" + json.dumps(example, ensure_ascii=False)
    srcs = [{k: s[k] for k in ("id", "title", "url") if k in s} | {"license": s.get("license", "")} for s in research["sources"]]
    user = json.dumps({"episode_id": ep.id, "language": cfg["channel"]["language"], "script": script, "sources": srcs,
                       "tone": cfg.get("tone", {})},
                      ensure_ascii=False)
    parts = int(cfg["llm"].get("scenes_parts", 2))
    beats = script.get("beats") or []
    if parts > 1 and len(beats) >= 8:
        doc = _scenes_in_parts(system, script, srcs, ep, cfg, ledger, parts)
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


def _scenes_in_parts(system: str, script: dict, srcs: list, ep, cfg: dict, ledger: CostLedger, parts: int) -> dict:
    """One scenes.json in several smaller Claude calls (2026-12-16: Napoleon hit the 128k output cap twice, $5.4 lost).
    Part 1 defines the whole document (cast for EVERY era of the full script, palette, thumbnail, sources);
    later parts only add scenes + claims for their beats and reuse the cast ids. Merged, then validated as usual."""
    beats = script["beats"]
    n = len(beats)
    cuts = [round(i * n / parts) for i in range(parts + 1)]
    lang = cfg["channel"]["language"]
    model, effort = cfg["llm"]["model"], cfg["llm"].get("effort", "high")
    doc = None
    for i in range(parts):
        part_beats = beats[cuts[i]:cuts[i + 1]]
        ids = [b.get("id") for b in part_beats]
        if i == 0:
            task = (f"This episode is written in {parts} parts to keep each answer short. Write the scenes.json document for PART 1 of "
                    f"{parts}: scenes ONLY for beats {ids[0]}..{ids[-1]} (the full script is given for context). Still return the full "
                    "document shape (title, question, palette, thumbnail, sources, claims for these scenes, scenes) and define `cast` for "
                    "the WHOLE script: every person and every life era that appears in ANY beat, so later parts can reuse the ids.")
            user = json.dumps({"task": task, "episode_id": ep.id, "language": lang, "script": script, "sources": srcs,
                               "tone": cfg.get("tone", {})}, ensure_ascii=False)
        else:
            task = (f"PART {i + 1} of {parts} of an episode whose earlier part is already written. Return ONLY a JSON object "
                    "{\"scenes\": [...], \"claims\": [...], \"cast\": {}} with scenes for beats "
                    f"{ids[0]}..{ids[-1]} (and nothing else). Continue the scene id numbering after {doc['scenes'][-1]['id']}; prefix "
                    f"new claim ids with \"p{i + 1}_\". Reuse the existing cast ids, palette and source ids; put a person in `cast` only "
                    "if it is new. Keep the same style, pacing and era wardrobe rules.")
            user = json.dumps({"task": task, "episode_id": ep.id, "language": lang, "beats": part_beats,
                               "script_title": script.get("title"), "question": script.get("question"),
                               "existing": {"cast": doc.get("cast"), "palette": doc.get("palette"), "sources": doc.get("sources"),
                                            "last_scenes": doc["scenes"][-2:]},
                               "tone": cfg.get("tone", {})}, ensure_ascii=False)
        out = llm.ask_json(system, user, model=model, effort=effort, ledger=ledger, purpose=f"scenes_json_p{i + 1}", est_usd=0.6)
        if i == 0:
            doc = out
        else:
            doc["scenes"].extend(out.get("scenes") or [])
            doc.setdefault("claims", []).extend(out.get("claims") or [])
            if isinstance(out.get("cast"), dict):
                for k, v in out["cast"].items():
                    doc.setdefault("cast", {}).setdefault(k, v)
        print(f"   scenes part {i + 1}/{parts}: {len(doc['scenes'])} scenes so far", flush=True)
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
