"""Cost ledger + budget guard. Every paid call records an estimate (and actual usage when the API returns it)."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import yaml

from .render.draw import ROOT


class BudgetExceeded(RuntimeError):
    pass


def pricing() -> dict:
    return yaml.safe_load((ROOT / "config" / "pricing.yaml").read_text())


@dataclass
class CostLedger:
    path: Path
    episode_id: str
    episode_limit_usd: float = 3.0
    month_spent_usd: float = 0.0
    month_limit_usd: float = 30.0

    def _entries(self) -> list[dict]:
        return json.loads(self.path.read_text()) if self.path.exists() else []

    def total(self) -> float:
        return round(sum(e["usd"] for e in self._entries()), 4)

    def add(self, kind: str, usd: float, detail: dict, estimated: bool = True):
        e = self._entries()
        e.append({"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "episode": self.episode_id, "kind": kind,
                  "usd": round(usd, 5), "estimated": estimated, **detail})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(e, indent=1, ensure_ascii=False))

    def check(self, next_usd: float = 0.0, what: str = ""):
        if self.total() + next_usd > self.episode_limit_usd:
            raise BudgetExceeded(f"episode budget {self.episode_limit_usd}$ would be exceeded by {what} ({self.total()}$ + {next_usd:.3f}$)")
        if self.month_spent_usd + self.total() + next_usd > self.month_limit_usd:
            raise BudgetExceeded(f"monthly budget {self.month_limit_usd}$ would be exceeded by {what}")

    # helpers ---------------------------------------------------------------
    def record_tts(self, engine: str, chars: int, scene_id: str = ""):
        price = pricing()["tts"].get(engine, {}).get("usd_per_1m_chars", 0.0)
        self.add("tts", chars / 1e6 * price, {"engine": engine, "chars": chars, "scene": scene_id})

    def record_llm(self, model: str, input_tokens: int, output_tokens: int, purpose: str, cached_input_tokens: int = 0):
        p = pricing()["llm"].get(model) or pricing()["llm"]["default"]
        usd = (input_tokens * p["input_per_1m"] + output_tokens * p["output_per_1m"] + cached_input_tokens * p.get("cache_read_per_1m", 0)) / 1e6
        self.add("llm", usd, {"model": model, "in": input_tokens, "out": output_tokens, "cached": cached_input_tokens, "purpose": purpose}, estimated=False)

    def record_image(self, provider: str, n: int, purpose: str):
        p = pricing()["image"].get(provider, {}).get("usd_per_image", 0.0)
        self.add("image", n * p, {"provider": provider, "n": n, "purpose": purpose})

    def record_video_qa(self, model: str, seconds: float, output_tokens: int):
        p = pricing()["video_qa"].get(model) or pricing()["video_qa"]["default"]
        tokens = seconds * p["tokens_per_second"]
        usd = (tokens * p["input_per_1m"] + output_tokens * p["output_per_1m"]) / 1e6
        self.add("video_qa", usd, {"model": model, "seconds": seconds, "input_tokens_est": int(tokens), "out": output_tokens})

    def record_render(self, minutes: float, runner: str = "github_actions"):
        p = pricing()["compute"].get(runner, {}).get("usd_per_minute", 0.0)
        self.add("render", minutes * p, {"runner": runner, "minutes": round(minutes, 2)})
