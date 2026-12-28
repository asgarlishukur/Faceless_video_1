"""Code-drawn props. `progress` animates state changes (e.g. suitcase lid closing)."""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image, ImageDraw

from . import tesla
from .draw import INK, SS, color, downsample, font, new_layer, shade
from .plevna import PLEVNA, plevna_prop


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
    elif ref in ("pigeon", "tiger", "gorilla", "cage", "bathtub", "rolls", "gift_box", "money", "ice_glove"):
        return _big(ref)
    elif ref in EPIC:
        return _epic(ref)
    elif ref in STEPPE:
        return _steppe(ref)
    elif ref in CRUSADE:
        return _crusade(ref)
    elif ref in tesla.PROPS:
        return tesla.prop(ref)
    elif ref in PLEVNA:
        return plevna_prop(ref)
    elif ref in ENVER:
        return _enver(ref)
    elif ref in SAFAVID:
        return _safavid(ref)
    elif ref in REBEL:
        return _rebel(ref)
    elif ref in SCIENCE:
        return _science(ref)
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


def _big(ref: str) -> Image.Image:
    """Animals and rich-boxer objects, drawn on a larger canvas."""
    S = SS
    im, d = new_layer(620 * S, 520 * S)
    ow = 6 * S

    def el(x0, y0, x1, y1, c, w=ow, o=INK):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=o, width=w)

    def pg(pts, c, w=ow):
        q = [(x * S, y * S) for x, y in pts]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")
    white = (255, 255, 255, 255)
    if ref == "pigeon":
        g, g2 = color("#9FB0C2"), color("#6F8299")
        for x in (270, 310):
            ln([(x, 380), (x, 440), (x + 22, 440)], INK, 12)
            ln([(x, 380), (x, 440), (x + 22, 440)], color("#E0705A"), 6)
        pg([(150, 290), (40, 330), (50, 375), (190, 360)], g2)
        el(130, 210, 410, 400, g)
        pg([(330, 270), (345, 150), (430, 150), (415, 300)], color("#5FA08A"))
        el(330, 90, 450, 205, g)
        pg([(445, 135), (495, 152), (445, 168)], color("#F2B632"), 4 * S)
        el(385, 122, 415, 152, color("#F28C3A"), 3 * S)
        el(394, 131, 406, 143, INK)
        pg([(170, 270), (320, 260), (270, 345), (120, 350)], g2)
        ln([(165, 325), (285, 312)], INK, 8)
        ln([(190, 296), (300, 285)], INK, 8)
    elif ref == "tiger":
        w, st, pk = color("#FAF6EC"), color("#2B2530"), color("#F0A0A8")
        ln([(150, 440), (70, 420), (60, 340), (95, 310)], INK, 40)
        ln([(150, 440), (70, 420), (60, 340), (95, 310)], w, 28)
        for a_, b_ in (((52, 385), (82, 378)), ((50, 350), (80, 350)), ((85, 440), (95, 412))):
            ln([a_, b_], st, 9)
        el(130, 190, 430, 490, w)
        for x in (210, 330):
            d.rounded_rectangle([x * S, 330 * S, (x + 74) * S, 495 * S], radius=30 * S, fill=w, outline=INK, width=ow)
            for q_ in (375, 410, 445):
                ln([(x + 4, q_), (x + 28, q_ + 8)], st, 8)
        for y in (250, 290, 330):
            ln([(140 + (y - 250) * 0.0, y + 14), (195, y)], st, 11)
            ln([(424, y + 14), (372, y)], st, 11)
        for sx in (-1, 1):
            el(300 + sx * 95 - 36, 28, 300 + sx * 95 + 36, 100, w)
            el(300 + sx * 95 - 18, 46, 300 + sx * 95 + 18, 84, pk, 0)
        el(170, 40, 430, 270, w)
        for x0, x1 in ((300, 300), (270, 278), (330, 322)):
            ln([(x0, 50 if x0 == 300 else 56), (x1, 96)], st, 11)
        for sx in (-1, 1):
            for y in (140, 170, 200):
                ln([(300 + sx * 122, y), (300 + sx * 86, y + 6)], st, 10)
            el(300 + sx * 50 - 23, 118, 300 + sx * 50 + 23, 166, color("#9FD3EA"), 5 * S)
            el(300 + sx * 50 - 9, 130, 300 + sx * 50 + 9, 156, INK)
            el(300 + sx * 27 - 32, 186, 300 + sx * 27 + 32, 240, white, 4 * S)
            for y in (206, 220):
                ln([(300 + sx * 44, y), (300 + sx * 96, y + (y - 212))], INK, 2.5)
        pg([(278, 172), (322, 172), (300, 198)], pk, 4 * S)
    elif ref == "gorilla":
        f, sk, sl = color("#3A3640"), color("#6E6570"), color("#A9ADB5")
        el(110, 170, 510, 500, f)
        d.chord([150 * S, 176 * S, 470 * S, 420 * S], 200, 340, fill=sl)
        for x in (70, 440):
            d.rounded_rectangle([x * S, 220 * S, (x + 110) * S, 490 * S], radius=52 * S, fill=f, outline=INK, width=ow)
            d.rounded_rectangle([(x - 4) * S, 440 * S, (x + 114) * S, 500 * S], radius=26 * S, fill=sk, outline=INK, width=ow)
        el(230, 300, 390, 450, shade(f, 1.35), 0)
        el(195, 25, 425, 285, f)
        pg([(235, 60), (310, 5), (385, 60)], f)
        el(218, 110, 402, 270, sk, 4 * S)
        d.rounded_rectangle([225 * S, 108 * S, 395 * S, 142 * S], radius=16 * S, fill=f, outline=INK, width=3 * S)
        for sx in (-1, 1):
            el(310 + sx * 40 - 15, 140, 310 + sx * 40 + 15, 168, white, 3 * S)
            el(310 + sx * 40 - 6, 147, 310 + sx * 40 + 6, 162, INK)
            el(310 + sx * 16 - 9, 184, 310 + sx * 16 + 9, 200, INK)
        d.arc([255 * S, 215 * S, 365 * S, 270 * S], 200, 340, fill=INK, width=6 * S)
    elif ref == "cage":
        d.rectangle([20 * S, 20 * S, 600 * S, 48 * S], fill=color("#8C929C"), outline=INK, width=ow)
        d.rectangle([20 * S, 480 * S, 600 * S, 508 * S], fill=color("#8C929C"), outline=INK, width=ow)
        for x in range(35, 600, 88):
            d.rectangle([x * S, 40 * S, (x + 20) * S, 488 * S], fill=color("#B4BAC4"), outline=INK, width=4 * S)
    elif ref == "bathtub":
        g = color("#F2B632")
        for x in (150, 440):
            pg([(x, 420), (x + 50, 420), (x + 38, 480), (x + 8, 480)], shade(g, 0.8))
        pg([(70, 230), (550, 230), (505, 400), (460, 435), (160, 435), (115, 400)], g)
        d.rounded_rectangle([45 * S, 205 * S, 575 * S, 248 * S], radius=20 * S, fill=shade(g, 1.12), outline=INK, width=ow)
        for k, (x, y, r) in enumerate(((130, 190, 34), (185, 170, 44), (250, 185, 38), (315, 165, 48), (385, 186, 38), (445, 172, 42), (500, 195, 30))):
            el(x - r, y - r, x + r, y + r, white, 4 * S)
        d.rounded_rectangle([45 * S, 205 * S, 575 * S, 248 * S], radius=20 * S, fill=shade(g, 1.12), outline=INK, width=ow)
        ln([(130, 285), (155, 375)], color("#FBE3A0"), 14)
        ln([(170, 285), (180, 335)], color("#FBE3A0"), 8)
    elif ref == "rolls":
        c = color("#C9CED6")
        pg([(170, 270), (215, 180), (420, 180), (475, 270)], shade(c, 0.95))
        pg([(200, 262), (232, 198), (312, 198), (312, 262)], color("#8EC5EA"), 4 * S)
        pg([(328, 262), (328, 198), (408, 198), (448, 262)], color("#8EC5EA"), 4 * S)
        d.rounded_rectangle([25 * S, 262 * S, 600 * S, 375 * S], radius=26 * S, fill=c, outline=INK, width=ow)
        ln([(40, 312), (590, 312)], shade(c, 0.7), 5)
        d.rectangle([568 * S, 262 * S, 604 * S, 352 * S], fill=color("#EEF1F5"), outline=INK, width=4 * S)  # grille
        for y in (280, 298, 316, 334):
            ln([(572, y), (600, y)], INK, 2.5)
        pg([(574, 262), (586, 232), (596, 262)], color("#F2B632"), 3 * S)
        el(528, 278, 562, 312, color("#FFF2B8"), 4 * S)
        d.rounded_rectangle([18 * S, 352 * S, 612 * S, 380 * S], radius=10 * S, fill=color("#EEF1F5"), outline=INK, width=4 * S)
        for x in (140, 480):
            el(x - 56, 322, x + 56, 434, INK)
            el(x - 30, 348, x + 30, 408, color("#EEF1F5"), 4 * S)
            el(x - 9, 369, x + 9, 387, INK)
        ln([(330, 292), (358, 292)], INK, 6)
    elif ref == "gift_box":
        r = color("#C8322E")
        pg([(170, 90), (440, 60), (450, 110), (180, 142)], shade(r, 1.1))
        ear = color("#8A5636")
        el(245, 135, 365, 300, ear)
        d.arc([268 * S, 158 * S, 345 * S, 270 * S], 150, 60, fill=shade(ear, 0.6), width=9 * S)
        el(282, 205, 320, 250, shade(ear, 0.65), 0)
        d.rectangle([165 * S, 255 * S, 455 * S, 470 * S], fill=r, outline=INK, width=ow)
        d.rectangle([288 * S, 258 * S, 332 * S, 467 * S], fill=color("#F2B632"), outline=INK, width=4 * S)
    elif ref == "money":
        g = color("#5FA56A")
        for k in range(5):
            y = 380 - k * 42
            x = 140 + (k % 2) * 14
            d.rounded_rectangle([x * S, y * S, (x + 320) * S, (y + 58) * S], radius=8 * S, fill=shade(g, 0.8 + 0.08 * k), outline=INK, width=ow)
            d.rectangle([(x + 130) * S, y * S, (x + 190) * S, (y + 58) * S], fill=color("#F4EFE0"), outline=INK, width=3 * S)
        d.text((300 * S, 240 * S), "$", font=font("display", 52 * S), fill=INK, anchor="mm")
    elif ref == "ice_glove":
        c = color("#BFE3F0")
        for x, y, r_ in ((205, 110, 30), (270, 75, 32), (335, 85, 32), (395, 130, 28)):
            d.rounded_rectangle([(x - r_) * S, y * S, (x + r_) * S, 330 * S], radius=r_ * S, fill=c, outline=INK, width=ow)
        d.rounded_rectangle([170 * S, 230 * S, 430 * S, 430 * S], radius=70 * S, fill=c, outline=INK, width=ow)
        d.rectangle([182 * S, 236 * S, 418 * S, 300 * S], fill=c)
        d.rounded_rectangle([255 * S, 420 * S, 345 * S, 480 * S], radius=12 * S, fill=c, outline=INK, width=ow)
        ln([(248, 424), (352, 424)], color("#C8322E"), 12)
        for x, y in ((230, 330), (300, 300), (360, 350), (290, 375)):
            d.rounded_rectangle([(x - 22) * S, (y - 20) * S, (x + 22) * S, (y + 20) * S], radius=6 * S, fill=(255, 255, 255, 230), outline=INK, width=3 * S)
    out = downsample(im)
    return out.crop(out.getbbox())


SCIENCE = ("compass", "violin", "parrot", "brain_jar", "sailboat", "nobel", "letter", "sundial", "sandals", "baby", "chair", "drawer", "buick", "hut", "eclipse", "cooler")


