"""QA loop: technical QA + (optional) Gemini review -> Claude patches only the failing scenes -> re-render -> re-check.

Stops when QA passes, or when max rounds / budget is reached (then the caller switches to a backup episode).
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import llm
from ..build import build_episode
from ..costs import BudgetExceeded, CostLedger
from . import video_review


def _checkpoint(scenes_path: Path, report: dict):
    """Remember that this exact video passed QA, so a re-run neither re-renders nor re-reviews it."""
    try:
        (scenes_path.parent / "build_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
    except Exception:
        pass


def qa_loop(scenes_path: Path, cfg: dict, ledger: CostLedger, log=print) -> dict:
    rounds = cfg["video_qa"].get("max_fix_rounds", 2)
    report = build_episode(scenes_path, log=log)
    if report.get("qa_passed") and report.get("qa_round") is not None:
        log("   QA already passed for this video earlier: skipping")
        return report
    for rnd in range(rounds + 1):
        doc = json.loads(scenes_path.read_text())
        issues = [i for i in report["qa_issues"] if i["severity"] == "error"]
        ai = None
        if video_review.available(cfg):
            try:
                ai = video_review.review(Path(report["mp4"]), doc, report, cfg["video_qa"].get("model", "gemini-3.5-flash-lite"), ledger)
                (scenes_path.parent / f"ai_review_{rnd}.json").write_text(json.dumps(ai, ensure_ascii=False, indent=1))
                issues += [i for i in ai.get("issues", []) if i.get("severity") == "error"]
            except BudgetExceeded as e:  # optional AI review: never throw away a finished video over its cost
                log(f"   video review skipped (budget): {e}")
            except Exception as e:  # QA provider outage must not block the channel; technical QA still applies
                log(f"   video review unavailable: {e}")
        report["ai_review"] = ai
        report["qa_round"] = rnd
        if not issues:
            report["qa_passed"] = True
            _checkpoint(scenes_path, report)
            return report
        log(f"   QA round {rnd}: {len(issues)} blocking issue(s)")
        for i in issues[:6]:
            log(f"     - {i.get('kind', i.get('type', '?'))} {i.get('scene') or ''} {i.get('time') or ''}: {str(i.get('msg', i.get('message', i)))[:200]}")
        if rnd == rounds or not llm.available():
            report["qa_passed"] = False
            report["blocking_issues"] = issues
            return report
        fixed = __import__("studio.writer", fromlist=["fix_scenes"]).fix_scenes(doc, issues, cfg, ledger)
        changed = [s["id"] for s, o in zip(fixed["scenes"], doc["scenes"]) if s != o]
        revoice = [s["id"] for s, o in zip(fixed["scenes"], doc["scenes"]) if s["narration"] != o["narration"]]
        # a lexicon change alters the spoken text of affected scenes only -> their voice cache key changes automatically
        scenes_path.write_text(json.dumps(fixed, ensure_ascii=False, indent=2))
        log(f"   re-rendering {changed}")
        report = build_episode(scenes_path, revoice=revoice, log=log)
    return report
