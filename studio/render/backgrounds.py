"""Procedural, seeded backgrounds in the channel's flat poster style (palette from config/style.yaml)."""
from __future__ import annotations

import random
from functools import lru_cache

from PIL import Image, ImageDraw

from .draw import H, INK, W, font, paper_texture, shade
from .style import P, style


def _vgrad(top, bottom, w=W, h=H) -> Image.Image:
    g = Image.linear_gradient("L").resize((w, h))
    return Image.composite(Image.new("RGBA", (w, h), bottom), Image.new("RGBA", (w, h), top), g)


def _numeral(im: Image.Image, text: str, fill, x=None, y=None, size=900):
    """Giant graphic numeral behind the action (poster look)."""
    d = ImageDraw.Draw(im)
    f = font("display", size)
    d.text((x if x is not None else W / 2, y if y is not None else H * 0.52), text, font=f, fill=fill, anchor="mm")


def poster(color="red", numeral=None, numeral_color="mustard") -> Image.Image:
    im = Image.new("RGBA", (W, H), P(color))
    if numeral:
        _numeral(im, str(numeral), P(numeral_color))
    return im


def stadium(time="day", crowd=True, seed=3) -> Image.Image:
    rng = random.Random(seed)
    night = time == "night"
    im = _vgrad(P("ink") if night else P("sky"), shade(P("sky_dark"), 0.6) if night else P("cream"))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 280), (W, 250), (W, 610), (0, 640)], fill=P("red"))
    d.rectangle([0, 600, W, 650], fill=P("red_dark"))
    if crowd:
        cols = [P("cream"), P("mustard"), P("sky"), P("white"), P("red_dark"), P("mustard_dark")]
        for row in range(8):
            y = 310 + row * 36
            for i in range(0, W + 40, 34):
                x = i + (row % 2) * 17 + rng.randint(-3, 3)
                yy = y - (x / W) * 28
                c = shade(rng.choice(cols), 0.75 if night else 1.0)
                d.ellipse([x - 11, yy - 11, x + 11, yy + 11], fill=c)
                d.rounded_rectangle([x - 13, yy + 6, x + 13, yy + 24], radius=6, fill=shade(c, 0.8))
    d.line([(0, 282), (W, 252)], fill=INK, width=6)
    for x in (170, W - 170):
        d.rectangle([x - 8, 50, x + 8, 270], fill=INK)
        d.rounded_rectangle([x - 72, 26, x + 72, 86], radius=10, fill=P("cream"), outline=INK, width=6)
        for k in range(4):
            d.ellipse([x - 60 + k * 31, 38, x - 36 + k * 31, 74], fill=P("mustard"))
    for k in range(8):
        y0 = 650 + k * 54
        d.rectangle([0, y0, W, y0 + 54], fill=P("grass") if k % 2 == 0 else P("grass_dark"))
    d.line([(0, 650), (W, 650)], fill=INK, width=6)
    L = (255, 255, 255, 210)
    d.line([(0, 705), (W, 705)], fill=L, width=6)
    d.ellipse([W / 2 - 380, 770, W / 2 + 380, 1130], outline=L, width=6)
    d.line([(W / 2, 705), (W / 2, H)], fill=L, width=6)
    return im


def home_interior(mood="warm") -> Image.Image:
    wall = P("mustard") if mood == "warm" else P("sky_dark")
    im = _vgrad(wall, shade(wall, 0.9))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 770, W, H], fill=P("brown"))
    for x in range(0, W + 200, 170):
        d.line([(x, 770), (x - 90, H)], fill=shade(P("brown"), 0.8), width=5)
    d.line([(0, 770), (W, 770)], fill=INK, width=6)
    d.rounded_rectangle([1250, 170, 1650, 520], radius=10, fill=P("sky") if mood == "warm" else P("ink"), outline=INK, width=8)
    d.line([(1450, 170), (1450, 520)], fill=INK, width=8)
    d.line([(1250, 345), (1650, 345)], fill=INK, width=8)
    for xs in ((1220, 1320, 1295, 1215), (1680, 1580, 1605, 1685)):
        d.polygon([(xs[0], 150), (xs[1], 150), (xs[2], 570), (xs[3], 570)], fill=P("red"), outline=INK, width=6)
    d.rounded_rectangle([300, 210, 560, 420], radius=8, fill=P("cream"), outline=INK, width=8)
    d.ellipse([385, 270, 475, 360], fill=P("red"), outline=INK, width=6)
    d.rounded_rectangle([760, 600, 1160, 642], radius=10, fill=P("red_dark"), outline=INK, width=6)
    for x in (800, 1120):
        d.rectangle([x - 11, 642, x + 11, 800], fill=shade(P("red_dark"), 0.8), outline=INK, width=5)
    return im