def _science(ref: str) -> Image.Image:
    """Objects from a scientist's life (Einstein episode), drawn on a larger canvas."""
    S = SS
    im, d = new_layer(620 * S, 520 * S)
    ow = 6 * S
    white, gold, wood, paper_ = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#FBF5E4")

    def el(x0, y0, x1, y1, c, w=ow, o=INK):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=o, width=w)

    def pg(pts, c, w=ow):
        q = [(x * S, y * S) for x, y in pts]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def rr(x0, y0, x1, y1, c, r=12, w=ow):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=c, outline=INK, width=w)
    if ref == "compass":
        rr(280, 20, 340, 80, gold, 20)
        el(120, 60, 500, 440, gold)
        el(155, 95, 465, 405, paper_)
        for k in range(12):
            a = math.radians(k * 30)
            r0 = 126 if k % 3 else 112
            ln([(310 + r0 * math.cos(a), 250 + r0 * math.sin(a)), (310 + 142 * math.cos(a), 250 + 142 * math.sin(a))], INK, 5)
        pg([(385, 145), (328, 262), (292, 238)], color("#C8322E"), 4 * S)
        pg([(235, 355), (292, 238), (328, 262)], color("#5C7FA8"), 4 * S)
        el(294, 234, 326, 266, gold, 4 * S)
    elif ref == "violin":
        w = color("#B5602C")
        ln([(300, 20), (300, 260)], INK, 40)
        el(215, 170, 385, 320, w)
        el(185, 280, 415, 500, w)
        d.rectangle([232 * S, 262 * S, 368 * S, 340 * S], fill=w)
        el(196, 268, 236, 330, (0, 0, 0, 0), 0, None)
        ln([(300, 20), (300, 300)], color("#3A2A22"), 28)
        for x in (291, 297, 303, 309):
            ln([(x, 40), (x, 440)], paper_, 2)
        rr(262, 372, 338, 384, color("#E8C98A"), 4, 3 * S)
        for q in (-1, 1):
            d.arc([(300 + q * 58 - 14) * S, 330 * S, (300 + q * 58 + 14) * S, 405 * S], 90 if q == 1 else 270, 270 if q == 1 else 90, fill=INK, width=6 * S)
            ln([(300 + q * 14, 45), (300 + q * 40, 45)], INK, 12)
        ln([(470, 60), (520, 490)], INK, 12)
        ln([(470, 60), (520, 490)], wood, 6)
    elif ref == "parrot":
        g, r = color("#3FA65A"), color("#D8433A")
        ln([(120, 455), (500, 455)], INK, 22)
        ln([(120, 455), (500, 455)], wood, 12)
        pg([(300, 380), (360, 380), (400, 510), (330, 515)], color("#2F6FB5"))
        el(220, 170, 400, 440, g)
        pg([(330, 220), (400, 270), (395, 400), (340, 380)], color("#2F6FB5"))
        el(215, 60, 385, 230, r)
        el(222, 100, 302, 190, white, 4 * S)
        el(248, 122, 282, 160, INK)
        ln([(236, 112), (292, 128)], INK, 7)  # a gloomy eyelid
        pg([(228, 135), (165, 165), (185, 225), (215, 195), (240, 185)], gold)
        for x in (270, 330):
            ln([(x, 430), (x, 462)], INK, 14)
    elif ref == "brain_jar":
        rr(170, 90, 450, 500, color("#CFEAF0"), 40)
        d.rounded_rectangle([180 * S, 170 * S, 440 * S, 490 * S], radius=34 * S, fill=color("#F3DFA0"))
        pk = color("#F0A3AC")
        for x, y, q in ((250, 290, 62), (310, 262, 66), (370, 290, 62), (275, 350, 60), (345, 350, 60)):
            el(x - q, y - q, x + q, y + q, pk, 5 * S)
        for x, y, q in ((250, 290, 56), (310, 262, 60), (370, 290, 56), (275, 350, 54), (345, 350, 54)):
            el(x - q, y - q, x + q, y + q, pk, 0)
        for box, a0, a1 in (((215, 250, 285, 320), 150, 350), ((270, 215, 345, 290), 170, 20), ((335, 255, 405, 325), 200, 40), ((240, 320, 310, 390), 180, 20), ((315, 320, 385, 385), 160, 10)):
            d.arc([v * S for v in box], a0, a1, fill=shade(pk, 0.65), width=7 * S)
        rr(155, 45, 465, 110, color("#8C929C"), 14)
        rr(225, 425, 395, 480, paper_, 6, 4 * S)
        d.text((310 * S, 452 * S), "A. E.", font=font("display", 40 * S), fill=INK, anchor="mm")
        ln([(200, 190), (200, 400)], white, 10)
    elif ref == "sailboat":
        ln([(300, 30), (300, 400)], INK, 14)
        pg([(312, 40), (312, 350), (510, 350)], paper_)
        pg([(288, 80), (288, 350), (150, 350)], color("#E9B949"))
        pg([(80, 385), (550, 385), (480, 490), (160, 490)], wood)
        ln([(100, 415), (530, 415)], paper_, 8)
        d.text((315 * S, 452 * S), "TİNEF", font=font("display", 42 * S), fill=paper_, anchor="mm")
    elif ref == "nobel":
        pg([(230, 20), (290, 20), (330, 190), (280, 200)], color("#2F6FB5"))
        pg([(390, 20), (330, 20), (290, 190), (340, 200)], color("#2F6FB5"))
        el(160, 160, 460, 460, gold)
        el(186, 186, 434, 434, None, 5 * S, shade(gold, 0.7))
        gd = shade(gold, 0.72)
        el(262, 222, 352, 330, gd, 0)
        d.chord([225 * S, 325 * S, 395 * S, 480 * S], 180, 360, fill=gd)
        d.text((310 * S, 400 * S), "NOBEL", font=font("display", 44 * S), fill=paper_, anchor="mm", stroke_width=3 * S, stroke_fill=INK)
    elif ref == "letter":
        pg([(130, 40), (470, 20), (500, 480), (160, 500)], paper_)
        ln([(170, 95), (330, 86)], INK, 12)
        for k in range(8):
            y = 145 + k * 32
            ln([(174 + k * 2, y), (438 + (k % 3) * 8, y - 14)], color("#9A938A"), 7)
        ln([(300, 440), (330, 405), (345, 445), (375, 400), (395, 440), (450, 420)], color("#2E4FA8"), 7)
    elif ref == "sundial":
        st = color("#B9B2A2")
        pg([(250, 260), (370, 260), (390, 470), (230, 470)], st)
        rr(195, 455, 425, 505, shade(st, 0.9), 8)
        el(110, 170, 510, 310, st)
        el(140, 186, 480, 290, shade(st, 1.12), 4 * S)
        for k in range(9):
            a = math.radians(180 + k * 22.5)
            ln([(310 + 130 * math.cos(a), 240 + 40 * math.sin(a)), (310 + 156 * math.cos(a), 240 + 47 * math.sin(a))], INK, 5)
        pg([(310, 252), (310, 90), (400, 246)], gold)
    elif ref == "sandals":
        for x in (120, 340):
            el(x, 130, x + 170, 480, color("#C98B4E"))
            el(x + 18, 150, x + 152, 462, shade(color("#C98B4E"), 1.2), 3 * S)
            for a_, b_ in (((x + 8, 250), (x + 162, 210)), ((x + 8, 210), (x + 162, 250)), ((x + 10, 370), (x + 160, 370))):
                ln([a_, b_], INK, 34)
                ln([a_, b_], color("#7A4A2A"), 22)
    elif ref == "baby":
        rr(110, 260, 510, 480, wood, 50)
        el(180, 160, 440, 420, paper_)
        el(225, 120, 395, 290, color("#F3CDAE"))
        for q in (-1, 1):
            el(310 + q * 34 - 11, 190, 310 + q * 34 + 11, 216, INK)
        d.arc([285 * S, 215 * S, 335 * S, 255 * S], 20, 160, fill=INK, width=6 * S)
        d.arc([290 * S, 96 * S, 340 * S, 146 * S], 120, 380, fill=color("#5A3A24"), width=9 * S)
        rr(110, 320, 510, 480, color("#E79AAE"), 40)
        for x in (190, 310, 430):
            el(x - 16, 385, x + 16, 417, white, 0)
    elif ref == "chair":
        for a_, b_ in (((190, 40), (190, 490)), ((400, 290), (420, 490)), ((250, 300), (250, 480)), ((370, 40), (370, 300))):
            ln([a_, b_], INK, 36)
            ln([a_, b_], wood, 24)
        for y in (80, 150, 220):
            rr(180, y, 382, y + 34, wood, 8)
        rr(165, 280, 440, 325, shade(wood, 1.15), 10)
    elif ref == "drawer":
        rr(70, 60, 550, 500, wood, 14)
        rr(100, 90, 520, 200, shade(wood, 1.12), 8)
        el(290, 132, 330, 160, gold, 4 * S)
        for k, (x, y) in enumerate(((150, 215), (230, 195), (310, 210), (390, 198))):
            pg([(x, y), (x + 95, y - 12), (x + 105, y + 110), (x + 8, y + 115)], paper_, 4 * S)
            ln([(x + 18, y + 28), (x + 82, y + 20)], color("#9A938A"), 6)
            ln([(x + 20, y + 48), (x + 84, y + 40)], color("#9A938A"), 6)
        rr(80, 290, 540, 440, shade(wood, 1.2), 8)
        rr(180, 325, 440, 400, paper_, 6, 4 * S)
        d.text((310 * S, 362 * S), "FİZİKA", font=font("display", 52 * S), fill=INK, anchor="mm")
    elif ref == "buick":
        c = color("#7A2E3A")
        pg([(170, 270), (225, 185), (430, 185), (490, 270)], c)
        pg([(200, 262), (240, 202), (318, 202), (318, 262)], color("#8EC5EA"), 4 * S)
        pg([(334, 262), (334, 202), (418, 202), (458, 262)], color("#8EC5EA"), 4 * S)
        rr(25, 262, 600, 378, c, 26)
        ln([(40, 320), (590, 320)], color("#C9CED6"), 8)
        el(556, 285, 594, 315, color("#FFF2B8"), 4 * S)
        for x in (140, 480):
            el(x - 56, 322, x + 56, 434, INK)
            el(x - 28, 350, x + 28, 406, color("#C9CED6"), 4 * S)
    elif ref == "hut":
        rr(110, 230, 510, 490, wood, 4)
        for y in (280, 330, 380, 430):
            ln([(116, y), (504, y)], shade(wood, 0.7), 5)
        pg([(60, 245), (310, 50), (560, 245)], color("#D9A53C"))
        rr(270, 330, 350, 490, color("#5A3A24"), 4)
        rr(150, 300, 230, 370, color("#8EC5EA"), 4)
        rr(390, 300, 470, 370, color("#8EC5EA"), 4)
    elif ref == "eclipse":
        for k in range(16):
            a = math.radians(k * 22.5)
            q = 250 if k % 2 else 215
            pg([(310 + 165 * math.cos(a - 0.12), 260 + 165 * math.sin(a - 0.12)), (310 + q * math.cos(a), 260 + q * math.sin(a)), (310 + 165 * math.cos(a + 0.12), 260 + 165 * math.sin(a + 0.12))], gold, 4 * S)
        el(140, 90, 480, 430, gold)
        el(165, 115, 455, 405, color("#241C3A"))
    elif ref == "cooler":
        rr(90, 60, 530, 270, color("#2F7FB5"), 18)
        rr(75, 30, 545, 100, paper_, 16)
        rr(230, 150, 390, 210, paper_, 8, 4 * S)
        d.text((310 * S, 180 * S), "PİVƏ", font=font("display", 44 * S), fill=INK, anchor="mm")
        rr(130, 270, 490, 500, color("#C99A5E"), 4)
        ln([(130, 330), (490, 330)], shade(color("#C99A5E"), 0.7), 5)
        d.text((310 * S, 420 * S), "BEYİN?", font=font("display", 58 * S), fill=INK, anchor="mm")
    out = downsample(im)
    return out.crop(out.getbbox())


EPIC = ("qirat", "wild_horse", "durat", "foals", "sky_stone", "misri_sword", "awl", "calf", "ox", "musket", "musket_shot", "saz", "seal_letter", "treasure", "plov", "foam_spring", "ferman", "epic_book")


def _horse(d, S, ow, coat, mane, ox=0, oy=0, k=1.0, saddle=None, lean=False):
    """Side-view horse facing right on a 700x560 canvas (k scales it, ox/oy move it)."""
    def q(pts):
        return [((ox + x * k) * S, (oy + y * k) * S) for x, y in pts]

    def shape(pts, c, w=None, smooth=False):
        if smooth:  # Catmull-Rom through the points: round body, neck, mane and tail
            n, out = len(pts), []
            for i in range(n):
                p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
                for j in range(5):
                    t = j / 5
                    out.append(tuple(0.5 * (2 * p1[m] + (p2[m] - p0[m]) * t + (2 * p0[m] - 5 * p1[m] + 4 * p2[m] - p3[m]) * t * t + (3 * p1[m] - p0[m] - 3 * p2[m] + p3[m]) * t ** 3) for m in (0, 1)))
            pts = out
        d.polygon(q(pts), fill=c)
        d.line(q(pts + pts[:2]), fill=INK, width=w or ow, joint="curve")
    far = shade(coat, 0.72)
    b = 14 if lean else 0
    for x, dx in ((215, -22), (455, 26)):  # far legs
        shape([(x - 20, 330), (x + 24, 330), (x + 12 + dx, 430), (x + 10 + dx, 518), (x - 16 + dx, 518), (x - 12 + dx, 430)], far)
    shape([(118, 215), (70, 230), (34, 300), (40, 400), (66, 425), (78, 330), (124, 268)], mane, smooth=True)  # tail
    for x, dx in ((160, 0), (420, 0)):  # near legs
        shape([(x - 28, 320), (x + 34, 320), (x + 17 + dx, 430), (x + 15 + dx, 522), (x - 17 + dx, 522), (x - 15 + dx, 430)], coat)
    for x in (160, 420, 193, 481):
        shape([(x - 19, 512), (x + 17, 512), (x + 25, 540), (x - 22, 540)], (58, 46, 42, 255), int(ow * 0.7))
    shape([(108, 250), (125, 205), (180, 190 + b), (270, 208 + b), (360, 206 + b), (415, 175), (470, 95), (515, 60), (545, 64), (590, 105), (640, 150), (650, 178), (628, 196), (590, 186),
           (545, 172), (520, 215), (498, 290), (462, 345), (380, 366 - b), (270, 372 - 2 * b), (180, 358 - b), (125, 318)], coat, smooth=True)
    shape([(512, 64), (516, 22), (540, 60)], coat)  # ear
    shape([(520, 52), (492, 50), (452, 92), (420, 140), (396, 184), (420, 196), (450, 160), (440, 204), (470, 168), (482, 130), (500, 108), (528, 84)], mane, smooth=True)  # mane
    d.ellipse([(ox + 556 * k) * S, (oy + 96 * k) * S, (ox + 582 * k) * S, (oy + 124 * k) * S], fill=(255, 255, 255, 255), outline=INK, width=int(ow * 0.6))
    d.ellipse([(ox + 566 * k) * S, (oy + 102 * k) * S, (ox + 580 * k) * S, (oy + 120 * k) * S], fill=INK)
    d.ellipse([(ox + 626 * k) * S, (oy + 160 * k) * S, (ox + 636 * k) * S, (oy + 170 * k) * S], fill=INK)
    d.line(q([(608, 182), (626, 180)]), fill=INK, width=int(ow * 0.6))
    if saddle:
        shape([(236, 196), (258, 178), (300, 206), (352, 200), (372, 168), (390, 180), (384, 292), (246, 296)], saddle)
        shape([(262, 290), (372, 288), (368, 312), (266, 314)], color("#F2B632"), int(ow * 0.6))
        for a_, c_ in ((INK, 15), (color("#8A4A2A"), 8)):
            d.line(q([(604, 118), (596, 186)]), fill=a_, width=int(c_ * k * S))
            d.line(q([(600, 172), (500, 190), (384, 196)]), fill=a_, width=int(c_ * k * S), joint="curve")


