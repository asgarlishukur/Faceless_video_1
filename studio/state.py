"""Channel + episode state. Small JSON files under data/ (synced by storage.py).

Episode stages (resumable, each one idempotent):
  planned -> researched -> scripted -> built -> qa_passed -> uploaded -> scheduled -> published
  failed (budget/attempts exhausted -> a backup takes the slot)
"""
from __future__ import annotations

import json
import os
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path

STAGES = ["planned", "researched", "scripted", "built", "qa_passed", "uploaded", "scheduled", "published"]


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


@dataclass
class Episode:
    id: str
    person: str
    qid: str | None
    angle: str
    question: str
    category: str
    slot: str | None  # ISO publish time (UTC) or None for backups
    role: str = "main"  # main | backup
    stage: str = "planned"
    attempts: dict = field(default_factory=dict)
    history: list = field(default_factory=list)
    youtube_video_id: str | None = None
    upload_token: str | None = None
    cost_usd: float = 0.0
    error: str | None = None
    meta: dict = field(default_factory=dict)

    def at_least(self, stage: str) -> bool:
        return self.stage in STAGES and STAGES.index(self.stage) >= STAGES.index(stage)

    def advance(self, stage: str, note: str = ""):
        self.stage = stage
        self.history.append({"ts": now(), "stage": stage, "note": note})


class ChannelState:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.path = self.root / "channel_state.json"
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {
            "episodes": {}, "published_keys": {}, "weeks": {}, "month_spend": {}}

    def save(self):
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=1, ensure_ascii=False))
        tmp.replace(self.path)

    # episodes
    def episode(self, eid: str) -> Episode:
        return Episode(**self.data["episodes"][eid])

    def put(self, ep: Episode):
        self.data["episodes"][ep.id] = asdict(ep)
        self.save()

    def episodes(self, week: str | None = None) -> list[Episode]:
        ids = self.data["weeks"].get(week, []) if week else list(self.data["episodes"])
        return [self.episode(i) for i in ids if i in self.data["episodes"]]

    # dedupe: one person + one story angle may only be published once
    @staticmethod
    def story_key(qid_or_name: str, angle: str) -> str:
        import re

        return f"{qid_or_name}::{re.sub(r'[^a-z0-9]+', '-', angle.lower()).strip('-')}"

    def is_used(self, qid_or_name: str, angle: str) -> bool:
        return self.story_key(qid_or_name, angle) in self.data["published_keys"]

    def angles_for(self, qid_or_name: str) -> list[str]:
        return [k.split("::", 1)[1] for k in self.data["published_keys"] if k.startswith(qid_or_name + "::")]

    def mark_used(self, ep: Episode):
        self.data["published_keys"][self.story_key(ep.qid or ep.person, ep.angle)] = ep.youtube_video_id or ep.id
        self.save()

    def add_month_spend(self, usd: float, month: str | None = None):
        m = month or time.strftime("%Y-%m")
        self.data["month_spend"][m] = round(self.data["month_spend"].get(m, 0.0) + usd, 4)
        self.save()

    def month_spend(self, month: str | None = None) -> float:
        return self.data["month_spend"].get(month or time.strftime("%Y-%m"), 0.0)


@contextmanager
def run_lock(root: Path, stale_after_s: int = 3 * 3600):
    """Prevents two overlapping runs (GitHub Actions also uses a concurrency group)."""
    p = Path(root) / "run.lock"
    if os.environ.get("GITHUB_ACTIONS") == "true":
        p.unlink(missing_ok=True)  # each Actions runner is fresh; the workflow concurrency group prevents overlap
    if p.exists() and time.time() - p.stat().st_mtime < stale_after_s:
        raise SystemExit(f"another run holds {p} (started {p.read_text()})")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(now())
    try:
        yield
    finally:
        p.unlink(missing_ok=True)
