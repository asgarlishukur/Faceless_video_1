"""Procedural, seeded backgrounds in the channel's flat poster style (palette from config/style.yaml)."""
from __future__ import annotations

import random
import math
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


def sunset_sky(horizon: int = 640) -> Image.Image:
    """Neon sunset: purple -> magenta -> orange sky, striped retro sun, palm silhouettes."""
    from .style import theme  # noqa: F401

    top, mid, low = (36, 16, 63, 255), (255, 46, 136, 255), (255, 170, 80, 255)
    a = _vgrad(top, mid, W, horizon // 2 + 40)
    b = _vgrad(mid, low, W, horizon - horizon // 2 + 40)
    im = Image.new("RGBA", (W, H), low)
    im.paste(a, (0, 0))
    im.paste(b, (0, horizon // 2))
    d = ImageDraw.Draw(im)
    rng = random.Random(7)
    for _ in range(70):  # stars in the upper sky
        x, y = rng.randint(0, W), rng.randint(0, horizon // 3)
        d.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(255, 230, 250, 200))
    # sun with horizontal cut stripes
    cx, cy, r = W * 0.5, horizon - 40, 260
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sun)
    sd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 214, 90, 255))
    for i in range(7):
        y0 = cy - 20 + i * 34
        sd.rectangle([0, y0, W, y0 + 6 + i * 3], fill=(0, 0, 0, 0))
    sun = sun.crop((0, 0, W, horizon))
    im.alpha_composite(sun, (0, 0))
    for px, sc in ((150, 1.0), (330, 0.75), (1650, 1.05), (1800, 0.8)):
        _palm(d, px, horizon + 10, sc)
    return im


def _palm(d, x, base, s):
    ink = (36, 16, 63, 255)
    pts = [(x + 6 * s * k, base - 60 * s * k - 4 * s * k * k) for k in range(8)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=ink, width=int(22 * s - i * 1.5 * s))
    tx, ty = pts[-1]
    import math
    for ang in (-160, -130, -100, -70, -40, -15, 10):
        a = math.radians(ang)
        ex, ey = tx + math.cos(a) * 190 * s, ty + math.sin(a) * 110 * s + 60 * s
        mx, my = (tx + ex) / 2, min(ty, ey) - 30 * s
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=ink, width=int(16 * s), joint="curve")


def poster(color="red", numeral=None, numeral_color="mustard") -> Image.Image:
    im = Image.new("RGBA", (W, H), P(color))
    if numeral:
        _numeral(im, str(numeral), P(numeral_color))
    return im


def stadium(time="day", crowd=True, seed=3) -> Image.Image:
    rng = random.Random(seed)
    night = time == "night"
    im = _vgrad(P("ink") if night else P("sky"), shade(P("sky_dark"), 0.6) if night else P("cream"))
    from .style import theme
    if theme().get("sunset"):
        im = sunset_sky(400)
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
    from .style import theme
    if theme().get("sunset"):
        im = sunset_sky(760)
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


def steppe(time="day", yurts=True, seed=11) -> Image.Image:
    """Mongolian steppe: big sky, blue mountains, rolling grass hills, white gers (yurts)."""
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([1460, 90, 1640, 270], fill=P("red") if ev else P("cream"))
    mtn = shade(P("sky_dark"), 0.8)
    pts = [(0, 600)]
    x = 0
    while x < W + 200:  # distant mountain ridge
        x += rng.randint(160, 280)
        pts.append((x, rng.randint(380, 520)))
        x += rng.randint(120, 220)
        pts.append((x, rng.randint(540, 600)))
    pts += [(W + 200, 640), (0, 640)]
    d.polygon(pts, fill=mtn, outline=INK, width=5)
    for k, (base, col) in enumerate(((640, P("grass_dark")), (720, P("grass")))):
        hp = [(0, H)] + [(i * 40, base + 26 * math.sin(i * 0.23 + k * 2)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=col)
        d.line(hp[1:-1], fill=INK, width=5)
    if yurts:
        for gx, s_ in ((300, 1.0), (560, 0.7), (1380, 0.85), (1640, 0.6)):
            base = 700 if s_ >= 0.85 else 680
            w, h = 220 * s_, 110 * s_
            d.rectangle([gx - w / 2, base - h, gx + w / 2, base], fill=P("white"), outline=INK, width=5)
            d.line([(gx - w / 2, base - h * 0.55), (gx + w / 2, base - h * 0.55)], fill=P("red"), width=int(8 * s_) + 2)
            d.chord([gx - w / 2 - 14 * s_, base - h - 90 * s_, gx + w / 2 + 14 * s_, base - h + 40 * s_], 180, 360, fill=P("cream"), outline=INK, width=5)
            d.ellipse([gx - 18 * s_, base - h - 62 * s_, gx + 18 * s_, base - h - 40 * s_], fill=P("red_dark"), outline=INK, width=3)
            d.rectangle([gx - 22 * s_, base - 70 * s_, gx + 22 * s_, base], fill=P("red"), outline=INK, width=4)
    for _ in range(90):  # grass tufts
        px, py = rng.randint(0, W), rng.randint(760, H)
        d.line([(px, py), (px - 6, py - 14)], fill=P("grass_dark"), width=3)
        d.line([(px, py), (px + 6, py - 14)], fill=P("grass_dark"), width=3)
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
    elif kind == "steppe":
        im = steppe(p.get("time", "day"), p.get("yurts", True))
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