def _epic(ref: str) -> Image.Image:
    """Objects of the Koroghlu epic, drawn on a larger canvas."""
    S = SS
    im, d = new_layer(700 * S, 560 * S)
    ow = 6 * S
    white, gold, wood, paper_, steel = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#FBF5E4"), color("#C9D2DC")

    def el(x0, y0, x1, y1, c, w=ow):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=INK, width=w)

    def pg(pts, c, w=ow):
        q = [(x * S, y * S) for x, y in pts]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def star(x, y, r, c=gold, n=4):
        pg([(x + (r if j % 2 == 0 else r * 0.36) * math.sin(math.pi * j / n), y - (r if j % 2 == 0 else r * 0.36) * math.cos(math.pi * j / n)) for j in range(2 * n)], c, 3 * S)
    if ref == "qirat":
        _horse(d, S, ow, color("#DDE1E6"), color("#4A4C58"), saddle=color("#B3362E"))
    elif ref == "wild_horse":  # Qirat / the sea stallion without a saddle
        _horse(d, S, ow, color("#DDE1E6"), color("#4A4C58"))
    elif ref == "durat":
        _horse(d, S, ow, color("#B9743C"), color("#3A2418"), saddle=color("#2F5F8A"))
    elif ref == "foals":  # two skinny, unpromising foals
        _horse(d, S, ow, color("#C9CDD3"), color("#5A5C66"), 0, 190, 0.66, lean=True)
        _horse(d, S, ow, color("#B9743C"), color("#3A2418"), 250, 225, 0.6, lean=True)
    elif ref in ("calf", "ox"):
        ox_ = ref == "ox"
        c, sp = (color("#8A5A3A"), color("#6B4229")) if ox_ else (color("#F1E7D6"), color("#B06A3C"))
        for x in (190, 440):
            pg([(x, 340), (x + 48, 340), (x + 42, 500), (x + 4, 500)], shade(c, 0.75))
        ln([(112, 240), (70, 300), (78, 400)], INK, 16)
        pg([(100, 235), (150, 200), (300, 195 if ox_ else 208), (440, 180), (500, 215), (505, 320), (460, 385), (150, 385), (104, 330)], c)
        for x0, y0, x1, y1 in ((170, 225, 270, 310), (330, 270, 410, 345)):
            d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=sp)
        for x in (140, 395):
            pg([(x, 350), (x + 54, 350), (x + 46, 512), (x + 6, 512)], c)
            pg([(x + 4, 500), (x + 48, 500), (x + 52, 530), (x, 530)], (58, 46, 42, 255))
        if ox_:
            pg([(505, 150), (470, 110), (478, 60), (500, 100), (535, 135)], paper_)
            pg([(580, 140), (625, 110), (625, 55), (598, 92), (556, 132)], paper_)
        pg([(478, 150), (540, 128), (600, 150), (628, 235), (600, 282), (535, 284), (494, 240)], c)
        pg([(482, 160), (430, 150), (440, 188), (486, 196)], sp)
        el(548, 224, 640, 292, color("#E8B7A0"))
        for x in (575, 610):
            el(x, 246, x + 13, 264, INK, 1)
        for x in (520, 575):
            el(x, 172, x + 30, 206, white, 4 * S)
            el(x + 10, 180, x + 25, 200, INK, 1)
    elif ref == "sky_stone":  # meteorite with a fiery trail and sparks
        for w_, c in ((150, color("#E8622E")), (105, color("#F2A632")), (60, color("#FBE38A"))):
            pg([(60, 40), (430 - w_ * 0.6, 300 + w_ * 0.55), (430 + w_ * 0.55, 300 - w_ * 0.6)], c, 4 * S)
        pg([(330, 330), (380, 255), (470, 240), (560, 285), (585, 380), (530, 465), (430, 480), (345, 430)], color("#4A4E5C"))
        for x, y, r in ((420, 330, 32), (505, 385, 40), (430, 420, 22)):
            el(x - r, y - r, x + r, y + r, color("#363A46"), 3 * S)
        for x, y, r in ((620, 250, 36), (280, 470, 28), (620, 480, 22)):
            star(x, y, r)
    elif ref == "misri_sword":  # curved, shining lightning sword, upright
        for k in range(12):
            a = math.radians(k * 30)
            ln([(350 + 175 * math.cos(a), 240 + 175 * math.sin(a)), (350 + 245 * math.cos(a), 240 + 245 * math.sin(a))], gold, 9)
        pg([(322, 420), (300, 300), (305, 190), (345, 80), (420, 15), (395, 120), (375, 220), (372, 310), (382, 420)], steel)
        ln([(345, 410), (330, 300), (335, 200), (365, 105)], white, 9)
        pg([(268, 408), (436, 408), (448, 440), (256, 440)], gold)
        pg([(328, 440), (376, 440), (380, 520), (324, 520)], color("#6B2A22"))
        for y in (458, 480, 502):
            ln([(328, y), (376, y)], gold, 5)
        el(320, 508, 384, 556, gold)
    elif ref == "awl":  # shoemaker's awl
        pg([(330, 250), (370, 250), (353, 520), (347, 520)], steel)
        pg([(300, 90), (400, 90), (418, 170), (385, 255), (315, 255), (282, 170)], wood)
        el(310, 60, 390, 112, shade(wood, 1.15))
        ln([(322, 225), (378, 225)], gold, 12)
        star(460, 470, 34)
    elif ref in ("musket", "musket_shot"):  # long matchlock gun (shot = with a puff of smoke)
        for x, y, r in ((632, 180, 46), (585, 140, 36), (650, 120, 30)) if ref == "musket_shot" else ():
            el(x - r, y - r, x + r, y + r, color("#D9D9D6"), 4 * S)
        pg([(120, 300), (560, 190), (566, 212), (130, 330)], steel)
        pg([(20, 340), (75, 298), (300, 250), (420, 226), (425, 246), (310, 282), (180, 325), (90, 410), (45, 420)], wood)
        for x, y in ((250, 262), (380, 232), (480, 211)):
            ln([(x, y - 4), (x + 8, y + 32)], gold, 11)
        d.arc([190 * S, 290 * S, 250 * S, 350 * S], 0, 200, fill=INK, width=8 * S)
        ln([(195, 285), (180, 245), (210, 232)], INK, 10)
    elif ref == "saz":
        ln([(200, 400), (610, 90)], INK, 34)
        ln([(200, 400), (610, 90)], color("#6B3F22"), 21)
        for k in range(7):
            x, y = 330 + k * 36, 302 - k * 27
            ln([(x - 9, y - 13), (x + 9, y + 13)], paper_, 4)
        pts = []
        for k in range(36):
            a = 2 * math.pi * k / 36
            u, v = 150 * math.cos(a), 105 * math.sin(a) * (1 - 0.34 * math.cos(a))
            pts.append((200 + u * 0.8 + v * 0.6, 400 - u * 0.6 + v * 0.8))
        pg(pts, color("#C27A34"))
        pg([(200 + (x - 200) * 0.72, 400 + (y - 400) * 0.72) for x, y in pts], color("#E0A45A"), 4 * S)
        el(225, 355, 262, 392, color("#5A3418"), 3 * S)
        for o in (-6, 0, 6):
            ln([(140 + o, 445 + o), (606 + o, 92 + o)], paper_, 2)
        for x, y in ((585, 80), (620, 60), (640, 100)):
            el(x - 12, y - 12, x + 12, y + 12, gold, 3 * S)
    elif ref == "seal_letter":
        pg([(150, 90), (520, 60), (555, 440), (185, 480)], paper_)
        for k in range(5):
            ln([(205 + k * 4, 160 + k * 44), (480 + k * 4, 138 + k * 44)], color("#9A938A"), 8)
        for a in (-0.5, 0.0):
            pg([(470 + 60 * a, 400), (520 + 60 * a, 400), (500 + 90 * a, 540), (470 + 90 * a, 515)], color("#8E2A26"), 4 * S)
        el(405, 325, 565, 485, color("#C8322E"))
        el(432, 352, 538, 458, color("#A8262A"), 4 * S)
        for k in range(3):  # calligraphic monogram
            ln([(455 + k * 14, 432), (462 + k * 14, 385), (476 + k * 14, 378)], gold, 6)
        ln([(448, 425), (485, 440), (522, 418)], gold, 7)
    elif ref == "treasure":
        d.chord([40 * S, 130 * S, 660 * S, 760 * S], 180, 360, fill=gold, outline=INK, width=ow)
        for k in range(34):
            a, q = k * 2.399, (k / 34) ** 0.5
            x, y = 350 + 270 * q * math.cos(a), 400 - 210 * abs(q * math.sin(a))
            el(x - 27, y - 19, x + 27, y + 19, color("#F7CC52") if k % 3 else color("#E0982A"), 4 * S)
        for x, y, c in ((210, 300, "#C8322E"), (350, 200, "#2FA37A"), (480, 310, "#3F7FC9")):
            pg([(x - 34, y), (x - 18, y - 26), (x + 18, y - 26), (x + 34, y), (x, y + 40)], color(c), 4 * S)
        for x, y, r in ((120, 150, 36), (570, 130, 42), (350, 90, 28)):
            star(x, y, r, white)
    elif ref == "plov":  # huge cauldron of plov
        d.pieslice([110 * S, 80 * S, 590 * S, 555 * S], 0, 180, fill=color("#3A3A44"), outline=INK, width=ow)
        pg([(130, 300), (200, 190), (300, 135), (410, 140), (510, 195), (570, 300)], color("#F6E3A0"))
        for k in range(26):
            x, y = 180 + (k * 137) % 340, 215 + (k * 53) % 75
            ln([(x, y), (x + 15, y - 6)], color("#E0A92E") if k % 3 else white, 6)
        for x, y in ((290, 185), (390, 195), (450, 240), (240, 240)):
            pg([(x - 26, y), (x, y - 20), (x + 28, y - 4), (x + 16, y + 20), (x - 18, y + 18)], color("#8A4A2A"), 4 * S)
        el(90, 280, 610, 350, color("#54545F"))
        for x in (90, 610):
            d.arc([(x - 40) * S, 290 * S, (x + 40) * S, 380 * S], 0, 360, fill=INK, width=12 * S)
        for x in (260, 350, 440):
            d.arc([(x - 22) * S, 20 * S, (x + 22) * S, 78 * S], 90, 270, fill=steel, width=9 * S)
            d.arc([(x - 22) * S, 68 * S, (x + 22) * S, 126 * S], 270, 90, fill=steel, width=9 * S)
    elif ref == "foam_spring":  # Goshabulag: twin spring foaming under two colliding stars
        star(290, 80, 60, n=5)
        star(400, 95, 66, color("#FBE38A"), n=5)
        for a in range(200, 341, 28):
            x, y = 345 + 105 * math.cos(math.radians(a)), 92 + 80 * math.sin(math.radians(a))
            ln([(x, y), (x + 26 * math.cos(math.radians(a)), y + 26 * math.sin(math.radians(a)))], gold, 8)
        pg([(70, 520), (100, 330), (200, 250), (330, 235), (480, 250), (590, 330), (640, 520)], color("#8A8F98"))
        for x in (235, 420):
            pg([(x - 32, 300), (x + 32, 300), (x + 46, 470), (x - 46, 470)], color("#8EC5EA"))
            ln([(x - 10, 312), (x - 16, 440)], white, 8)
        for k in range(17):
            x = 90 + k * 33
            r = 30 + (k * 7) % 16
            el(x - r, 490 - r - (k % 3) * 10, x + r, 490 + r - (k % 3) * 10, white, 4 * S)
    elif ref == "ferman":  # sultan's order scroll: WANTED
        pg([(170, 60), (530, 60), (530, 480), (170, 480)], paper_)
        for y in (60, 480):
            d.rounded_rectangle([140 * S, (y - 24) * S, 560 * S, (y + 24) * S], radius=22 * S, fill=color("#E0C48C"), outline=INK, width=ow)
        d.text((350 * S, 132 * S), "1580", font=font("display", 74 * S), fill=color("#8E2A26"), anchor="mm")
        d.text((350 * S, 208 * S), "TUTUN!", font=font("display", 82 * S), fill=INK, anchor="mm")
        for k in range(4):
            ln([(215, 270 + k * 36), (485 - (k % 2) * 60, 270 + k * 36)], color("#9A938A"), 8)
        el(425, 375, 505, 455, color("#C8322E"))
    elif ref == "epic_book":
        pg([(130, 90), (500, 90), (540, 120), (540, 510), (170, 510), (130, 480)], paper_)
        pg([(130, 90), (500, 90), (500, 480), (130, 480)], color("#7A2A2E"))
        d.rectangle([155 * S, 115 * S, 475 * S, 455 * S], outline=gold, width=7 * S)
        d.text((315 * S, 185 * S), "KOROĞLU", font=font("display", 66 * S), fill=gold, anchor="mm")
        d.text((315 * S, 400 * S), "1842", font=font("display", 78 * S), fill=paper_, anchor="mm")
        d.arc([240 * S, 225 * S, 390 * S, 375 * S], 300, 90, fill=paper_, width=13 * S)
        ln([(262, 335), (300, 362)], gold, 12)
    out = downsample(im)
    return out.crop(out.getbbox())


