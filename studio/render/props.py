"""Code-drawn props. `progress` animates state changes (e.g. suitcase lid closing)."""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

from .draw import INK, SS, color, downsample, font, new_layer, shade


def _rot(pts, cx, cy, ang):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def suitcase(state: str, progress: float) -> Image.Image:
    S = SS
    w, h = 300 * S, 420 * S
    im, d = new_layer(w, h)
    ow = 6 * S
    body_c, band = color("#B5654A"), color("#7A3E2C")
    x0, x1, y0, y1 = 20 * S, 280 * S, 290 * S, 410 * S
    # opened -> lid at -110deg, closed -> 0deg
    closed = progress if state == "closed" else 1 - progress
    o = 1 - closed
    lid_h = 34 * S + 150 * S * o
    lid_c = shade(body_c, 0.62) if o > 0.35 else shade(body_c, 1.1)
    d.rounded_rectangle([x0 + 6 * S * o, y0 - lid_h, x1 - 6 * S * o, y0 + 4 * S], radius=14 * S, fill=lid_c, outline=INK, width=ow)
    if o > 0.35:
        d.rounded_rectangle([x0 + 24 * S, y0 - lid_h + 20 * S, x1 - 24 * S, y0 - 14 * S], radius=10 * S, outline=shade(body_c, 0.45), width=ow // 2)
    d.rounded_rectangle([x0, y0, x1, y1], radius=16 * S, fill=body_c, outline=INK, width=ow)
    if closed < 0.6:  # clothes peeking out
        d.rectangle([x0 + ow * 2, y0 + ow, x1 - ow * 2, y0 + 30 * S], fill=shade(body_c, 0.6))
        for i, c in enumerate(["#4F7FC1", "#E9D9B5", "#E26D5A"]):
            cx = x0 + 60 * S + i * 70 * S
            d.rounded_rectangle([cx - 34 * S, y0 - 12 * S + i * 3 * S, cx + 34 * S, y0 + 22 * S], radius=10 * S, fill=color(c), outline=INK, width=ow // 2)
    d.rectangle([x0 + 40 * S, y0, x0 + 58 * S, y1], fill=band)
    d.rectangle([x1 - 58 * S, y0, x1 - 40 * S, y1], fill=band)
    d.rounded_rectangle([x0, y0, x1, y1], radius=16 * S, outline=INK, width=ow)
    if closed > 0.9:
        hx = (x0 + x1) / 2
        d.arc([hx - 40 * S, y0 - 80 * S, hx + 40 * S, y0 - 20 * S], 180, 360, fill=INK, width=ow * 2)
        d.rounded_rectangle([hx - 16 * S, y0 - 40 * S, hx + 16 * S, y0 - 12 * S], radius=4 * S, fill=color("sun"), outline=INK, width=ow // 2)
    out = downsample(im)
    return out.crop(out.getbbox())


@lru_cache(maxsize=32)
def _static(ref: str) -> Image.Image:
    S = SS
    im, d = new_layer(320 * S, 320 * S)
    ow = 6 * S
    if ref == "sockball":
        cx, cy, r = 160 * S, 200 * S, 80 * S
        d.ellipse([cx + r * 0.55, cy - r * 1.15, cx + r * 1.2, cy - r * 0.5], fill=color("#E8E1D0"), outline=INK, width=ow)
        ball, bd = new_layer(320 * S, 320 * S)
        bd.ellipse([cx - r, cy - r * 0.9, cx + r, cy + r * 0.9], fill=color("#E8E1D0"))
        for i in range(-3, 4):
            y = cy + i * 26 * S
            bd.line([(cx - r, y - 10 * S), (cx + r, y + 10 * S)], fill=color("#C9563C"), width=9 * S)
        bd.line([(cx - r * 0.2, cy - r), (cx + r * 0.3, cy + r)], fill=color("#8A6A3A"), width=ow)
        mask = Image.new("L", ball.size, 0)
        from PIL import ImageDraw as _D
        _D.Draw(mask).ellipse([cx - r, cy - r * 0.9, cx + r, cy + r * 0.9], fill=255)
        im.paste(ball, (0, 0), mask)
        d.ellipse([cx - r, cy - r * 0.9, cx + r, cy + r * 0.9], outline=INK, width=ow)
    elif ref == "football":
        cx, cy, r = 160 * S, 200 * S, 85 * S
        base = color("#A7643A")
        ball, bd = new_layer(320 * S, 320 * S)
        bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=base)
        seam = shade(base, 0.6)
        bd.arc([cx - r * 2.2, cy - r * 0.55, cx + r * 0.25, cy + r * 0.55], 300, 60, fill=seam, width=ow // 2)
        bd.arc([cx - r * 0.25, cy - r * 0.55, cx + r * 2.2, cy + r * 0.55], 120, 240, fill=seam, width=ow // 2)
        bd.line([(cx - r, cy), (cx + r, cy)], fill=seam, width=ow // 2)
        for i in range(-2, 3):
            bd.line([(cx - 12 * S + i * 9 * S, cy - 14 * S), (cx - 12 * S + i * 9 * S, cy + 14 * S)], fill=color("#F1E3C8"), width=3 * S)
        bd.ellipse([cx - r * 0.6, cy - r * 0.72, cx - r * 0.25, cy - r * 0.45], fill=(255, 255, 255, 80))
        mask = Image.new("L", ball.size, 0)
        from PIL import ImageDraw as _D
        _D.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        im.paste(ball, (0, 0), mask)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=ow)
    elif ref == "ball80s":  # white 1980s match ball with dark panels
        cx, cy, r = 160 * S, 200 * S, 85 * S
        ball, bd = new_layer(320 * S, 320 * S)
        bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color("#FBF8F0"))
        dark = color("#2B2135")

        def pent(px, py, pr, rot):
            return [(px + pr * math.cos(math.radians(rot + 72 * k)), py + pr * math.sin(math.radians(rot + 72 * k))) for k in range(5)]
        for k in range(5):
            a = math.radians(-90 + 72 * k)
            bd.line([(cx + r * 0.3 * math.cos(a), cy + r * 0.3 * math.sin(a)), (cx + r * math.cos(a), cy + r * math.sin(a))], fill=dark, width=5 * S)
            bd.polygon(pent(cx + r * 0.98 * math.cos(a), cy + r * 0.98 * math.sin(a), r * 0.33, -90 + 72 * k), fill=dark)
        bd.polygon(pent(cx, cy, r * 0.34, -90), fill=dark)
        mask = Image.new("L", ball.size, 0)
        ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        im.paste(ball, (0, 0), mask)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=INK, width=ow)
    elif ref == "jersey":  # blue football shirt with a glittery silver 10
        b = color("#2F55B0")
        d.polygon([(110 * S, 40 * S), (210 * S, 40 * S), (300 * S, 95 * S), (265 * S, 155 * S), (232 * S, 135 * S), (232 * S, 300 * S),
                   (88 * S, 300 * S), (88 * S, 135 * S), (55 * S, 155 * S), (20 * S, 95 * S)], fill=b, outline=INK, width=ow)
        for x in (112, 148, 184):
            d.rectangle([x * S, 125 * S, (x + 14) * S, 296 * S], fill=shade(b, 0.88))
        d.polygon([(125 * S, 40 * S), (195 * S, 40 * S), (160 * S, 78 * S)], fill=color("#FBF8F0"), outline=INK, width=4 * S)
        d.text((160 * S, 205 * S), "10", font=font("display", 120 * S), fill=color("#D9DDE6"), anchor="mm", stroke_width=4 * S, stroke_fill=INK)
        for sx, sy in ((108, 160), (215, 170), (200, 265), (118, 255)):  # glitter
            d.polygon([(sx * S, (sy - 13) * S), ((sx + 4) * S, (sy - 4) * S), ((sx + 13) * S, sy * S), ((sx + 4) * S, (sy + 4) * S), (sx * S, (sy + 13) * S),
                       ((sx - 4) * S, (sy + 4) * S), ((sx - 13) * S, sy * S), ((sx - 4) * S, (sy - 4) * S)], fill=(255, 255, 255, 255))
    elif ref == "earring":  # sparkling diamond stud
        g = color("#CFE9F5")
        top, mid, tip = 90 * S, 140 * S, 280 * S
        d.polygon([(105 * S, top), (215 * S, top), (265 * S, mid), (160 * S, tip), (55 * S, mid)], fill=g, outline=INK, width=ow)
        d.line([(55 * S, mid), (265 * S, mid)], fill=INK, width=4 * S)
        for x0, x1 in ((105, 125), (215, 195)):
            d.line([(x0 * S, top), (x1 * S, mid), (160 * S, tip)], fill=INK, width=4 * S)
        d.line([(125 * S, mid), (160 * S, top), (195 * S, mid)], fill=INK, width=4 * S)
        d.polygon([(130 * S, 150 * S), (160 * S, 150 * S), (155 * S, 235 * S)], fill=(255, 255, 255, 170))
        for sx, sy, q in ((40, 70, 24), (285, 90, 18), (255, 235, 16)):
            d.polygon([(sx * S, (sy - q) * S), ((sx + q / 4) * S, (sy - q / 4) * S), ((sx + q) * S, sy * S), ((sx + q / 4) * S, (sy + q / 4) * S), (sx * S, (sy + q) * S),
                       ((sx - q / 4) * S, (sy + q / 4) * S), ((sx - q) * S, sy * S), ((sx - q / 4) * S, (sy - q / 4) * S)], fill=color("#F2B632"), outline=INK)
    elif ref == "newspaper":
        d.polygon([(40 * S, 120 * S), (270 * S, 100 * S), (285 * S, 280 * S), (55 * S, 300 * S)], fill=color("#F2EEE4"), outline=INK, width=ow)
        d.rectangle([70 * S, 130 * S, 250 * S, 160 * S], fill=color("#2B2135"))
        for i in range(6):
            d.line([(75 * S, 185 * S + i * 16 * S), (250 * S, 180 * S + i * 16 * S)], fill=color("#9A938A"), width=5 * S)
    elif ref == "trophy":
        g = color("#F2B632")
        d.rounded_rectangle([105 * S, 255 * S, 215 * S, 300 * S], radius=8 * S, fill=color("#6B4A2B"), outline=INK, width=ow)
        d.polygon([(135 * S, 255 * S), (185 * S, 255 * S), (172 * S, 205 * S), (148 * S, 205 * S)], fill=g, outline=INK, width=ow)
        d.chord([85 * S, 40 * S, 235 * S, 230 * S], 0, 180, fill=g, outline=INK, width=ow)
        d.rectangle([85 * S, 40 * S, 235 * S, 135 * S], fill=g)
        d.line([(85 * S, 40 * S), (85 * S, 135 * S)], fill=INK, width=ow)
        d.line([(235 * S, 40 * S), (235 * S, 135 * S)], fill=INK, width=ow)
        d.line([(85 * S, 40 * S), (235 * S, 40 * S)], fill=INK, width=ow)
        for side in (-1, 1):
            hx = 160 * S + side * 95 * S
            d.arc([hx - 40 * S, 60 * S, hx + 40 * S, 150 * S], 270 if side > 0 else 90, 90 if side > 0 else 270, fill=INK, width=ow * 2)
        d.ellipse([110 * S, 60 * S, 135 * S, 120 * S], fill=(255, 255, 255, 110))
    elif ref == "goblet":  # gold goblet + a big pearl (Cleopatra's pearl wager)
        g = color("#F2B632")
        d.rounded_rectangle([110 * S, 280 * S, 210 * S, 305 * S], radius=8 * S, fill=g, outline=INK, width=ow)
        d.rectangle([150 * S, 200 * S, 170 * S, 282 * S], fill=g, outline=INK, width=ow)
        d.chord([80 * S, 70 * S, 240 * S, 230 * S], 0, 180, fill=g, outline=INK, width=ow)
        d.line([(80 * S, 150 * S), (240 * S, 150 * S)], fill=INK, width=ow)
        d.ellipse([95 * S, 140 * S, 225 * S, 162 * S], fill=color("#C9D79A"), outline=INK, width=ow // 2)
        d.ellipse([130 * S, 40 * S, 190 * S, 100 * S], fill=color("#FBF7EE"), outline=INK, width=ow)
        d.ellipse([142 * S, 52 * S, 160 * S, 70 * S], fill=(255, 255, 255, 255))
        d.ellipse([110 * S, 175 * S, 130 * S, 215 * S], fill=(255, 255, 255, 110))
    elif ref == "fish":  # dried salted fish (Antony's fishing prank)
        b = color("#B8A27A")
        d.ellipse([50 * S, 150 * S, 240 * S, 240 * S], fill=b, outline=INK, width=ow)
        d.polygon([(232 * S, 195 * S), (300 * S, 145 * S), (300 * S, 245 * S)], fill=shade(b, 0.85), outline=INK)
        d.ellipse([85 * S, 178 * S, 105 * S, 198 * S], fill=(255, 255, 255, 255), outline=INK, width=3 * S)
        d.line([(88 * S, 182 * S), (102 * S, 194 * S)], fill=INK, width=3 * S)
        d.line([(88 * S, 194 * S), (102 * S, 182 * S)], fill=INK, width=3 * S)
        for k in range(5):
            x = 130 * S + k * 20 * S
            d.arc([x - 14 * S, 165 * S, x + 14 * S, 225 * S], 300, 60, fill=shade(b, 0.7), width=3 * S)
        for k in range(8):
            d.ellipse([(80 + k * 19) * S, (210 + (k % 2) * 6) * S, (85 + k * 19) * S, (215 + (k % 2) * 6) * S], fill=(255, 255, 255, 255))
    elif ref == "scroll":
        pc = color("#EAD9A8")
        d.rectangle([60 * S, 120 * S, 260 * S, 260 * S], fill=pc, outline=INK, width=ow)
        for x in (60, 260):
            d.rounded_rectangle([(x - 18) * S, 105 * S, (x + 18) * S, 275 * S], radius=14 * S, fill=shade(pc, 0.85), outline=INK, width=ow)
        for k in range(5):
            d.line([(90 * S, (145 + k * 24) * S), (230 * S, (145 + k * 24) * S)], fill=color("#7A5A3A"), width=5 * S)
    elif ref == "basket":  # fig basket with a small, friendly cartoon snake peeking out
        bc = color("#B8843E")
        gc = color("#2FA45A")
        d.polygon([(70 * S, 190 * S), (250 * S, 190 * S), (225 * S, 300 * S), (95 * S, 300 * S)], fill=bc, outline=INK, width=ow)
        for k in range(4):
            y = (210 + k * 24) * S
            d.line([(80 * S + k * 6 * S, y), (240 * S - k * 6 * S, y)], fill=shade(bc, 0.75), width=4 * S)
        for fx in (105, 140, 215):
            d.ellipse([(fx - 22) * S, 160 * S, (fx + 22) * S, 205 * S], fill=color("#6B2D5C"), outline=INK, width=4 * S)
        pts = [(175 * S, 195 * S), (190 * S, 150 * S), (170 * S, 115 * S), (190 * S, 80 * S)]
        d.line(pts, fill=INK, width=30 * S, joint="curve")
        d.line(pts, fill=gc, width=20 * S, joint="curve")
        d.ellipse([172 * S, 55 * S, 220 * S, 95 * S], fill=gc, outline=INK, width=4 * S)
        d.ellipse([196 * S, 64 * S, 208 * S, 76 * S], fill=(255, 255, 255, 255))
        d.ellipse([200 * S, 67 * S, 206 * S, 73 * S], fill=INK)
        d.line([(218 * S, 82 * S), (236 * S, 86 * S)], fill=color("#C9473A"), width=4 * S)
    elif ref == "coin":
        g = color("#F2B632")
        d.ellipse([40 * S, 40 * S, 280 * S, 280 * S], fill=g, outline=INK, width=ow)
        d.ellipse([60 * S, 60 * S, 260 * S, 260 * S], outline=shade(g, 0.7), width=4 * S)
        gd = shade(g, 0.72)  # profile: forehead, long nose, chin, bun
        d.polygon([(150 * S, 95 * S), (175 * S, 110 * S), (180 * S, 140 * S), (200 * S, 160 * S), (180 * S, 168 * S), (182 * S, 190 * S),
                   (165 * S, 205 * S), (150 * S, 235 * S), (115 * S, 235 * S), (110 * S, 120 * S)], fill=gd)
        d.ellipse([95 * S, 100 * S, 140 * S, 145 * S], fill=gd)
        d.line([(115 * S, 125 * S), (170 * S, 112 * S)], fill=color("#FBF0C8"), width=5 * S)
    elif ref == "shoe_box":
        d.polygon([(60 * S, 180 * S), (260 * S, 180 * S), (250 * S, 290 * S), (70 * S, 290 * S)], fill=color("wood"), outline=INK, width=ow)
        d.rectangle([150 * S, 110 * S, 170 * S, 180 * S], fill=shade("wood", 0.8), outline=INK, width=ow // 2)
        d.rounded_rectangle([110 * S, 100 * S, 210 * S, 125 * S], radius=10 * S, fill=shade("wood", 0.9), outline=INK, width=ow // 2)
    out = downsample(im)
    return out.crop(out.getbbox())


def _carpet(state: str, q: float) -> Image.Image:
    """Patterned carpet: rolled = a long roll seen side-on; open = unrolled flat (q animates the unrolling)."""
    S = SS
    o = q if state == "open" else 1 - q
    im, d = new_layer(620 * S, 260 * S)
    ow = 6 * S
    red, gold, blue = color("#B3362E"), color("#E8B84A"), color("#2E4FA8")
    L = 520 * S * max(o, 0.0)
    y1 = 250 * S
    if L > 30 * S:  # the flat, unrolled part
        d.rectangle([40 * S, y1 - 46 * S, 40 * S + L, y1], fill=red, outline=INK, width=ow)
        d.rectangle([52 * S, y1 - 36 * S, 28 * S + L, y1 - 10 * S], outline=gold, width=5 * S)
        k = 0
        x = 80 * S
        while x < 20 * S + L:
            d.polygon([(x, y1 - 23 * S), (x + 14 * S, y1 - 33 * S), (x + 28 * S, y1 - 23 * S), (x + 14 * S, y1 - 13 * S)], fill=blue if k % 2 else gold)
            x += 46 * S
            k += 1
    r = (40 + 50 * (1 - o)) * S  # the roll
    rx = 40 * S + L
    if (1 - o) > 0.02:
        length = 200 * S
        d.rectangle([rx - r * 0.2, y1 - 2 * r, rx + length, y1], fill=red, outline=INK, width=ow)
        for k in range(1, 6):
            x = rx + length * k / 6
            d.line([(x, y1 - 2 * r + 6 * S), (x, y1 - 6 * S)], fill=gold, width=6 * S)
        d.ellipse([rx + length - r * 0.6, y1 - 2 * r, rx + length + r * 0.6, y1], fill=shade(red, 0.8), outline=INK, width=ow)
        d.arc([rx + length - r * 0.4, y1 - 1.6 * r, rx + length + r * 0.4, y1 - 0.4 * r], 0, 300, fill=gold, width=5 * S)
    out = downsample(im)
    return out.crop(out.getbbox())


def _ship(state: str) -> Image.Image:
    S = SS
    im, d = new_layer(760 * S, 520 * S)
    ow = 6 * S
    war = state == "war"
    hull = color("#6B4A2B") if war else color("#E8B84A")
    sail = color("#B3362E") if war else color("#6B2D7A")
    d.line([(380 * S, 380 * S), (380 * S, 60 * S)], fill=INK, width=14 * S)
    d.line([(380 * S, 380 * S), (380 * S, 60 * S)], fill=color("#7A5030"), width=8 * S)
    d.line([(230 * S, 80 * S), (530 * S, 80 * S)], fill=INK, width=10 * S)
    d.polygon([(240 * S, 84 * S), (520 * S, 84 * S), (540 * S, 320 * S), (220 * S, 320 * S)], fill=sail, outline=INK)
    d.line([(240 * S, 84 * S), (520 * S, 84 * S), (540 * S, 320 * S), (220 * S, 320 * S), (240 * S, 84 * S)], fill=INK, width=ow)
    if not war:  # sun emblem on the royal sail
        d.ellipse([330 * S, 150 * S, 430 * S, 250 * S], fill=color("#E8B84A"), outline=INK, width=4 * S)
    hp = [(40 * S, 330 * S), (720 * S, 330 * S), (660 * S, 450 * S), (120 * S, 450 * S)]
    d.polygon(hp, fill=hull, outline=INK)
    d.line(hp + [hp[0]], fill=INK, width=ow)
    d.line([(40 * S, 330 * S), (10 * S, 250 * S)], fill=INK, width=16 * S)  # curled stern
    d.line([(40 * S, 330 * S), (10 * S, 250 * S)], fill=hull, width=8 * S)
    if war:
        d.polygon([(660 * S, 430 * S), (750 * S, 445 * S), (660 * S, 460 * S)], fill=color("#9A9A9A"), outline=INK)  # ram
        for k in range(6):
            d.ellipse([(150 + k * 85) * S, 360 * S, (180 + k * 85) * S, 390 * S], fill=color("#C9473A"), outline=INK, width=3 * S)
    else:
        d.line([(60 * S, 360 * S), (700 * S, 360 * S)], fill=color("#FBF0C8"), width=6 * S)
    for k in range(8):  # oars
        x = (140 + k * 65) * S
        d.line([(x, 420 * S), (x - 40 * S, 510 * S)], fill=INK, width=9 * S)
        d.line([(x, 420 * S), (x - 40 * S, 510 * S)], fill=color("#D9D9DE") if not war else color("#B89D6B"), width=4 * S)
    out = downsample(im)
    return out.crop(out.getbbox())


def prop_sprite(ref: str, state: str | None, progress: float) -> Image.Image:
    if ref == "carpet":
        return _carpet_cached(state or "rolled", round(progress * 12) / 12)
    if ref == "ship":
        return _ship_cached(state or "gold")
    if ref == "suitcase":
        q = round(progress * 12) / 12
        return _suitcase_cached(state or "open", q)
    return _static(ref)


@lru_cache(maxsize=64)
def _suitcase_cached(state: str, q: float) -> Image.Image:
    return suitcase(state, q)


@lru_cache(maxsize=32)
def _carpet_cached(state: str, q: float) -> Image.Image:
    return _carpet(state, q)


@lru_cache(maxsize=4)
def _ship_cached(state: str) -> Image.Image:
    return _ship(state)
