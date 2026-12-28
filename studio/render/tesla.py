"""Backgrounds and props of the Nikola Tesla episode: Smiljan, 1890s New York, his coil laboratory, the 1893 Chicago fair,
Niagara, Colorado Springs, Wardenclyffe and the hotel room. backgrounds.py / props.py route these names here."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

from .draw import INK, SS, color, downsample, font, new_layer, shade

GLOW, CORE = (150, 120, 235, 255), (252, 248, 255, 255)


def bolt_points(x0, y0, x1, y1, seed, jag=0.16, n=9):
    rng = random.Random(seed)
    dx, dy = x1 - x0, y1 - y0
    pts = [(x0, y0)]
    for i in range(1, n):
        k = rng.uniform(-jag, jag)
        pts.append((x0 + dx * i / n - dy * k, y0 + dy * i / n + dx * k))
    return pts + [(x1, y1)]


def bolt(d, x0, y0, x1, y1, seed, w=10, branches=2):
    """Cartoon lightning: violet glow, white core, short side branches."""
    pts = bolt_points(x0, y0, x1, y1, seed)
    rng = random.Random(seed + 99)
    lines = [(pts, w)]
    for _ in range(branches):
        i = rng.randint(2, len(pts) - 3)
        px, py = pts[i]
        a = math.atan2(y1 - y0, x1 - x0) + rng.choice((-1, 1)) * rng.uniform(0.5, 0.9)
        ln = math.hypot(x1 - x0, y1 - y0) * rng.uniform(0.2, 0.34)
        lines.append((bolt_points(px, py, px + ln * math.cos(a), py + ln * math.sin(a), seed + i, n=5), w * 0.6))
    for grow, c in ((2.6, GLOW), (1.0, CORE)):
        for p, q in lines:
            d.line(p, fill=c, width=max(2, int(q * grow)), joint="curve")


BACKGROUNDS = ("smiljan", "new_york", "tesla_lab", "expo", "niagara", "colorado", "wardenclyffe", "hotel_room")


def background(kind: str, p: dict) -> Image.Image:
    from . import backgrounds as B

    W, H, P, vgrad = B.W, B.H, B.P, B._vgrad
    time = p.get("time", "day")
    night = time in ("night", "storm")
    ev = time == "evening"
    dark_sky = (color("#262B52"), color("#5A5C94"))
    im = vgrad(*dark_sky) if night else vgrad(P("mustard") if ev else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    k_ = 0.55 if night else 1.0

    def hills(base, amp, f, ph, c):
        hp = [(0, H)] + [(i * 40, base + amp * math.sin(i * f + ph)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=c)
        d.line(hp[1:-1], fill=INK, width=5)

    def stars(n, y1, seed=5):
        rng = random.Random(seed)
        for _ in range(n):
            x, y, r = rng.randint(0, W), rng.randint(0, y1), rng.randint(2, 5)
            d.ellipse([x - r, y - r, x + r, y + r], fill=P("cream"))

    if kind == "smiljan":  # Lika village: hills, white church with a small bell tower, a peasant house
        if time == "storm":
            for x, y, q in ((300, 110, 1.3), (900, 80, 1.6), (1550, 120, 1.4)):
                for ox, oy, r in ((-120, 10, 80), (0, -20, 100), (120, 10, 80)):
                    d.ellipse([x + (ox - r) * q, y + (oy - r * 0.7) * q, x + (ox + r) * q, y + (oy + r * 0.7) * q], fill=color("#3A3E66"))
            bolt(d, 620, 160, 480, 600, 3, 12)
            bolt(d, 1560, 170, 1700, 560, 8, 12)
        elif night:
            stars(60, 420)
        hills(560, 60, 0.14, 1.2, shade(P("grass_dark"), 0.8 * k_))
        hills(680, 30, 0.11, 3.0, shade(P("grass_dark"), k_))
        wall, roof = shade(P("white"), 0.62 if night else 1.0), shade(P("red_dark"), k_ + 0.1)
        d.rectangle([1180, 500, 1560, 780], fill=wall, outline=INK, width=7)
        d.polygon([(1150, 505), (1230, 390), (1510, 390), (1590, 505)], fill=roof, outline=INK)
        d.rectangle([1040, 330, 1190, 780], fill=wall, outline=INK, width=7)
        d.polygon([(1025, 335), (1115, 190), (1205, 335)], fill=roof, outline=INK)
        d.line([(1115, 192), (1115, 120)], fill=INK, width=9)
        d.line([(1088, 148), (1142, 148)], fill=INK, width=9)
        d.rounded_rectangle([1083, 380, 1147, 470], radius=30, fill=INK)
        for x in (1270, 1390, 1490):
            d.rounded_rectangle([x, 570, x + 44, 670], radius=20, fill=P("mustard") if night else P("sky_dark"), outline=INK, width=5)
        d.rectangle([210, 590, 620, 790], fill=shade(P("cream"), 0.62 if night else 1.0), outline=INK, width=7)
        d.polygon([(170, 595), (300, 430), (530, 430), (660, 595)], fill=shade(P("brown"), k_ + 0.1), outline=INK)
        for x in (270, 490):
            d.rectangle([x, 640, x + 70, 710], fill=P("mustard") if night else P("sky_dark"), outline=INK, width=5)
        d.rectangle([382, 660, 452, 790], fill=shade(P("brown"), 0.6), outline=INK, width=5)
        d.rectangle([0, 780, W, H], fill=shade(P("grass"), k_), outline=INK, width=6)
        d.polygon([(400, 783), (470, 783), (900, H), (300, H)], fill=shade(P("cream_dark"), k_))
    elif kind == "new_york":  # 1880s Manhattan street: brick blocks, water tanks, a forest of poles and wires
        if night:
            stars(50, 300)
        rng = random.Random(41)
        x = -30
        for i in range(9):  # far blocks
            w, h = rng.randint(190, 260), rng.randint(330, 560)
            c = shade((P("sky_dark"), P("mustard_dark"), P("cream_dark"))[i % 3], 0.8 * k_)
            d.rectangle([x, 760 - h, x + w, 760], fill=c, outline=INK, width=5)
            for wy in range(int(785 - h), 700, 62):
                for wx in range(int(x + 22), int(x + w - 34), 50):
                    d.rectangle([wx, wy, wx + 22, wy + 32], fill=P("mustard") if (night or ev) and (wx + wy) % 3 else shade(INK, 1.5))
            x += w
        for x, w, h, c in ((-20, 330, 600, "red_dark"), (1580, 370, 640, "red_dark"), (330, 240, 400, "mustard_dark"), (1360, 230, 430, "brown")):
            cc = shade(P(c), k_)
            d.rectangle([x, 800 - h, x + w, 800], fill=cc, outline=INK, width=7)
            d.rectangle([x - 14, 780 - h, x + w + 14, 812 - h], fill=shade(cc, 0.75), outline=INK, width=6)
            for wy in range(int(845 - h), 640, 108):
                for wx in range(int(x + 34), int(x + w - 50), 78):
                    d.rounded_rectangle([wx, wy, wx + 42, wy + 68], radius=16, fill=P("mustard") if night or ev else P("cream"), outline=INK, width=5)
            d.rectangle([x + 20, 680, x + w - 20, 800], fill=shade(P("cream_dark"), k_), outline=INK, width=5)
            d.polygon([(x + 10, 680), (x + w - 10, 680), (x + w + 10, 726), (x - 10, 726)], fill=shade(P("grass_dark"), k_), outline=INK)
        for x, y in ((130, 190), (1760, 150)):  # water tanks
            for u in (-38, 38):
                d.line([(x + u, y), (x + u * 1.25, y + 40)], fill=INK, width=9)
            d.rectangle([x - 52, y - 82, x + 52, y], fill=shade(P("brown"), k_), outline=INK, width=6)
            d.polygon([(x - 62, y - 80), (x, y - 128), (x + 62, y - 80)], fill=shade(P("brown"), 0.7 * k_), outline=INK)
        d.rectangle([0, 796, W, H], fill=shade(P("cream_dark"), 0.82 * k_), outline=INK, width=6)
        for r in range(5):
            y = 815 + r * 56
            for i in range(-1, 21):
                x = i * 96 + (r % 2) * 48
                d.arc([x, y, x + 90, y + 44], 190, 350, fill=shade(P("cream_dark"), 0.6 * k_), width=4)
        for x in (640, 1290):  # poles with cross-arms
            d.rectangle([x - 11, 170, x + 11, 830], fill=shade(P("brown"), 0.8 * k_), outline=INK, width=5)
            for j in range(4):
                y = 205 + j * 48
                d.rectangle([x - 105, y, x + 105, y + 13], fill=shade(P("brown"), 0.8 * k_), outline=INK, width=4)
                for u in (-90, -45, 45, 90):
                    d.ellipse([x + u - 7, y - 14, x + u + 7, y], fill=P("sky"), outline=INK, width=3)
        for j in range(4):
            for u in (-90, -45, 45, 90):
                y = 198 + j * 48
                for xa, xb in ((-60, 640 + u), (640 + u, 1290 + u), (1290 + u, W + 60)):
                    d.line([(xa + (xb - xa) * t / 10, y + 40 * 4 * (t / 10) * (1 - t / 10)) for t in range(11)], fill=INK, width=3)
    elif kind == "tesla_lab":  # night in the laboratory: a giant coil throwing sparks
        im = vgrad(color("#2A2848"), color("#4A4470"))
        d = ImageDraw.Draw(im)
        for x in range(0, W, 120):
            d.line([(x, 0), (x, 760)], fill=color("#24223E"), width=5)
        for x in (170, 1590):
            d.rectangle([x, 150, x + 170, 480], fill=color("#5C6BA8"), outline=INK, width=8)
            d.line([(x + 85, 150), (x + 85, 480)], fill=INK, width=6)
            d.line([(x, 315), (x + 170, 315)], fill=INK, width=6)
        d.rectangle([0, 760, W, H], fill=color("#5A4438"), outline=INK, width=6)
        for x in range(-300, W + 300, 170):
            d.line([(x, H), (W / 2 + (x - W / 2) * 0.72, 760)], fill=color("#423028"), width=5)
        if p.get("arcs", True):
            for i, (x, y) in enumerate(((250, 90), (560, 40), (1380, 50), (1690, 110), (330, 520), (1600, 540))):
                bolt(d, 960, 215, x, y, 20 + i, 11)
        d.rounded_rectangle([700, 740, 1220, 800], radius=14, fill=color("#7A5238"), outline=INK, width=7)
        for j in range(5):
            d.ellipse([730 + j * 6, 690 - j * 17, 1190 - j * 6, 750 - j * 17], outline=color("#E08A3C"), width=11)
        d.rectangle([885, 290, 1035, 720], fill=color("#C46A34"), outline=INK, width=8)
        for y in range(304, 716, 13):
            d.line([(889, y), (1031, y)], fill=color("#8A4420"), width=4)
        d.rounded_rectangle([800, 180, 1120, 290], radius=55, fill=color("#C9CED6"), outline=INK, width=8)
        d.rounded_rectangle([840, 196, 1080, 222], radius=13, fill=color("#EEF1F5"))
    elif kind == "expo":  # Chicago 1893: the White City at night under electric bulbs
        im = vgrad(color("#262B52"), color("#4E5590"))
        d = ImageDraw.Draw(im)
        stars(50, 260, 9)
        d.polygon([(960, 200), (180, -20), (420, -20)], fill=color("#4A5088"))
        d.polygon([(960, 200), (1500, -20), (1740, -20)], fill=color("#4A5088"))
        wh = color("#F4EBD6")

        def bulbs(x0, y0, x1, y1, n):
            for i in range(n + 1):
                x, y = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
                d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=color("#FFD95A"), outline=INK, width=2)

        d.pieslice([730, 170, 1190, 650], 180, 360, fill=wh, outline=INK, width=8)
        for a in range(190, 360, 34):
            d.line([(960, 180), (960 + 230 * math.cos(math.radians(a)), 410 + 240 * math.sin(math.radians(a)))], fill=shade(wh, 0.8), width=4)
        d.rectangle([925, 120, 995, 180], fill=wh, outline=INK, width=6)
        for x0, x1, top in ((120, 700, 470), (1220, 1800, 470), (680, 1240, 400)):
            d.rectangle([x0, top, x1, 730], fill=wh, outline=INK, width=7)
            d.rectangle([x0 - 16, top - 26, x1 + 16, top + 14], fill=shade(wh, 0.92), outline=INK, width=6)
            for x in range(x0 + 34, x1 - 40, 88):
                d.rounded_rectangle([x, top + 60, x + 52, 730], radius=26, fill=color("#E9A93C"), outline=INK, width=5)
            bulbs(x0, top - 6, x1, top - 6, 12)
        for a in range(184, 358, 12):
            x, y = 960 + 230 * math.cos(math.radians(a)), 410 + 240 * math.sin(math.radians(a))
            d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=color("#FFD95A"), outline=INK, width=2)
        d.rectangle([0, 726, W, 880], fill=color("#3E5C9A"), outline=INK, width=6)
        for i in range(34):
            x, y = (i * 173) % W, 744 + (i * 47) % 118
            d.line([(x, y), (x + 66, y)], fill=color("#FFD95A") if i % 2 else color("#7E9BD0"), width=6)
        d.rectangle([0, 876, W, H], fill=color("#A89C8C"), outline=INK, width=6)
        for x in (90, 1830):
            d.rectangle([x - 9, 520, x + 9, 900], fill=INK)
            d.ellipse([x - 42, 440, x + 42, 524], fill=color("#FFE58A"), outline=INK, width=6)
    elif kind == "niagara":
        hills(420, 26, 0.12, 0.5, P("grass_dark"))
        d.rectangle([0, 452, W, 520], fill=P("sky_dark"), outline=INK, width=5)
        fall = color("#CFE9F2")
        d.polygon([(0, 500), (460, 500), (700, 540), (1220, 540), (1460, 500), (W, 500), (W, 860), (0, 860)], fill=fall)
        d.line([(0, 500), (460, 500), (700, 540), (1220, 540), (1460, 500), (W, 500)], fill=INK, width=7, joint="curve")
        for x in range(12, W, 44):
            y0 = 508 if x < 460 or x > 1460 else 548
            d.line([(x, y0), (x + (6 if x % 3 else -6), 838)], fill=P("sky_dark") if x % 3 else P("white"), width=9)
        for x, w in ((420, 80), (1430, 70)):
            d.polygon([(x - w, 520), (x + w, 520), (x + w * 1.3, 800), (x - w * 1.3, 800)], fill=P("brown"), outline=INK)
        d.arc([260, 300, 1700, 1500], 200, 340, fill=P("red"), width=14)
        d.arc([276, 316, 1684, 1500], 200, 340, fill=P("mustard"), width=14)
        d.arc([292, 332, 1668, 1500], 200, 340, fill=P("grass"), width=14)
        for i in range(30):
            x, y, r = (i * 211) % W, 815 + (i * 37) % 60, 44 + (i * 13) % 34
            d.ellipse([x - r, y - r, x + r, y + r], fill=P("white"))
        d.rectangle([0, 900, W, H], fill=P("cream_dark"), outline=INK, width=6)
        d.line([(0, 850), (W, 850)], fill=INK, width=12)
        for x in range(40, W, 150):
            d.line([(x, 850), (x, 905)], fill=INK, width=11)
    elif kind == "colorado":  # the 1899 experimental station: wooden barn, tall mast with a copper ball, Pikes Peak
        if night:
            stars(70, 420, 12)
        d.polygon([(-50, 640), (260, 360), (470, 480), (820, 230), (1120, 470), (1420, 330), (1980, 640)], fill=shade(P("sky_dark"), 0.7 * k_ + 0.1))
        d.line([(-50, 640), (260, 360), (470, 480), (820, 230), (1120, 470), (1420, 330), (1980, 640)], fill=INK, width=6)
        d.polygon([(820, 230), (700, 318), (770, 330), (815, 300), (870, 345), (925, 312)], fill=shade(P("white"), 0.8 if night else 1.0), outline=INK)
        hills(655, 16, 0.12, 1.0, shade(P("mustard_dark"), 0.85 * k_))
        d.rectangle([0, 740, W, H], fill=shade(P("mustard_dark"), k_), outline=INK, width=6)
        wood = shade(P("brown"), 0.75 if night else 1.1)
        if night and p.get("arcs", True):
            for i, (x, y) in enumerate(((1000, 120), (1130, 330), (1760, 90), (1840, 350), (1300, 30))):
                bolt(d, 1440, 150, x, y, 50 + i, 11)
        d.line([(1440, 480), (1440, 160)], fill=INK, width=20)
        d.line([(1440, 480), (1440, 160)], fill=color("#C9CED6"), width=9)
        d.ellipse([1398, 105, 1482, 189], fill=color("#D98A3C"), outline=INK, width=7)
        d.polygon([(1385, 470), (1440, 260), (1495, 470)], outline=INK, width=9)
        d.rectangle([1160, 560, 1720, 790], fill=wood, outline=INK, width=8)
        d.polygon([(1130, 565), (1250, 465), (1630, 465), (1750, 565)], fill=shade(wood, 0.72), outline=INK)
        for x in range(1200, 1720, 46):
            d.line([(x, 566), (x, 786)], fill=shade(wood, 0.72), width=4)
        d.rectangle([1370, 620, 1510, 790], fill=color("#FFD95A") if night else shade(wood, 0.5), outline=INK, width=6)
        for x in range(60, 1100, 130):  # fence
            d.rectangle([x, 730, x + 18, 800], fill=wood, outline=INK, width=4)
        d.rectangle([40, 750, 1110, 764], fill=wood, outline=INK, width=4)
    elif kind == "wardenclyffe":
        if night:
            stars(60, 400, 14)
        hills(650, 14, 0.13, 0.6, shade(P("grass_dark"), k_))
        rng = random.Random(8)
        for x in range(20, W, 95):
            y = 690 + rng.randint(-10, 10)
            d.polygon([(x - 46, y), (x, y - rng.randint(110, 160)), (x + 46, y)], fill=shade(P("grass_dark"), 0.75 * k_), outline=INK)
        d.rectangle([0, 730, W, H], fill=shade(P("grass"), k_), outline=INK, width=6)
        if night and p.get("arcs", True) and p.get("tower", True):
            for i, (x, y) in enumerate(((1090, 90), (1850, 80), (1120, 330), (1840, 330))):
                bolt(d, 1470, 170, x, y, 70 + i, 10)
        wood = shade(P("mustard_dark"), 0.85 * k_ + 0.1)
        if not p.get("tower", True):  # 1917: a heap of broken beams after the demolition
            for x0, y0, x1, y1 in ((1210, 790, 1500, 700), (1300, 700, 1640, 790), (1390, 790, 1470, 640), (1500, 660, 1730, 780), (1240, 740, 1700, 745), (1420, 700, 1590, 650)):
                d.line([(x0, y0), (x1, y1)], fill=INK, width=26)
                d.line([(x0, y0), (x1, y1)], fill=wood, width=14)
            d.pieslice([1560, 690, 1800, 890], 180, 360, fill=shade(color("#B8A48A"), k_), outline=INK, width=7)
        else:
            n = 6
            for lv in range(n):  # lattice tower
                y0, y1 = 770 - lv * 80, 690 - lv * 80
                w0, w1 = 190 - lv * 18, 172 - lv * 18
                for a, b in (((-w0, y0), (w1, y1)), ((w0, y0), (-w1, y1)), ((-w0, y0), (-w1, y1)), ((w0, y0), (w1, y1)), ((-w1, y1), (w1, y1)), ((0, y0), (0, y1))):
                    d.line([(1470 + a[0], a[1]), (1470 + b[0], b[1])], fill=INK, width=17)
                    d.line([(1470 + a[0], a[1]), (1470 + b[0], b[1])], fill=wood, width=8)
            d.pieslice([1270, 110, 1670, 480], 180, 360, fill=shade(color("#B8A48A"), k_ + 0.1), outline=INK, width=8)
            for u in (-0.6, -0.2, 0.2, 0.6):
                d.line([(1470, 112), (1470 + 200 * u, 295)], fill=INK, width=4)
            d.arc([1290, 200, 1650, 330], 180, 360, fill=INK, width=4)
        d.rectangle([260, 540, 900, 790], fill=shade(P("red_dark"), k_ + 0.1), outline=INK, width=8)
        d.polygon([(230, 545), (330, 450), (830, 450), (930, 545)], fill=shade(P("brown"), 0.7 * k_), outline=INK)
        d.rectangle([540, 340, 620, 455], fill=shade(P("red_dark"), k_ + 0.1), outline=INK, width=7)
        for x in range(310, 860, 100):
            d.rounded_rectangle([x, 590, x + 56, 700], radius=28, fill=P("mustard") if night or ev else P("cream"), outline=INK, width=6)
    else:  # hotel_room: a 1930s Manhattan room at night with an open window
        im = vgrad(color("#8A6A52"), color("#A88466"))
        d = ImageDraw.Draw(im)
        for x in range(30, W, 90):
            d.line([(x, 0), (x, 780)], fill=color("#94735A"), width=8)
        night_ = time != "day"
        d.rectangle([700, 90, 1220, 620], fill=color("#2F3668") if night_ else P("sky"), outline=INK, width=9)
        rng = random.Random(6)
        x = 712
        while x < 1200:
            w, h = rng.randint(56, 92), rng.randint(150, 380)
            x1 = min(x + w, 1210)
            d.rectangle([x, 612 - h, x1, 612], fill=color("#1E2347") if night_ else P("sky_dark"), outline=INK, width=4)
            for wy in range(626 - h, 596, 32):
                for wx in range(x + 10, x1 - 14, 22):
                    if rng.random() < 0.6:
                        d.rectangle([wx, wy, wx + 9, wy + 14], fill=color("#FFD95A"))
            x = x1
        d.line([(960, 90), (960, 620)], fill=INK, width=12)
        d.rectangle([670, 612, 1250, 652], fill=P("cream"), outline=INK, width=7)
        for q in (-1, 1):
            x = 960 + q * 262
            d.polygon([(x - 60, 60), (x + 60, 60), (x + 60 + q * 14, 720), (x - 60 + q * 14, 720)], fill=P("red_dark"), outline=INK)
            for u in (-28, 4, 34):
                d.line([(x + u, 70), (x + u + q * 12, 712)], fill=shade(P("red_dark"), 0.75), width=5)
        d.rectangle([640, 40, 1280, 74], fill=P("brown"), outline=INK, width=6)
        d.rectangle([0, 780, W, H], fill=color("#5E4236"), outline=INK, width=6)
        d.rectangle([1410, 420, 1890, 800], fill=P("brown"), outline=INK, width=8)  # bed
        d.rounded_rectangle([1390, 640, 1910, 850], radius=26, fill=P("cream"), outline=INK, width=8)
        d.rounded_rectangle([1640, 570, 1870, 690], radius=36, fill=P("white"), outline=INK, width=7)
        d.rectangle([90, 640, 400, 850], fill=P("brown"), outline=INK, width=8)  # night table + lamp
        d.rectangle([232, 520, 252, 645], fill=P("mustard"), outline=INK, width=4)
        d.polygon([(165, 530), (195, 400), (290, 400), (320, 530)], fill=color("#FFE58A"), outline=INK)
        d.ellipse([228, 725, 262, 759], fill=P("mustard"), outline=INK, width=4)
    return im


PROPS = ("sparky_cat", "may_motor", "ac_motor", "copper_egg", "rc_boat", "death_box", "resistance_box", "white_dove", "napkins", "four_cents",
         "contract", "glow_lamp", "water_wheel", "blue_butterfly", "shaker", "socket_phone", "gold_urn", "sand_drawing", "ditch_shovel", "umbrella_old", "taxi_1937")


def prop(ref: str) -> Image.Image:
    S = SS
    im, d = new_layer(900 * S, 660 * S)
    ow = 6 * S
    white, gold, wood, steel, red, cream, copper = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#9AA8B6"), color("#C8322E"), color("#F6EBD2"), color("#D07A3A")

    def el(x0, y0, x1, y1, c, w=ow):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=INK if w else None, width=w)

    def pg(pts, c, w=ow):
        q = [(x * S, y * S) for x, y in pts]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def rr(x0, y0, x1, y1, c, r=10, w=ow):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=c, outline=INK, width=w)

    def txt(x, y, t, size, c=INK):
        d.text((x * S, y * S), t, font=font("display", size * S), fill=c, anchor="mm")

    def spark(x, y, r, c=gold):
        pg([(x + (r if j % 2 == 0 else r * 0.4) * math.sin(math.pi * j / 4), y - (r if j % 2 == 0 else r * 0.4) * math.cos(math.pi * j / 4)) for j in range(8)], c, 3 * S)

    def zap(x0, y0, x1, y1, seed, w=7):
        bolt(d, x0 * S, y0 * S, x1 * S, y1 * S, seed, w * S, 0)

    if ref == "sparky_cat":  # Mačak: sitting black cat whose fur throws sparks
        c = color("#3A3644")
        ln([(300, 600), (170, 600), (130, 500), (190, 430), (170, 380)], INK, 50)
        ln([(300, 600), (170, 600), (130, 500), (190, 430), (170, 384)], c, 38)
        pg([(300, 630), (290, 470), (350, 350), (480, 320), (590, 400), (610, 630)], c)
        for x in (420, 520):
            rr(x, 470, x + 62, 636, c, 26)
        pg([(340, 200), (330, 70), (420, 130)], c)
        pg([(610, 200), (620, 70), (530, 130)], c)
        el(320, 110, 630, 375, c)
        for x in (400, 550):
            el(x - 38, 190, x + 38, 266, color("#F2D24A"), 4 * S)
            el(x - 13, 198, x + 13, 260, INK, 0)
        pg([(458, 276), (492, 276), (475, 298)], color("#E58A8A"), 3 * S)
        d.arc([440 * S, 285 * S, 476 * S, 320 * S], 0, 170, fill=white, width=5 * S)
        d.arc([474 * S, 285 * S, 510 * S, 320 * S], 10, 180, fill=white, width=5 * S)
        for q in (-1, 1):
            for j in (-1, 0, 1):
                ln([(475 + q * 70, 295 + j * 8), (475 + q * 190, 285 + j * 28)], white, 4)
        for x0, y0, x1, y1, s in ((330, 400, 210, 300, 1), (300, 480, 180, 420, 2), (610, 430, 720, 330, 3), (615, 520, 740, 480, 4), (475, 110, 475, 10, 5)):
            zap(x0, y0, x1, y1, s)
        for x, y in ((200, 280), (735, 320), (755, 475), (160, 330)):
            spark(x, y, 26)
    elif ref == "may_motor":  # four May bugs turning a cross on a spindle that drives a disc
        rr(300, 600, 600, 645, wood)
        ln([(450, 610), (450, 170)], INK, 24)
        ln([(450, 610), (450, 170)], wood, 13)
        el(255, 430, 645, 520, wood)
        el(425, 455, 475, 490, INK, 0)
        for a, b in (((120, 230), (780, 170)), ((230, 120), (670, 280))):
            ln([a, b], INK, 26)
            ln([a, b], shade(wood, 1.25), 14)
        for x, y in ((125, 215), (775, 150), (235, 95), (665, 262)):
            el(x - 62, y - 42, x + 62, y + 42, color("#8A4A24"))
            ln([(x, y - 40), (x, y + 40)], INK, 5)
            el(x + 40, y - 28, x + 92, y + 26, color("#4A3020"))
            for q in (-1, 1):
                ln([(x + 85, y), (x + 112, y + q * 24)], INK, 5)
                pg([(x - 10, y - 20), (x - 70, y - 75 - q * 6), (x - 20, y - 70)], (220, 240, 250, 210), 3 * S)
        d.arc([330 * S, 20 * S, 570 * S, 110 * S], 200, 340, fill=red, width=12 * S)
        pg([(548, 30), (580, 78), (528, 72)], red, 3 * S)
    elif ref == "ac_motor":
        rr(180, 540, 720, 610, shade(steel, 0.7))
        rr(240, 480, 330, 550, steel)
        rr(570, 480, 660, 550, steel)
        el(200, 90, 700, 560, steel)
        el(255, 142, 645, 508, shade(steel, 0.55))
        for k in range(8):
            a = math.pi * 2 * k / 8 + 0.2
            x, y = 450 + 158 * math.cos(a), 325 + 148 * math.sin(a)
            el(x - 38, y - 38, x + 38, y + 38, copper)
            el(x - 16, y - 16, x + 16, y + 16, shade(copper, 0.6), 3 * S)
        el(350, 230, 550, 420, shade(steel, 1.2))
        el(415, 290, 485, 360, INK)
        d.arc([375 * S, 252 * S, 525 * S, 398 * S], 200, 330, fill=red, width=13 * S)
        pg([(500, 262), (540, 300), (490, 312)], red, 3 * S)
        rr(690, 295, 830, 355, shade(steel, 1.15), 8)
        zap(230, 120, 120, 40, 11)
        zap(670, 120, 790, 40, 12)
    elif ref == "copper_egg":
        el(200, 470, 700, 620, wood)
        el(240, 455, 660, 570, color("#E9D9B5"))
        for q in (-1, 1):
            d.arc([(450 + q * 20 - 190) * S, 300 * S, (450 + q * 20 + 190) * S, 540 * S], 30 if q > 0 else 130, 60 if q > 0 else 160, fill=red, width=11 * S)
        pts = [(450 + 122 * math.sin(t) * (1 - 0.18 * math.cos(t)), 330 - 185 * math.cos(t)) for t in [math.pi * 2 * k / 48 for k in range(48)]]
        pg(pts, copper)
        el(385, 220, 430, 320, shade(copper, 1.45), 0)
        for x, y in ((250, 180), (650, 170), (680, 330)):
            spark(x, y, 30)
    elif ref == "rc_boat":  # the 1898 telautomaton
        ln([(330, 250), (330, 60)], INK, 9)
        ln([(560, 260), (560, 90)], INK, 9)
        el(312, 30, 348, 66, gold)
        el(544, 62, 576, 94, gold)
        for x, y in ((330, 48), (560, 78)):
            for a in range(0, 360, 45):
                ln([(x + 30 * math.cos(math.radians(a)), y + 30 * math.sin(math.radians(a))), (x + 48 * math.cos(math.radians(a)), y + 48 * math.sin(math.radians(a)))], gold, 6)
        rr(270, 235, 640, 330, steel, 40)
        for x in (320, 400, 480, 560):
            el(x, 262, x + 38, 300, color("#86C1DA"), 4 * S)
        pg([(60, 320), (850, 305), (760, 470), (640, 510), (190, 510), (100, 440)], color("#5A7A5A"))
        ln([(90, 395), (812, 385)], cream, 12)
        for j in range(3):
            d.arc([(640 + j * 34) * S, (60 - j * 28) * S, (760 + j * 60) * S, (210 + j * 28) * S], 300, 60, fill=red, width=9 * S)
        for x in range(10, 880, 98):
            pg([(x, 600), (x + 24, 505), (x + 49, 530), (x + 74, 505), (x + 98, 600)], color("#5FA3C4"), 4 * S)
    elif ref in ("death_box", "resistance_box"):
        if ref == "death_box":  # parcel in brown paper, tied with string: DO NOT OPEN
            rr(170, 190, 730, 620, color("#B98A56"), 8)
            pg([(170, 195), (260, 110), (800, 110), (730, 195)], shade(color("#B98A56"), 1.15))
            pg([(730, 195), (800, 110), (800, 540), (730, 618)], shade(color("#B98A56"), 0.78))
            ln([(450, 195), (450, 618)], cream, 13)
            ln([(172, 300), (728, 300)], cream, 13)
            rr(225, 335, 675, 575, cream, 8)
            txt(450, 395, "AÇMAYIN!", 82, red)
            txt(450, 465, "PARTLAYAR", 60)
            txt(450, 530, "10 000 $", 60, color("#2F7F6A"))
            for q in (-1, 1):
                el(450 + q * 48 - 44, 72, 450 + q * 48 + 44, 132, cream)
        else:  # the opened box: an ordinary old measuring instrument
            pg([(180, 300), (230, 60), (720, 60), (720, 300)], shade(wood, 0.8))
            pg([(215, 290), (255, 90), (690, 90), (690, 290)], shade(wood, 0.55), 4 * S)
            rr(180, 290, 720, 620, wood, 8)
            rr(215, 320, 685, 500, INK, 8)
            for r in range(2):
                for c in range(6):
                    x, y = 258 + c * 77, 365 + r * 85
                    el(x - 25, y - 25, x + 25, y + 25, gold, 4 * S)
                    ln([(x, y), (x + 15 * math.cos(c + r), y + 15 * math.sin(c + r))], INK, 6)
            rr(300, 530, 600, 595, cream, 6)
            txt(450, 562, "ADİ REZİSTOR", 40)
    elif ref == "white_dove":  # his favourite white pigeon with light grey wing tips
        for a in range(0, 360, 20):
            ln([(450 + 245 * math.cos(math.radians(a)), 330 + 245 * math.sin(math.radians(a))), (450 + 290 * math.cos(math.radians(a)), 330 + 290 * math.sin(math.radians(a)))], gold, 9)
        el(222, 102, 678, 558, color("#FFE9A8"), 0)
        ln([(430, 520), (420, 600)], color("#D8625A"), 13)
        ln([(490, 520), (500, 600)], color("#D8625A"), 13)
        for x in (420, 500):
            ln([(x - 26, 604), (x, 596), (x + 30, 604)], color("#D8625A"), 11)
        pg([(330, 440), (190, 520), (175, 470), (215, 445), (300, 370)], shade(white, 0.86))
        pts = [(560, 160), (610, 190), (620, 240), (590, 300), (600, 390), (560, 480), (470, 530), (370, 500), (310, 430), (360, 350), (450, 310), (490, 250), (500, 190)]
        pg(pts, white)
        pg([(330, 440), (400, 340), (520, 330), (510, 420), (430, 480)], shade(white, 0.93), 5 * S)
        pg([(330, 440), (370, 398), (400, 470)], color("#A9AEBB"), 4 * S)
        pg([(612, 208), (662, 226), (614, 242)], color("#D89A3A"), 4 * S)
        el(560, 190, 592, 222, INK, 0)
        el(570, 196, 580, 206, white, 0)
    elif ref == "napkins":
        for k in range(18):
            y, q = 600 - k * 25, (0, 10, -8, 5, -12, 8)[k % 6]
            pg([(240 + q, y), (300 + q, y - 40), (680 + q, y - 40), (640 + q, y)], white if k % 2 else color("#EEF1F5"), 4 * S)
        rr(600, 40, 860, 180, red, 24)
        txt(730, 108, "18", 112, white)
    elif ref == "four_cents":
        for x, y in ((250, 250), (560, 210), (350, 460), (650, 440)):
            el(x - 118, y - 112, x + 118, y + 112, copper)
            el(x - 92, y - 87, x + 92, y + 87, shade(copper, 1.18), 4 * S)
            txt(x, y - 12, "1", 110)
            txt(x, y + 52, "SENT", 38)
    elif ref == "contract":
        pg([(170, 40), (700, 40), (700, 600), (170, 600)], cream)
        txt(435, 105, "MÜQAVİLƏ", 74, red)
        for y in (180, 220, 260):
            ln([(220, y), (650, y)], shade(cream, 0.7), 10)
        txt(435, 340, "1  at gücü =", 60)
        txt(435, 430, "2,50 $", 112, color("#2F7F6A"))
        ln([(230, 545), (300, 510), (330, 555), (380, 505), (440, 550)], color("#2E4FA8"), 9)
        el(570, 480, 680, 590, red)
        spark(625, 535, 34)
    elif ref == "glow_lamp":  # wireless lamp glowing in the open air
        for a in range(0, 360, 24):
            r1 = 275 if a % 48 else 310
            ln([(450 + 225 * math.cos(math.radians(a)), 260 + 225 * math.sin(math.radians(a))), (450 + r1 * math.cos(math.radians(a)), 260 + r1 * math.sin(math.radians(a)))], gold, 11)
        el(255, 65, 645, 455, color("#FFE58A"))
        el(330, 120, 410, 220, color("#FFF8DA"), 0)
        ln([(400, 440), (380, 290), (420, 250), (450, 290), (480, 250), (520, 290), (500, 440)], copper, 9)
        for k in range(4):
            rr(365, 440 + k * 38, 535, 480 + k * 38, steel, 12, 4 * S)
        el(415, 580, 485, 625, INK)
    elif ref == "water_wheel":
        x0, y0, r = 450, 330, 270
        el(x0 - r, y0 - r, x0 + r, y0 + r, wood)
        im.paste((0, 0, 0, 0), (0, 0), _ring(im.size, (x0 - 205) * S, (y0 - 205) * S, (x0 + 205) * S, (y0 + 205) * S))
        d.ellipse([(x0 - 205) * S, (y0 - 205) * S, (x0 + 205) * S, (y0 + 205) * S], outline=INK, width=ow)
        for k in range(12):
            a = math.pi * k / 6
            if k < 6:
                ln([(x0 - 208 * math.cos(a), y0 - 208 * math.sin(a)), (x0 + 208 * math.cos(a), y0 + 208 * math.sin(a))], INK, 27)
                ln([(x0 - 208 * math.cos(a), y0 - 208 * math.sin(a)), (x0 + 208 * math.cos(a), y0 + 208 * math.sin(a))], shade(wood, 1.2), 15)
            ca, sa = math.cos(a), math.sin(a)
            pg([(x0 + 235 * ca - 40 * sa, y0 + 235 * sa + 40 * ca), (x0 + 310 * ca - 40 * sa, y0 + 310 * sa + 40 * ca), (x0 + 310 * ca, y0 + 310 * sa), (x0 + 235 * ca, y0 + 235 * sa)], shade(wood, 0.8), 4 * S)
        el(x0 - 48, y0 - 48, x0 + 48, y0 + 48, steel)
    elif ref == "blue_butterfly":  # butterflies with St Elmo's fire halos, Colorado Springs
        for cx, cy, q in ((280, 250, 1.0), (610, 160, 0.72), (640, 450, 0.88)):
            el(cx - 190 * q, cy - 170 * q, cx + 190 * q, cy + 170 * q, (120, 170, 255, 110), 0)
            for s_ in (-1, 1):
                pg([(cx, cy - 10 * q), (cx + s_ * 60 * q, cy - 125 * q), (cx + s_ * 155 * q, cy - 110 * q), (cx + s_ * 140 * q, cy - 15 * q), (cx, cy + 15 * q)], color("#4F86E8"))
                pg([(cx, cy + 5 * q), (cx + s_ * 125 * q, cy + 20 * q), (cx + s_ * 105 * q, cy + 110 * q), (cx + s_ * 40 * q, cy + 100 * q)], color("#86C1FF"))
                el(cx + s_ * 100 * q - 20 * q, cy - 85 * q, cx + s_ * 100 * q + 20 * q, cy - 45 * q, cream, 3 * S)
                ln([(cx, cy - 50 * q), (cx + s_ * 32 * q, cy - 105 * q)], INK, 5)
            el(cx - 14 * q, cy - 60 * q, cx + 14 * q, cy + 75 * q, INK, 0)
            zap(cx - 120 * q, cy - 130 * q, cx - 185 * q, cy - 60 * q, int(cx), 5)
            zap(cx + 120 * q, cy + 110 * q, cx + 185 * q, cy + 40 * q, int(cy), 5)
    elif ref == "shaker":  # vibrating platform
        rr(110, 470, 790, 530, steel, 10)
        for x in (190, 370, 550, 700):
            for j in range(4):
                ln([(x - 26, 535 + j * 20), (x + 26, 545 + j * 20)], INK, 9)
        rr(110, 612, 790, 650, shade(wood, 0.9), 8)
        for q in (-1, 1):
            for j in range(3):
                x = 450 + q * (370 + j * 26)
                ln([(x, 440), (x + 12, 465), (x - 10, 490), (x + 12, 515), (x, 545)], red, 8)
    elif ref == "socket_phone":
        rr(90, 120, 420, 450, white, 36)
        el(145, 175, 365, 395, color("#E4E7EC"))
        el(195, 260, 232, 300, INK, 0)
        el(278, 260, 315, 300, INK, 0)
        ln([(255, 285), (255, 540), (480, 600), (690, 600), (690, 520)], INK, 20)
        ln([(255, 285), (255, 540), (480, 600), (690, 600), (690, 520)], cream, 9)
        el(205, 235, 305, 330, color("#3A3440"))
        rr(570, 60, 810, 530, INK, 34)
        rr(592, 100, 788, 480, color("#7FC98A"), 12, 0)
        pg([(705, 170), (630, 305), (685, 305), (665, 420), (755, 265), (695, 265)], gold, 4 * S)
    elif ref == "gold_urn":
        rr(300, 590, 600, 645, color("#5A4A44"))
        rr(385, 520, 515, 600, color("#7A6A60"))
        el(210, 60, 690, 540, gold)
        el(290, 120, 430, 260, shade(gold, 1.35), 0)
        d.arc([240 * S, 90 * S, 660 * S, 510 * S], 20, 110, fill=shade(gold, 0.7), width=16 * S)
    elif ref == "sand_drawing":  # rotating field sketched with a stick
        pg([(40, 520), (190, 340), (720, 330), (870, 510), (700, 640), (200, 645)], color("#E8CF98"))
        for r, w in ((1.0, 11), (0.45, 9)):
            d.ellipse([(450 - 210 * r) * S, (485 - 105 * r) * S, (450 + 210 * r) * S, (485 + 105 * r) * S], outline=color("#8A6A3A"), width=w * S)
        for a in range(0, 360, 60):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            ln([(450 + 105 * ca, 485 + 52 * sa), (450 + 200 * ca, 485 + 100 * sa)], color("#8A6A3A"), 9)
        d.arc([330 * S, 425 * S, 570 * S, 545 * S], 200, 340, fill=red, width=11 * S)
        ln([(610, 420), (820, 60)], INK, 24)
        ln([(610, 420), (820, 60)], wood, 13)
    elif ref == "ditch_shovel":
        ln([(300, 80), (520, 430)], INK, 38)
        ln([(300, 80), (520, 430)], wood, 25)
        rr(230, 40, 370, 90, wood, 20)
        pg([(450, 410), (580, 330), (680, 480), (670, 610), (540, 560)], steel)
        pg([(90, 645), (170, 530), (270, 480), (380, 540), (450, 645)], color("#8A6242"))
    elif ref == "umbrella_old":
        ln([(450, 90), (450, 580)], INK, 20)
        d.arc([450 * S, 520 * S, 560 * S, 640 * S], 0, 180, fill=INK, width=20 * S)
        pts = [(100, 340)] + [(450 - 350 * math.cos(math.radians(a)), 340 - 270 * math.sin(math.radians(a))) for a in range(5, 180, 7)] + [(800, 340)]
        low = []
        for k in range(5):
            x1 = 800 - 140 * k
            low += [(x1 - 35, 312), (x1 - 70, 300), (x1 - 105, 312), (x1 - 140, 340)]
        pg(pts + low, color("#3E4F7A"))
        for x in (240, 380, 520, 660):
            ln([(450, 72), (x, 330)], INK, 6)
        ln([(450, 72), (450, 40)], INK, 14)
    else:  # taxi_1937
        for x in (220, 680):
            el(x - 82, 440, x + 82, 604, INK)
            el(x - 42, 480, x + 42, 564, steel)
        pg([(60, 500), (70, 360), (230, 330), (320, 170), (610, 170), (690, 330), (850, 370), (860, 500)], gold)
        pg([(270, 325), (345, 205), (455, 205), (455, 325)], color("#BFE0EC"))
        pg([(485, 325), (485, 205), (590, 205), (645, 325)], color("#BFE0EC"))
        for i in range(14):
            d.rectangle([(90 + i * 54) * S, (400 + (i % 2) * 22) * S, (144 + i * 54) * S, (422 + (i % 2) * 22) * S], fill=INK)
        rr(395, 115, 545, 172, cream, 10)
        txt(470, 142, "TAXI", 46)
        el(800, 380, 862, 440, color("#FFF1B0"))
        for x in (220, 680):
            d.arc([(x - 105) * S, 415 * S, (x + 105) * S, 630 * S], 180, 360, fill=INK, width=12 * S)
    out = downsample(im)
    return out.crop(out.getbbox())


def _ring(size, x0, y0, x1, y1):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).ellipse([x0, y0, x1, y1], fill=255)
    return m
