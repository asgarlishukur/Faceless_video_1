"""Procedural, seeded backgrounds in the channel's flat poster style (palette from config/style.yaml)."""
from __future__ import annotations

import random
import math
from functools import lru_cache

from PIL import Image, ImageDraw

from . import tesla
from .draw import H, INK, W, color, font, paper_texture, shade
from .plevna import plevna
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
    # framed landscape (was a red disc on white: looked like Japan's flag)
    d.rectangle([308, 218, 552, 412], fill=P("sky"))
    d.ellipse([480, 236, 528, 284], fill=P("mustard"), outline=INK, width=4)
    d.polygon([(308, 412), (308, 370), (385, 280), (440, 345), (475, 310), (552, 385), (552, 412)], fill=P("grass"), outline=INK)
    d.rounded_rectangle([300, 210, 560, 420], radius=8, outline=INK, width=8)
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


def _palm_tree(d, x, base, s, trunk, leaf):
    """Flat date palm (daytime, coloured; _palm is the neon silhouette)."""
    pts = [(x + 5 * s * k, base - 52 * s * k - 3 * s * k * k) for k in range(8)]
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=INK, width=int(26 * s - i * 1.5 * s))
        d.line([pts[i], pts[i + 1]], fill=trunk, width=int(18 * s - i * 1.5 * s))
    tx, ty = pts[-1]
    for ang in (-165, -135, -105, -75, -45, -15, 12):
        a = math.radians(ang)
        ex, ey = tx + math.cos(a) * 170 * s, ty + math.sin(a) * 95 * s + 55 * s
        mx, my = (tx + ex) / 2, min(ty, ey) - 28 * s
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=INK, width=int(22 * s), joint="curve")
        d.line([(tx, ty), (mx, my), (ex, ey)], fill=leaf, width=int(13 * s), joint="curve")