STEPPE = ("white_sheep", "black_sheep", "elephant", "giraffe", "lion", "bat", "cannon", "cannon_shot", "cargo_crate", "law_book", "feed_trough")


def _smooth(pts, n=6):
    """Closed Catmull-Rom curve through the points."""
    out, m = [], len(pts)
    for i in range(m):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % m], pts[(i + 2) % m]
        for j in range(n):
            t = j / n
            out.append(tuple(0.5 * (2 * p1[k] + (p2[k] - p0[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t * t + (3 * p1[k] - p0[k] - 3 * p2[k] + p3[k]) * t ** 3) for k in (0, 1)))
    return out


def _steppe(ref: str) -> Image.Image:
    """Objects of the Aq Qoyunlu court and wars (Uzun Hasan)."""
    S = SS
    im, d = new_layer(700 * S, 640 * S)
    ow = 6 * S
    white, gold, wood, steel = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#C9D2DC")

    def el(x0, y0, x1, y1, c, w=ow):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=INK if w else None, width=w)

    def pg(pts, c, w=ow, smooth=False):
        q = [(x * S, y * S) for x, y in (_smooth(pts) if smooth else pts)]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def rr(x0, y0, x1, y1, c, r=10, w=ow):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=c, outline=INK, width=w)

    def txt(x, y, t, size, c=INK):
        d.text((x * S, y * S), t, font=font("display", size * S), fill=c, anchor="mm")

    def eye(x, y, r=13):
        el(x - r, y - r, x + r, y + r, white, 3 * S)
        el(x - r * 0.2, y - r * 0.55, x + r * 0.85, y + r * 0.55, INK, 0)
    if ref in ("white_sheep", "black_sheep"):
        wool, face = (color("#FBF7EC"), color("#E9C9A8")) if ref == "white_sheep" else (color("#4A4650"), color("#8A7A78"))
        for x in (210, 270, 420, 480):
            rr(x - 17, 420, x + 17, 560, face, 10)
        blobs = [(350 + 175 * math.cos(k * math.pi / 6), 330 + 100 * math.sin(k * math.pi / 6)) for k in range(12)]
        for x, y in blobs:
            el(x - 62, y - 62, x + 62, y + 62, wool)
        el(180, 235, 520, 425, wool, 0)
        el(478, 170, 632, 350, face)
        pg([(490, 235), (430, 250), (440, 285), (498, 270)], face)
        for x, y in ((500, 190), (550, 165), (600, 190)):
            el(x - 36, y - 32, x + 36, y + 32, wool)
        eye(552, 248)
        eye(602, 248)
        ln([(560, 308), (580, 318), (604, 308)], INK, 6)
    elif ref == "elephant":
        g = color("#A9B2BE")
        for x in (215, 420):
            rr(x, 380, x + 78, 590, shade(g, 0.76), 16)
        ln([(98, 260), (62, 330), (72, 410)], INK, 15)
        pg([(95, 280), (130, 180), (250, 135), (380, 140), (480, 180), (510, 290), (480, 400), (380, 440), (200, 440), (115, 390)], g, smooth=True)
        for x in (140, 345):
            rr(x, 385, x + 88, 605, g, 16)
            for j in (0, 1, 2):
                el(x + 6 + j * 27, 578, x + 30 + j * 27, 606, color("#F4EFE6"), 3 * S)
        pg([(205, 138), (375, 134), (395, 330), (190, 330)], color("#C8322E"))
        ln([(196, 308), (392, 308)], gold, 13)
        for x in (225, 275, 325, 370):
            el(x - 11, 326, x + 11, 352, gold, 3 * S)
        pg([(450, 130), (530, 95), (600, 130), (625, 210), (640, 320), (650, 420), (690, 455), (672, 492), (612, 470), (590, 390), (570, 300), (500, 300), (450, 230)], g, smooth=True)
        pg([(570, 295), (600, 345), (660, 350), (612, 372), (560, 330)], white, 4 * S)
        pg([(430, 130), (375, 170), (370, 270), (420, 330), (480, 290), (495, 180)], shade(g, 0.88), smooth=True)
        eye(556, 190, 15)
    elif ref == "giraffe":
        c, sp = color("#F2C25E"), color("#A8602C")
        for x in (215, 395):
            rr(x, 400, x + 34, 600, shade(c, 0.78), 10)
        pg([(170, 330), (250, 290), (350, 290), (420, 260), (470, 90), (530, 90), (500, 280), (470, 400), (380, 430), (220, 430), (165, 400)], c)
        for x in (180, 430):
            rr(x, 400, x + 38, 610, c, 10)
        pg([(465, 100), (480, 40), (540, 30), (640, 80), (640, 118), (540, 128)], c, smooth=True)
        for x in (490, 520):
            ln([(x, 45), (x - 4, 8)], INK, 12)
            el(x - 16, 0, x + 8, 22, sp, 3 * S)
        pg([(470, 62), (425, 48), (440, 82)], c)
        eye(540, 68)
        for x, y, r in ((225, 345, 24), (290, 330, 26), (350, 345, 22), (260, 395, 22), (330, 398, 24), (410, 340, 26), (400, 400, 20), (455, 260, 20), (470, 200, 18), (490, 145, 15)):
            pg([(x - r, y - r * 0.4), (x, y - r), (x + r, y - r * 0.3), (x + r * 0.7, y + r * 0.8), (x - r * 0.6, y + r * 0.8)], sp, 2 * S)
    elif ref == "lion":
        c, mane = color("#E9AE52"), color("#9A5226")
        ln([(190, 540), (90, 520), (80, 420)], INK, 26)
        ln([(190, 540), (90, 520), (80, 420)], c, 14)
        el(52, 372, 108, 436, mane)
        pg([(200, 560), (190, 420), (260, 300), (420, 300), (480, 420), (490, 580), (220, 585)], c, smooth=True)
        for x in (330, 430):
            rr(x, 430, x + 62, 590, c, 22)
        for k in range(14):
            a = k * 2 * math.pi / 14
            x, y = 390 + 128 * math.cos(a), 215 + 122 * math.sin(a)
            el(x - 52, y - 52, x + 52, y + 52, mane)
        el(270, 100, 510, 330, mane, 0)
        for x in (308, 472):
            el(x - 28, 98, x + 28, 154, c)
        el(290, 115, 490, 320, c)
        eye(352, 200, 18)
        eye(432, 200, 18)
        el(340, 235, 444, 305, color("#F8E3BC"), 3 * S)
        pg([(374, 232), (412, 232), (393, 256)], INK, 2 * S)
        ln([(393, 256), (393, 272), (370, 284)], INK, 5)
        ln([(393, 272), (416, 284)], INK, 5)
    elif ref == "bat":
        c = color("#5A4E6E")
        for q in (-1, 1):
            pg([(350 + q * x, y) for x, y in ((40, 250), (150, 130), (320, 150), (330, 320), (260, 280), (210, 350), (150, 300), (90, 370), (40, 340))], c)
            pg([(350 + q * x, y) for x, y in ((25, 180), (75, 90), (92, 200))], shade(c, 1.2))
        el(262, 165, 438, 400, shade(c, 1.2))
        for x in (315, 385):  # sleepy half-closed eyes
            el(x - 25, 225, x + 25, 275, white, 4 * S)
            d.chord([(x - 25) * S, 225 * S, (x + 25) * S, 275 * S], 180, 360, fill=shade(c, 1.05), outline=INK, width=4 * S)
            el(x - 8, 252, x + 8, 268, INK, 0)
        ln([(322, 315), (350, 326), (378, 315)], INK, 6)
        for x in (334, 360):
            pg([(x, 320), (x + 12, 320), (x + 6, 340)], white, 2 * S)
        txt(480, 90, "Z", 80, gold)
        txt(545, 40, "Z", 56, gold)
    elif ref in ("cannon", "cannon_shot"):
        b = color("#C08A3A")
        pg([(60, 470), (110, 390), (420, 390), (440, 450), (180, 500), (60, 520)], wood)
        pg([(110, 300), (150, 270), (540, 215), (556, 330), (150, 400), (110, 370)], b)
        el(66, 312, 118, 362, b)
        for x, y0, y1 in ((190, 262, 396), (330, 243, 372), (450, 226, 352)):
            ln([(x, y0), (x + 6, y1)], shade(b, 0.65), 15)
        pg([(535, 200), (585, 194), (602, 336), (550, 344)], shade(b, 1.12))
        el(172, 360, 388, 576, wood)
        el(202, 390, 358, 546, shade(wood, 1.35))
        for k in range(8):
            a = math.radians(k * 45)
            ln([(280, 468), (280 + 82 * math.cos(a), 468 + 82 * math.sin(a))], INK, 11)
        el(250, 438, 310, 498, steel)
        if ref == "cannon_shot":
            for x, y, r in ((620, 230, 52), (655, 180, 40), (650, 285, 44), (600, 165, 34)):
                el(x - r, y - r, x + r, y + r, white, 4 * S)
            pg([(592, 215), (640, 238), (690, 262), (642, 278), (598, 312), (612, 264)], color("#F0783C"), 4 * S)
    elif ref == "cargo_crate":
        rr(90, 180, 610, 570, wood, 8)
        for y in (275, 375, 475):
            ln([(96, y), (604, y)], shade(wood, 0.65), 7)
        for x in (90, 550):
            rr(x, 170, x + 60, 580, shade(wood, 0.8), 6)
        rr(180, 250, 520, 490, color("#F3E7C8"), 10)
        txt(350, 318, "16 TOP", 86, color("#8E2A26"))
        txt(350, 420, "1000 TÜFƏNG", 50)
    elif ref == "law_book":
        pg([(120, 80), (510, 80), (560, 115), (560, 570), (170, 570), (120, 535)], color("#FBF5E4"))
        pg([(120, 80), (510, 80), (510, 535), (120, 535)], color("#2F6B52"))
        d.rectangle([148 * S, 108 * S, 482 * S, 507 * S], outline=gold, width=8 * S)
        txt(315, 200, "QANUN", 82, gold)
        txt(315, 278, "NAMƏ", 82, gold)
        pg([(315, 335), (375, 405), (315, 475), (255, 405)], gold, 4 * S)
        el(290, 380, 340, 430, color("#C8322E"), 4 * S)
    elif ref == "feed_trough":
        for x in (130, 510):
            ln([(x, 420), (x - 40, 580)], INK, 34)
            ln([(x, 420), (x - 40, 580)], wood, 22)
            ln([(x + 20, 420), (x + 60, 580)], INK, 34)
            ln([(x + 20, 420), (x + 60, 580)], wood, 22)
        pg([(50, 290), (650, 290), (600, 470), (100, 470)], wood)
        pg([(50, 290), (650, 290), (610, 345), (90, 345)], shade(wood, 0.55))
        ln([(110, 405), (590, 405)], shade(wood, 0.7), 7)
        pg([(326, 322), (350, 308), (378, 320), (352, 334)], gold, 3 * S)
        for x in (290, 352, 414):
            ln([(x, 262), (x + (x - 352) * 0.3, 215)], gold, 8)
    out = downsample(im)
    return out.crop(out.getbbox())


CRUSADE = ("litter", "silver_mask", "true_cross", "camel", "feast_tray", "beacon", "mangonel", "dinar_sack", "crown_gold", "crown_small", "water_bucket", "wedding_tower", "film_clapper", "stone_castle", "throne_back", "throne_front")


