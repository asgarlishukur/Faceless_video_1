"""Research: pull source text from Wikipedia (+ Wikidata facts), keep source records.

The script writer only sees these texts, and every claim in scenes.json must cite one of
these source ids, so each important claim stays traceable to where it came from.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import requests

# Wikimedia's User-Agent policy requires a contact URL or email; generic agents get HTTP 403 from the Action API.
UA = {"User-Agent": "FacelessStudio/1.1 (https://github.com/asgarlishukur/Faceless_video_1) python-requests",
      "Api-User-Agent": "FacelessStudio/1.1 (https://github.com/asgarlishukur/Faceless_video_1)"}
WIKI_API = "https://{lang}.wikipedia.org/w/api.php"


def _get(url, params, retries=3):
    for i in range(retries):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=30)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            body = getattr(getattr(e, "response", None), "text", "") or ""
            print(f"   research: {url} failed ({e.__class__.__name__}: {e}) {body[:200]!r}", flush=True)
            if i == retries - 1:
                raise
            time.sleep(2 ** i)


def wiki_article(title: str, lang: str = "en") -> dict | None:
    data = _get(WIKI_API.format(lang=lang), {"action": "query", "prop": "extracts|info|pageprops", "explaintext": 1, "inprop": "url",
                                             "redirects": 1, "titles": title, "format": "json", "formatversion": 2})
    pages = data.get("query", {}).get("pages", [])
    if not pages or pages[0].get("missing"):
        return None
    p = pages[0]
    refs = _get(WIKI_API.format(lang=lang), {"action": "parse", "page": p["title"], "prop": "externallinks", "format": "json",
                                             "formatversion": 2, "redirects": 1}).get("parse", {}).get("externallinks", [])
    return {"title": p["title"], "url": p["fullurl"], "text": p.get("extract", ""), "qid": p.get("pageprops", {}).get("wikibase_item"),
            "external_refs": len(refs), "lang": lang}


def wikidata_facts(qid: str) -> dict:
    data = _get("https://www.wikidata.org/w/api.php", {"action": "wbgetentities", "ids": qid, "format": "json", "props": "claims|labels",
                                                        "languages": "en|az"})
    ent = data["entities"][qid]
    c = ent.get("claims", {})

    def val(prop):
        try:
            v = c[prop][0]["mainsnak"]["datavalue"]["value"]
            return v.get("time") or v.get("id") or v
        except (KeyError, IndexError):
            return None

    return {"qid": qid, "label_en": ent.get("labels", {}).get("en", {}).get("value"), "label_az": ent.get("labels", {}).get("az", {}).get("value"),
            "birth": val("P569"), "death": val("P570"), "birthplace_qid": val("P19"), "occupation_qid": val("P106")}


def pageviews(title: str, days: int = 30, lang: str = "en") -> int:
    end = time.strftime("%Y%m%d", time.gmtime())
    start = time.strftime("%Y%m%d", time.gmtime(time.time() - days * 86400))
    url = (f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lang}.wikipedia/all-access/user/"
           f"{requests.utils.quote(title.replace(' ', '_'), safe='')}/daily/{start}/{end}")
    try:
        r = requests.get(url, headers=UA, timeout=30)
        return sum(i["views"] for i in r.json().get("items", [])) if r.ok else 0
    except requests.RequestException:
        return 0


def research(person: str, out_dir: Path, langs=("en", "az")) -> dict:
    """Returns {sources:[...], quality:{...}} and writes research.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    sources = []
    qid = None
    for lang in langs:
        try:
            a = wiki_article(person, lang)
        except requests.RequestException:
            a = None
        if a and len(a["text"]) > 500:
            qid = qid or a["qid"]
            sources.append({"id": f"wiki_{lang}", "title": f"{a['title']} — Wikipedia ({lang})", "url": a["url"],
                            "license": "CC BY-SA 4.0 (facts only, no text reused)", "accessed": time.strftime("%Y-%m-%d"),
                            "text": a["text"][:60000], "sha1": hashlib.sha1(a["text"].encode()).hexdigest()[:12],
                            "external_refs": a["external_refs"]})
    facts = wikidata_facts(qid) if qid else {}
    if qid:
        sources.append({"id": "wikidata", "title": f"Wikidata {qid}", "url": f"https://www.wikidata.org/wiki/{qid}",
                        "license": "CC0", "accessed": time.strftime("%Y-%m-%d"), "text": json.dumps(facts, ensure_ascii=False)})
    main = next((s for s in sources if s["id"] == "wiki_en"), sources[0] if sources else None)
    quality = {"n_sources": len(sources), "main_chars": len(main["text"]) if main else 0,
               "external_refs": main.get("external_refs", 0) if main else 0}
    quality["ok"] = quality["main_chars"] >= 8000 and quality["external_refs"] >= 20
    res = {"person": person, "qid": qid, "facts": facts, "sources": sources, "quality": quality}
    (out_dir / "research.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return res
