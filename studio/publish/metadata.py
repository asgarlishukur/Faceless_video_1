"""Title, description (hook, teaser, chapters, sources), tags and hashtags."""
from __future__ import annotations

from ..text_norm import upper_az

DISCLOSURE = {
    "az": "Bu video mənbələrə əsaslanan bədii nəqldir: qəhrəmanın adından danışılır, lakin səs süni intellektlə yaradılmış kanal səsidir, "
          "real şəxsin səsi deyil. Ssenari AI köməyi ilə hazırlanıb və mənbələrlə yoxlanılıb. Təsvirlər orijinal animasiyadır.",
    "en": "Source-based dramatised narration told in the first person. The voice is the channel's AI narrator, not the real person's voice. "
          "Script prepared with AI assistance and checked against the sources below. Illustrations are original animation.",
}
LABELS = {"az": {"chapters": "Bölmələr", "sources": "Mənbələr", "credits": "Müəllif qeydləri"},
          "en": {"chapters": "Chapters", "sources": "Sources", "credits": "Credits"}}


def _ts(t: float) -> str:
    m, s = divmod(int(t), 60)
    return f"{m}:{s:02d}"


def chapters(doc: dict, report: dict, min_len: float = 10.0) -> list[tuple[float, str]]:
    """YouTube chapters need >= 3 entries, first at 0:00, each >= 10 s. Uses scene `chapter` titles when present."""
    out: list[tuple[float, str]] = []
    starts = {t["id"]: t["start"] for t in report["timeline"]}
    for s in doc["scenes"]:
        title = s.get("chapter")
        if title and (not out or starts[s["id"]] - out[-1][0] >= min_len):
            out.append((0.0 if not out else starts[s["id"]], title))
    return out if len(out) >= 3 else []


def build_metadata(doc: dict, report: dict, lang: str, trending_tags: list[str] | None = None, extra_credits: list[str] | None = None) -> dict:
    L = LABELS.get(lang, LABELS["en"])
    title = doc.get("title", doc["episode_id"])[:100]
    lines = [doc.get("question", ""), ""]
    if doc.get("description"):  # fun teaser written with the script goes right under the hook, above the chapters
        lines += [doc["description"], ""]
    ch = chapters(doc, report)
    if ch:
        lines += [L["chapters"] + ":"] + [f"{_ts(t)} {name}" for t, name in ch] + [""]
    lines += [L["sources"] + ":"] + [f"• {s['title']}: {s['url']}" for s in doc.get("sources", [])][:3] + [""]
    # No long AI/credits text (owner, 2026-12-07). AI voice is disclosed via YouTube's own containsSyntheticMedia flag.
    people = [c["name"].split(" (")[0] for c in doc["cast"].values()]
    hero = people[0] if people else ""
    base_tags = [hero, "biography", "animation", "tarix", "bioqrafiya", "komediya", "maraqlı faktlar", "azərbaycanca",
                 "tarixi şəxsiyyətlər", "animasiya", "history", "funny history"] + [p for p in people[1:4]]

    def tag(name: str) -> str:
        return "#" + "".join(w[:1].upper() + w[1:] for w in name.replace("-", " ").split())

    # Many hashtags (owner, 2026-12-07) but at most 15: YouTube ignores ALL hashtags on a video with more than 15.
    hashtags = [tag(hero) if hero else None] + [tag(p) for p in people[1:3]] + [
        "#tarix", "#bioqrafiya", "#animasiya", "#komediya", "#maraqlıfaktlar", "#tarixifaktlar", "#azərbaycanca",
        "#funhistory", "#history"] + [f"#{t}" for t in (trending_tags or [])]
    hashtags = list(dict.fromkeys(h for h in hashtags if h))[:15]
    lines.append(" ".join(hashtags))
    desc = "\n".join(lines)[:4900]
    tags, total = [], 0
    base_tags = list(dict.fromkeys(base_tags))
    for t in base_tags + [f"ep-{doc['episode_id']}"]:  # last tag = idempotency marker
        if t and total + len(t) + 2 < 480:
            tags.append(t)
            total += len(t) + 2
    if f"ep-{doc['episode_id']}" not in tags:
        tags[-1] = f"ep-{doc['episode_id']}"
    return {"title": title, "description": desc, "tags": tags, "hashtags": hashtags, "thumbnail_text": upper_az(doc.get("thumbnail", {}).get("text", ""))}
