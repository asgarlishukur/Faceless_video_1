"""1280x720 thumbnail: poster background + giant numeral + hero character + 2–4 word hook."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .render.backgrounds import poster
from .render.characters import sprite
from .render.draw import INK, font
from .render.style import P, cel_shade, set_palette_override


def make_thumbnail(doc: dict, out: Path, text: str | None = None, numeral: str | None = None, hero: str | None = None):
    set_palette_override(doc.get("palette"), doc.get("theme"))
    th = doc.get("thumbnail", {})
    text = text or th.get("text") or doc.get("title", "")
    numeral = numeral or th.get("numeral")
    if numeral and len(str(numeral)) > 4:  # a giant word gets cut off by the frame; only short numbers/years work
        numeral = None
    hero = hero or th.get("hero") or next(iter(doc["cast"]))
    im = poster(th.get("color", "red"), numeral, th.get("numeral_color", "mustard")).convert("RGBA")
    look = doc["cast"][hero]["look"]
    s = cel_shade(sprite(look, th.get("pose", "cheer"), "happy", 0, False, "left"))
    k = 1000 / s.height
    s = s.resize((int(s.width * k), int(s.height * k)), Image.LANCZOS)
    im.alpha_composite(s, (1920 - s.width - 120, 1080 - s.height + 120))
    d = ImageDraw.Draw(im)
    from .text_norm import upper_az

    words = upper_az(text).split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) > 11 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    f = font("display", 170 if len(lines) <= 2 else 130)
    y = 140
    for ln in lines[:3]:
        bw = f.getbbox(ln)[2]
        d.rounded_rectangle([80, y - 10, 80 + bw + 60, y + 190], radius=24, fill=P("cream"), outline=INK, width=10)
        d.text((110, y + 90), ln, font=f, fill=P("ink"), anchor="lm")
        y += 220
    from .render.style import theme

    if theme().get("paper"):
        from .render.engine import paper_finish

        im = paper_finish(im, float(theme().get("desaturate", 0)))
    im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    return out
