"""Map element: Natural Earth countries, pins with labels, animated routes."""
from __future__ import annotations

import json
import math
from functools import lru_cache

from PIL import Image, ImageDraw

from .draw import INK, ROOT, SS, W, H, font, shade
from .style import P


@lru_cache(maxsize=1)
def _countries():
    return json.loads((ROOT / "assets" / "geo" / "countries_50m.json").read_text())["features"]


class Projection:
    def __init__(self, bbox, w=W, h=H, margin=60):
        lon0, lat0, lon1, lat1 = bbox
        self.k = math.cos(math.radians((lat0 + lat1) / 2))
        bw, bh = (lon1 - lon0) * self.k, (lat1 - lat0)
        s = min((w - 2 * margin) / bw, (h - 2 * margin) / bh)
        self.s = s
        self.ox = w / 2 - ((lon0 + lon1) / 2) * self.k * s
        self.oy = h / 2 + ((lat0 + lat1) / 2) * s

    def __call__(self, lon, lat):
        return self.ox + lon * self.k * self.s, self.oy - lat * self.s


def _polys(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    return geom["coordinates"]


@lru_cache(maxsize=8)
def base_map(bbox: tuple, focus: tuple, title: str | None) -> Image.Image:
    S = SS
    proj = Projection(bbox, W * S, H * S, 60 * S)
    im = Image.new("RGBA", (W * S, H * S), P("sky"))
    d = ImageDraw.Draw(im)
    # subtle wave dashes in the ocean
    for y in range(80 * S, H * S, 90 * S):
        for x in range((y // 3) % (160 * S), W * S, 160 * S):
            d.arc([x, y, x + 50 * S, y + 20 * S], 200, 340, fill=shade(P("sky"), 0.9), width=3 * S)
    lon0, lat0, lon1, lat1 = bbox
    pad = 15
    for f in _countries():
        iso = f["properties"]["ADM0_A3"]
        is_focus = iso in focus
        for poly in _polys(f["geometry"]):
            ring = poly[0]
            xs = [p[0] for p in ring]
            ys = [p[1] for p in ring]
            if max(xs) < lon0 - pad or min(xs) > lon1 + pad or max(ys) < lat0 - pad or min(ys) > lat1 + pad:
                continue
            pts = [proj(x, y) for x, y in ring]
            if len(pts) < 3:
                continue
            fill = P("mustard") if is_focus else P("cream")
            # cel shadow offset for focus country
            if is_focus:
                d.polygon([(x + 10 * S, y + 12 * S) for x, y in pts], fill=shade(P("sky"), 0.75))
            d.polygon(pts, fill=fill)
            d.line(pts + [pts[0]], fill=INK if is_focus else shade(P("cream"), 0.7), width=(6 if is_focus else 3) * S, joint="curve")
    if title:
        f = font("display", 64 * S)
        tw = f.getbbox(title)[2]
        x0, y0 = 70 * S, 60 * S
        d.rounded_rectangle([x0 + 8 * S, y0 + 10 * S, x0 + tw + 70 * S, y0 + 120 * S], radius=18 * S, fill=INK)
        d.rounded_rectangle([x0, y0, x0 + tw + 62 * S, y0 + 110 * S], radius=18 * S, fill=P("cream"), outline=INK, width=6 * S)
        d.text((x0 + 31 * S, y0 + 58 * S), title, font=f, fill=INK, anchor="lm")
    return im.resize((W, H), Image.LANCZOS)


def draw_pin(d: ImageDraw.ImageDraw, x, y, label, p: float, side: int = 1):
    """Pin dropping from above with a label pill. p in 0..1."""
    from .draw import back_out, clamp01

    drop = (1 - back_out(clamp01(p * 1.4))) * 120
    yy = y - drop
    r = 26
    d.ellipse([x - 10, y - 4, x + 10, y + 6], fill=(0, 0, 0, 60))
    d.polygon([(x, yy), (x - r * 0.8, yy - 44), (x + r * 0.8, yy - 44)], fill=P("red"), outline=INK)
    d.ellipse([x - r, yy - 84, x + r, yy - 30], fill=P("red"), outline=INK, width=6)
    d.ellipse([x - 10, yy - 66, x + 10, yy - 46], fill=P("cream"))
    if p > 0.35 and label:
        q = clamp01((p - 0.35) / 0.4)
        f = font("display", 54)
        tw = f.getbbox(label)[2]
        bx = x + side * 40 if side > 0 else x - 40 - tw - 40
        by = yy - 96
        w = (tw + 40) * back_out(q)
        if w > 10:
            d.rounded_rectangle([bx, by - 36, bx + w, by + 36], radius=16, fill=P("ink"))
            if q > 0.6:
                d.text((bx + 20, by + 2), label, font=f, fill=P("cream"), anchor="lm")


def route_points(a, b, n=60, bend=0.22):
    (x0, y0), (x1, y1) = a, b
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    cx, cy = mx - dy * bend, my + dx * bend - abs(dx) * 0.15
    return [((1 - t) ** 2 * x0 + 2 * (1 - t) * t * cx + t * t * x1, (1 - t) ** 2 * y0 + 2 * (1 - t) * t * cy + t * t * y1)
            for t in (i / n for i in range(n + 1))]


def draw_route(d: ImageDraw.ImageDraw, pts, p: float):
    k = max(1, int(len(pts) * p))
    seg = pts[:k]
    for i in range(0, len(seg) - 1, 2):
        d.line([seg[i], seg[i + 1]], fill=INK, width=9)
    return seg[-1]