def egypt(time="day", seed=21) -> Image.Image:
    """Ancient Egypt: desert dunes, three pyramids, the Nile with a reed boat, date palms."""
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([1480, 80, 1660, 260], fill=P("red") if ev else P("cream"))
    sand, sand_d = P("mustard"), P("mustard_dark")
    for px, w, h in ((560, 520, 330), (980, 420, 260), (1290, 300, 180)):  # pyramids (lit face + shadow face)
        base = 640
        d.polygon([(px - w / 2, base), (px, base - h), (px + w / 2, base)], fill=shade(sand, 1.04), outline=INK, width=6)
        d.polygon([(px, base - h), (px + w / 2, base), (px + w * 0.1, base)], fill=shade(sand_d, 0.92), outline=INK, width=6)
        for k in range(1, 6):
            y = base - h * k / 6
            hw = w / 2 * (1 - k / 6)
            d.line([(px - hw, y), (px + hw * 0.2, y)], fill=shade(sand, 0.9), width=3)
    dune = [(0, 690)] + [(i * 40, 640 + 30 * math.sin(i * 0.17 + 1)) for i in range(W // 40 + 2)] + [(W, 690)]
    d.polygon(dune + [(W, 760), (0, 760)], fill=shade(sand, 1.08))
    d.line(dune[1:-1], fill=INK, width=5)
    river = [(0, 770), (W, 740), (W, 860), (0, 890)]  # the Nile
    d.polygon(river, fill=P("sky_dark"), outline=INK, width=5)
    for _ in range(14):
        x, y = rng.randint(40, W - 80), rng.randint(780, 860)
        d.line([(x, y), (x + 50, y - 2)], fill=shade(P("sky"), 1.1), width=4)
    bx, by = 1360, 800  # papyrus reed boat with a sail
    d.chord([bx - 140, by - 50, bx + 140, by + 40], 0, 180, fill=P("brown"), outline=INK, width=5)
    d.line([(bx, by - 5), (bx, by - 170)], fill=INK, width=7)
    d.polygon([(bx + 6, by - 165), (bx + 6, by - 30), (bx + 110, by - 40)], fill=P("cream"), outline=INK, width=5)
    d.rectangle([0, 885, W, H], fill=shade(sand, 1.02))
    d.line([(0, 888), (W, 858)], fill=INK, width=5)
    for x, sc in ((120, 1.1), (300, 0.8), (1700, 1.05), (1840, 0.75)):
        _palm_tree(d, x, 900, sc, P("brown"), P("grass_dark"))
    for _ in range(60):
        px, py = rng.randint(0, W), rng.randint(900, H)
        d.ellipse([px - 6, py - 2, px + 6, py + 2], fill=shade(sand, 0.88))
    return im


def palace(style_="egypt", time="day", seed=23) -> Image.Image:
    """Palace hall. egypt: painted lotus columns, hieroglyph frieze, torches. rome: white marble columns, red curtain, laurel frieze."""
    rng = random.Random(seed)
    rome = style_ == "rome"
    wall = P("cream") if rome else shade(P("mustard"), 1.05)
    im = _vgrad(wall, shade(wall, 0.9))
    d = ImageDraw.Draw(im)
    if rome:
        d.rectangle([0, 0, W, 120], fill=P("red_dark"))
        for x in range(0, W, 120):
            d.chord([x, 60, x + 120, 200], 0, 180, fill=P("red"), outline=INK, width=4)
    else:  # hieroglyph frieze band
        d.rectangle([0, 60, W, 170], fill=P("sky_dark"), outline=INK, width=6)
        for x in range(30, W, 70):
            k = rng.randint(0, 3)
            c = P("cream")
            if k == 0:
                d.ellipse([x, 90, x + 40, 130], outline=c, width=6)  # sun
            elif k == 1:
                d.polygon([(x, 140), (x + 20, 85), (x + 40, 140)], outline=c, width=6)  # pyramid
            elif k == 2:
                d.line([(x + 20, 85), (x + 20, 145)], fill=c, width=7)  # reed
                d.ellipse([x + 8, 80, x + 32, 100], fill=c)
            else:
                d.arc([x, 85, x + 40, 145], 200, 520, fill=c, width=6)  # eye / snake curl
                d.ellipse([x + 15, 108, x + 25, 118], fill=c)
    floor_y = 800
    for cx in (140, 560, 1360, 1780):  # columns
        w = 130
        col = P("white") if rome else P("cream")
        d.rectangle([cx - w / 2, 200, cx + w / 2, floor_y], fill=col, outline=INK, width=6)
        if rome:
            for k in range(1, 4):
                x = cx - w / 2 + w * k / 4
                d.line([(x, 230), (x, floor_y - 20)], fill=shade(col, 0.85), width=4)
            d.rectangle([cx - w / 2 - 22, 180, cx + w / 2 + 22, 222], fill=col, outline=INK, width=6)
        else:
            for k, c in enumerate((P("red"), P("sky_dark"), P("grass_dark"))):
                y = 260 + k * 36
                d.rectangle([cx - w / 2 + 3, y, cx + w / 2 - 3, y + 22], fill=c)
            d.chord([cx - w / 2 - 40, 140, cx + w / 2 + 40, 300], 0, 180, fill=P("grass"), outline=INK, width=6)  # lotus capital
            for k in range(-2, 3):
                d.line([(cx + k * 30, 222), (cx + k * 34, 290)], fill=P("grass_dark"), width=4)
        d.rectangle([cx - w / 2 - 14, floor_y - 34, cx + w / 2 + 14, floor_y], fill=shade(col, 0.88), outline=INK, width=6)
    if rome:  # red curtain swag in the middle
        d.polygon([(800, 200), (1120, 200), (1060, 520), (980, 470), (860, 520)], fill=P("red"), outline=INK, width=6)
    else:  # torches on the wall
        for tx in (360, 1560):
            d.rectangle([tx - 10, 380, tx + 10, 470], fill=P("brown"), outline=INK, width=4)
            d.polygon([(tx - 26, 380), (tx, 300), (tx + 26, 380)], fill=P("red"), outline=INK, width=4)
            d.polygon([(tx - 12, 380), (tx, 336), (tx + 12, 380)], fill=P("mustard"))
    fl = shade(P("cream_dark"), 0.95) if rome else P("brown")
    d.rectangle([0, floor_y, W, H], fill=fl)
    d.line([(0, floor_y), (W, floor_y)], fill=INK, width=6)
    for k in range(1, 6):
        d.line([(W / 2 + (k - 3) * 200, floor_y), (W / 2 + (k - 3) * 520, H)], fill=shade(fl, 0.85), width=4)
    if time == "evening":
        night = Image.new("RGBA", (W, H), (30, 20, 60, 70))
        im.alpha_composite(night)
    return im


def ring(ropes="classic", seed=31) -> Image.Image:
    """Boxing ring seen from inside the arena: dark crowd, spotlights, ropes behind the fighters, light canvas."""
    rng = random.Random(seed)
    dark = color("#241C3A")
    im = _vgrad(shade(dark, 0.7), shade(dark, 1.25))
    beam = Image.new("RGBA", im.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(beam)
    for x in (330, 760, 1160, 1590):
        bd.polygon([(x - 30, 60), (x + 30, 60), (x + 250, 720), (x - 250, 720)], fill=(255, 236, 170, 34))
    im = im.convert("RGBA")
    im.alpha_composite(beam)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 34, W, 54], fill=INK)
    for x in (330, 760, 1160, 1590):
        d.rounded_rectangle([x - 58, 26, x + 58, 78], radius=10, fill=P("cream"), outline=INK, width=6)
    cols = [P("cream"), P("mustard"), P("sky"), P("red"), P("mustard_dark")]
    for row in range(7):
        y = 330 + row * 46
        for i in range(0, W + 50, 44):
            x = i + (row % 2) * 22 + rng.randint(-4, 4)
            c = shade(rng.choice(cols), 0.42 + row * 0.03)
            d.ellipse([x - 15, y - 15, x + 15, y + 15], fill=c)
            d.rounded_rectangle([x - 20, y + 10, x + 20, y + 40], radius=9, fill=shade(c, 0.8))
    d.rectangle([0, 660, W, 760], fill=shade(P("sky_dark"), 0.55))
    d.polygon([(130, 760), (W - 130, 760), (W, H), (0, H)], fill=P("cream"))
    d.rectangle([0, 760, 0, H], fill=P("cream"))
    d.polygon([(0, 760), (130, 760), (0, H)], fill=shade(P("sky_dark"), 0.45))
    d.polygon([(W, 760), (W - 130, 760), (W, H)], fill=shade(P("sky_dark"), 0.45))
    d.line([(0, H), (130, 760), (W - 130, 760), (W, H)], fill=INK, width=8, joint="curve")
    d.ellipse([W / 2 - 360, 830, W / 2 + 360, 1040], outline=P("sky"), width=10)
    rc = [P("red"), P("white"), P("sky")] if ropes != "blue" else [P("sky"), P("white"), P("sky")]
    for k, y in enumerate((470, 555, 640)):
        for a, b in (((130, y), (W - 130, y)), ((130, y), (-20, y + 40 + k * 30)), ((W - 130, y), (W + 20, y + 40 + k * 30))):
            d.line([a, b], fill=INK, width=22)
            d.line([a, b], fill=rc[k], width=12)
    for x, c in ((130, P("red")), (W - 130, P("sky"))):
        d.rectangle([x - 16, 430, x + 16, 770], fill=P("cream_dark"), outline=INK, width=6)
        d.rounded_rectangle([x - 34, 448, x + 34, 664], radius=14, fill=c, outline=INK, width=6)
    return im.convert("RGB")


def rooftop(time="day", seed=37) -> Image.Image:
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([930, 110, 1090, 270], fill=P("cream") if not ev else P("red"))
    x = -30
    while x < W:  # skyline
        w, h = rng.randint(130, 240), rng.randint(170, 420)
        c = shade(rng.choice([P("sky_dark"), P("cream_dark"), P("mustard_dark")]), 0.9)
        d.rectangle([x, 740 - h, x + w, 740], fill=c, outline=INK, width=5)
        for wy in range(int(740 - h) + 28, 700, 58):
            for wx in range(int(x) + 22, int(x + w) - 30, 46):
                d.rectangle([wx, wy, wx + 20, wy + 30], fill=P("mustard") if ev else shade(c, 1.25))
        x += w + rng.randint(0, 14)
    # water tower
    for lx in (1010, 1090):
        d.line([(lx, 470), (lx + (lx - 1050) * 0.4, 740)], fill=INK, width=12)
    d.rectangle([985, 330, 1115, 475], fill=P("brown"), outline=INK, width=6)
    d.polygon([(970, 332), (1050, 255), (1130, 332)], fill=P("red_dark"), outline=INK, width=6)
    # roof + parapet
    d.rectangle([0, 690, W, 780], fill=P("red_dark"), outline=INK, width=6)
    for r in range(3):
        y = 690 + r * 30
        d.line([(0, y), (W, y)], fill=shade(P("red_dark"), 0.7), width=3)
        for bx in range((r % 2) * 35, W, 70):
            d.line([(bx, y), (bx, y + 30)], fill=shade(P("red_dark"), 0.7), width=3)
    d.rectangle([0, 780, W, H], fill=shade(P("sky_dark"), 0.75))
    d.line([(0, 780), (W, 780)], fill=INK, width=6)
    # pigeon coop
    wood = P("mustard_dark")
    d.rectangle([70, 380, 500, 900], fill=wood, outline=INK, width=8)
    d.polygon([(40, 385), (285, 270), (530, 385)], fill=P("red"), outline=INK, width=8)
    for r in range(3):
        for c_ in range(3):
            x0, y0 = 96 + c_ * 132, 420 + r * 152
            d.rectangle([x0, y0, x0 + 114, y0 + 120], fill=shade(wood, 0.45), outline=INK, width=6)
            if (r + c_) % 2 == 0:  # a pigeon in the box
                g = shade(P("sky_dark"), 1.25)
                d.ellipse([x0 + 22, y0 + 52, x0 + 92, y0 + 112], fill=g, outline=INK, width=4)
                d.ellipse([x0 + 60, y0 + 24, x0 + 98, y0 + 62], fill=g, outline=INK, width=4)
                d.polygon([(x0 + 96, y0 + 40), (x0 + 111, y0 + 46), (x0 + 96, y0 + 51)], fill=P("mustard"), outline=INK)
                d.ellipse([x0 + 76, y0 + 36, x0 + 84, y0 + 44], fill=INK)
    return im


def cell() -> Image.Image:
    wall = color("#9AA3AE")
    im = _vgrad(wall, shade(wall, 0.82))
    d = ImageDraw.Draw(im)
    for r in range(8):
        y = r * 100
        d.line([(0, y), (W, y)], fill=shade(wall, 0.75), width=4)
        for bx in range((r % 2) * 110, W, 220):
            d.line([(bx, y), (bx, y + 100)], fill=shade(wall, 0.75), width=4)
    d.rectangle([0, 780, W, H], fill=color("#6E7580"))
    d.line([(0, 780), (W, 780)], fill=INK, width=6)
    d.rectangle([1180, 150, 1480, 400], fill=P("sky"), outline=INK, width=10)
    for x in range(1240, 1470, 60):
        d.line([(x, 150), (x, 400)], fill=INK, width=14)
    d.rounded_rectangle([1240, 640, 1700, 700], radius=16, fill=P("cream"), outline=INK, width=7)  # bunk
    d.rounded_rectangle([1570, 600, 1690, 650], radius=18, fill=(255, 255, 255), outline=INK, width=6)
    for x in (1270, 1670):
        d.rectangle([x - 9, 700, x + 9, 850], fill=INK)
    for x in (40, 130, 220, W - 130, W - 40):  # bars in front
        d.rectangle([x - 14, 0, x + 14, H], fill=color("#4A505C"), outline=INK, width=5)
    return im


def office(seed=41) -> Image.Image:
    """Early 1900s office: panelled wall, shelves full of folders, tall window, long wooden desk behind the people."""
    rng = random.Random(seed)
    im = _vgrad(P("cream"), P("cream_dark"))
    d = ImageDraw.Draw(im)
    wood = P("brown")
    d.rectangle([0, 560, W, 790], fill=shade(P("mustard_dark"), 0.95), outline=INK, width=6)
    for x in range(60, W, 230):
        d.rectangle([x, 600, x + 180, 760], outline=shade(P("mustard_dark"), 0.7), width=5)
    for sx in (70, 1330):  # shelves with coloured folders
        d.rectangle([sx, 90, sx + 520, 560], fill=wood, outline=INK, width=8)
        for r in range(3):
            y0 = 112 + r * 148
            d.rectangle([sx + 20, y0, sx + 500, y0 + 128], fill=shade(wood, 0.55), outline=INK, width=5)
            x = sx + 28
            while x < sx + 460:
                w, h = rng.randint(22, 40), rng.randint(84, 118)
                d.rectangle([x, y0 + 126 - h, x + w, y0 + 126], fill=rng.choice([P("red"), P("sky"), P("mustard"), P("cream"), P("sky_dark")]), outline=INK, width=4)
                x += w + 3
    d.rectangle([780, 100, 1140, 540], fill=P("sky"), outline=INK, width=12)
    d.line([(960, 100), (960, 540)], fill=INK, width=10)
    d.line([(780, 310), (1140, 310)], fill=INK, width=10)
    d.rectangle([0, 790, W, H], fill=shade(wood, 0.85))
    d.line([(0, 790), (W, 790)], fill=INK, width=6)
    for y in (860, 940, 1020):
        d.line([(0, y), (W, y)], fill=shade(wood, 0.65), width=4)
    return im


def classroom(formula="", seed=43) -> Image.Image:
    """Lecture room with a big blackboard; `formula` is written on the board in chalk."""
    im = _vgrad(P("cream"), P("cream_dark"))
    d = ImageDraw.Draw(im)
    bd = color("#2F5A48")
    d.rectangle([190, 70, W - 190, 640], fill=P("brown"), outline=INK, width=8)
    d.rectangle([220, 100, W - 220, 610], fill=bd, outline=INK, width=6)
    ch_ = shade(bd, 1.55)
    for x, y, t in ((330, 190, "a² + b² = c²"), (1450, 200, "∑ x / n"), (360, 540, "v = s : t"), (1480, 540, "π = 3,14")):
        d.text((x + 60, y), t, font=font("body", 46), fill=ch_, anchor="mm")
    d.arc([1380, 280, 1560, 460], 0, 330, fill=ch_, width=5)
    d.polygon([(330, 440), (330, 280), (520, 440)], outline=ch_, width=5)
    if formula:
        d.text((W / 2, 340), str(formula), font=font("display", 200), fill=P("cream"), anchor="mm")
    d.rectangle([300, 640, W - 300, 668], fill=P("brown"), outline=INK, width=5)
    d.rectangle([0, 790, W, H], fill=shade(P("mustard_dark"), 0.85))
    d.line([(0, 790), (W, 790)], fill=INK, width=6)
    for x in range(-200, W + 200, 240):
        d.line([(x, H), (W / 2 + (x - W / 2) * 0.7, 790)], fill=shade(P("mustard_dark"), 0.65), width=4)
    return im


def lake(time="day", seed=47) -> Image.Image:
    """Open water with a green far shore; people stand on a wooden pier in front."""
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([1500, 80, 1670, 250], fill=P("red") if ev else P("cream"))
    for x, y, s_ in ((330, 170, 1.0), (980, 120, 0.8)):
        for dx, r in ((-70, 40), (0, 58), (70, 42)):
            d.ellipse([x + dx * s_ - r * s_, y - r * s_, x + dx * s_ + r * s_, y + r * s_], fill=P("white"))
    hp = [(0, 520)] + [(i * 60, 440 + 34 * math.sin(i * 0.5) + 16 * math.sin(i * 1.3)) for i in range(W // 60 + 2)] + [(W, 520)]
    d.polygon(hp, fill=P("grass_dark"))
    d.line(hp[1:-1], fill=INK, width=5)
    sea = shade(P("sky_dark"), 0.95)
    d.rectangle([0, 515, W, H], fill=sea)
    d.line([(0, 515), (W, 515)], fill=INK, width=5)
    for _ in range(70):
        x, y = rng.randint(0, W), rng.randint(540, 860)
        w = 20 + (y - 520) * 0.16
        d.arc([x - w, y - 9, x + w, y + 9], 200, 340, fill=shade(sea, 1.35), width=4)
    d.rectangle([0, 890, W, H], fill=P("mustard_dark"), outline=INK, width=6)
    for x in range(0, W + 1, 160):
        d.line([(x, 890), (x - 40, H)], fill=shade(P("mustard_dark"), 0.65), width=5)
    return im


def jungle(time="day", seed=53) -> Image.Image:
    """Tropical mountains: misty green ridges, dense foliage, palms, an earth path in front."""
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([1430, 80, 1590, 240], fill=P("red") if ev else P("cream"))
    for k, (base, col) in enumerate(((430, shade(P("grass_dark"), 1.25)), (540, P("grass")), (660, P("grass_dark")))):
        hp = [(0, H)] + [(i * 40, base + 70 * math.sin(i * 0.17 + k * 2.1) + 24 * math.sin(i * 0.61 + k)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=col)
        d.line(hp[1:-1], fill=INK, width=5)
    for x, b, s in ((150, 800, 1.15), (1770, 800, 1.2), (560, 740, 0.7), (1330, 750, 0.75)):
        _palm_tree(d, x, b, s, P("brown"), shade(P("grass_dark"), 0.8))
    for x in range(-40, W + 80, 110):  # bushes along the path
        r = rng.randint(70, 110)
        y = 830 + rng.randint(-10, 20)
        d.ellipse([x - r, y - r, x + r, y + r], fill=shade(P("grass_dark"), rng.choice((0.75, 0.88, 1.0))), outline=INK, width=5)
    d.rectangle([0, 860, W, H], fill=P("mustard_dark"), outline=INK, width=6)
    for _ in range(60):
        px, py = rng.randint(0, W), rng.randint(890, H)
        d.line([(px, py), (px + rng.randint(14, 34), py)], fill=shade(P("mustard_dark"), 0.75), width=4)
    return im


def ship_cabin() -> Image.Image:
    """Inside an old cargo ship: riveted steel wall, round portholes with the sea, pipes, plank floor."""
    im = _vgrad(shade(P("sky"), 0.92), shade(P("sky"), 0.8))
    d = ImageDraw.Draw(im)
    for x in range(0, W + 1, 320):
        d.line([(x, 0), (x, 790)], fill=shade(P("sky"), 0.6), width=6)
        for y in range(40, 790, 75):
            d.ellipse([x + 14, y, x + 26, y + 12], fill=shade(P("sky"), 0.6))
    for y, w_ in ((60, 44), (120, 26)):
        d.rectangle([0, y, W, y + w_], fill=P("mustard_dark"), outline=INK, width=5)
    for cx in (480, 1440):
        d.ellipse([cx - 150, 230, cx + 150, 530], fill=P("mustard"), outline=INK, width=8)
        d.ellipse([cx - 112, 268, cx + 112, 492], fill=P("cream"), outline=INK, width=6)
        d.chord([cx - 112, 268, cx + 112, 492], 5, 175, fill=P("sky_dark"), outline=INK, width=5)
        for k in range(8):
            a = math.radians(k * 45 + 22)
            d.ellipse([cx + 131 * math.cos(a) - 8, 380 + 131 * math.sin(a) - 8, cx + 131 * math.cos(a) + 8, 380 + 131 * math.sin(a) + 8], fill=INK)
    d.rectangle([0, 790, W, H], fill=P("brown"))
    d.line([(0, 790), (W, 790)], fill=INK, width=8)
    for y in (850, 920, 1000):
        d.line([(0, y), (W, y)], fill=shade(P("brown"), 0.65), width=5)
    return im


def chenlibel(time="day", fort=True, seed=61) -> Image.Image:
    """Koroghlu's mountain home: two snow-capped peaks, mist in the pass, a stone fortress on the ridge, grass in front."""
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([890, 90, 1050, 250], fill=P("red") if ev else P("cream"))
    rock = shade(P("sky_dark"), 0.78)
    for px, top, w in ((380, 130, 620), (1540, 90, 680)):  # the two peaks
        d.polygon([(px - w, 700), (px, top), (px + w, 700)], fill=rock)
        d.polygon([(px, top), (px + w, 700), (px + w * 0.2, 700)], fill=shade(rock, 0.84))
        h = 700 - top
        snow = [(px, top)] + [(px + w * q, top + h * v) for q, v in ((0.32, 0.32), (0.22, 0.27), (0.13, 0.38), (0.04, 0.28), (-0.06, 0.4), (-0.15, 0.27), (-0.24, 0.36), (-0.32, 0.32))]
        d.polygon(snow, fill=P("white"))
        d.line(snow + [snow[0]], fill=INK, width=5, joint="curve")
        d.line([(px - w, 700), (px, top), (px + w, 700)], fill=INK, width=6, joint="curve")
    mist = Image.new("RGBA", im.size, (0, 0, 0, 0))
    md = ImageDraw.Draw(mist)
    for x, y, w in ((620, 560, 700), (980, 610, 820), (200, 620, 560), (1500, 590, 640)):
        md.rounded_rectangle([x - w / 2, y - 26, x + w / 2, y + 26], radius=26, fill=P("white")[:3] + (150,))
    im.alpha_composite(mist)
    for k, (base, col) in enumerate(((660, P("grass_dark")), (770, P("grass")))):
        hp = [(0, H)] + [(i * 40, base + 34 * math.sin(i * 0.19 + k * 2.3)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=col)
        d.line(hp[1:-1], fill=INK, width=5)
        if k == 0 and fort:  # fortress between the hills
            st = P("cream_dark")
            for x0, x1, y0 in ((820, 1120, 560), (770, 850, 480), (1090, 1170, 480)):
                d.rectangle([x0, y0, x1, 720], fill=st, outline=INK, width=5)
                n = 3 if x1 - x0 < 100 else 7
                for j in range(n):
                    q = (x1 - x0) / (2 * n - 1)
                    d.rectangle([x0 + 2 * j * q, y0 - 24, x0 + (2 * j + 1) * q, y0], fill=st, outline=INK, width=4)
            d.pieslice([925, 610, 1015, 730], 180, 360, fill=P("brown"), outline=INK, width=5)
            d.line([(970, 536), (970, 440)], fill=INK, width=7)
            d.polygon([(972, 442), (1050, 464), (972, 488)], fill=P("red"), outline=INK)
    d.rectangle([0, 900, W, H], fill=shade(P("grass"), 0.86))
    for _ in range(80):
        px, py = rng.randint(0, W), rng.randint(800, H)
        d.line([(px, py), (px + 5, py - 16)], fill=P("grass_dark"), width=4)
    return im


def mill(seed=67) -> Image.Image:
    """Inside an old water mill: stone wall, big wooden wheel, turning millstones, flour sacks, dusted floor."""
    rng = random.Random(seed)
    wall = shade(P("cream_dark"), 0.92)
    im = _vgrad(wall, shade(wall, 0.85))
    d = ImageDraw.Draw(im)
    for r in range(9):  # stones
        x = -60 - (r % 2) * 70
        while x < W:
            w = rng.randint(130, 210)
            d.rounded_rectangle([x, r * 92, x + w, r * 92 + 86], radius=22, fill=shade(wall, rng.choice((0.9, 1.0, 1.06))), outline=shade(wall, 0.68), width=4)
            x += w + 6
    for x in (0, W - 60):
        d.rectangle([x, 0, x + 60, 820], fill=P("brown"), outline=INK, width=6)
    d.rectangle([0, 0, W, 62], fill=P("brown"), outline=INK, width=6)
    cx, cy, r = 1560, 420, 260  # wheel
    for k in range(12):
        a = math.radians(k * 30)
        d.line([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], fill=INK, width=24)
        d.line([(cx, cy), (cx + r * math.cos(a), cy + r * math.sin(a))], fill=P("brown"), width=14)
        px, py = cx + (r + 22) * math.cos(a), cy + (r + 22) * math.sin(a)
        d.rectangle([px - 24, py - 24, px + 24, py + 24], fill=P("mustard_dark"), outline=INK, width=5)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=32)
    d.ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], outline=P("mustard_dark"), width=20)
    d.ellipse([cx - 40, cy - 40, cx + 40, cy + 40], fill=P("mustard_dark"), outline=INK, width=6)
    d.polygon([(330, 180), (610, 180), (520, 400), (420, 400)], fill=P("brown"), outline=INK)  # hopper
    d.line([(330, 180), (610, 180), (520, 400), (420, 400), (330, 180)], fill=INK, width=6, joint="curve")
    for y0, c in ((560, (138, 134, 128, 255)), (450, (166, 161, 152, 255))):
        d.rounded_rectangle([250, y0, 690, y0 + 105], radius=26, fill=c, outline=INK, width=6)
    d.rectangle([220, 665, 720, 820], fill=P("brown"), outline=INK, width=6)
    d.rectangle([0, 820, W, H], fill=P("mustard_dark"), outline=INK, width=6)
    for y in (890, 975):
        d.line([(0, y), (W, y)], fill=shade(P("mustard_dark"), 0.75), width=5)
    for sx, s in ((95, 1.0), (890, 0.9), (1080, 0.75)):  # flour sacks
        w, h = 180 * s, 230 * s
        d.rounded_rectangle([sx, 850 - h, sx + w, 855], radius=int(46 * s), fill=P("cream"), outline=INK, width=6)
        d.polygon([(sx + w * 0.3, 850 - h - 36 * s), (sx + w * 0.7, 850 - h - 36 * s), (sx + w * 0.58, 850 - h + 12), (sx + w * 0.42, 850 - h + 12)], fill=P("white"), outline=INK)
        d.text((sx + w / 2, 850 - h * 0.45), "UN", font=font("display", int(62 * s)), fill=P("brown"), anchor="mm")
    for _ in range(70):
        px, py = rng.randint(0, W), rng.randint(845, H)
        q = rng.randint(4, 14)
        d.ellipse([px - 2 * q, py - q / 2, px + 2 * q, py + q / 2], fill=P("white"))
    return im


def stable(dark=False, seed=71) -> Image.Image:
    """Wooden stable: planks, stalls, straw, a small window; dark = closed for forty days, one thin ray of light."""
    rng = random.Random(seed)
    k_ = 0.5 if dark else 1.0
    wood = shade(P("brown"), k_)
    im = _vgrad(wood, shade(wood, 0.85))
    d = ImageDraw.Draw(im)
    for x in range(0, W, 120):
        d.rectangle([x, 0, x + 120, 780], fill=shade(wood, rng.choice((0.9, 1.0, 1.12))), outline=shade(wood, 0.6), width=5)
    if not dark:
        d.rectangle([840, 150, 1080, 340], fill=P("sky"), outline=INK, width=10)
        d.line([(960, 150), (960, 340)], fill=INK, width=8)
    for x in (300, 1620):  # posts
        d.rectangle([x - 32, 0, x + 32, 800], fill=shade(P("mustard_dark"), k_), outline=INK, width=6)
    d.rectangle([0, 60, W, 110], fill=shade(P("mustard_dark"), k_), outline=INK, width=6)
    for x0, x1 in ((0, 268), (1652, W)):  # stall boards
        for y in (520, 610, 700):
            d.rectangle([x0, y, x1, y + 52], fill=shade(P("mustard_dark"), k_ * 0.9), outline=INK, width=5)
    d.rectangle([0, 790, W, H], fill=shade(P("mustard"), k_), outline=INK, width=6)
    for _ in range(260):
        px, py = rng.randint(0, W), rng.randint(805, H)
        a = rng.uniform(-0.6, 0.6)
        d.line([(px, py), (px + 46 * math.cos(a), py + 46 * math.sin(a))], fill=shade(P("mustard"), k_ * rng.choice((0.75, 0.88, 1.15))), width=5)
    if dark:
        ray = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(ray).polygon([(1330, 200), (1340, 200), (1120, 860), (900, 860)], fill=(255, 236, 170, 120))
        im.alpha_composite(ray)
        d.ellipse([1322, 190, 1348, 216], fill=(255, 246, 210, 255))
    return im


def ottoman(time="day") -> Image.Image:
    """Eastern palace hall (Istanbul / a pasha's court): pointed arches, blue tiles, hanging lamps, carpet."""
    ev = time == "evening"
    wall = P("cream")
    im = _vgrad(wall, shade(wall, 0.9))
    d = ImageDraw.Draw(im)
    tile = shade(P("sky_dark"), 0.8)
    d.rectangle([0, 0, W, 130], fill=tile, outline=INK, width=6)
    for x in range(0, W, 96):
        d.polygon([(x + 48, 18), (x + 84, 65), (x + 48, 112), (x + 12, 65)], fill=P("cream"), outline=INK)
        d.ellipse([x + 34, 51, x + 62, 79], fill=P("red"))
    for cx in (360, 960, 1560):  # pointed arches with a garden / night sky outside
        w, y0, y1 = 200, 330, 800
        pts = [(cx - w, y1), (cx - w, y0 + 120)]
        for q in range(0, 11):
            t = q / 10
            pts.append((cx - w + w * t, y0 + 120 - 170 * math.sin(t * math.pi / 2) ** 0.8 - (18 * t if t > 0.8 else 0)))
        pts += [(2 * cx - x, y) for x, y in reversed(pts)]
        d.polygon(pts, fill=shade(P("sky_dark"), 0.55) if ev else P("sky"))
        d.rectangle([cx - w, 690, cx + w, y1], fill=P("grass_dark"))
        for bx in (-120, 0, 120):
            d.ellipse([cx + bx - 80, 610, cx + bx + 80, 770], fill=P("grass_dark"), outline=INK, width=4)
        d.line(pts + [pts[0]], fill=INK, width=22, joint="curve")
        d.line(pts + [pts[0]], fill=P("mustard"), width=12, joint="curve")
    for x in (660, 1260):  # columns + lamps
        d.rectangle([x - 34, 250, x + 34, 800], fill=P("white"), outline=INK, width=6)
        d.rectangle([x - 52, 226, x + 52, 262], fill=P("mustard"), outline=INK, width=6)
    for x in (120, 1800):
        d.line([(x, 130), (x, 260)], fill=INK, width=6)
        d.ellipse([x - 44, 250, x + 44, 350], fill=P("mustard"), outline=INK, width=6)
    d.rectangle([0, 800, W, H], fill=P("red_dark"), outline=INK, width=6)
    for y in (826, 1050):
        d.line([(0, y), (W, y)], fill=P("mustard"), width=9)
    for x in range(40, W, 180):
        d.polygon([(x + 70, 880), (x + 130, 940), (x + 70, 1000), (x + 10, 940)], fill=P("red"), outline=P("mustard"), width=6)
    return im


def camp(time="day", snow=False, tents=True, seed=83) -> Image.Image:
    """Medieval field camp: mountains, striped tents with pennants; night = moon and campfires, snow = winter."""
    rng = random.Random(seed)
    night = time == "night"
    k_ = 0.5 if night else 1.0
    im = _vgrad(shade(P("sky_dark"), 0.38), shade(P("sky_dark"), 0.75)) if night else _vgrad(P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    if night:
        for _ in range(70):
            x, y, r = rng.randint(0, W), rng.randint(0, 430), rng.randint(2, 5)
            d.ellipse([x - r, y - r, x + r, y + r], fill=P("cream"))
        d.ellipse([1500, 80, 1650, 230], fill=P("cream"), outline=INK, width=5)
    rock = shade(P("sky_dark"), 0.8 * k_)
    for px, top, w in ((180, 330, 420), (760, 250, 520), (1340, 320, 470), (1830, 270, 430)):
        d.polygon([(px - w, 680), (px, top), (px + w, 680)], fill=rock)
        h = 680 - top
        q0 = 0.6 if snow else 0.28
        cap = [(px, top)] + [(px + w * u, top + h * v) for u, v in ((q0, q0), (q0 * 0.6, q0 * 0.85), (q0 * 0.3, q0 * 1.15), (0, q0 * 0.85), (-q0 * 0.35, q0 * 1.15), (-q0 * 0.65, q0 * 0.85), (-q0, q0))]
        d.polygon(cap, fill=shade(P("white"), 0.72 if night else 1.0))
        d.line([(px - w, 680), (px, top), (px + w, 680)], fill=INK, width=6, joint="curve")
    ground = shade(P("white"), 0.62 if night else 0.97) if snow else shade(P("grass"), k_)
    hp = [(0, H)] + [(i * 40, 650 + 18 * math.sin(i * 0.21)) for i in range(W // 40 + 2)] + [(W, H)]
    d.polygon(hp, fill=ground)
    d.line(hp[1:-1], fill=INK, width=5)
    for i, (x, y, q) in enumerate(((620, 700, 0.62), (960, 690, 0.55), (1290, 700, 0.62), (240, 790, 1.0), (1680, 790, 1.0)) if tents else ()):  # tents
        c = shade(P("red") if i % 2 else P("mustard"), 0.72 if night else 1.0)
        w, wall, roof = 190 * q, 130 * q, 165 * q
        d.rectangle([x - w, y - wall, x + w, y], fill=shade(P("cream"), 0.75 if night else 1.0), outline=INK, width=5)
        for j in (-0.75, -0.25, 0.25, 0.75):
            d.rectangle([x + w * j - w * 0.1, y - wall, x + w * j + w * 0.1, y], fill=c)
        d.polygon([(x - w * 0.2, y), (x, y - wall * 0.86), (x + w * 0.2, y)], fill=shade(P("brown"), 0.6), outline=INK)
        d.rectangle([x - w, y - wall, x + w, y], outline=INK, width=5)
        rf = [(x - w * 1.12, y - wall), (x, y - wall - roof), (x + w * 1.12, y - wall)]
        d.polygon(rf, fill=c)
        d.line(rf + [rf[0], rf[1]], fill=INK, width=6, joint="curve")
        top_ = y - wall - roof
        d.line([(x, top_), (x, top_ - 62 * q)], fill=INK, width=6)
        d.polygon([(x + 2, top_ - 62 * q), (x + 62 * q, top_ - 44 * q), (x + 2, top_ - 26 * q)], fill=P("sky"), outline=INK)
        if snow:
            d.polygon([(x - w * 0.5, y - wall - roof * 0.55), (x, top_), (x + w * 0.5, y - wall - roof * 0.55), (x + w * 0.2, y - wall - roof * 0.42), (x - w * 0.15, y - wall - roof * 0.5)], fill=shade(P("white"), 0.8 if night else 1.0))
    if not tents:  # bare mountain pass: snowy pines instead of the camp
        for x, y, q in ((130, 800, 1.2), (330, 730, 0.8), (640, 705, 0.6), (1300, 705, 0.6), (1590, 735, 0.85), (1810, 805, 1.25)):
            d.rectangle([x - 10 * q, y - 30 * q, x + 10 * q, y], fill=shade(P("brown"), k_), outline=INK, width=3)
            for j in range(3):
                w, y1 = (105 - 24 * j) * q, y - (25 + 68 * j) * q
                d.polygon([(x - w, y1), (x, y1 - 115 * q), (x + w, y1)], fill=shade(P("grass_dark"), 0.7 * k_), outline=INK)
                if snow:
                    d.polygon([(x - w * 0.5, y1 - 57 * q), (x, y1 - 115 * q), (x + w * 0.5, y1 - 57 * q), (x + w * 0.15, y1 - 45 * q), (x - w * 0.2, y1 - 50 * q)], fill=shade(P("white"), 0.72 if night else 1.0))
    if night and tents:
        for x in (800, 1130):  # campfires
            d.line([(x - 42, 738), (x + 42, 722)], fill=P("brown"), width=13)
            d.line([(x - 42, 722), (x + 42, 738)], fill=P("brown"), width=13)
            d.polygon([(x - 30, 722), (x - 12, 668), (x, 694), (x + 12, 652), (x + 30, 722)], fill=P("red"), outline=INK)
            d.polygon([(x - 13, 722), (x + 2, 684), (x + 14, 722)], fill=P("mustard"))
    for _ in range(80):
        px, py = rng.randint(0, W), rng.randint(820, H)
        if snow:
            d.ellipse([px - 9, py - 3, px + 9, py + 3], fill=shade(ground, 0.9))
        else:
            d.line([(px, py), (px + 5, py - 15)], fill=shade(P("grass_dark"), k_), width=4)
    if snow:
        for _ in range(130):
            px, py, r = rng.randint(0, W), rng.randint(0, 900), rng.randint(3, 8)
            d.ellipse([px - r, py - r, px + r, py + r], fill=P("white"))
    return im


def fortress(time="day", stone="black", gate="open", seed=89) -> Image.Image:
    """Two round towers, battlements and an arched gate; stone black = Diyarbakir basalt, sand = crusader castle / Ascalon."""
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([190, 70, 340, 220], fill=P("red") if ev else P("cream"))
    st = (208, 176, 122, 255) if stone == "sand" else (92, 90, 100, 255)
    if time == "night":
        im = _vgrad(shade(P("sky_dark"), 0.38), shade(P("sky_dark"), 0.8))
        d = ImageDraw.Draw(im)
        d.ellipse([190, 70, 320, 200], fill=P("cream"), outline=INK, width=5)
        for _ in range(60):
            x, y, r = rng.randint(0, W), rng.randint(0, 380), rng.randint(2, 5)
            d.ellipse([x - r, y - r, x + r, y + r], fill=P("cream"))
        st = shade(st, 0.6)

    def wall(x0, y0, x1, y1, col, merlon):
        d.rectangle([x0, y0, x1, y1], fill=col, outline=INK, width=6)
        r, y = 0, y0 + 8
        while y < y1 - 20:
            x = x0 + 6 - (r % 2) * 40
            while x < x1:
                w = rng.randint(76, 118)
                a, b = max(x, x0 + 6), min(x + w - 6, x1 - 6)
                if b - a > 14:
                    d.rounded_rectangle([a, y, b, min(y + 42, y1 - 6)], radius=8, fill=shade(col, rng.choice((0.88, 1.0, 1.12))))
                x += w
            y += 50
            r += 1
        n = max(3, int((x1 - x0) / (merlon * 2)))
        q = (x1 - x0) / (2 * n - 1)
        for j in range(n):
            d.rectangle([x0 + 2 * j * q, y0 - 46, x0 + (2 * j + 1) * q, y0 + 3], fill=col, outline=INK, width=6)
    wall(0, 400, W, 830, st, 42)
    for x0, x1 in ((470, 720), (1200, 1450)):
        wall(x0, 250, x1, 840, shade(st, 1.16), 24)
        cx = (x0 + x1) / 2
        d.rounded_rectangle([cx - 15, 400, cx + 15, 480], radius=14, fill=INK)
        d.line([(cx, 204), (cx, 90)], fill=INK, width=8)
        d.polygon([(cx + 3, 92), (cx + 98, 122), (cx + 3, 152)], fill=P("white"), outline=INK)
    d.rectangle([810, 610, 1110, 840], fill=(48, 40, 44, 255))
    d.pieslice([810, 460, 1110, 760], 180, 360, fill=(48, 40, 44, 255), outline=INK, width=8)
    d.rectangle([806, 606, 816, 840], fill=INK)
    d.rectangle([1104, 606, 1114, 840], fill=INK)
    if gate == "closed":
        d.pieslice([818, 468, 1102, 752], 180, 360, fill=P("brown"), outline=INK, width=6)
        d.rectangle([818, 606, 1102, 840], fill=P("brown"), outline=INK, width=6)
        for x in range(860, 1100, 48):
            d.line([(x, 520), (x, 836)], fill=shade(P("brown"), 0.7), width=5)
        d.line([(960, 470), (960, 836)], fill=INK, width=8)
        for y in (590, 760):
            d.rectangle([818, y, 1102, y + 24], fill=(70, 66, 74, 255), outline=INK, width=4)
        d.rounded_rectangle([926, 650, 994, 716], radius=10, fill=P("mustard"), outline=INK, width=5)
        d.arc([936, 612, 984, 676], 180, 360, fill=INK, width=10)
    else:
        for x0, x1 in ((742, 812), (1108, 1178)):  # open gate leaves
            d.rectangle([x0, 560, x1, 840], fill=P("brown"), outline=INK, width=6)
            for y in (620, 700, 780):
                d.line([(x0, y), (x1, y)], fill=INK, width=6)
    d.rectangle([0, 830, W, H], fill=P("mustard_dark"), outline=INK, width=6)
    d.polygon([(800, 836), (1120, 836), (1440, H), (480, H)], fill=shade(P("mustard"), 0.95))
    for _ in range(70):
        px, py, q = rng.randint(0, W), rng.randint(850, H), rng.randint(4, 12)
        d.ellipse([px - 2 * q, py - q / 2, px + 2 * q, py + q / 2], fill=shade(P("mustard_dark"), 0.85))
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
def jerusalem(time="day", seed=97) -> Image.Image:
    """12th-century Jerusalem: sandstone wall, flat roofs, domes, cypresses and the Tower of David on the left."""
    rng = random.Random(seed)
    night, ev = time == "night", time == "evening"
    k = 0.55 if night else 1.0
    im = _vgrad(shade(P("sky_dark"), 0.38), shade(P("sky_dark"), 0.8)) if night else _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    if night:
        for _ in range(70):
            x, y, r = rng.randint(0, W), rng.randint(0, 380), rng.randint(2, 5)
            d.ellipse([x - r, y - r, x + r, y + r], fill=P("cream"))
        d.ellipse([1560, 70, 1690, 200], fill=P("cream"), outline=INK, width=5)
    else:
        d.ellipse([1540, 70, 1700, 230], fill=P("red") if ev else P("cream"))
    st = shade((222, 194, 142, 255), k)
    hp = [(0, H)] + [(i * 40, 520 + 40 * math.sin(i * 0.11 + 1)) for i in range(W // 40 + 2)] + [(W, H)]
    d.polygon(hp, fill=shade(P("mustard_dark"), 0.8 * k))
    for x, y, w, h in [(rng.randint(0, 1800), rng.randint(430, 610), rng.randint(110, 190), 0) for _ in range(34)]:  # houses
        c = shade(st, rng.choice((0.86, 0.95, 1.05)))
        d.rectangle([x, y, x + w, 760], fill=c, outline=INK, width=4)
        if rng.random() < 0.35:
            d.chord([x + 14, y - 40, x + w - 14, y + 40], 180, 360, fill=shade(c, 1.08), outline=INK, width=4)
        for wx in range(int(x + 22), int(x + w - 26), 44):
            d.rounded_rectangle([wx, y + 34, wx + 16, y + 62], radius=8, fill=P("mustard") if night else shade(P("brown"), 0.7))
    for cx, r, top, c in ((820, 105, 330, P("sky_dark")), (1290, 130, 300, P("mustard"))):  # two big domes
        d.rectangle([cx - r - 20, top + r, cx + r + 20, 740], fill=shade(st, 1.06), outline=INK, width=5)
        for q in range(-2, 3):
            d.rounded_rectangle([cx + q * r * 0.42 - 13, top + r + 34, cx + q * r * 0.42 + 13, top + r + 92], radius=12, fill=shade(P("brown"), 0.65))
        d.chord([cx - r, top - 10, cx + r, top + 2 * r + 10], 180, 360, fill=shade(c, k), outline=INK, width=6)
        d.line([(cx, top - 10), (cx, top - 58)], fill=INK, width=7)
    for x, y in ((610, 640), (1060, 650), (1540, 640), (1700, 660)):  # cypresses
        d.polygon([(x - 26, y + 90), (x, y - 100), (x + 26, y + 90)], fill=shade(P("grass_dark"), 0.8 * k), outline=INK)
    d.rectangle([190, 250, 420, 760], fill=shade(st, 0.94), outline=INK, width=6)  # Tower of David
    for j in range(5):
        d.rectangle([184 + j * 50, 212, 214 + j * 50, 254], fill=shade(st, 0.94), outline=INK, width=5)
    for y in range(300, 740, 56):
        d.line([(194, y), (416, y)], fill=shade(st, 0.8), width=4)
    d.rounded_rectangle([290, 360, 320, 440], radius=14, fill=INK)
    d.rectangle([0, 700, W, 850], fill=st, outline=INK, width=6)  # city wall
    for x in range(0, W, 96):
        d.rectangle([x, 660, x + 52, 704], fill=st, outline=INK, width=5)
    for r_, y in enumerate((736, 774, 812)):
        d.line([(0, y), (W, y)], fill=shade(st, 0.84), width=4)
        for x in range((r_ % 2) * 60, W, 120):
            d.line([(x, y), (x, y + 36)], fill=shade(st, 0.84), width=4)
    d.rectangle([0, 846, W, H], fill=shade(P("cream_dark"), k), outline=INK, width=6)
    for _ in range(60):
        px, py, q = rng.randint(0, W), rng.randint(865, H), rng.randint(4, 11)
        d.ellipse([px - 2 * q, py - q / 2, px + 2 * q, py + q / 2], fill=shade(P("cream_dark"), 0.86 * k))
    return im


def crusader_hall(time="day", feast=False) -> Image.Image:
    """Stone hall of the kings of Jerusalem: round arches, narrow windows, banners, torches; feast = garlands + a long table."""
    ev = time == "evening"
    k = 0.74 if ev else 1.0
    st = shade((214, 198, 168, 255), k)
    im = _vgrad(shade(st, 0.9), st)
    d = ImageDraw.Draw(im)
    for r_, y in enumerate(range(0, 800, 80)):
        d.line([(0, y), (W, y)], fill=shade(st, 0.88), width=4)
        for x in range((r_ % 2) * 90, W, 180):
            d.line([(x, y), (x, y + 80)], fill=shade(st, 0.88), width=4)
    for cx in (300, 960, 1620):  # round arches with a narrow window
        d.pieslice([cx - 210, 170, cx + 210, 590], 180, 360, fill=shade(st, 0.78), outline=INK, width=6)
        d.rectangle([cx - 210, 380, cx + 210, 800], fill=shade(st, 0.78), outline=INK, width=6)
        d.rectangle([cx - 204, 372, cx + 204, 392], fill=shade(st, 0.78))
        d.rounded_rectangle([cx - 46, 300, cx + 46, 600], radius=46, fill=shade(P("sky_dark"), 0.45) if ev else P("sky"), outline=INK, width=8)
        d.line([(cx, 304), (cx, 596)], fill=INK, width=6)
    for cx, c in ((630, P("sky_dark")), (1290, P("sky_dark"))):  # pillars + long banners
        d.rectangle([cx - 56, 120, cx + 56, 800], fill=shade(st, 1.08), outline=INK, width=6)
        d.rectangle([cx - 80, 100, cx + 80, 150], fill=shade(st, 1.14), outline=INK, width=6)
        d.polygon([(cx - 64, 190), (cx + 64, 190), (cx + 64, 520), (cx, 570), (cx - 64, 520)], fill=P("white"), outline=INK)
        d.line([(cx - 64, 190), (cx + 64, 190), (cx + 64, 520), (cx, 570), (cx - 64, 520), (cx - 64, 190)], fill=INK, width=6)
        d.line([(cx, 270), (cx, 430)], fill=P("mustard"), width=20)
        d.line([(cx - 46, 340), (cx + 46, 340)], fill=P("mustard"), width=20)
    for x in (70, 1850):  # torches
        d.line([(x, 470), (x, 560)], fill=P("brown"), width=18)
        d.polygon([(x - 30, 470), (x - 12, 400), (x, 430), (x + 14, 380), (x + 30, 470)], fill=P("red"), outline=INK)
        d.polygon([(x - 13, 468), (x + 2, 425), (x + 14, 468)], fill=P("mustard"))
    d.rectangle([0, 800, W, H], fill=shade(P("brown"), 0.85 * k), outline=INK, width=6)
    d.polygon([(700, 806), (1220, 806), (1420, H), (500, H)], fill=shade(P("red_dark"), k), outline=INK)
    for q in (0.06, 0.94):
        d.line([(700 + 520 * q, 806), (500 + 920 * q, H)], fill=P("mustard"), width=10)
    if feast:
        for j in range(4):  # garlands
            x0 = j * 480
            pts = [(x0 + i * 24, 150 + 90 * math.sin(math.pi * i / 20)) for i in range(21)]
            d.line(pts, fill=P("grass_dark"), width=16, joint="curve")
            for i in range(1, 20, 3):
                x, y = pts[i]
                d.ellipse([x - 17, y - 17, x + 17, y + 17], fill=(P("red"), P("mustard"), P("white"))[i % 3], outline=INK, width=4)
        d.rectangle([330, 690, 1590, 740], fill=P("white"), outline=INK, width=6)
        d.rectangle([350, 740, 1570, 806], fill=shade(P("white"), 0.9), outline=INK, width=6)
        for j, x in enumerate(range(420, 1560, 160)):
            d.ellipse([x - 56, 664, x + 56, 706], fill=P("mustard"), outline=INK, width=5)
            c = (P("brown"), P("red"), P("grass"))[j % 3]
            d.chord([x - 40, 628, x + 40, 712], 180, 360, fill=c, outline=INK, width=5)
    return im


def gilan(time="day", seed=211) -> Image.Image:
    """Misty Caspian forest of Gilan / Lahijan: thick ironwood trunks, ferns, a mossy path."""
    rng = random.Random(seed)
    ev = time == "evening"
    leaf = shade(P("grass_dark"), 0.8 if ev else 1.0)
    im = _vgrad(P("mustard") if ev else shade(P("sky"), 1.05), P("cream"))
    d = ImageDraw.Draw(im)
    for base, q in ((470, 1.35), (590, 1.15)):
        hp = [(0, H)] + [(i * 40, base + 55 * math.sin(i * 0.19 + q * 3)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=shade(leaf, q))
        d.line(hp[1:-1], fill=INK, width=4)
    for x, w_, k in ((70, 58, 0.8), (430, 34, 1.1), (760, 26, 1.25), (1170, 28, 1.25), (1500, 36, 1.1), (1850, 60, 0.8)):  # trunks
        c = shade(P("brown"), k)
        d.polygon([(x - w_, 0), (x + w_, 0), (x + w_ * 1.05, 700), (x + w_ * 1.7, 860), (x - w_ * 1.7, 860), (x - w_ * 1.05, 700)], fill=c, outline=INK, width=6)
        for j in range(5):
            y = 120 + j * 135 + rng.randint(-20, 20)
            d.line([(x - w_ * 0.4, y), (x - w_ * 0.2, y + 60)], fill=shade(c, 0.7), width=5)
    for x in range(-60, W + 120, 150):  # canopy
        r = rng.randint(105, 150)
        y = rng.randint(-40, 20)
        d.ellipse([x - r, y - r, x + r, y + r], fill=shade(leaf, rng.choice((0.8, 0.95, 1.1))), outline=INK, width=5)
    d.rectangle([0, 850, W, H], fill=shade(P("grass_dark"), 1.15), outline=INK, width=6)
    d.polygon([(780, 853), (1130, 853), (1480, H), (440, H)], fill=P("mustard_dark"))
    for x in range(20, W, 130):  # ferns along the path
        if 560 < x < 1340:
            continue
        for a in (-60, -30, 0, 30, 60):
            ex, ey = x + 70 * math.sin(math.radians(a)), 905 - 78 * math.cos(math.radians(a))
            d.line([(x, 912), (ex, ey)], fill=INK, width=15)
            d.line([(x, 912), (ex, ey)], fill=shade(leaf, 0.85), width=8)
    return im


def istanbul(time="day") -> Image.Image:
    """Istanbul c. 1910: the Bosphorus, hills of houses, domes and slim minarets, a stone quay in front."""
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    hill = shade(P("sky_dark"), 0.95 if ev else 1.15)
    hp = [(0, 640)] + [(i * 60, 430 + 60 * math.sin(i * 0.31 + 0.8)) for i in range(W // 60 + 2)] + [(W, 640)]
    d.polygon(hp, fill=hill)
    rng = random.Random(311)
    for x in range(0, W, 62):  # houses
        h = rng.randint(50, 95)
        c = rng.choice([P("cream"), P("mustard"), P("red"), P("cream_dark"), P("mustard_dark")])
        d.rectangle([x, 640 - h, x + 58, 640], fill=shade(c, 0.95), outline=INK, width=4)
        d.polygon([(x - 4, 640 - h), (x + 29, 640 - h - 30), (x + 62, 640 - h)], fill=P("red_dark"), outline=INK)
        for wx in (12, 34):
            d.rectangle([x + wx, 640 - h + 14, x + wx + 12, 640 - h + 34], fill=P("mustard") if ev else INK)
    stone = P("cream_dark")
    for cx, q in ((520, 0.88), (1420, 1.08)):  # mosques
        for m in (-250, 250) if q < 1 else (-270, -200, 200, 270):  # minarets
            x = cx + m * q
            d.rectangle([x - 12, 560 - 380 * q, x + 12, 600], fill=stone, outline=INK, width=5)
            d.rectangle([x - 20, 560 - 250 * q, x + 20, 575 - 250 * q], fill=stone, outline=INK, width=4)
            d.polygon([(x - 15, 560 - 380 * q), (x, 560 - 470 * q), (x + 15, 560 - 380 * q)], fill=P("sky_dark"), outline=INK)
        d.rectangle([cx - 175 * q, 470, cx + 175 * q, 610], fill=stone, outline=INK, width=6)
        for sx in (-110, 110):
            d.pieslice([cx + (sx - 75) * q, 470 - 62 * q, cx + (sx + 75) * q, 470 + 62 * q], 180, 360, fill=shade(P("sky_dark"), 0.95), outline=INK, width=5)
        d.rectangle([cx - 104 * q, 425, cx + 104 * q, 474], fill=stone, outline=INK, width=5)
        d.pieslice([cx - 120 * q, 440 - 130 * q, cx + 120 * q, 440 + 110 * q], 180, 360, fill=shade(P("sky_dark"), 0.85), outline=INK, width=6)
        d.line([(cx, 440 - 130 * q), (cx, 440 - 175 * q)], fill=INK, width=6)
        d.ellipse([cx - 11, 440 - 192 * q, cx + 11, 440 - 192 * q + 22], fill=P("mustard"), outline=INK, width=3)
        for wx in range(-2, 3):
            d.rounded_rectangle([cx + wx * 62 * q - 14, 510, cx + wx * 62 * q + 14, 575], radius=13, fill=INK)
    d.rectangle([0, 638, W, 850], fill=P("sky_dark"), outline=INK, width=5)
    for k in range(40):
        x, y = (k * 173) % W, 655 + (k * 67) % 170
        d.arc([x, y, x + 74, y + 20], 200, 340, fill=P("white"), width=5)
    d.rectangle([0, 846, W, H], fill=P("cream_dark"), outline=INK, width=6)  # quay
    for y in (920, 1000):
        d.line([(0, y), (W, y)], fill=shade(P("cream_dark"), 0.8), width=4)
    for k in range(26):
        y = (850, 922, 1002)[k % 3]
        d.line([(k * 78 + 20, y), (k * 78 + 20, y + 70)], fill=shade(P("cream_dark"), 0.8), width=4)
    return im


def desert(time="day") -> Image.Image:
    """North African desert front (Libya 1911): dunes, palms, low Bedouin tents, a blue strip of the Mediterranean."""
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([1530, 90, 1690, 250], fill=P("red") if ev else P("mustard"), outline=INK, width=5)
    d.rectangle([0, 540, W, 640], fill=P("sky_dark"), outline=INK, width=4)
    sand = P("mustard")
    for base, amp, q, ph in ((620, 38, 0.86, 0.3), (720, 46, 1.0, 2.1), (840, 26, 1.1, 4.0)):
        hp = [(0, H)] + [(i * 40, base + amp * math.sin(i * 0.17 + ph)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=shade(sand, q))
        d.line(hp[1:-1], fill=INK, width=5)
        if base == 620:
            for x, y, s_ in ((180, 720, 0.95), (330, 735, 0.75), (1750, 735, 0.95)):
                _palm_tree(d, x, y, s_, P("brown"), P("grass_dark"))
        if base == 720:
            for x, w in ((640, 190), (1300, 220)):  # black goat-hair tents
                pts = [(x - w, 800), (x - w * 0.6, 706), (x, 672), (x + w * 0.6, 706), (x + w, 800)]
                d.polygon(pts, fill=shade(P("brown"), 0.55))
                d.line(pts + [pts[0]], fill=INK, width=6, joint="curve")
                d.polygon([(x - 45, 800), (x, 715), (x + 45, 800)], fill=P("mustard_dark"), outline=INK)
                for u in (-0.6, 0.6):
                    d.line([(x + w * u, 706), (x + w * u * 0.95, 800)], fill=P("red"), width=9)
    for k in range(50):
        x, y = (k * 331) % W, 880 + (k * 97) % 190
        d.arc([x, y, x + 56, y + 16], 200, 340, fill=shade(sand, 0.8), width=4)
    return im


def moscow(time="day") -> Image.Image:
    """Moscow embankment 1920: the red Kremlin wall and towers, onion domes, the river."""
    ev = time == "evening"
    im = _vgrad(shade(P("sky_dark"), 0.6), shade(P("sky"), 0.85)) if ev else _vgrad(shade(P("sky"), 0.95), P("cream"))
    d = ImageDraw.Draw(im)
    wh = P("cream")
    for cx, w, h, dome in ((780, 90, 250, "mustard"), (960, 120, 300, "mustard"), (1140, 90, 250, "mustard")):  # cathedrals behind the wall
        d.rectangle([cx - w, 600 - h, cx + w, 640], fill=wh, outline=INK, width=6)
        for wx in (-0.45, 0.45):
            d.rounded_rectangle([cx + w * wx - 13, 640 - h, cx + w * wx + 13, 720 - h], radius=12, fill=INK)
        r = w * 0.62
        top = 600 - h
        on = [(cx - r * 0.55, top), (cx - r, top - r * 0.75), (cx - r * 0.7, top - r * 1.35), (cx - r * 0.2, top - r * 1.75), (cx, top - r * 2.2), (cx + r * 0.2, top - r * 1.75), (cx + r * 0.7, top - r * 1.35), (cx + r, top - r * 0.75), (cx + r * 0.55, top)]
        d.polygon(on, fill=P(dome))
        d.line(on + [on[0]], fill=INK, width=6, joint="curve")
    wall = P("red_dark")
    d.rectangle([0, 560, W, 760], fill=wall, outline=INK, width=6)
    for x in range(0, W, 56):  # swallow-tail merlons
        d.polygon([(x + 6, 562), (x + 6, 516), (x + 24, 534), (x + 42, 516), (x + 42, 562)], fill=wall, outline=INK)
    for k in range(60):
        x, y = (k * 211) % W, 590 + (k * 53) % 150
        d.line([(x, y), (x + 34, y)], fill=shade(wall, 0.75), width=4)
    for cx, q in ((250, 1.05), (1650, 1.05), (560, 0.8), (1360, 0.8)):  # towers with green spires and a star-like finial
        w = 78 * q
        d.rectangle([cx - w, 760 - 400 * q, cx + w, 760], fill=shade(wall, 1.12), outline=INK, width=7)
        d.rectangle([cx - w * 0.7, 760 - 490 * q, cx + w * 0.7, 760 - 400 * q], fill=shade(wall, 1.12), outline=INK, width=6)
        d.polygon([(cx - w * 0.8, 760 - 490 * q), (cx, 760 - 680 * q), (cx + w * 0.8, 760 - 490 * q)], fill=shade(P("grass_dark"), 0.85), outline=INK)
        d.ellipse([cx - 11, 760 - 700 * q, cx + 11, 760 - 700 * q + 22], fill=P("mustard"), outline=INK, width=3)
        d.ellipse([cx - w * 0.45, 760 - 360 * q, cx + w * 0.45, 760 - 360 * q + w * 0.9], fill=wh, outline=INK, width=5)
    d.rectangle([0, 756, W, 880], fill=P("sky_dark"), outline=INK, width=5)
    for k in range(26):
        x, y = (k * 173) % W, 772 + (k * 41) % 90
        d.arc([x, y, x + 74, y + 18], 200, 340, fill=P("white"), width=5)
    d.rectangle([0, 876, W, H], fill=P("cream_dark"), outline=INK, width=6)
    for y in (940, 1010):
        d.line([(0, y), (W, y)], fill=shade(P("cream_dark"), 0.8), width=4)
    return im


def airfield(time="day") -> Image.Image:
    """Grass airfield 1919: hangar, windsock, clouds."""
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    for x, y, q in ((330, 190, 1.1), (980, 130, 0.9), (1560, 230, 1.2)):  # clouds (one flat shape with an outline)
        lobes = [(-110, 0, 62), (-40, -40, 78), (50, -30, 72), (120, 5, 58), (0, 15, 70)]
        for grow, c in ((6, INK), (0, P("white"))):
            for dx, dy, r in lobes:
                d.ellipse([x + (dx - r) * q - grow, y + (dy - r) * q - grow, x + (dx + r) * q + grow, y + (dy + r) * q + grow], fill=c)
    hp = [(0, H)] + [(i * 40, 640 + 22 * math.sin(i * 0.16 + 1)) for i in range(W // 40 + 2)] + [(W, H)]
    d.polygon(hp, fill=shade(P("grass_dark"), 1.0))
    d.line(hp[1:-1], fill=INK, width=5)
    d.pieslice([90, 420, 650, 1000], 180, 360, fill=P("mustard_dark"), outline=INK, width=8)  # hangar
    d.pieslice([170, 500, 570, 920], 180, 360, fill=shade(P("brown"), 0.5), outline=INK, width=6)
    d.line([(1700, 740), (1700, 420)], fill=INK, width=12)
    for k in range(4):  # windsock
        x0, x1 = 1700 + k * 42, 1742 + k * 42
        a, b = 36 - k * 6, 30 - k * 6
        d.polygon([(x0, 450 - a + k * 5), (x1, 455 - b + k * 5), (x1, 455 + b + k * 5), (x0, 450 + a + k * 5)], fill=P("red") if k % 2 == 0 else P("white"), outline=INK)
    d.rectangle([0, 716, W, H], fill=shade(P("grass"), 1.05), outline=INK, width=6)
    d.polygon([(700, 719), (1220, 719), (1700, H), (220, H)], fill=shade(P("mustard_dark"), 1.12))
    for y, w in ((760, 14), (850, 22), (970, 32)):
        d.polygon([(960 - w, y), (960 + w, y), (960 + w * 1.3, y + 46), (960 - w * 1.3, y + 46)], fill=P("cream"))
    return im


def baku(time="day") -> Image.Image:
    """Medieval Baku: Caspian Sea, sandstone city walls and the Maiden Tower."""
    ev = time == "evening"
    st = shade(P("mustard_dark"), 1.15)
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([300, 90, 470, 260], fill=P("red") if ev else P("mustard"))
    d.rectangle([0, 520, W, 800], fill=P("sky_dark"), outline=INK, width=5)
    for k in range(34):
        x, y = (k * 173) % W, 545 + (k * 67) % 200
        d.arc([x, y, x + 70, y + 22], 200, 340, fill=P("white"), width=5)
    d.rectangle([0, 560, 760, 830], fill=st, outline=INK, width=7)  # wall
    for x in range(0, 760, 76):
        d.rounded_rectangle([x + 4, 512, x + 50, 572], radius=16, fill=st, outline=INK, width=6)
    for y in range(610, 830, 48):
        d.line([(4, y), (756, y)], fill=shade(st, 0.78), width=4)
    d.pieslice([300, 640, 460, 800], 180, 360, fill=INK)
    d.rectangle([300, 718, 460, 830], fill=INK)
    tw = shade(st, 0.94)  # Maiden Tower: ribbed cylinder + solid buttress
    d.polygon([(1650, 360), (1800, 360), (1830, 830), (1650, 830)], fill=shade(tw, 0.85), outline=INK, width=7)
    d.rectangle([1360, 250, 1680, 830], fill=tw, outline=INK, width=8)
    d.ellipse([1360, 222, 1680, 282], fill=shade(tw, 1.12), outline=INK, width=7)
    for y in range(300, 820, 26):
        d.arc([1362, y - 16, 1678, y + 22], 8, 172, fill=shade(tw, 0.74), width=6)
    for y in (380, 520, 660):
        d.rounded_rectangle([1508, y, 1534, y + 62], radius=12, fill=INK)
    d.rectangle([0, 826, W, H], fill=P("cream_dark"), outline=INK, width=6)
    for k in range(60):
        px, py = (k * 331) % W, 860 + (k * 97) % 210
        d.line([(px, py), (px + 26, py)], fill=shade(P("cream_dark"), 0.8), width=4)
    return im


def holyland(time="day", seed=101) -> Image.Image:
    """Dry sunny hills of Palestine with olive trees and a dusty road (marches, Montgisard)."""
    rng = random.Random(seed)
    ev = time == "evening"
    im = _vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    d.ellipse([1440, 80, 1610, 250], fill=P("red") if ev else P("mustard"))
    for base, amp, f, ph, c in ((500, 60, 0.13, 0.5, shade(P("mustard_dark"), 0.8)), (610, 42, 0.17, 2.4, P("mustard_dark")), (720, 22, 0.12, 4.0, P("cream_dark"))):
        hp = [(0, H)] + [(i * 40, base + amp * math.sin(i * f + ph)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=c)
        d.line(hp[1:-1], fill=INK, width=5)
    for x, y, q in ((170, 700, 1.0), (520, 660, 0.7), (1010, 640, 0.6), (1420, 665, 0.75), (1770, 705, 1.05)):  # olive trees
        d.line([(x, y + 60 * q), (x + 8 * q, y - 40 * q)], fill=INK, width=int(34 * q))
        d.line([(x, y + 58 * q), (x + 8 * q, y - 40 * q)], fill=P("brown"), width=int(22 * q))
        for ox, oy, r in ((-60, -60, 52), (62, -64, 54), (0, -110, 64), (0, -50, 56)):
            d.ellipse([x + (ox - r) * q, y + (oy - r) * q, x + (ox + r) * q, y + (oy + r) * q], fill=P("grass_dark"), outline=INK, width=4)
        d.ellipse([x - 70 * q, y - 120 * q, x + 70 * q, y - 30 * q], fill=P("grass_dark"))
    d.polygon([(880, 742), (1010, 742), (1500, H), (420, H)], fill=P("cream"))
    for _ in range(80):
        px, py, q = rng.randint(0, W), rng.randint(780, H), rng.randint(4, 12)
        d.ellipse([px - 2 * q, py - q / 2, px + 2 * q, py + q / 2], fill=shade(P("cream_dark"), 0.84))
    return im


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
    elif kind == "egypt":
        im = egypt(p.get("time", "day"))
    elif kind == "palace":
        im = palace(p.get("style", "egypt"), p.get("time", "day"))
    elif kind == "ring":
        im = ring(p.get("ropes", "classic"))
    elif kind == "rooftop":
        im = rooftop(p.get("time", "day"))
    elif kind == "cell":
        im = cell()
    elif kind == "office":
        im = office()
    elif kind == "classroom":
        im = classroom(p.get("formula", ""))
    elif kind == "lake":
        im = lake(p.get("time", "day"))
    elif kind == "jungle":
        im = jungle(p.get("time", "day"))
    elif kind == "chenlibel":
        im = chenlibel(p.get("time", "day"), p.get("fort", True))
    elif kind == "mill":
        im = mill()
    elif kind == "stable":
        im = stable(p.get("dark", False))
    elif kind == "ottoman":
        im = ottoman(p.get("time", "day"))
    elif kind == "camp":
        im = camp(p.get("time", "day"), p.get("snow", False), p.get("tents", True))
    elif kind == "fortress":
        im = fortress(p.get("time", "day"), p.get("stone", "black"), p.get("gate", "open"))
    elif kind == "jerusalem":
        im = jerusalem(p.get("time", "day"))
    elif kind == "crusader_hall":
        im = crusader_hall(p.get("time", "day"), p.get("feast", False))
    elif kind == "holyland":
        im = holyland(p.get("time", "day"))
    elif kind == "gilan":
        im = gilan(p.get("time", "day"))
    elif kind == "istanbul":
        im = istanbul(p.get("time", "day"))
    elif kind == "desert":
        im = desert(p.get("time", "day"))
    elif kind == "moscow":
        im = moscow(p.get("time", "day"))
    elif kind == "plevna":
        im = plevna(p.get("time", "day"), p.get("snow", False), p.get("river", False), p.get("flags", True))
    elif kind == "airfield":
        im = airfield(p.get("time", "day"))
    elif kind == "baku":
        im = baku(p.get("time", "day"))
    elif kind in tesla.BACKGROUNDS:
        im = tesla.background(kind, p)
    elif kind == "ship_cabin":
        im = ship_cabin()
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