def _crusade(ref: str) -> Image.Image:
    """Objects of the kingdom of Jerusalem (Baldwin IV)."""
    S = SS
    wide = ref == "litter"
    im, d = new_layer((1200 if wide else 700) * S, 640 * S)
    ow = 6 * S
    white, gold, wood, steel, sand = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#C9D2DC"), color("#D8B77C")

    def el(x0, y0, x1, y1, c, w=ow):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=INK if w else None, width=w)

    def pg(pts, c, w=ow, smooth=False):
        q = [(x * S, y * S) for x, y in (_smooth(pts) if smooth else pts)]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def rr(x0, y0, x1, y1, c, r=10, w=ow):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=c, outline=INK, width=w)

    def txt(x, y, t, size, c=INK):
        d.text((x * S, y * S), t, font=font("display", size * S), fill=c, anchor="mm")

    def flame(x, y, k):
        pg([(x - 70 * k, y), (x - 84 * k, y - 70 * k), (x - 40 * k, y - 120 * k), (x - 26 * k, y - 80 * k), (x + 6 * k, y - 190 * k), (x + 44 * k, y - 96 * k), (x + 64 * k, y - 128 * k), (x + 84 * k, y - 56 * k), (x + 66 * k, y)], color("#E8542E"), smooth=True)
        pg([(x - 36 * k, y), (x - 34 * k, y - 48 * k), (x + 2 * k, y - 104 * k), (x + 36 * k, y - 44 * k), (x + 34 * k, y)], gold, 3 * S, smooth=True)
    if wide:  # royal litter hung between two horses; a riding character is placed behind it, in the open middle
        _horse(d, S, ow, color("#B9743C"), color("#3A2418"), 0, 190, 0.74)
        _horse(d, S, ow, color("#DDE1E6"), color("#4A4C58"), 700, 190, 0.74)
        for c, w in ((INK, 26), (wood, 15)):
            ln([(130, 392), (1090, 392)], c, w)
        rr(440, 350, 770, 470, color("#2E5BBA"), 18)
        d.rectangle([452 * S, 366 * S, 758 * S, 384 * S], fill=gold)
        for x in range(470, 760, 45):
            pg([(x, 402), (x + 15, 422), (x, 442), (x - 15, 422)], gold, 3 * S)
        for x in (520, 690):
            ln([(x, 470), (x, 500)], gold, 10)
            el(x - 12, 492, x + 12, 516, gold, 3 * S)
    elif ref == "silver_mask":
        c = color("#CBD3DD")
        pg([(350, 40), (500, 80), (560, 210), (545, 370), (470, 510), (350, 585), (230, 510), (155, 370), (140, 210), (200, 80)], c, smooth=True)
        ln([(200, 250), (205, 170), (260, 105)], white, 18)
        for x in (258, 442):
            el(x - 62, 235, x + 62, 300, INK, 0)
            d.arc([(x - 85) * S, 170 * S, (x + 85) * S, 320 * S], 205, 335, fill=shade(c, 0.62), width=12 * S)
        ln([(345, 225), (385, 385), (325, 395)], shade(c, 0.62), 11)
        el(285, 430, 415, 482, shade(c, 0.8))
        ln([(296, 456), (404, 456)], INK, 6)
        d.arc([215 * S, 60 * S, 485 * S, 190 * S], 200, 340, fill=shade(c, 0.74), width=9 * S)
    elif ref == "true_cross":  # jewelled gold reliquary cross on a staff
        for c, w in ((INK, 34), (wood, 22)):
            ln([(350, 330), (350, 630)], c, w)
        for g, c in ((10, INK), (0, gold)):
            d.rectangle([(312 - g) * S, (30 - g) * S, (388 + g) * S, (400 + g) * S], fill=c)
            d.rectangle([(200 - g) * S, (128 - g) * S, (500 + g) * S, (204 + g) * S], fill=c)
        for x, y, c in ((350, 70, "#C8322E"), (240, 166, "#2E5BBA"), (460, 166, "#2E5BBA"), (350, 166, "#2F8F5B"), (350, 270, "#C8322E"), (350, 350, "#2E5BBA")):
            el(x - 19, y - 19, x + 19, y + 19, color(c), 4 * S)
        for a in range(0, 360, 45):
            q = math.radians(a + 22.5)
            ln([(350 + 175 * math.cos(q), 166 + 140 * math.sin(q)), (350 + 225 * math.cos(q), 166 + 180 * math.sin(q))], gold, 9)
    elif ref == "camel":  # fast riding camel, facing right
        c = color("#D9A860")
        for x, dx in ((225, -34), (430, 34)):
            pg([(x, 360), (x + 40, 360), (x + 26 + dx, 480), (x + 26 + dx, 600), (x + 2 + dx, 600), (x + dx, 480)], shade(c, 0.72))
        ln([(118, 300), (82, 360), (92, 410)], INK, 13)
        pg([(110, 320), (140, 255), (215, 235), (260, 130), (320, 120), (370, 225), (440, 250), (490, 300), (530, 270), (548, 160), (560, 90), (600, 80), (606, 160), (590, 280), (540, 370), (460, 400), (200, 400), (125, 375)], c, smooth=True)
        for x, dx in ((170, 26), (400, -20)):
            pg([(x, 370), (x + 48, 370), (x + 34 + dx, 490), (x + 34 + dx, 612), (x + 4 + dx, 612), (x + 4 + dx, 490)], c)
        pg([(548, 100), (560, 52), (610, 42), (668, 76), (680, 108), (640, 124), (580, 122)], c, smooth=True)
        pg([(556, 62), (546, 28), (578, 48)], c, 4 * S)
        el(596, 62, 622, 88, white, 3 * S)
        el(606, 68, 620, 84, INK, 0)
        ln([(640, 104), (672, 102)], INK, 5)
        pg([(222, 238), (262, 130), (320, 120), (372, 226), (388, 330), (210, 330)], color("#C8322E"))
        ln([(214, 306), (384, 306)], gold, 13)
        for x in (235, 285, 335, 372):
            el(x - 10, 326, x + 10, 350, gold, 3 * S)
        ln([(560, 118), (480, 200), (380, 220)], color("#8A4A2A"), 8)
        for y in (470, 520, 570):  # speed lines
            ln([(20, y), (110, y)], INK, 8)
    elif ref == "feast_tray":  # wedding dishes on a big tray
        el(40, 400, 660, 560, gold)
        el(80, 415, 620, 530, shade(gold, 1.12), 4 * S)
        pg([(200, 440), (190, 340), (260, 290), (370, 290), (430, 350), (420, 440), (310, 470)], color("#B8652E"), smooth=True)  # roast
        for x0, x1 in ((205, 130), (410, 485)):
            ln([(x0, 380), (x1, 320)], INK, 30)
            ln([(x0, 380), (x1, 320)], color("#C97A3E"), 18)
            el(x1 - 20, 300, x1 + 20, 340, white, 4 * S)
        for x, y in ((520, 440), (560, 420), (540, 395), (585, 450)):
            el(x - 24, y - 24, x + 24, y + 24, color("#7A3E8A"), 4 * S)
        for x in (110, 150):
            el(x - 26, 420, x + 26, 472, color("#C8322E"), 4 * S)
        for x in (260, 320, 380):  # steam
            ln([(x, 250), (x + 16, 215), (x - 6, 180), (x + 12, 140)], steel, 11)
    elif ref == "beacon":  # signal fire on a stone tower
        pg([(200, 250), (500, 250), (530, 620), (170, 620)], sand)
        for y in (320, 390, 460, 530):
            ln([(196 - (y - 250) * 0.08, y), (504 + (y - 250) * 0.08, y)], shade(sand, 0.8), 6)
        for x in (190, 270, 350, 430):
            rr(x, 200, x + 56, 256, sand, 3)
        rr(330, 370, 370, 470, INK, 18)
        flame(345, 215, 1.1)
    elif ref == "mangonel":  # stone thrower
        for x in (110, 520):
            el(x, 500, x + 110, 610, wood)
            el(x + 35, 535, x + 75, 575, steel, 4 * S)
        rr(70, 460, 650, 515, wood, 6)
        for x in (230, 390):
            ln([(x, 465), (330, 220)], INK, 34)
            ln([(x, 465), (330, 220)], wood, 22)
        ln([(170, 480), (560, 110)], INK, 32)
        ln([(170, 480), (560, 110)], shade(wood, 1.25), 20)
        d.chord([500 * S, 30 * S, 640 * S, 170 * S], 0, 180, fill=shade(wood, 0.7), outline=INK, width=ow)
        el(520, 30, 620, 122, color("#9A9AA2"))
        el(305, 195, 355, 245, steel)
    elif ref == "dinar_sack":
        pg([(200, 230), (130, 380), (150, 560), (350, 600), (550, 560), (570, 380), (500, 230), (350, 210)], color("#B08A55"), smooth=True)
        pg([(230, 225), (190, 130), (290, 165), (350, 120), (410, 165), (510, 130), (470, 225)], color("#B08A55"))
        ln([(215, 228), (485, 228)], INK, 28)
        ln([(215, 228), (485, 228)], color("#C8322E"), 17)
        el(250, 300, 450, 500, gold)
        el(275, 325, 425, 475, shade(gold, 1.15), 4 * S)
        txt(350, 402, "D", 120, color("#8A5A14"))
        for x, y in ((90, 575), (590, 580), (640, 545)):
            el(x - 46, y - 24, x + 46, y + 24, gold)
    elif ref in ("crown_gold", "crown_small"):
        s = 1.0 if ref == "crown_gold" else 0.45
        q = lambda x, y: (350 + (x - 350) * s, 560 + (y - 560) * s)
        pg([q(*p) for p in ((90, 540), (60, 220), (190, 360), (230, 130), (320, 330), (350, 80), (380, 330), (470, 130), (510, 360), (640, 220), (610, 540))], gold)
        x0, y0 = q(86, 460)
        x1, y1 = q(614, 560)
        rr(x0, y0, x1, y1, shade(gold, 0.86), 12 * s)
        for x, y in ((60, 220), (230, 130), (350, 80), (470, 130), (640, 220)):
            x, y = q(x, y)
            el(x - 24 * s, y - 24 * s, x + 24 * s, y + 24 * s, white, int(4 * S))
        for x, c in ((180, "#C8322E"), (265, "#2E5BBA"), (350, "#2F8F5B"), (435, "#2E5BBA"), (520, "#C8322E")):
            x, y = q(x, 510)
            el(x - 25 * s, y - 25 * s, x + 25 * s, y + 25 * s, color(c), int(4 * S))
    elif ref == "water_bucket":  # one bucket of water = one gold coin (Jacob's Ford)
        d.arc([150 * S, 130 * S, 430 * S, 470 * S], 180, 360, fill=INK, width=14 * S)
        pg([(130, 300), (450, 300), (410, 590), (170, 590)], wood)
        el(130, 262, 450, 338, color("#6FB4DE"))
        for y in (400, 520):
            ln([(146 + (y - 400) * 0.13, y), (434 - (y - 400) * 0.13, y)], steel, 17)
        el(470, 330, 670, 530, gold)
        el(495, 355, 645, 505, shade(gold, 1.15), 4 * S)
        txt(570, 432, "1", 120, color("#8A5A14"))
        txt(460, 200, "=", 100)
    elif ref == "wedding_tower":  # the newly-weds' tower: garland, lit window, hearts
        pg([(190, 200), (510, 200), (530, 625), (170, 625)], sand)
        for y in range(270, 620, 60):
            ln([(192 - (y - 200) * 0.045, y), (508 + (y - 200) * 0.045, y)], shade(sand, 0.82), 6)
        for x in (170, 265, 360, 455):
            rr(x, 140, x + 68, 206, sand, 3)
        rr(290, 310, 410, 480, gold, 58)
        ln([(350, 316), (350, 476)], INK, 7)
        ln([(294, 400), (406, 400)], INK, 7)
        pts = [(190 + 20 * k, 225 + 48 * math.sin(math.pi * k / 16)) for k in range(17)]
        ln(pts, color("#4F8A3C"), 15)
        for k in range(1, 16, 3):
            x, y = pts[k]
            el(x - 15, y - 15, x + 15, y + 15, color("#C8322E") if k % 2 else white, 3 * S)
        for x, y, r in ((110, 210, 34), (590, 150, 42), (620, 330, 26)):
            pg([(x, y + r), (x - r, y - r * 0.1), (x - r * 0.8, y - r * 0.8), (x - r * 0.3, y - r * 0.8), (x, y - r * 0.35), (x + r * 0.3, y - r * 0.8), (x + r * 0.8, y - r * 0.8), (x + r, y - r * 0.1)], color("#E2566A"), 4 * S)
    elif ref == "throne_back":  # drawn behind a seated (riding) character
        pg([(150, 620), (150, 170), (230, 90), (350, 40), (470, 90), (550, 170), (550, 620)], wood)
        pg([(190, 620), (190, 190), (250, 125), (350, 85), (450, 125), (510, 190), (510, 620)], color("#8E2B2E"))
        for x, y in ((150, 160), (350, 34), (550, 160)):
            el(x - 26, y - 26, x + 26, y + 26, gold)
    elif ref == "throne_front":  # seat, armrests and a blanket over the knees, drawn in front of the character
        for x in (110, 520):
            rr(x, 330, x + 70, 620, wood, 10)
            rr(x - 14, 310, x + 84, 358, shade(wood, 1.2), 18)
        pg([(175, 390), (525, 390), (540, 600), (160, 600)], color("#2E5BBA"), smooth=False)
        ln([(164, 572), (536, 572)], gold, 17)
        for x in range(215, 500, 67):
            pg([(x, 450), (x + 20, 480), (x, 510), (x - 20, 480)], gold, 3 * S)
        rr(100, 596, 600, 630, wood, 6)
    elif ref == "film_clapper":
        rr(90, 240, 610, 590, color("#2B2B33"), 14)
        pg([(80, 150), (600, 80), (612, 150), (92, 222)], color("#2B2B33"))
        for k in range(4):
            x = 130 + k * 130
            pg([(x, 145 - k * 17), (x + 55, 138 - k * 17), (x + 30, 212 - k * 17), (x - 25, 219 - k * 17)], white, 2 * S)
        txt(350, 340, "HOLLİVUD", 88, white)
        txt(350, 480, "2005", 150, gold)
    elif ref == "stone_castle":  # unfinished castle with scaffolding (Chastellet)
        rr(90, 330, 610, 620, sand, 3)
        for y in (390, 450, 510, 570):
            ln([(94, y), (606, y)], shade(sand, 0.82), 6)
        rr(60, 190, 210, 620, shade(sand, 1.08), 3)
        for x in (60, 113, 166):
            rr(x, 145, x + 44, 196, shade(sand, 1.08), 3)
        pg([(500, 620), (500, 300), (550, 270), (590, 330), (650, 290), (650, 620)], shade(sand, 1.08))
        d.pieslice([280 * S, 430 * S, 430 * S, 580 * S], 180, 360, fill=INK)
        d.rectangle([280 * S, 504 * S, 430 * S, 616 * S], fill=INK)
        for x in (470, 575, 680):
            ln([(x, 620), (x, 180)], INK, 16)
            ln([(x, 620), (x, 180)], wood, 8)
        for y in (250, 400):
            ln([(455, y), (694, y)], INK, 18)
            ln([(455, y), (694, y)], wood, 10)
    out = downsample(im)
    return out.crop(out.getbbox())


SAFAVID = ("bundle", "tree_basket", "red_taj", "opium_box", "spinning_wheel", "beggar_set", "bear", "apple_pole", "divan_book", "black_flag", "broken_bridge", "chained_guns", "ruby_earrings", "war_drum")


