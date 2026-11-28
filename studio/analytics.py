"""YouTube Analytics per video + cost join + weekly markdown report."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

METRICS = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained,subscribersLost,likes,comments,shares"
MONEY = "estimatedRevenue"


def load(root: Path) -> dict:
    p = root / "analytics.json"
    return json.loads(p.read_text()) if p.exists() else {"videos": {}, "updated": None}


def save(root: Path, data: dict):
    (root / "analytics.json").write_text(json.dumps(data, indent=1, ensure_ascii=False))


def refresh(root: Path, state, log=print) -> dict:
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError

    from .publish.youtube import credentials

    data = load(root)
    eps = [e for e in state.episodes() if e.youtube_video_id]
    if not eps:
        return data
    ya = build("youtubeAnalytics", "v2", credentials=credentials(), cache_discovery=False)
    end = dt.date.today().isoformat()
    for ep in eps:
        row = {"episode": ep.id, "person": ep.person, "category": ep.category, "cost_usd": ep.cost_usd, "slot": ep.slot}
        for metrics, monetary in ((METRICS, False), (MONEY, True)):
            try:
                r = ya.reports().query(ids="channel==MINE", startDate="2020-01-01", endDate=end, metrics=metrics,
                                       filters=f"video=={ep.youtube_video_id}").execute()
                if r.get("rows"):
                    row.update({h["name"]: v for h, v in zip(r["columnHeaders"], r["rows"][0])})
            except HttpError as e:
                if not monetary:  # revenue is only available once the channel is monetised
                    log(f"   analytics failed for {ep.youtube_video_id}: {e}")
        data["videos"][ep.youtube_video_id] = row
    data["updated"] = dt.datetime.utcnow().isoformat() + "Z"
    save(root, data)
    return data


def weekly_report(root: Path, state, analytics: dict, upcoming: list, out: Path) -> Path:
    vids = analytics.get("videos", {})
    month = dt.date.today().strftime("%Y-%m")
    lines = [f"# Weekly report — {dt.date.today().isoformat()}", "",
             f"Spend this month: ${state.month_spend(month):.2f}", "",
             "## Published / scheduled", "", "| Episode | Video | Status | Cost $ | Views | Avg view % | Watch min | Subs + | Revenue $ |",
             "|---|---|---|---|---|---|---|---|---|"]
    for ep in sorted(state.episodes(), key=lambda e: e.slot or ""):
        if ep.stage in ("uploaded", "scheduled", "published"):
            v = vids.get(ep.youtube_video_id or "", {})
            lines.append(f"| {ep.person}: {ep.angle} | {ep.youtube_video_id or '-'} | {ep.stage} | {ep.cost_usd:.2f} | {v.get('views', '-')} | "
                         f"{v.get('averageViewPercentage', '-')} | {v.get('estimatedMinutesWatched', '-')} | {v.get('subscribersGained', '-')} | "
                         f"{v.get('estimatedRevenue', '-')} |")
    failed = [e for e in state.episodes() if e.stage == "failed"]
    if failed:
        lines += ["", "## Failed (replaced by backups)", ""] + [f"- {e.person}: {e.error}" for e in failed]
    lines += ["", "## Next topics", ""] + [f"- {c['person']} — {c.get('question') or c['angle']} (score {c.get('score', '-')})" for c in upcoming]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out
