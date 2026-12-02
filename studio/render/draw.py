"""Shared drawing helpers: palette, fonts, supersampled canvases, easing."""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = ROOT / "assets" / "fonts"
W, H = 1920, 1080
SS = 2  # supersampling for sprites

INK = (43, 33, 53, 255)  # outline colour of the channel style
PALETTE = {
    "ink": INK, "cream": (250, 243, 227, 255), "sun": (247, 200, 80, 255), "coral": (238, 110, 90, 255),
    "teal": (52, 160, 150, 255), "sky": (150, 205, 235, 255), "night": (32, 40, 78, 255), "grass": (96, 172, 84, 255),
    "grass_dark": (78, 150, 70, 255), "brazil_yellow": (252, 210, 40, 255), "brazil_green": (20, 140, 70, 255),
    "brazil_blue": (40, 70, 160, 255), "white": (255, 255, 255, 255), "wood": (170, 110, 70, 255),
}


def hex2rgba(h: str, a: int = 255) -> tuple[int, int, int, int]:
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def color(c) -> tuple:
    if isinstance(c, str):
        return PALETTE[c] if c in PALETTE else hex2rgba(c)
    return tuple(c) if len(c) == 4 else (*c, 255)


def shade(c, f: float) -> tuple:
    c = color(c)
    return (max(0, min(255, int(c[0] * f))), max(0, min(255, int(c[1] * f))), max(0, min(255, int(c[2] * f))), c[3])


@lru_cache(maxsize=64)
def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    files = {"display": "Baloo2-ExtraBold.ttf", "display_semi": "Baloo2-SemiBold.ttf",
             "body": "Nunito-ExtraBold.ttf", "body_semi": "Nunito-SemiBold.ttf"}
    return ImageFont.truetype(str(FONTS / files[name]), size)


def new_layer(w: int, h: int) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def downsample(im: Image.Image, factor: int = SS) -> Image.Image:
    return im.resize((im.width // factor, im.height // factor), Image.LANCZOS)


def thick_line(d: ImageDraw.ImageDraw, pts, width: float, fill, outline=INK, ow: float = 0):
    """Limb-style line with round caps and an ink outline."""
    pts = [tuple(map(float, p)) for p in pts]
    if ow:
        d.line(pts, fill=outline, width=int(width + 2 * ow), joint="curve")
        for p in (pts[0], pts[-1]):
            r = width / 2 + ow
            d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=outline)
    d.line(pts, fill=fill, width=int(width), joint="curve")
    for p in (pts[0], pts[-1]):
        r = width / 2
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


def drop_shadow(im: Image.Image, offset=(0, 10), blur=14, alpha=70) -> Image.Image:
    a = im.split()[3].point(lambda v: v * alpha // 255)
    sh = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0))
    blk = Image.new("RGBA", im.size, (20, 10, 30, 255))
    blk.putalpha(a)
    sh.alpha_composite(blk, (40 + offset[0], 40 + offset[1]))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    sh.alpha_composite(im, (40, 40))
    return sh


def text_size(f: ImageFont.FreeTypeFont, s: str) -> tuple[int, int, int, int]:
    return f.getbbox(s)


def outlined_text(d: ImageDraw.ImageDraw, xy, s: str, f, fill, stroke=INK, sw: int = 6, anchor="mm"):
    d.text(xy, s, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor)


# ------------------------------------------------------------------ easing
def clamp01(x: float) -> float:
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 3


def ease_in(p: float) -> float:
    return p ** 3


def ease_in_out(p: float) -> float:
    return 4 * p ** 3 if p < 0.5 else 1 - (-2 * p + 2) ** 3 / 2


def back_out(p: float, s: float = 1.9) -> float:
    p -= 1
    return p * p * ((s + 1) * p + s) + 1


def lerp(a: float, b: float, p: float) -> float:
    return a + (b - a) * p


def paper_texture(w: int, h: int, seed: int = 7, strength: int = 10) -> Image.Image:
    """Subtle grain overlay that gives flat colours a printed-paper feel."""
    import numpy as np

    rng = np.random.default_rng(seed)
    n = rng.normal(0, 1, (h // 4, w // 4)).astype("float32")
    im = Image.fromarray(((n * strength) + 128).clip(0, 255).astype("uint8"), "L").resize((w, h), Image.BILINEAR)
    im = im.filter(ImageFilter.GaussianBlur(1.2))
    rgba = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    a = im.point(lambda v: abs(v - 128) * 2)
    tone = im.point(lambda v: 255 if v > 128 else 0)
    rgba = Image.merge("RGBA", (tone, tone, tone, a.point(lambda v: min(v // 2, 22))))
    return rgba


def arc_points(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
