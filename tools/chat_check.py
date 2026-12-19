"""Free checks for an episode written in the chat (owner 2026-12-19: no Claude API; the chat writes episodes/<dir>/).

  python tools/chat_check.py episodes/<dir>            # validate scenes.json against the renderer schema + catalog
  python tools/chat_check.py episodes/<dir> --sheet out.jpg   # also draw every cast look (era costumes) on one sheet

Runs locally (no keys, no network, no cost). Exit 1 when scenes.json is invalid.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.schema import validate  # noqa: E402


def cast_sheet(doc: dict, out: Path, cols: int = 5):
    from PIL import Image, ImageDraw

    from studio.render.characters import sprite
    from studio.render.draw import font

    cast = doc.get("cast") or {}
    tiles = []
    for cid, c in cast.items():
        im = sprite(c.get("look", {}), pose="stand", expression="happy")
        im.thumbnail((330, 560))
        tiles.append((c.get("name") or cid, im))
    if not tiles:
        return
    W, H = 360, 640
    rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (W * min(cols, len(tiles)), H * rows), (241, 233, 214))
    d = ImageDraw.Draw(sheet)
    f = font("body", 26)
    for i, (name, im) in enumerate(tiles):
        x, y = (i % cols) * W, (i // cols) * H
        sheet.paste(im, (x + (W - im.width) // 2, y + 570 - im.height), im)
        d.text((x + W // 2, y + 600), name[:26], fill=(43, 33, 53), font=f, anchor="mm")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, quality=90)
    print(f"cast sheet: {out} ({len(tiles)} looks)")


def main():
    src = Path(sys.argv[1])
    doc = json.loads((src / "scenes.json").read_text())
    info = json.loads((src / "episode.json").read_text()) if (src / "episode.json").exists() else {}
    rep = validate(doc)
    words = sum(len(s["narration"]["text"].split()) for s in doc["scenes"])
    print(f"{info.get('person', src.name)}: {len(doc['scenes'])} scenes, {words} words (~{words / 150:.1f} min), "
          f"{len(doc.get('cast', {}))} cast looks")
    if "--sheet" in sys.argv:
        cast_sheet(doc, Path(sys.argv[sys.argv.index("--sheet") + 1]))
    if not rep.ok:
        print("INVALID:\n  " + "\n  ".join(rep.errors[:60]))
        raise SystemExit(1)
    print("OK: scenes.json is valid")


if __name__ == "__main__":
    main()
