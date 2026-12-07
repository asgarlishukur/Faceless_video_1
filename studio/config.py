from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def channel() -> dict:
    p = Path(os.environ.get("STUDIO_CONFIG", ROOT / "config" / "channel.yaml"))
    cfg = yaml.safe_load(p.read_text())
    if os.environ.get("STUDIO_MODE") in ("test", "production"):
        cfg["mode"] = os.environ["STUDIO_MODE"]
    if os.environ.get("STUDIO_PROFANITY") in ("none", "mild", "medium", "strong"):  # one-off episode override
        cfg["tone"]["profanity"] = os.environ["STUDIO_PROFANITY"]
        if os.environ.get("STUDIO_PROFANITY_MAX"):
            cfg["tone"]["profanity_max_per_episode"] = int(os.environ["STUDIO_PROFANITY_MAX"])
    if os.environ.get("STUDIO_MUST_USE"):  # one-off: owner's words that must appear in this episode's script
        cfg["tone"]["must_use_words"] = [w.strip() for w in os.environ["STUDIO_MUST_USE"].split(",") if w.strip()]
    if os.environ.get("S3_BUCKET"):
        cfg["storage"]["backend"] = "s3"
    return cfg


def lexicon(lang: str) -> dict:
    p = ROOT / "config" / f"lexicon.{lang}.yaml"
    return (yaml.safe_load(p.read_text()) or {}) if p.exists() else {}


def data_root() -> Path:
    return ROOT / channel()["storage"].get("local_root", "data")
