"""Command line entry point:  python -m studio <command>"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from .config import ROOT


def cmd_validate(a):
    from .schema import load_and_validate

    _, rep = load_and_validate(Path(a.scenes))
    for w in rep.warnings:
        print("warning:", w)
    for e in rep.errors:
        print("error:", e)
    print("OK" if rep.ok else "INVALID")
    sys.exit(0 if rep.ok else 1)


def cmd_render(a):
    from .build import build_episode

    rep = build_episode(Path(a.scenes), preview=a.preview, revoice=a.revoice, only_scenes=a.scene, workers=a.workers)
    _print_summary(rep)


def cmd_pilot(a):
    """One command acceptance test: renders the Pele pilot with the same renderer used for full episodes."""
    from .build import build_episode

    scenes = ROOT / "episodes" / "pele-pilot" / "scenes.json"
    rep = build_episode(scenes, preview=a.preview, workers=a.workers)
    _print_summary(rep)
    if a.copy_to:
        dst = Path(a.copy_to)
        dst.mkdir(parents=True, exist_ok=True)
        ep = scenes.parent
        for f in [rep["mp4"], rep["srt"], rep["thumbnail"], ep / "build_report.json", ep / "claims.md", scenes]:
            shutil.copy(f, dst / Path(f).name)
        print("copied to", dst)


def _print_summary(rep):
    dur = sum(t["duration"] for t in rep["timeline"])
    print(f"\nMP4: {rep['mp4']}  ({dur:.1f}s)\nSRT: {rep['srt']}\nThumbnail: {rep['thumbnail']}\nCost: ${rep['cost_usd']:.4f}")
    errs = [i for i in rep["qa_issues"] if i["severity"] == "error"]
    warns = [i for i in rep["qa_issues"] if i["severity"] != "error"]
    print(f"Technical QA: {'PASSED' if not errs else 'FAILED'} ({len(errs)} errors, {len(warns)} warnings)")
    for i in rep["qa_issues"]:
        print(f"  [{i['severity']}] {i['kind']} scene={i['scene']} t={i['time']}: {i['message']}")


def cmd_schema(a):
    from .schema import export_schema

    export_schema(ROOT / "schemas" / "scenes.schema.json")
    from .render.catalog import catalog_for_prompt

    (ROOT / "schemas" / "renderer_catalog.json").write_text(json.dumps(catalog_for_prompt(), indent=1, ensure_ascii=False))
    print("schemas/ updated")


def main(argv=None):
    p = argparse.ArgumentParser(prog="studio", description="Automated faceless YouTube studio")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("pilot", help="render the Pele pilot (acceptance test)")
    s.add_argument("--preview", action="store_true", help="half resolution, fast")
    s.add_argument("--workers", type=int)
    s.add_argument("--copy-to", help="also copy outputs to this folder")
    s.set_defaults(fn=cmd_pilot)

    s = sub.add_parser("render", help="render any scenes.json")
    s.add_argument("scenes")
    s.add_argument("--preview", action="store_true")
    s.add_argument("--scene", action="append", help="force re-render of this scene id (repeatable)")
    s.add_argument("--revoice", action="append", help="re-synthesise voice for this scene id (repeatable)")
    s.add_argument("--workers", type=int)
    s.set_defaults(fn=cmd_render)

    s = sub.add_parser("validate", help="validate a scenes.json")
    s.add_argument("scenes")
    s.set_defaults(fn=cmd_validate)

    s = sub.add_parser("schema", help="export JSON schema + renderer catalog")
    s.set_defaults(fn=cmd_schema)

    _register_more(sub)
    a = p.parse_args(argv)
    a.fn(a)


def _register_more(sub):
    """Commands for the automated weekly pipeline live in studio/pipeline.py."""
    try:
        from .pipeline import register

        register(sub)
    except ImportError:
        pass