def _safavid(ref: str) -> Image.Image:
    """Objects of Shah Ismail's story (hidden basket, Qizilbash crown, insult gifts, Chaldiran guns...)."""
    from .characters import _qizilbash_taj

    S = SS
    im, d = new_layer(900 * S, 660 * S)
    ow = 6 * S
    white, gold, wood, steel, red = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#C9D2DC"), color("#D3242B")

    def el(x0, y0, x1, y1, c, w=ow):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=INK if w else None, width=w)

    def pg(pts, c, w=ow, smooth=False):
        q = [(x * S, y * S) for x, y in (_smooth(pts) if smooth else pts)]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def rr(x0, y0, x1, y1, c, r=10, w=ow):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=c, outline=INK, width=w)

    def txt(x, y, t, size, c=INK):
        d.text((x * S, y * S), t, font=font("display", size * S), fill=c, anchor="mm")

    def wheel(cx, cy, r, spokes=8, w=20):
        d.ellipse([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], outline=INK, width=(w + 8) * S)
        d.ellipse([(cx - r + 4) * S, (cy - r + 4) * S, (cx + r - 4) * S, (cy + r - 4) * S], outline=wood, width=w * S)
        for k in range(spokes):
            a = math.pi * 2 * k / spokes
            p1 = (cx + (r - w) * math.cos(a), cy + (r - w) * math.sin(a))
            ln([(cx, cy), p1], INK, 13)
            ln([(cx, cy), p1], wood, 7)
        el(cx - 20, cy - 20, cx + 20, cy + 20, gold)

    if ref == "bundle":  # cloth parcel tied with a knot
        c = color("#7A3E8A")
        pg([(170, 600), (140, 430), (260, 290), (450, 250), (640, 290), (760, 430), (730, 600), (450, 640)], c, smooth=True)
        for q in (-1, 1):
            pg([(450, 250), (450 + q * 90, 110), (450 + q * 230, 60), (450 + q * 250, 160), (450 + q * 130, 250)], shade(c, 1.2), smooth=True)
            ln([(450 + q * 30, 290), (450 + q * 120, 400), (450 + q * 150, 560)], shade(c, 0.65), 8)
        for x, y in ((260, 470), (380, 540), (520, 540), (640, 470), (330, 380), (570, 380)):
            el(x - 17, y - 17, x + 17, y + 17, gold, 3 * S)
        el(395, 210, 505, 300, shade(c, 0.85))
    elif ref == "tree_basket":  # ironwood tree, a basket hanging from the branch, two eyes looking out
        leaf = color("#4F7F45")
        pg([(110, 650), (150, 430), (130, 220), (210, 200), (240, 420), (290, 650)], color("#7A4E30"), smooth=True)
        ln([(190, 300), (420, 215), (640, 205)], INK, 46)
        ln([(190, 300), (420, 215), (640, 205)], color("#7A4E30"), 33)
        for x, y, r in ((90, 170, 90), (220, 95, 105), (380, 90, 95), (530, 105, 85), (660, 150, 75), (300, 175, 60)):
            el(x - r, y - r * 0.85, x + r, y + r * 0.85, leaf)
        for x, y, r in ((150, 130, 80), (300, 95, 80), (450, 100, 70), (590, 130, 60)):
            el(x - r, y - r * 0.7, x + r, y + r * 0.7, shade(leaf, 1.15), 0)
        for x in (455, 645):
            ln([(550, 215), (x, 440)], INK, 10)
            ln([(550, 215), (x, 440)], color("#E8D7A8"), 5)
        el(465, 345, 635, 505, color("#3A2A20"))
        for x in (520, 580):  # the hidden boy's eyes
            el(x - 21, 395, x + 21, 440, white, 4 * S)
            el(x - 6, 408, x + 12, 430, INK, 0)
        pg([(440, 445), (660, 445), (630, 580), (470, 580)], color("#D9A53C"))
        for y in (478, 512, 546):
            ln([(452, y), (648, y)], shade(color("#D9A53C"), 0.65), 6)
        for x in range(480, 640, 34):
            ln([(x, 450), (x + 4, 576)], shade(color("#D9A53C"), 0.65), 5)
    elif ref == "red_taj":  # the crown itself, big, with the numbered folds
        _qizilbash_taj(d, 450 * S, 420 * S, 215 * S, S, 7 * S, red, color("#FBF7EC"), color("#2B2B33"), True)
    elif ref == "opium_box":
        rr(200, 330, 700, 620, gold, 26)
        rr(224, 354, 676, 596, shade(gold, 1.12), 18, 4 * S)
        pg([(200, 330), (235, 150), (735, 120), (700, 330)], shade(gold, 0.85))
        for x in (300, 400, 500, 600):
            el(x - 58, 268, x + 58, 372, color("#6A4A32"))
        rr(190, 330, 710, 372, gold, 8)
        rr(275, 420, 625, 540, color("#FBF7EC"), 12)
        txt(450, 482, "TİRYƏK", 88, color("#8E2B2E"))
    elif ref == "spinning_wheel":
        for x in (330, 560):
            ln([(450, 330), (x, 640)], INK, 34)
            ln([(450, 330), (x, 640)], wood, 22)
        wheel(450, 270, 220, 10, 26)
        rr(620, 470, 860, 505, wood, 6)
        ln([(820, 500), (820, 645)], INK, 26)
        ln([(820, 500), (820, 645)], wood, 15)
        pg([(690, 300), (735, 380), (720, 470), (660, 470), (645, 380)], white, smooth=True)
        ln([(690, 300), (690, 250)], INK, 9)
        ln([(660, 385), (560, 90)], white, 4)
    elif ref == "beggar_set":  # dervish staff and begging bowl
        ln([(250, 645), (300, 60)], INK, 36)
        ln([(250, 645), (300, 60)], wood, 23)
        d.arc([195 * S, 20 * S, 315 * S, 130 * S], 150, 370, fill=INK, width=36 * S)
        d.arc([201 * S, 26 * S, 309 * S, 124 * S], 150, 370, fill=wood, width=23 * S)
        pg([(400, 430), (430, 560), (530, 630), (680, 620), (780, 540), (820, 410), (610, 450)], color("#8A5A34"), smooth=True)
        el(400, 385, 822, 470, color("#4A2E1E"))
        d.arc([420 * S, 230 * S, 800 * S, 620 * S], 190, 350, fill=INK, width=9 * S)
        txt(610, 540, "0", 100, gold)
    elif ref == "bear":
        fur = color("#7A5034")
        el(230, 230, 670, 640, fur)
        el(320, 330, 580, 610, shade(fur, 1.35), 0)
        for q in (-1, 1):
            pg([(450 + q * 190, 330), (450 + q * 330, 180), (450 + q * 380, 110), (450 + q * 310, 90), (450 + q * 240, 170), (450 + q * 130, 290)], fur, smooth=True)
            for k in range(3):
                ln([(450 + q * (320 + k * 24), 100 + k * 6), (450 + q * (325 + k * 28), 66 + k * 8)], white, 9)
            el(450 + q * 120 - 48, 30, 450 + q * 120 + 48, 126, fur)
            el(450 + q * 120 - 22, 56, 450 + q * 120 + 22, 100, shade(fur, 1.4), 0)
            el(450 + q * 100 - 70, 590, 450 + q * 100 + 70, 652, shade(fur, 0.85))
        el(290, 50, 610, 330, fur)
        for q in (-1, 1):
            el(450 + q * 68 - 24, 140, 450 + q * 68 + 24, 192, white, 4 * S)
            el(450 + q * 62 - 11, 154, 450 + q * 62 + 11, 182, INK, 0)
            ln([(450 + q * 100, 112), (450 + q * 38, 134)], INK, 11)
        el(370, 190, 530, 312, shade(fur, 1.4))
        el(418, 196, 482, 238, INK, 0)
        d.chord([400 * S, 232 * S, 500 * S, 304 * S], 0, 180, fill=color("#8E2B2E"), outline=INK, width=4 * S)
        for x in (420, 466):
            pg([(x, 268), (x + 14, 268), (x + 7, 286)], white, 2 * S)
    elif ref == "apple_pole":  # archery game: apples on a tall pole, one split by an arrow
        ln([(450, 650), (450, 190)], INK, 30)
        ln([(450, 650), (450, 190)], wood, 19)
        rr(250, 176, 650, 208, wood, 8)
        for x in (290, 370, 530, 610):
            el(x - 34, 112, x + 34, 178, red)
            ln([(x, 116), (x + 8, 92)], INK, 7)
        pg([(414, 122), (440, 96), (440, 172), (418, 168)], red)
        pg([(486, 122), (460, 96), (460, 172), (482, 168)], red)
        ln([(170, 170), (640, 112)], INK, 12)
        pg([(640, 92), (690, 106), (645, 130)], steel, 4 * S)
        for k in range(3):
            ln([(180 + k * 20, 168 - k * 2), (160 + k * 20, 140 - k * 2)], gold, 8)
            ln([(180 + k * 20, 168 - k * 2), (166 + k * 20, 198 - k * 2)], gold, 8)
    elif ref == "divan_book":
        rr(230, 90, 690, 630, color("#1F6B5A"), 18)
        rr(230, 90, 278, 630, shade(color("#1F6B5A"), 0.7), 18)
        rr(306, 122, 664, 598, shade(color("#1F6B5A"), 1.12), 10, 4 * S)
        pg([(485, 180), (560, 300), (485, 420), (410, 300)], gold)
        pg([(485, 225), (530, 300), (485, 375), (440, 300)], red, 4 * S)
        txt(485, 490, "XƏTAİ", 104, gold)
        txt(485, 562, "DİVANI", 56, white)
    elif ref == "black_flag":
        ln([(200, 650), (200, 30)], INK, 24)
        ln([(200, 650), (200, 30)], wood, 14)
        el(180, 6, 220, 50, gold)
        pg([(210, 70), (360, 40), (520, 95), (760, 60), (690, 200), (770, 330), (520, 360), (360, 310), (210, 350)], color("#26222B"), smooth=True)
        ln([(250, 180), (380, 150), (520, 205), (650, 190)], color("#4A4552"), 8)
    elif ref == "broken_bridge":
        st = color("#B9A078")
        for q in (-1, 1):
            c = 450
            pts = [(c + q * 440, 330), (c + q * 170, 250), (c + q * 120, 290), (c + q * 150, 330), (c + q * 105, 370), (c + q * 190, 400), (c + q * 230, 620), (c + q * 440, 620)]
            pg(pts, st)
            d.pieslice([(c + q * 330 - 70) * S, 420 * S, (c + q * 330 + 70) * S, 700 * S], 180, 360, fill=color("#4F8FB8"), outline=INK, width=ow)
            for y in (370, 410):
                ln([(c + q * 250, y), (c + q * 430, y + 6)], shade(st, 0.75), 5)
        for x, y in ((420, 420), (480, 350), (450, 510)):
            pg([(x - 26, y), (x, y - 24), (x + 28, y - 4), (x + 8, y + 24)], shade(st, 0.9))
        rr(10, 610, 890, 650, color("#4F8FB8"), 14)
    elif ref == "chained_guns":  # the Ottoman gun line: bronze barrels on carriages, chained together
        for k, x in enumerate((30, 320, 610)):
            br = color("#B8853A")
            rr(x + 20, 330, x + 235, 400, wood, 10)
            pg([(x + 8, 300), (x + 40, 190), (x + 150, 220), (x + 262, 222), (x + 262, 300), (x + 150, 316)], br, smooth=False)
            rr(x + 236, 208, x + 272, 314, shade(br, 1.15), 8)
            wheel(x + 125, 440, 92, 8, 16)
        for x0 in (265, 555):
            for j in range(6):
                q = j / 5
                y = 400 + 60 * math.sin(math.pi * q)
                d.ellipse([(x0 - 14 + 105 * q - 17) * S, (y - 11) * S, (x0 - 14 + 105 * q + 17) * S, (y + 11) * S], outline=INK, width=12 * S)
                d.ellipse([(x0 - 14 + 105 * q - 14) * S, (y - 8) * S, (x0 - 14 + 105 * q + 14) * S, (y + 8) * S], outline=steel, width=6 * S)
    elif ref == "ruby_earrings":
        for x in (280, 620):
            d.arc([(x - 60) * S, 30 * S, (x + 60) * S, 190 * S], 150, 400, fill=INK, width=24 * S)
            d.arc([(x - 56) * S, 34 * S, (x + 56) * S, 186 * S], 150, 400, fill=gold, width=15 * S)
            el(x - 42, 180, x + 42, 250, gold)
            pg([(x, 250), (x + 105, 400), (x, 610), (x - 105, 400)], color("#C81E3C"))
            pg([(x, 285), (x + 40, 395), (x, 470), (x - 40, 395)], color("#F05A72"), 3 * S)
            ln([(x - 100, 400), (x + 100, 400)], INK, 4)
    else:  # war_drum
        pg([(230, 200), (670, 200), (610, 600), (290, 600)], red)
        el(220, 130, 680, 270, color("#F3E6C8"))
        for k in range(5):
            x = 270 + k * 72
            ln([(x, 270), (x + 36, 520), (x + 72, 270)], gold, 8)
        for q in (-1, 1):
            ln([(450 + q * 330, 20), (450 + q * 90, 180)], INK, 24)
            ln([(450 + q * 330, 20), (450 + q * 90, 180)], wood, 14)
            el(450 + q * 90 - 28, 158, 450 + q * 90 + 28, 208, white)
    out = downsample(im)
    return out.crop(out.getbbox())


ENVER = ("enveriye", "biplane", "crashed_plane", "yavuz", "steamer", "alphabet_book", "love_letters", "portrait_easel", "gold_seal", "postcard", "telegram", "kit_1911", "deer")