def street(time="day", road="dirt", seed=5) -> Image.Image:
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([1500, 90, 1680, 270], fill=P("cream") if not ev else P("red"))
    cols = [P("cream"), P("red"), P("mustard"), P("sky_dark"), P("cream_dark")]
    x = -40
    while x < W:
        w, h = rng.randint(230, 340), rng.randint(260, 380)
        c = rng.choice(cols)
        top = 730 - h
        d.rectangle([x, top, x + w, 730], fill=c, outline=INK, width=6)
        d.rectangle([x + w * 0.7, top, x + w, 730], fill=shade(c, 0.86))
        d.rectangle([x, top, x + w, 730], outline=INK, width=6)
        d.polygon([(x - 20, top), (x + w / 2, top - 90), (x + w + 20, top)], fill=P("red_dark"), outline=INK, width=6)
        d.rounded_rectangle([x + w * 0.38, 730 - 150, x + w * 0.62, 730], radius=6, fill=P("brown"), outline=INK, width=5)
        d.rectangle([x + 30, top + 50, x + 90, top + 110], fill=P("mustard") if ev else P("sky"), outline=INK, width=5)
        x += w + rng.randint(10, 40)
    road_c = P("cream_dark") if road == "dirt" else shade(P("sky_dark"), 0.7)
    d.rectangle([0, 730, W, H], fill=road_c)
    d.line([(0, 730), (W, 730)], fill=INK, width=6)
    for _ in range(70):
        px, py = rng.randint(0, W), rng.randint(750, H)
        d.ellipse([px - 5, py - 2, px + 5, py + 2], fill=shade(road_c, 0.85))
    return im


def pitch_topdown() -> Image.Image:
    im = Image.new("RGBA", (W, H), P("grass"))
    d = ImageDraw.Draw(im)
    for k in range(12):
        if k % 2:
            d.rectangle([k * 160, 0, k * 160 + 160, H], fill=P("grass_dark"))
    L = (255, 255, 255, 230)
    m = 70
    d.rectangle([m, m, W - m, H - m], outline=L, width=6)
    d.line([(W / 2, m), (W / 2, H - m)], fill=L, width=6)
    d.ellipse([W / 2 - 150, H / 2 - 150, W / 2 + 150, H / 2 + 150], outline=L, width=6)
    for side in (0, 1):
        x0 = m if side == 0 else W - m - 260
        d.rectangle([x0, H / 2 - 300, x0 + 260, H / 2 + 300], outline=L, width=6)
        x1 = m if side == 0 else W - m - 90
        d.rectangle([x1, H / 2 - 130, x1 + 90, H / 2 + 130], outline=L, width=6)
    return im


def paper(c="cream") -> Image.Image:
    col = P(c) if not str(c).startswith("#") else c
    from .draw import hex2rgba
    col = hex2rgba(col) if isinstance(col, str) else col
    return _vgrad(col, shade(col, 0.93))


@lru_cache(maxsize=16)
def _bg(kind: str, key: tuple) -> Image.Image:
    p = dict(key)
    if kind == "stadium":
        im = stadium(p.get("time", "day"), p.get("crowd", True))
    elif kind == "home_interior":
        im = home_interior(p.get("mood", "warm"))
    elif kind == "street":
        im = street(p.get("time", "day"), p.get("road", "dirt"))
    elif kind == "pitch_topdown":
        im = pitch_topdown()
    elif kind == "map":
        im = paper("sky")
    elif kind == "poster":
        im = poster(p.get("color", "red"), p.get("numeral"), p.get("numeral_color", "mustard"))
    else:
        im = paper(p.get("color", "cream"))
    im = im.convert("RGBA")
    if p.get("numeral") and kind != "poster":
        layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
        _numeral(layer, str(p["numeral"]), P(p.get("numeral_color", "cream"), 150), y=H * 0.40, size=700)
        im.alpha_composite(layer)
    if style().get("grain", True):
        im.alpha_composite(_grain())
    return im


@lru_cache(maxsize=1)
def _grain() -> Image.Image:
    return paper_texture(W, H)


def background(spec: dict) -> Image.Image:
    return _bg(spec["type"], tuple(sorted((spec.get("params") or {}).items())))
