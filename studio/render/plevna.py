"""Drawings for the Gazi Osman Pasha episode: the Plevna redoubts and the Vid bridge, and the objects of the siege."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

from .draw import INK, SS, color, downsample, font, new_layer, shade

PLEVNA = {
    "two_rifles": "Two rifles side by side with paper tags: MARTİNİ (UZAQ) single-shot and VİNÇESTER (YAXIN) lever-action.",
    "shovel": "Soldier's spade stuck in a heap of earth.",
    "corn_ration": "Daily siege ration: small bag 300 Q of corn flour and one corn cob.",
    "who_newspaper": "1877 newspaper with a faceless man in a fez, WHO IS OSMAN PASHA?",
    "gift_sword": "Gold-hilted curved sword on a red velvet cushion.",
    "sultan_gifts": "Binoculars and two revolvers with a red ribbon.",
    "raki_barrel": "Wooden barrel lying on its side, wine pouring out on the ground.",
    "carriage": "Open black carriage (phaeton), side view facing right (place a riding character behind it).",
    "eagle_order": "Gold double-headed eagle order on a blue ribbon.",
    "march_sheet": "Sheet of music titled PLEVNE MARŞI.",
    "white_flag": "White flag on a pole.",
    "census_book": "Thick census register, NƏFƏR 1, 2, 3...",
    "gift_tiara": "Diamond tiara in an open blue case.",
    "field_telegraph": "Field telegraph key on a wooden box with a paper tape.",
    "ox_cart": "Refugee ox cart loaded with bundles, side view facing right.",
}


def plevna(time="day", snow=False, river=False, flags=True) -> Image.Image:
    """Plevna 1877: green (or snowy) hills with earth redoubts, the little town with a minaret, a trench parapet in front.
    river = the stone bridge over the Vid instead of the town; flags = Ottoman flags on the redoubts (false after the surrender)."""
    from .backgrounds import H, W, P, _vgrad

    ev, night = time == "evening", time == "night"
    k = 0.6 if night else 1.0
    if night:
        im = _vgrad(shade(P("sky_dark"), 0.4), shade(P("sky_dark"), 0.8))
    elif ev:
        im = _vgrad(P("mustard"), P("cream"))
    else:
        im = _vgrad(shade(P("sky"), 0.88) if snow else P("sky"), P("cream"))
    d = ImageDraw.Draw(im)
    rng = random.Random(1877)
    white = P("white")
    if night:
        d.ellipse([1520, 80, 1640, 200], fill=P("cream"), outline=INK, width=4)

    def hill(base, amp, f, ph, c):
        hp = [(0, H)] + [(i * 40, base + amp * math.sin(i * f + ph)) for i in range(W // 40 + 2)] + [(W, H)]
        d.polygon(hp, fill=c)
        d.line(hp[1:-1], fill=INK, width=5)
        return lambda x: base + amp * math.sin(x / 40 * f + ph)

    far = shade(white, 0.84 * k) if snow else shade(P("grass_dark"), 1.12 * k)
    mid = shade(white, 0.92 * k) if snow else shade(P("grass"), 0.95 * k)
    near = shade(white, 1.0 * k) if snow else shade(P("grass"), 1.05 * k)
    earth = shade(P("brown"), 1.15 * k)
    top = hill(430, 46, 0.16, 0.6, far)
    for x, w in ((260, 200), (960, 240), (1650, 200)):  # earth redoubts on the ridge
        y = top(x) + 24
        q = [(x - w, y + 34), (x - w * 0.8, y - 62), (x - w * 0.3, y - 62), (x - w * 0.24, y - 40), (x - w * 0.08, y - 40), (x, y - 62),
             (x + w * 0.24, y - 62), (x + w * 0.3, y - 40), (x + w * 0.46, y - 40), (x + w * 0.52, y - 62), (x + w * 0.8, y - 62), (x + w, y + 34)]
        d.polygon(q, fill=earth)
        d.line(q + [q[0]], fill=INK, width=5, joint="curve")
        if snow:
            d.line([(x - w * 0.8, y - 62), (x - w * 0.3, y - 62)], fill=shade(white, k), width=12)
            d.line([(x + w * 0.52, y - 62), (x + w * 0.8, y - 62)], fill=shade(white, k), width=12)
        for cx in (x - w * 0.16, x + w * 0.38):  # gun muzzles in the embrasures
            d.line([(cx, y - 40), (cx + 44, y - 62)], fill=INK, width=18)
        if not flags:
            continue
        d.line([(x, y - 62), (x, y - 160)], fill=INK, width=7)
        d.polygon([(x + 3, y - 160), (x + 84, y - 150), (x + 78, y - 108), (x + 3, y - 114)], fill=shade(P("red"), k), outline=INK)
        d.ellipse([x + 24, y - 148, x + 50, y - 122], fill=shade(white, k))
        d.ellipse([x + 32, y - 146, x + 54, y - 124], fill=shade(P("red"), k))
    hill(600, 30, 0.12, 2.2, mid)
    if river:
        d.polygon([(0, 640), (W, 620), (W, 800), (0, 820)], fill=shade(P("sky_dark"), k), outline=INK)
        for i in range(24):
            x, y = (i * 211) % W, 660 + (i * 47) % 120
            d.arc([x, y, x + 80, y + 18], 200, 340, fill=shade(white, k), width=5)
        st = shade(P("cream_dark"), k)
        d.polygon([(420, 640), (960, 560), (1500, 640), (1500, 800), (420, 800)], fill=st)
        for cx in (600, 840, 1080, 1320):
            d.pieslice([cx - 88, 664, cx + 88, 940], 180, 360, fill=shade(P("sky_dark"), 0.7 * k), outline=INK, width=6)
        d.line([(420, 640), (960, 560), (1500, 640)], fill=INK, width=8, joint="curve")
        d.line([(420, 604), (960, 524), (1500, 604)], fill=INK, width=8, joint="curve")
        for i in range(19):
            x = 420 + i * 60
            y = 640 - 80 * (1 - abs(x - 960) / 540)
            d.line([(x, y), (x, y - 36)], fill=INK, width=8)
    else:
        for i in range(17):  # the town in the hollow
            x = 520 + i * 54
            h = rng.randint(44, 76)
            y = 690 + (i % 3) * 14
            d.rectangle([x, y - h, x + 50, y], fill=shade(rng.choice([P("cream"), P("cream_dark"), P("mustard")]), k), outline=INK, width=4)
            d.polygon([(x - 7, y - h), (x + 25, y - h - 32), (x + 57, y - h)], fill=shade(white, k) if snow else shade(P("red_dark"), k), outline=INK)
            d.rectangle([x + 18, y - h + 16, x + 32, y - h + 34], fill=P("mustard") if night or ev else INK)
        for x in (760, 1190):
            d.rectangle([x - 11, 440, x + 11, 660], fill=shade(P("cream"), k), outline=INK, width=4)
            d.rectangle([x - 19, 500, x + 19, 515], fill=shade(P("cream"), k), outline=INK, width=4)
            d.polygon([(x - 15, 440), (x, 380), (x + 15, 440)], fill=shade(P("sky_dark"), k), outline=INK)
    hill(790, 18, 0.13, 1.0, near)
    # trench line with gabions left and right, open in the middle
    for x0, x1 in ((-20, 330), (1590, 1940)):
        d.rectangle([x0, 800, x1, 872], fill=earth, outline=INK, width=6)
        for x in range(x0 + 14, x1 - 40, 82):
            d.rounded_rectangle([x, 742, x + 70, 850], radius=10, fill=shade(P("mustard_dark"), k), outline=INK, width=5)
            for j in range(3):
                d.line([(x + 4, 768 + j * 26), (x + 66, 768 + j * 26)], fill=INK, width=3)
            if snow:
                d.ellipse([x - 2, 728, x + 72, 760], fill=shade(white, k), outline=INK, width=3)
    for _ in range(60):
        x, y, q = rng.randint(0, W), rng.randint(890, H), rng.randint(5, 12)
        if snow:
            d.arc([x, y, x + q * 6, y + q], 200, 340, fill=shade(white, 0.8 * k), width=4)
        else:
            d.line([(x, y), (x + 3, y - q * 1.6)], fill=shade(P("grass_dark"), k), width=4)
    if snow:
        for _ in range(150):
            x, y, r = rng.randint(0, W), rng.randint(0, H), rng.randint(3, 7)
            d.ellipse([x - r, y - r, x + r, y + r], fill=white)
    return im


def plevna_prop(ref: str) -> Image.Image:
    S = SS
    im, d = new_layer(900 * S, 660 * S)
    ow = 6 * S
    white, gold, wood, steel, red, cream = (255, 255, 255, 255), color("#F2B632"), color("#9A5B30"), color("#7C8A98"), color("#C8322E"), color("#F6EBD2")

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

    def txt(x, y, t, size, c=INK, f="display"):
        d.text((x * S, y * S), t, font=font(f, size * S), fill=c, anchor="mm")

    def wheel(x, y, r, c, n=8):
        el(x - r, y - r, x + r, y + r, INK, 0)
        el(x - r + 11, y - r + 11, x + r - 11, y + r - 11, (0, 0, 0, 0), 0)
        for j in range(n):
            a = math.pi * j / n
            ln([(x - (r - 6) * math.cos(a), y - (r - 6) * math.sin(a)), (x + (r - 6) * math.cos(a), y + (r - 6) * math.sin(a))], INK, 9)
        el(x - 17, y - 17, x + 17, y + 17, c, 4 * S)

    if ref == "two_rifles":
        # Martini: long single-shot rifle with an under-lever
        pg([(40, 170), (150, 130), (270, 128), (270, 168), (160, 186), (60, 240)], wood)
        rr(262, 112, 360, 170, steel, 6)
        ln([(290, 170), (300, 214), (360, 214), (366, 178)], INK, 10)
        rr(355, 128, 700, 160, wood, 8)
        rr(355, 114, 860, 134, steel, 4)
        for x in (480, 620):
            rr(x, 110, x + 18, 164, gold, 3, 3 * S)
        rr(300, 226, 700, 300, cream, 8)
        txt(500, 264, "MARTİNİ: UZAĞA", 42)
        # Winchester 1866: brass receiver, lever loop, tube magazine
        pg([(90, 440), (200, 400), (310, 396), (310, 440), (210, 458), (105, 520)], wood)
        pg([(300, 382), (430, 382), (430, 448), (300, 448)], gold)
        d.arc([300 * S, 420 * S, 420 * S, 510 * S], 0, 180, fill=INK, width=12 * S)
        rr(425, 386, 800, 408, steel, 4)
        rr(425, 412, 770, 432, steel, 4)
        rr(425, 404, 580, 446, wood, 8)
        rr(300, 536, 700, 610, cream, 8)
        txt(500, 574, "VİNÇESTER: YAXINA", 40)
    elif ref == "shovel":
        pg([(120, 640), (200, 540), (330, 480), (470, 460), (610, 500), (720, 570), (790, 640)], color("#8A5A36"))
        for x, y in ((270, 560), (400, 530), (560, 580), (660, 600), (330, 610)):
            el(x - 16, y - 10, x + 16, y + 10, color("#6A4228"), 0)
        ln([(450, 480), (450, 90)], INK, 38)
        ln([(450, 480), (450, 90)], wood, 24)
        rr(380, 40, 520, 84, wood, 20)
        pg([(370, 350), (530, 350), (536, 470), (450, 560), (364, 470)], steel)
        ln([(450, 365), (450, 520)], shade(steel, 0.7), 8)
    elif ref == "corn_ration":
        pg([(120, 250), (420, 250), (460, 600), (80, 600)], color("#D8C29A"))
        pg([(150, 250), (110, 170), (270, 200), (430, 165), (390, 250)], color("#D8C29A"))
        ln([(140, 252), (402, 252)], red, 16)
        txt(270, 410, "300 Q", 92)
        txt(270, 500, "BİR GÜNƏ", 46, red)
        pg([(560, 600), (520, 420), (590, 470)], color("#6E9A44"))
        el(560, 130, 730, 590, gold)
        for r in range(9):
            for c_ in range(4):
                x, y = 588 + c_ * 36, 190 + r * 42
                if ((x + 9 - 645) / 85) ** 2 + ((y - 360) / 230) ** 2 < 0.86:
                    el(x - 10, y - 14, x + 26, y + 18, shade(gold, 1.12), 3 * S)
        pg([(570, 610), (540, 380), (640, 520), (650, 610)], color("#7FAE4E"))
        pg([(640, 612), (650, 500), (760, 370), (725, 610)], color("#6E9A44"))
    elif ref == "who_newspaper":
        rr(170, 20, 730, 640, cream, 4)
        txt(450, 74, "NEW YORK, 1877", 46)
        ln([(200, 112), (700, 112)], INK, 6)
        txt(450, 160, "WHO IS", 74, red)
        txt(450, 230, "OSMAN PASHA?", 72, red)
        rr(320, 285, 580, 520, color("#D9CDB0"), 2, 4 * S)
        el(385, 365, 515, 495, color("#8C8274"))
        pg([(395, 385), (412, 305), (488, 305), (505, 385)], red, 4 * S)
        txt(450, 440, "?", 90, white)
        for y in range(300, 520, 34):
            ln([(200, y), (300, y)], color("#8A8070"), 7)
            ln([(600, y), (700, y)], color("#8A8070"), 7)
        for y in (552, 584, 614):
            ln([(200, y), (700 - (y - 552) * 2, y)], color("#8A8070"), 7)
    elif ref == "gift_sword":
        pg([(90, 480), (160, 420), (740, 420), (810, 480), (780, 600), (120, 600)], red)
        for x in (100, 800):
            el(x - 24, 560, x + 24, 640, gold)
        arc = [(230 + 520 * t, 420 - 150 * t - 120 * math.sin(math.pi * t) * 0.35 - 90 * t * t) for t in [j / 24 for j in range(25)]]
        ln(arc, INK, 48)
        ln(arc, color("#DDE4EA"), 34)
        ln([(x, y - 6) for x, y in arc[2:-2]], white, 8)
        ln([(212, 350), (262, 476)], INK, 34)
        ln([(212, 350), (262, 476)], gold, 22)
        pg([(110, 440), (225, 390), (240, 424), (130, 484)], gold)
        el(70, 436, 136, 502, gold)
        el(90, 456, 116, 482, red, 3 * S)
    elif ref == "sultan_gifts":
        for x in (120, 270):  # binoculars
            pg([(x + 20, 170), (x + 110, 170), (x + 135, 440), (x - 5, 440)], color("#3A3A44"))
            rr(x + 14, 130, x + 116, 178, gold, 8)
            el(x - 10, 410, x + 140, 480, color("#9CC7DC"))
        rr(228, 230, 292, 290, gold, 8)
        gun = color("#5A5664")
        for oy in (0, 220):  # two revolvers
            pg([(720, 180 + oy), (800, 190 + oy), (830, 300 + oy), (755, 312 + oy)], wood)
            rr(500, 124 + oy, 715, 156 + oy, gun, 4)
            pg([(700, 116 + oy), (790, 116 + oy), (815, 150 + oy), (800, 196 + oy), (700, 196 + oy)], gun)
            rr(712, 108 + oy, 780, 188 + oy, shade(gun, 1.4), 12)
        ln([(60, 560), (840, 560)], INK, 46)
        ln([(60, 560), (840, 560)], red, 34)
        pg([(450, 560), (350, 500), (350, 630)], red)
        pg([(450, 560), (550, 500), (550, 630)], red)
        el(420, 530, 480, 592, gold)
    elif ref == "raki_barrel":
        el(70, 540, 640, 652, color("#7A2440"), 4 * S)
        pg([(150, 500), (185, 500), (260, 600), (90, 600)], color("#9A2F52"), 4 * S)
        pg([(200, 210), (420, 165), (660, 165), (860, 210), (860, 530), (660, 575), (420, 575), (200, 530)], wood)
        for y in (260, 330, 410, 480):
            ln([(200, y), (420, y + (y - 370) * 0.12), (660, y + (y - 370) * 0.12), (860, y)], shade(wood, 0.65), 5)
        for x, a, b in ((300, 188, 552), (740, 184, 556)):
            rr(x, a, x + 34, b, steel, 4)
        el(140, 210, 262, 530, shade(wood, 1.2))
        el(176, 440, 226, 500, color("#5A1A30"))
    elif ref == "carriage":
        for x, r in ((230, 135), (690, 105)):
            wheel(x, 640 - r, r, gold)
        ln([(230, 500), (690, 520), (880, 470)], INK, 16)
        pg([(110, 230), (170, 200), (215, 330), (560, 345), (600, 260), (690, 260), (700, 330), (640, 455), (200, 455), (130, 380)], color("#2E3140"))
        pg([(150, 236), (190, 330), (215, 420), (165, 380)], red)
        ln([(150, 420), (640, 432)], gold, 8)
        rr(640, 215, 760, 262, red, 12)
        ln([(750, 262), (820, 400), (880, 410)], INK, 14)
        pg([(520, 290), (570, 270), (570, 350), (520, 352)], gold, 3 * S)
        el(395, 362, 445, 422, gold, 4 * S)
        el(408, 366, 444, 414, color("#2E3140"), 0)
    elif ref == "eagle_order":
        pg([(300, 10), (600, 10), (510, 210), (390, 210)], color("#5F9CC8"))
        for s in (-1, 1):
            m = lambda x: 450 + s * x  # noqa: E731
            pg([(m(20), 330), (m(120), 250), (m(260), 230), (m(330), 290), (m(270), 320), (m(320), 380), (m(240), 390), (m(270), 460), (m(180), 450), (m(120), 500), (m(30), 480)], gold)
            pg([(m(5), 330), (m(20), 250), (m(60), 200), (m(110), 206), (m(150), 246), (m(100), 250), (m(70), 280), (m(60), 340)], gold)
            el(m(82) - 7, 218, m(82) + 7, 232, INK, 0)
            pg([(m(30), 480), (m(90), 560), (m(20), 600)], gold)
        el(380, 330, 520, 520, red)
        ln([(450, 350), (450, 500)], white, 14)
        ln([(405, 400), (495, 400)], white, 14)
        pg([(395, 200), (400, 140), (430, 170), (450, 130), (470, 170), (500, 140), (505, 200)], gold)
    elif ref == "march_sheet":
        rr(170, 30, 730, 640, cream, 6)
        txt(450, 105, "PLEVNE MARŞI", 74, red)
        for r in range(4):
            y0 = 210 + r * 106
            for j in range(5):
                ln([(205, y0 + j * 14), (695, y0 + j * 14)], INK, 3)
            for i in range(6):
                x, y = 250 + i * 76, y0 + ((i * 5 + r * 3) % 5) * 14
                el(x - 15, y - 11, x + 15, y + 11, INK, 0)
                ln([(x + 13, y), (x + 13, y - 56)], INK, 6)
                if i % 2:
                    ln([(x + 13, y - 56), (x + 34, y - 34)], INK, 8)
    elif ref == "white_flag":
        ln([(200, 640), (200, 30)], INK, 28)
        ln([(200, 640), (200, 30)], wood, 16)
        pg([(210, 50), (360, 90), (520, 50), (700, 90), (680, 330), (510, 290), (360, 330), (210, 290)], white)
        ln([(360, 110), (355, 310)], color("#C9CDD6"), 8)
        ln([(525, 75), (515, 275)], color("#C9CDD6"), 8)
    elif ref == "census_book":
        pg([(80, 180), (450, 230), (450, 610), (80, 550)], color("#5A7A5A"))
        pg([(820, 180), (450, 230), (450, 610), (820, 550)], color("#5A7A5A"))
        pg([(110, 160), (450, 212), (450, 580), (110, 525)], cream)
        pg([(790, 160), (450, 212), (450, 580), (790, 525)], cream)
        for j, t in enumerate(("1", "2", "3", "4")):
            txt(160, 240 + j * 76, t, 60, red)
            ln([(205, 244 + j * 76), (410, 268 + j * 76)], color("#6A5A4A"), 9)
            ln([(490, 268 + j * 76), (740, 240 + j * 76)], color("#6A5A4A"), 9)
        txt(450, 90, "ƏHALİ SAYIMI", 78, red)
    elif ref == "gift_tiara":
        pg([(140, 60), (760, 60), (800, 380), (100, 380)], color("#2F4F8A"))
        pg([(175, 90), (725, 90), (755, 355), (145, 355)], color("#5F86C4"))
        pg([(100, 380), (800, 380), (840, 600), (60, 600)], color("#2F4F8A"))
        pts = [(220, 470), (200, 300), (290, 380), (330, 230), (400, 350), (450, 160), (500, 350), (570, 230), (610, 380), (700, 300), (680, 470)]
        pg(pts, color("#E8EEF4"))
        for x, y in ((200, 300), (330, 230), (450, 160), (570, 230), (700, 300)):
            el(x - 21, y - 21, x + 21, y + 21, color("#BFE4F4"))
        for x in range(260, 660, 48):
            el(x - 13, 420, x + 13, 446, red if x % 96 else color("#BFE4F4"), 3 * S)
    elif ref == "field_telegraph":
        rr(120, 400, 780, 610, wood)
        rr(150, 370, 750, 410, shade(wood, 1.2), 6)
        el(180, 220, 330, 370, gold)
        el(228, 268, 282, 322, cream)
        pg([(330, 290), (560, 250), (700, 300), (820, 200), (840, 236), (706, 340), (560, 288), (330, 322)], cream, 4 * S)
        for i, x in enumerate(range(360, 690, 42)):
            ln([(x, 296 - (i % 3) * 5), (x + (22 if i % 2 else 7), 295 - (i % 3) * 5)], INK, 7)
        ln([(430, 366), (640, 350)], INK, 24)
        ln([(430, 366), (640, 350)], gold, 12)
        el(610, 316, 670, 356, INK, 0)
        txt(450, 510, "TELEQRAF", 84, cream)
    else:  # ox_cart
        wheel(330, 530, 110, wood, 6)
        for x in (210, 300, 400):
            el(x - 95, 160 + (x % 7) * 6, x + 95, 380, color({210: "#B8443A", 300: "#E9B949", 400: "#5F86A8"}[x]))
        pg([(90, 350), (520, 350), (500, 440), (110, 440)], wood)
        ln([(500, 420), (700, 400)], INK, 16)
        ox = color("#C9A27A")
        for x in (600, 650, 770, 815):
            rr(x, 470, x + 30, 638, shade(ox, 0.85), 6)
        pg([(575, 360), (640, 325), (800, 325), (850, 360), (850, 480), (580, 490)], ox)
        pg([(800, 330), (830, 270), (886, 290), (896, 360), (860, 390), (820, 380)], ox)
        ln([(835, 272), (815, 220), (850, 205)], INK, 16)
        el(850, 300, 866, 318, INK, 0)
    out = downsample(im)
    return out.crop(out.getbbox())