def _enver(ref: str) -> Image.Image:
    """Objects of Enver Pasha's story (kabalak hat, planes that never arrive, Yavuz, his alphabet, letters to Naciye...)."""
    from .characters import _kabalak

    S = SS
    im, d = new_layer(900 * S, 660 * S)
    ow = 6 * S
    white, gold, wood, steel, red, cream, khaki = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#8FA0B0"), color("#C8322E"), color("#F6EBD2"), color("#A79A6A")

    def el(x0, y0, x1, y1, c, w=ow):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=INK if w else None, width=w)

    def pg(pts, c, w=ow, smooth=False):
        q = [(x * S, y * S) for x, y in (_smooth(pts) if smooth else pts)]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def rr(x0, y0, x1, y1, c, r=10, w=ow):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=c, outline=INK, width=w)

    def txt(x, y, t, size, c=INK, f="display"):
        d.text((x * S, y * S), t, font=font(f, size * S), fill=c, anchor="mm")

    def heart(x, y, r, c=red):
        pts = [(x + r * 16 * math.sin(t) ** 3 / 17, y - r * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17) for t in [math.pi * 2 * k / 40 for k in range(40)]]
        pg(pts, c, 3 * S)

    def smoke(pts, c):
        for x, y, r in pts:
            el(x - r, y - r, x + r, y + r, c, 4 * S)

    if ref == "enveriye":  # the hat itself on a small wooden stand
        rr(330, 590, 570, 640, wood)
        rr(420, 470, 480, 600, wood, 4)
        _kabalak(d, 450 * S, 370 * S, 270 * S, S, ow, khaki)
    elif ref in ("biplane", "crashed_plane"):
        body = color("#D9C08A")
        rr(330, 90, 700, 122, body, 14)  # upper wing
        for x in (380, 650):
            ln([(x, 120), (x - 20, 330)], INK, 9)
        ln([(380, 120), (630, 330)], INK, 4)
        ln([(650, 120), (360, 330)], INK, 4)
        pg([(760, 230), (800, 280), (760, 350), (560, 370), (150, 300), (120, 270), (160, 245), (560, 225)], body, smooth=False)
        pg([(110, 130), (170, 130), (225, 262), (130, 268)], red)  # tail fin
        pg([(60, 268), (230, 262), (230, 288), (70, 292)], shade(body, 0.85))
        rr(300, 325, 680, 357, shade(body, 0.92), 14)  # lower wing
        el(745, 225, 805, 350, steel)
        el(480, 200, 580, 262, shade(wood, 0.6))
        ln([(560, 355), (600, 440)], INK, 10)
        ln([(660, 355), (620, 440)], INK, 10)
        el(565, 400, 655, 490, shade(INK, 1.6))
        el(592, 427, 628, 463, cream)
        ln([(170, 300), (150, 350)], INK, 10)
        if ref == "biplane":
            el(800, 130, 826, 290, wood, 4 * S)
            el(800, 285, 826, 445, wood, 4 * S)
            el(790, 268, 832, 308, gold)
        else:
            pg([(805, 280), (840, 180), (870, 150), (850, 220), (826, 290)], wood, 4 * S)
            im = im.rotate(-24, resample=Image.BICUBIC, center=(500 * S, 330 * S), translate=(0, 55 * S))
            d = ImageDraw.Draw(im)
            smoke([(735, 215, 50), (790, 150, 44), (745, 95, 38), (800, 60, 30)], color("#8C8A90"))
            pg([(480, 655), (560, 600), (630, 615), (690, 560), (760, 540), (830, 590), (895, 655)], color("#8A7250"), smooth=False)
            for x, y in ((290, 90), (370, 40), (460, 30)):  # cartoon stars
                pg([(x + (26 if j % 2 == 0 else 11) * math.sin(math.pi * j / 5), y - (26 if j % 2 == 0 else 11) * math.cos(math.pi * j / 5)) for j in range(10)], gold, 3 * S)
    elif ref in ("yavuz", "steamer"):
        war = ref == "yavuz"
        hull = steel if war else color("#2F4A6A")
        smoke([(330, 70, 40), (270, 45, 32), (520, 60, 40), (460, 34, 30)], color("#8C8A90"))
        for x in (330, 520):  # funnels
            rr(x - 34, 110, x + 34, 330, shade(steel, 0.8) if war else red, 6)
            rr(x - 34, 110, x + 34, 150, color("#3A3440"), 6)
        rr(240, 300, 640, 400, shade(steel, 1.15) if war else cream, 10)
        for x in range(280, 630, 60):
            el(x, 330, x + 32, 362, color("#86C1DA"), 3 * S)
        ln([(690, 390), (690, 120)], INK, 10)
        if war:
            for x, q in ((700, 1), (180, -1)):  # big gun turrets
                ln([(x, 350), (x + q * 150, 318)], INK, 30)
                ln([(x, 350), (x + q * 146, 319)], shade(steel, 0.75), 20)
                rr(x - 60, 330, x + 60, 402, shade(steel, 0.9), 18)
            pg([(690, 120), (840, 120), (840, 210), (690, 210)], red, 4 * S)
            el(724, 134, 786, 196, white, 0)
            el(742, 140, 796, 190, red, 0)
            el(786, 154, 808, 176, white, 0)
        else:  # Italian tricolour
            for k, c in enumerate((color("#2E8B57"), white, red)):
                pg([(690 + 50 * k, 120), (740 + 50 * k, 120), (740 + 50 * k, 210), (690 + 50 * k, 210)], c, 3 * S)
        pg([(40, 396), (870, 396), (800, 560), (110, 560)], hull)
        ln([(80, 500), (824, 500)], red if war else white, 12)
        if war:
            txt(450, 448, "YAVUZ", 60, white)
        for x in range(30, 860, 100):
            pg([(x, 600), (x + 25, 550), (x + 50, 566), (x + 75, 550), (x + 100, 600)], color("#5FA3C4"), 4 * S)
    elif ref == "alphabet_book":
        pg([(120, 60), (740, 60), (780, 100), (780, 620), (160, 620), (120, 580)], shade(cream, 0.85))
        rr(120, 50, 740, 585, color("#2F7F6A"), 16)
        rr(155, 85, 705, 550, cream, 10)
        txt(430, 150, "ƏLİFBA", 88, red)
        for k in range(9):  # separate cards, one letter each
            x, y = 200 + (k % 3) * 165, 215 + (k // 3) * 108
            rr(x, y, x + 130, y + 92, (gold, color("#86C1DA"), color("#EE8E7A"))[(k + k // 3) % 3], 12, 4 * S)
            txt(x + 65, y + 44, "ƏNVƏRPAŞA"[k], 66)
    elif ref == "love_letters":
        for k in range(7):
            y = 600 - k * 58
            q = (0, 22, -16, 14, -22, 10, 0)[k]
            rr(170 + q, y - 44, 700 + q, y + 8, cream if k % 2 else color("#F3D9C0"), 8)
        ln([(435, 230), (435, 606)], red, 26)
        pg([(170, 30), (700, 30), (700, 256), (170, 256)], cream)
        ln([(170, 30), (435, 170), (700, 30)], INK, 7)
        heart(435, 160, 62)
        rr(610, 330, 860, 470, gold, 24)
        txt(735, 398, "417", 104)
    elif ref == "portrait_easel":
        for pts in ([(300, 640), (430, 20)], [(600, 640), (470, 20)], [(450, 60), (450, 600)]):
            ln(pts, INK, 28)
            ln(pts, wood, 17)
        rr(230, 90, 670, 500, cream, 6)
        rr(215, 500, 685, 535, wood, 6)
        el(340, 170, 560, 420, color("#E8B893"))  # a proud but clumsy portrait: crossed eyes, crooked nose, huge ears
        el(300, 270, 350, 350, color("#E8B893"))
        el(552, 250, 610, 350, color("#E8B893"))
        el(385, 250, 435, 300, white, 4 * S)
        el(462, 235, 525, 298, white, 4 * S)
        el(412, 268, 430, 286, INK, 0)
        el(466, 262, 486, 282, INK, 0)
        ln([(450, 290), (482, 345), (440, 350)], INK, 8)
        ln([(390, 385), (430, 372), (480, 392), (520, 366)], red, 12)
        pg([(340, 230), (360, 140), (450, 180), (520, 130), (565, 225), (450, 200)], color("#5A3420"))
        txt(580, 468, "Altman", 36, red)
    elif ref == "gold_seal":
        el(170, 60, 730, 620, gold)
        el(215, 105, 685, 575, shade(gold, 0.86))
        el(330, 190, 560, 420, cream, 4 * S)
        el(385, 200, 590, 405, shade(gold, 0.86), 0)
        pg([(520 + (46 if j % 2 == 0 else 19) * math.sin(math.pi * j / 5), 305 - (46 if j % 2 == 0 else 19) * math.cos(math.pi * j / 5)) for j in range(10)], cream, 4 * S)
        txt(450, 455, "BAŞ", 58)
        txt(450, 510, "KOMANDAN", 52)
        for k in range(24):
            a = math.pi * 2 * k / 24
            el(450 + 258 * math.cos(a) - 12, 340 + 258 * math.sin(a) - 12, 450 + 258 * math.cos(a) + 12, 340 + 258 * math.sin(a) + 12, cream, 3 * S)
    elif ref == "postcard":
        rr(90, 90, 810, 580, cream, 10)
        rr(125, 125, 775, 480, color("#86C1DA"), 6)
        for x in (310, 590):  # two moustached officers
            pg([(x - 115, 478), (x - 95, 385), (x + 95, 385), (x + 115, 478)], color("#5C6B4A"))
            el(x - 72, 235, x + 72, 395, color("#F0C6A2"))
            pg([(x - 70, 275), (x - 55, 175), (x + 55, 175), (x + 70, 275)], color("#4A3A30"))
            el(x - 34, 298, x - 14, 322, INK, 0)
            el(x + 14, 298, x + 34, 322, INK, 0)
            ln([(x - 50, 325), (x - 34, 350), (x, 343), (x + 34, 350), (x + 50, 325)], INK, 13)
        txt(450, 530, "HÜRRİYYƏT 1908", 60, red)
        rr(690, 60, 840, 200, red, 4)
        txt(765, 130, "10", 70, white)
    elif ref == "deer":  # the stag that joined Niyazi Bey's band in 1908
        c = color("#B8743C")
        for x in (290, 350, 560, 620):
            pg([(x, 420), (x + 34, 420), (x + 26, 640), (x + 6, 640)], shade(c, 0.85 if x in (350, 620) else 1.0))
        pg([(240, 300), (330, 265), (560, 275), (660, 300), (670, 400), (600, 455), (320, 455), (240, 400)], c, smooth=True)
        pg([(250, 300), (205, 285), (225, 350)], white)
        pg([(570, 320), (640, 180), (720, 190), (690, 350)], c)
        for q in (0, 1):  # antlers
            x = 690 + 40 * q
            for pts in ([(x, 130), (x - 40 + 50 * q, 60), (x - 30 + 60 * q, 10)], [(x - 22 + 28 * q, 90), (x - 80 + 160 * q, 50)]):
                ln(pts, INK, 20)
                ln(pts, color("#E4CFA2"), 11)
        pg([(640, 165), (690, 125), (770, 150), (850, 215), (835, 245), (740, 245), (660, 230)], c, smooth=True)
        pg([(650, 160), (590, 130), (620, 185)], c)
        el(826, 205, 856, 232, INK, 0)
        el(725, 160, 757, 194, white, 3 * S)
        el(740, 168, 754, 184, INK, 0)
        for x, y in ((360, 320), (430, 300), (500, 325), (400, 365), (470, 370), (330, 370)):
            el(x - 11, y - 11, x + 11, y + 11, cream, 0)
    elif ref == "telegram":
        rr(110, 80, 790, 590, color("#F3E2B4"), 6)
        rr(110, 80, 790, 185, red, 6)
        txt(450, 130, "TELEQRAM", 72, white)
        for k, w in enumerate((560, 500, 540, 360)):
            rr(165, 240 + k * 74, 165 + w, 270 + k * 74, color("#6A5A4A"), 4, 2 * S)
        el(600, 420, 760, 575, color("#D9A83A"))
        txt(680, 496, "!", 110, red)
    else:  # kit_1911: 100 liras, 100 cartridges, one pistol
        el(60, 330, 330, 610, color("#B98A4A"))
        pg([(140, 340), (120, 270), (270, 270), (250, 340)], color("#B98A4A"))
        ln([(125, 335), (265, 335)], red, 16)
        txt(195, 480, "100 L", 74)
        rr(390, 400, 640, 610, color("#6E7A4A"), 8)
        for k in range(5):
            pg([(410 + k * 44, 402), (410 + k * 44, 330), (425 + k * 44, 290), (440 + k * 44, 330), (440 + k * 44, 402)], gold, 4 * S)
        txt(515, 505, "100", 88, white)
        gun = color("#5A5664")  # old service revolver
        pg([(660, 160), (745, 170), (775, 275), (700, 290)], wood)
        rr(440, 104, 660, 136, gun, 4)
        pg([(640, 96), (735, 96), (760, 130), (745, 178), (640, 178)], gun)
        rr(655, 88, 725, 168, shade(gun, 1.4), 12)
        d.arc([610 * S, 135 * S, 680 * S, 215 * S], 0, 190, fill=INK, width=8 * S)
    out = downsample(im)
    return out.crop(out.getbbox())


REBEL = ("motorcycle", "toilet", "melons", "raft", "yacht", "banknote", "camera", "two_boxes", "tooth", "tshirt", "bazooka", "rugby_ball", "armored_train", "long_cigar", "soup", "leaf_trail")


def _rebel(ref: str) -> Image.Image:
    """Objects from a travelling rebel's life (Che Guevara episode), drawn on a larger canvas."""
    S = SS
    im, d = new_layer(700 * S, 520 * S)
    ow = 6 * S
    white, gold, wood, paper_, steel = (255, 255, 255, 255), color("#F2B632"), color("#A8693A"), color("#FBF5E4"), color("#9AA3AE")

    def el(x0, y0, x1, y1, c, w=ow, o=INK):
        d.ellipse([x0 * S, y0 * S, x1 * S, y1 * S], fill=c, outline=o, width=w)

    def pg(pts, c, w=ow):
        q = [(x * S, y * S) for x, y in pts]
        d.polygon(q, fill=c)
        d.line(q + [q[0], q[1]], fill=INK, width=w, joint="curve")

    def ln(pts, c=INK, w=6):
        d.line([(x * S, y * S) for x, y in pts], fill=c, width=int(w * S), joint="curve")

    def rr(x0, y0, x1, y1, c, r=12, w=ow):
        d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=c, outline=INK, width=w)

    def txt(x, y, t, size, c=INK):
        d.text((x * S, y * S), t, font=font("display", size * S), fill=c, anchor="mm")
    if ref == "motorcycle":
        for x in (150, 550):
            el(x - 105, 290, x + 105, 500, color("#2B2B33"))
            el(x - 76, 319, x + 76, 471, color("#E9E1CC"))
            for k in range(8):
                a = math.radians(k * 22.5)
                ln([(x - 74 * math.cos(a), 395 - 74 * math.sin(a)), (x + 74 * math.cos(a), 395 + 74 * math.sin(a))], steel, 4)
            el(x - 18, 377, x + 18, 413, steel)
        for c, w in ((INK, 26), (steel, 15)):
            ln([(550, 395), (480, 180)], c, w)
            ln([(150, 395), (300, 380), (440, 390)], c, w)
            ln([(150, 395), (240, 260)], c, w)
        rr(290, 300, 430, 420, steel, 18)  # engine
        for y in (325, 350, 375):
            ln([(300, y), (420, y)], INK, 5)
        ln([(400, 420), (110, 440)], INK, 30)
        ln([(400, 420), (110, 440)], color("#C9CED6"), 18)  # exhaust
        pg([(270, 215), (450, 200), (490, 245), (450, 300), (290, 300)], color("#8A2F2A"))  # tank
        txt(384, 252, "PODEROSA", 30, gold)
        pg([(110, 230), (285, 222), (300, 262), (130, 272)], color("#5A3A24"))  # seat
        rr(70, 150, 190, 232, wood, 18)  # bags
        rr(96, 95, 172, 152, color("#7F8F5A"), 20)
        ln([(130, 152), (130, 230)], INK, 6)
        ln([(485, 195), (455, 120), (400, 125)], INK, 20)
        el(480, 160, 550, 232, gold)
    elif ref == "toilet":
        rr(230, 20, 470, 190, white, 16)
        rr(330, 8, 370, 28, steel, 6, 3 * S)
        rr(210, 200, 490, 250, color("#E8EEF2"), 20)
        pg([(225, 250), (475, 250), (425, 400), (420, 490), (280, 490), (275, 400)], white)
        rr(255, 470, 445, 505, white, 10)
        for x, h in ((130, 60), (570, 40), (170, 210)):
            d.arc([(x - 25) * S, h * S, (x + 25) * S, (h + 60) * S], 90, 270, fill=color("#7FA35A"), width=9 * S)
            d.arc([(x - 25) * S, (h + 52) * S, (x + 25) * S, (h + 112) * S], 270, 90, fill=color("#7FA35A"), width=9 * S)
    elif ref == "melons":
        for x, y, r in ((190, 390, 110), (490, 395, 105), (340, 250, 112)):
            el(x - r, y - r, x + r, y + r, color("#5E9B4A"))
            for q in (0.35, 0.72):
                d.arc([(x - r * q) * S, (y - r + 5) * S, (x + r * q) * S, (y + r - 5) * S], 0, 360, fill=shade(color("#5E9B4A"), 0.65), width=7 * S)
        d.pieslice([350 * S, 330 * S, 650 * S, 520 * S], 0, 180, fill=color("#5E9B4A"), outline=INK, width=ow)
        d.pieslice([375 * S, 340 * S, 625 * S, 495 * S], 0, 180, fill=color("#F2A65A"))
    elif ref == "raft":
        pg([(170, 180), (350, 90), (530, 180)], color("#D9A53C"))
        for x in (190, 510):
            ln([(x, 180), (x, 380)], INK, 18)
            ln([(x, 180), (x, 380)], wood, 9)
        for k in range(7):
            rr(40 + k * 88, 380, 128 + k * 88, 440, wood if k % 2 else shade(wood, 1.15), 20)
        ln([(50, 398), (650, 398)], color("#E8D7A8"), 9)
        rr(215, 250, 485, 325, paper_, 8)
        txt(350, 288, "MAMBO-TANQO", 33)
        ln([(620, 60), (600, 500)], INK, 14)
    elif ref == "yacht":
        pg([(30, 330), (680, 290), (610, 460), (110, 470)], white)
        ln([(70, 400), (640, 375)], color("#2F6FB5"), 12)
        pg([(170, 322), (200, 210), (480, 200), (520, 300)], paper_)
        for x in (225, 305, 385):
            rr(x, 230, x + 58, 282, color("#8EC5EA"), 6, 4 * S)
        rr(260, 130, 430, 205, paper_, 8)
        ln([(345, 130), (345, 30)], INK, 9)
        pg([(345, 35), (425, 58), (345, 82)], color("#C8322E"), 4 * S)
        txt(350, 428, "GRANMA", 48)
    elif ref == "banknote":
        g = color("#7FB08A")
        rr(30, 130, 670, 430, g, 14)
        rr(56, 156, 644, 404, color("#DCE9D2"), 10, 4 * S)
        el(80, 185, 270, 375, g, 4 * S)
        txt(175, 282, "10", 100, paper_)
        txt(455, 205, "KUBA MİLLİ BANKI", 38)
        ln([(330, 372), (600, 372)], INK, 4)
        d.text((465 * S, 310 * S), "Che", font=font("display", 130 * S), fill=color("#2E4FA8"), anchor="mm")
    elif ref == "camera":
        rr(90, 150, 610, 470, color("#2B2B33"), 30)
        rr(90, 150, 610, 225, color("#C9CED6"), 24)
        rr(270, 95, 430, 160, color("#C9CED6"), 12)
        rr(130, 120, 200, 155, steel, 8)
        el(230, 210, 470, 450, steel)
        el(262, 242, 438, 418, color("#22304E"))
        el(300, 280, 400, 380, color("#5C9CC0"), 4 * S)
        el(318, 292, 350, 324, white, 0)
    elif ref == "two_boxes":
        rr(20, 230, 330, 480, paper_, 12)
        rr(120, 190, 230, 236, paper_, 10)
        d.rectangle([150 * S, 265 * S, 200 * S, 395 * S], fill=color("#C8322E"))
        d.rectangle([110 * S, 305 * S, 240 * S, 355 * S], fill=color("#C8322E"))
        txt(175, 435, "DƏRMAN", 46)
        rr(370, 230, 680, 480, color("#6E7440"), 6)
        rr(360, 205, 690, 262, shade(color("#6E7440"), 1.2), 6)
        for x in (450, 505, 560):
            pg([(x, 385), (x, 325), (x + 16, 290), (x + 32, 325), (x + 32, 385)], gold, 4 * S)
        txt(525, 435, "PATRON", 46, paper_)
    elif ref == "tooth":
        pg([(220, 90), (290, 60), (350, 90), (410, 60), (480, 90), (490, 220), (450, 340), (425, 480), (385, 470), (350, 340), (315, 470), (275, 480), (250, 340), (210, 220)], white)
        for q in (-1, 1):
            el(350 + q * 55 - 15, 165, 350 + q * 55 + 15, 200, INK)
            ln([(350 + q * 85, 135), (350 + q * 35, 152)], INK, 9)
        d.arc([310 * S, 215 * S, 390 * S, 265 * S], 200, 340, fill=INK, width=8 * S)
        for c, w in ((INK, 34), (steel, 22)):
            ln([(660, 60), (520, 130), (478, 110)], c, w)
            ln([(660, 170), (520, 130), (486, 175)], c, w)
    elif ref == "tshirt":
        pg([(230, 60), (290, 95), (410, 95), (470, 60), (620, 150), (560, 260), (500, 225), (500, 490), (200, 490), (200, 225), (140, 260), (80, 150)], color("#C8322E"))
        el(275, 200, 425, 370, INK, 0)
        pg([(255, 330), (270, 215), (430, 215), (445, 330), (400, 390), (300, 390)], INK, 0 or 2 * S)
        el(300, 235, 400, 360, color("#F3CDAE"), 0)
        pg([(262, 238), (285, 175), (390, 165), (440, 232)], INK, 2 * S)
        d.chord([298 * S, 280 * S, 402 * S, 385 * S], 15, 165, fill=INK)
        pg([(300, 325), (326, 318), (350, 324), (374, 318), (400, 325), (388, 372), (350, 392), (312, 372)], INK, 1 * S)
        el(336, 334, 364, 344, color("#F3CDAE"), 0)
        star = [(350 + (17 if j % 2 == 0 else 7) * math.sin(math.pi * j / 5), 203 - (17 if j % 2 == 0 else 7) * math.cos(math.pi * j / 5)) for j in range(10)]
        d.polygon([(x * S, y * S) for x, y in star], fill=gold)
        for q in (-1, 1):
            el(350 + q * 20 - 6, 280, 350 + q * 20 + 6, 292, INK, 0)
        pg([(520, 330), (670, 300), (690, 390), (540, 420)], gold)
        txt(606, 360, "-20%", 54)
    elif ref == "bazooka":
        rr(60, 190, 560, 270, color("#6E7440"), 16)
        rr(30, 175, 90, 285, shade(color("#6E7440"), 0.8), 10)
        rr(530, 175, 590, 285, shade(color("#6E7440"), 0.8), 10)
        rr(250, 270, 285, 370, wood, 8)
        rr(370, 270, 405, 350, wood, 8)
        rr(290, 140, 350, 192, steel, 8)
        for k in range(8):
            a = math.radians(k * 45)
            pg([(640 + 14 * math.cos(a - 0.6), 230 + 14 * math.sin(a - 0.6)), (640 + 56 * math.cos(a), 230 + 56 * math.sin(a)), (640 + 14 * math.cos(a + 0.6), 230 + 14 * math.sin(a + 0.6))], gold, 3 * S)
    elif ref == "rugby_ball":
        el(110, 170, 590, 460, color("#A5572E"))
        ln([(230, 230), (470, 230)], paper_, 9)
        for x in (260, 305, 350, 395, 440):
            ln([(x, 208), (x, 252)], paper_, 9)
        for x in (190, 510):
            d.arc([(x - 30) * S, 212 * S, (x + 30) * S, 418 * S], 90 if x < 350 else 270, 270 if x < 350 else 450, fill=paper_, width=9 * S)
    elif ref == "armored_train":
        ln([(10, 500), (690, 440)], INK, 12)
        for q, (x, y) in enumerate(((60, 210), (370, 120))):
            sk = 45 if q else -25
            pg([(x, y + sk), (x + 270, y), (x + 290, y + 190), (x + 20, y + 190 + sk)], shade(steel, 0.8 + 0.12 * q))
            for k in range(3):
                pg([(x + 40 + k * 78, y + 62 + sk * 0.6), (x + 92 + k * 78, y + 56 + sk * 0.5), (x + 94 + k * 78, y + 84 + sk * 0.5), (x + 42 + k * 78, y + 90 + sk * 0.6)], INK, 2 * S)
            for k in (60, 210):
                el(x + k - 34, y + 170 + sk * 0.6, x + k + 34, y + 238 + sk * 0.6, color("#3A3A44"))
        pg([(255, 400), (350, 310), (470, 380), (430, 500), (290, 500)], color("#B89D6B"))
    elif ref == "long_cigar":
        rr(20, 235, 640, 300, color("#7A4A2A"), 30)
        rr(130, 232, 200, 303, gold, 4)
        txt(165, 268, "1", 46)
        el(610, 232, 672, 303, color("#F0783C"))
        for x in (560, 600):
            d.arc([(x - 40) * S, 60 * S, (x + 40) * S, 220 * S], 90, 280, fill=color("#C9CED6"), width=12 * S)
    elif ref == "soup":
        d.chord([130 * S, 150 * S, 570 * S, 490 * S], 0, 180, fill=color("#5C7FA8"), outline=INK, width=ow)
        el(130, 270, 570, 370, color("#5C7FA8"))
        el(155, 283, 545, 357, color("#E0B060"), 4 * S)
        rr(280, 470, 420, 500, color("#5C7FA8"), 8)
        for x in (260, 350, 440):
            d.arc([(x - 25) * S, 90 * S, (x + 25) * S, 170 * S], 90, 270, fill=steel, width=9 * S)
            d.arc([(x - 25) * S, 160 * S, (x + 25) * S, 240 * S], 270, 90, fill=steel, width=9 * S)
    elif ref == "leaf_trail":  # chewed sugar-cane peel left on the path
        for k, (x, y) in enumerate(((70, 440), (190, 470), (310, 430), (430, 465), (550, 430), (640, 465))):
            a = 0.5 * (-1) ** k
            pts = _rot([(x - 60, y - 14), (x + 60, y - 14), (x + 60, y + 14), (x - 60, y + 14)], x, y, a)
            pg(pts, color("#C9C46A") if k % 2 else color("#9DB85A"), 4 * S)
            ln([((pts[0][0] + pts[3][0]) / 2, (pts[0][1] + pts[3][1]) / 2), (x, y)], INK, 3)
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
