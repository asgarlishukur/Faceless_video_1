"""Free checks for an episode written in the chat (owner 2026-12-19: no Claude API; the chat writes episodes/<dir>/).

  python tools/chat_check.py episodes/<dir>            # validate scenes.json against the renderer schema + catalog
  python tools/chat_check.py episodes/<dir> --sheet out.jpg   # also draw every cast look (era costumes) on one sheet
  python tools/chat_check.py episodes/<dir> --stills out.jpg [scene ids]   # 3D: two frames of every scene (or of these scenes)

Runs locally (no keys, no network, no cost). Exit 1 when scenes.json is invalid.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import config  # noqa: E402
from studio.render import three_d  # noqa: E402
from studio.schema import validate  # noqa: E402

# written before the 3D style existed: no "style" in scenes.json means 2D for them
OLD_2D = {"baldwin-iv", "che-guevara", "churchill", "cleopatra", "einstein", "enver-pasha", "gazi-osman-pasha", "koroglu", "maradona",
          "neon-sample", "pele-full", "pele-pilot", "shah-ismail", "tesla", "tyson", "uzun-hasan"}


def cast_sheet(doc: dict, out: Path, cols: int = 5):
    from PIL import Image, ImageDraw

    from studio.render.characters import sprite
    from studio.render.draw import font

    if three_d.is_3d(doc):
        three_d.cast_sheet(doc, out)
        print(f"cast sheet: {out} ({len(doc['cast'])} looks, 3D)")
        return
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


def scene_stills(doc: dict, out: Path, only: list[str]):
    """3D only: two frames of every scene (or of the listed scene ids) with estimated word times, joined into one picture."""
    from concurrent.futures import ThreadPoolExecutor

    from PIL import Image

    from studio.render.engine import SceneTiming
    from studio.text_norm import tokenize

    if not three_d.is_3d(doc):
        raise SystemExit("--stills is for 3D episodes")

    def one(sc):
        toks = tokenize(sc["narration"]["text"])
        words = [{"text": t.text, "start": 0.35 + i * 0.42, "end": 0.7 + i * 0.42} for i, t in enumerate(toks)]
        dur = 0.35 + len(toks) * 0.42 + 0.4
        folder = out.parent / f"{out.stem}-stills" / sc["id"]
        return three_d.stills(doc, sc, SceneTiming(duration=dur, words=words), [dur * 0.45, dur * 0.9], folder, 1 / 3)

    todo = [s for s in doc["scenes"] if not only or s["id"] in only]
    with ThreadPoolExecutor(3) as ex:
        shots = [Image.open(p) for pair in ex.map(one, todo) for p in pair]
    w, h, cols = *shots[0].size, 4
    sheet = Image.new("RGB", (w * cols, h * ((len(shots) + cols - 1) // cols)))
    for i, im in enumerate(shots):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(out, quality=88)
    print(f"stills: {out} ({len(todo)} scenes)")


def main():
    src = Path(sys.argv[1])
    doc = json.loads((src / "scenes.json").read_text())
    info = json.loads((src / "episode.json").read_text()) if (src / "episode.json").exists() else {}
    rep = validate(doc)
    words = sum(len(s["narration"]["text"].split()) for s in doc["scenes"])
    print(f"{info.get('person', src.name)}: {len(doc['scenes'])} scenes, {words} words (~{words / 150:.1f} min), "
          f"{len(doc.get('cast', {}))} cast looks, style {doc.get('style', '2d')}")
    if "style" not in doc and src.resolve().name not in OLD_2D:
        want = config.channel()["render"].get("style", "3d")
        rep.errors.append(f'no "style" in scenes.json: the channel style is "{want}", add "style": "{want}" at the top level')
    if rep.ok and "--stills" in sys.argv:
        scene_stills(doc, Path(sys.argv[sys.argv.index("--stills") + 1]), sys.argv[sys.argv.index("--stills") + 2:])
    if rep.ok and "--sheet" in sys.argv:
        cast_sheet(doc, Path(sys.argv[sys.argv.index("--sheet") + 1]))
    if not rep.ok:
        print("INVALID:\n  " + "\n  ".join(rep.errors[:60]))
        raise SystemExit(1)
    print("OK: scenes.json is valid")


if __name__ == "__main__":
    main()
