"""Code-drawn props. `progress` animates state changes (e.g. suitcase lid closing)."""
from __future__ import annotations

import math
from functools import lru_cache

from PIL import Image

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
    elif ref == "shoe_box":
        d.polygon([(60 * S, 180 * S), (260 * S, 180 * S), (250 * S, 290 * S), (70 * S, 290 * S)], fill=color("wood"), outline=INK, width=ow)
        d.rectangle([150 * S, 110 * S, 170 * S, 180 * S], fill=shade("wood", 0.8), outline=INK, width=ow // 2)
        d.rounded_rectangle([110 * S, 100 * S, 210 * S, 125 * S], radius=10 * S, fill=shade("wood", 0.9), outline=INK, width=ow // 2)
    out = downsample(im)
    return out.crop(out.getbbox())


def prop_sprite(ref: str, state: str | None, progress: float) -> Image.Image:
    if ref == "suitcase":
        q = round(progress * 12) / 12
        return _suitcase_cached(state or "open", q)
    return _static(ref)


@lru_cache(maxsize=64)
def _suitcase_cached(state: str, q: float) -> Image.Image:
    return suitcase(state, q)
