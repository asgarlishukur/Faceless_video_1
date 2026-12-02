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
