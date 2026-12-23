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
    elif ref in ("pigeon", "tiger", "gorilla", "cage", "bathtub", "rolls", "gift_box", "money", "ice_glove"):
        return _big(ref)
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
