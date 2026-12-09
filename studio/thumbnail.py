"""1280x720 thumbnail: poster background + giant numeral + hero character + 2–4 word hook."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from .render.backgrounds import poster
from .render.characters import sprite
from .render.draw import INK, font
from .render.style import P, cel_shade, set_palette_override


# Bold colour schemes for the "burst" thumbnail; the episode id picks one so thumbnails never look the same.
SCHEMES = [
    {"ray_a": (233, 51, 109), "ray_b": (158, 24, 84), "text_a": (255, 214, 64), "text_b": (240, 150, 30), "tag": (20, 20, 28)},   # hot pink
    {"ray_a": (35, 170, 220), "ray_b": (18, 92, 160), "text_a": (255, 230, 70), "text_b": (255, 160, 40), "tag": (200, 30, 50)},  # electric blue
    {"ray_a": (255, 196, 30), "ray_b": (240, 120, 20), "text_a": (255, 255, 255), "text_b": (210, 225, 240), "tag": (30, 20, 40)}, # sun orange
    {"ray_a": (60, 200, 120), "ray_b": (20, 120, 80), "text_a": (255, 236, 90), "text_b": (255, 170, 40), "tag": (25, 25, 35)},   # money green
    {"ray_a": (150, 70, 220), "ray_b": (80, 30, 150), "text_a": (255, 225, 80), "text_b": (255, 120, 170), "tag": (15, 15, 25)},  # purple
]


def _burst(doc: dict, out: Path, text: str, numeral: str | None, hero: str):
    """Loud YouTube-style thumbnail: sunburst rays, giant two-tone tilted words, big sticker-outlined hero, year ribbon."""
    import hashlib
    import math

    from PIL import ImageChops, ImageFilter

    from .text_norm import upper_az

    W2, H2 = 1920, 1080
    sc = SCHEMES[int(hashlib.md5(doc["episode_id"].encode()).hexdigest(), 16) % len(SCHEMES)]
    im = Image.new("RGBA", (W2, H2), sc["ray_b"] + (255,))
    d = ImageDraw.Draw(im)
    cx, cy, n = 1380, 560, 28
    for i in range(n):
        if i % 2:
            continue
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d.polygon([(cx, cy), (cx + 3000 * math.cos(a0), cy + 3000 * math.sin(a0)), (cx + 3000 * math.cos(a1), cy + 3000 * math.sin(a1))],
                  fill=sc["ray_a"] + (255,))
    glow = Image.new("L", (W2, H2), 0)
    ImageDraw.Draw(glow).ellipse([cx - 520, cy - 520, cx + 520, cy + 520], fill=150)
    im.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W2, H2), 255)] * 3, glow.filter(ImageFilter.GaussianBlur(160)))))
    # hero: big, white sticker outline + hard shadow
    look = doc["cast"][hero]["look"]
    s = cel_shade(sprite(look, "point", "surprised", 2, False, "left"))
    k = 1150 / s.height
    s = s.resize((int(s.width * k), int(s.height * k)), Image.LANCZOS)
    a = s.getchannel("A").filter(ImageFilter.MaxFilter(31))
    sticker = Image.new("RGBA", s.size, (255, 255, 255, 0))
    sticker.putalpha(a)
    shadow = Image.new("RGBA", s.size, (0, 0, 0, 0))
    shadow.putalpha(a.point(lambda v: v * 0.55))
    x0, y0 = W2 - s.width - 40, H2 - s.height + 260
    im.alpha_composite(shadow, (x0 + 22, y0 + 22))
    im.alpha_composite(sticker, (x0, y0))
    im.alpha_composite(s, (x0, y0))
    # words: up to 3 lines, giant, two-tone fill, thick black outline, tilted
    words = upper_az(text).split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) > 9 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    lines = lines[:3]
    size = 230 if len(lines) <= 2 else 180
    layer = Image.new("RGBA", (1300, 1000), (0, 0, 0, 0))
    y = 40
    for ln in lines:
        f = font("display", size)
        while f.getbbox(ln, stroke_width=22)[2] > 1240 and size > 90:
            size -= 10
            f = font("display", size)
        l, t, r, b = f.getbbox(ln, stroke_width=22)
        ld = ImageDraw.Draw(layer)
        ld.text((40 + 14, y + 16), ln, font=f, fill=(0, 0, 0, 255), stroke_width=22, stroke_fill=(0, 0, 0, 255))
        ld.text((40, y), ln, font=f, fill=(0, 0, 0, 255), stroke_width=22, stroke_fill=(0, 0, 0, 255))
        mask = Image.new("L", layer.size, 0)
        ImageDraw.Draw(mask).text((40, y), ln, font=f, fill=255)
        fill = Image.new("RGBA", layer.size, sc["text_b"] + (255,))
        ImageDraw.Draw(fill).rectangle([0, 0, layer.width, y + (b - t) * 0.55], fill=sc["text_a"] + (255,))
        fill.putalpha(ImageChops.multiply(fill.getchannel("A"), mask))
        layer.alpha_composite(fill)
        y += (b - t) + 10
    layer = layer.rotate(5, resample=Image.BICUBIC, expand=True)
    im.alpha_composite(layer, (30, 60))
    if numeral:
        f = font("display", 110)
        tw = f.getbbox(str(numeral))[2]
        rib = Image.new("RGBA", (tw + 110, 170), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rib)
        rd.rounded_rectangle([6, 6, tw + 104, 164], radius=26, fill=sc["tag"] + (255,), outline=(255, 255, 255, 255), width=8)
        rd.text((55, 85), str(numeral), font=f, fill=(255, 255, 255, 255), anchor="lm")
        rib = rib.rotate(-6, resample=Image.BICUBIC, expand=True)
        im.alpha_composite(rib, (90, H2 - rib.height - 70))
    from .render.style import theme

    if theme().get("paper"):
        from .render.engine import paper_finish

        im = paper_finish(im, 0.0)
    im.convert("RGB").resize((1280, 720), Image.LANCZOS).save(out, quality=92)
    return out


def make_thumbnail(doc: dict, out: Path, text: str | None = None, numeral: str | None = None, hero: str | None = None,
                   style: str = "burst"):
    set_palette_override(doc.get("palette"), doc.get("theme"))
    if style == "burst":  # owner 2026-12-09: thumbnails must be loud and different every time, not monotone
        th = doc.get("thumbnail", {})
        num = numeral or th.get("numeral")
        return _burst(doc, out, text or th.get("text") or doc.get("title", ""), num if num and len(str(num)) <= 6 else None,
                      hero or th.get("hero") or next(iter(doc["cast"])))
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
