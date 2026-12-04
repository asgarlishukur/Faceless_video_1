"""Weekly topic selection: candidates from the seed list, anniversaries and Wikipedia 'most read';
scored on interest, source quality, story strength, visual potential and channel history."""
from __future__ import annotations

import datetime as dt
import json
import math
import re
from pathlib import Path

import requests
import yaml

from . import llm
from .config import ROOT
from .research import UA, pageviews, wiki_article

WEIGHTS = {"interest": 0.25, "sources": 0.20, "story": 0.25, "visual": 0.15, "history": 0.10, "anniversary": 0.05}


def seed_candidates() -> list[dict]:
    return yaml.safe_load((ROOT / "config" / "topics.yaml").read_text())


def most_read(date: dt.date, lang="en") -> list[str]:
    """Live trend signal (real data, never invented): Wikipedia's most-read articles for a day."""
    url = f"https://api.wikimedia.org/feed/v1/wikipedia/{lang}/featured/{date:%Y/%m/%d}"
    try:
        r = requests.get(url, headers=UA, timeout=30)
        return [a["normalizedtitle"] for a in r.json().get("mostread", {}).get("articles", [])] if r.ok else []
    except requests.RequestException:
        return []


def anniversaries(start: dt.date, days: int, lang="en") -> dict[str, str]:
    """title -> 'born 23 Oct' for births/deaths falling in the window."""
    out = {}
    for k in range(days):
        d = start + dt.timedelta(days=k)
        for kind in ("births", "deaths"):
            url = f"https://api.wikimedia.org/feed/v1/wikipedia/{lang}/onthisday/{kind}/{d:%m}/{d:%d}"
            try:
                r = requests.get(url, headers=UA, timeout=30)
                for e in r.json().get(kind, []) if r.ok else []:
                    for p in e.get("pages", [])[:1]:
                        out[p.get("normalizedtitle", "")] = f"{kind[:-1]} {d:%d %b} {e.get('year')}"
            except requests.RequestException:
                continue
    return out


def category_performance(analytics: dict) -> dict[str, float]:
    """Average (views × avg view %) per category, normalised to 0..1. Empty until videos have data."""
    agg: dict[str, list[float]] = {}
    for v in analytics.get("videos", {}).values():
        if v.get("category") and v.get("views"):
            agg.setdefault(v["category"], []).append(v["views"] * (v.get("averageViewPercentage", 40) / 100))
    if not agg:
        return {}
    avg = {k: sum(x) / len(x) for k, x in agg.items()}
    m = max(avg.values()) or 1
    return {k: v / m for k, v in avg.items()}


def select_week(state, analytics: dict, cfg: dict, week_start: dt.date, ledger=None, log=print) -> list[dict]:
    seeds = seed_candidates()
    ann = anniversaries(week_start, 14)
    trending = set(most_read(dt.date.today() - dt.timedelta(days=1)))
    perf = category_performance(analytics)
    cands = []
    for s in seeds:
        key = s.get("wiki", s["person"])
        if state.is_used(key, s["angle"]):
            continue
        if any((e.person or "").casefold() == key.casefold() and (e.youtube_video_id or e.at_least("scripted"))
               for e in state.episodes()):
            continue  # this person already has a video or a script: no duplicates
        views = pageviews(key)
        art = None
        try:
            art = wiki_article(key)
        except requests.RequestException:
            pass
        src_score = 0.0
        if art:
            src_score = min(1.0, len(art["text"]) / 60000) * 0.6 + min(1.0, art["external_refs"] / 300) * 0.4
        cands.append({**s, "qid": art and art.get("qid"), "views_30d": views, "interest": min(1.0, math.log10(views + 1) / 6),
                      "sources": src_score, "anniversary": 1.0 if key in ann else 0.0, "anniversary_note": ann.get(key),
                      "trending": key in trending, "history": perf.get(s["category"], 0.5),
                      "used_angles": state.angles_for(art.get("qid") if art and art.get("qid") else key)})
    # story + visual potential: one Claude call scores all candidates (or a neutral prior without a key)
    if llm.available() and cands:
        rated = llm.ask_json(
            "You rate story candidates for a first-person animated biography channel. For each candidate return story (0..1: is there one concrete, "
            "surprising, well-documented episode with a clear question?) and visual (0..1: can it be shown with characters, maps, timelines, pitch "
            "diagrams, scoreboards?). Penalise angles that repeat used_angles of the same person. Suggest a sharper 'question' in the channel language. "
            "Return JSON {\"ratings\": [{\"person\": ..., \"story\": x, \"visual\": y, \"question\": \"...\"}]}.",
            json.dumps({"channel_language": cfg["channel"]["language"],
                        "candidates": [{k: c[k] for k in ("person", "angle", "category", "used_angles")} for c in cands]}, ensure_ascii=False),
            model=cfg["llm"]["model"], effort="low", ledger=ledger, purpose="topic_scoring", est_usd=0.1)
        by = {r["person"]: r for r in rated.get("ratings", [])}
        for c in cands:
            r = by.get(c["person"], {})
            c["story"], c["visual"], c["question"] = r.get("story", 0.5), r.get("visual", 0.5), r.get("question", c["angle"])
    else:
        for c in cands:
            c["story"], c["visual"] = 0.6, (0.8 if c["category"] in ("footballer", "explorer", "athlete") else 0.6)
            c["question"] = c["angle"] + "?"
    for c in cands:
        c["score"] = round(sum(WEIGHTS[k] * float(c[k]) for k in WEIGHTS) + (0.05 if c["trending"] else 0), 4)
    cands.sort(key=lambda c: c["score"], reverse=True)
    picked, cats = [], {}
    for c in cands:  # keep variety: at most 2 per category per week
        if cats.get(c["category"], 0) >= 2:
            continue
        picked.append(c)
        cats[c["category"]] = cats.get(c["category"], 0) + 1
        if len(picked) == cfg["channel"]["episodes_per_week"] + cfg["channel"]["backups_per_week"]:
            break
    for c in picked:
        log(f"   {c['score']:.3f} {c['person']} — {c['angle']} (views30d={c['views_30d']}, trend={c['trending']}, ann={c['anniversary_note']})")
    return picked


def slug(s: str) -> str:
    s = s.lower()
    for a, b in {"ə": "e", "ı": "i", "ö": "o", "ü": "u", "ş": "s", "ç": "c", "ğ": "g", "é": "e", "ã": "a", "á": "a", "í": "i", "ó": "o"}.items():
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40]
