"""Code-drawn 2D characters ("rig" = look parameters).

A character's look is fixed in the episode cast, so every frame of every scene
draws the same person. Sprites are cached per (look, pose, expression, mouth, blink).
An `asset` PNG (e.g. from an image generator) can replace the drawn body later.
"""
from __future__ import annotations

import hashlib
import json
import math
from functools import lru_cache

from PIL import Image, ImageDraw

from .draw import INK, SS, color, downsample, font, new_layer, shade, thick_line

DEFAULT_LOOK = {
    "age": "adult",  # kid | teen | adult | elder
    "skin": "#8D5A3B",
    "hair": {"style": "short_curly", "color": "#1E1614"},
    "shirt": {"color": "#FFFFFF", "trim": "#2B2135", "number": None, "style": "tshirt"},
    "pants": {"color": "#2B3A67", "style": "shorts"},
    "socks": "#FFFFFF",
    "shoes": "#2B2135",
    "mustache": False,
    "beard": False,
    "glasses": False,
    "hat": None,
}

AGE = {  # total height px (at scale 1), head ratio (big expressive heads read better on small screens)
    "kid": (540, 0.42), "teen": (720, 0.36), "adult": (780, 0.34), "elder": (750, 0.34),
}
BODY = {"kid": 0.33, "teen": 0.27, "adult": 0.25, "elder": 0.25}  # body width ratio (independent of head size)


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def look_key(look: dict) -> str:
    return hashlib.sha1(json.dumps(look, sort_keys=True).encode()).hexdigest()[:12]


@lru_cache(maxsize=512)
def _sprite_cached(look_json: str, pose: str, expression: str, mouth: int, blink: bool, facing: str, look_dir: int = 0) -> Image.Image:
    look = _merge(DEFAULT_LOOK, json.loads(look_json))
    return _draw_person(look, pose, expression, mouth, blink, facing, look_dir)


def sprite(look: dict, pose="stand", expression="neutral", mouth=0, blink=False, facing="right", look_dir=0) -> Image.Image:
    """mouth: 0 closed, 1 small open, 2 wide open, 3 round 'o'. look_dir: -1/0/1 pupils left/centre/right (screen)."""
    if facing == "left":
        look_dir = -look_dir  # drawn facing right, then mirrored
    return _sprite_cached(json.dumps(look, sort_keys=True), pose, expression, mouth, blink, facing, look_dir)


# ---------------------------------------------------------------- wardrobe (owner 2026-12-15: heroes must wear
# era outfits that change through their life + resemble the real person by hair, signature clothes, accessories)
DRESSES = ("dress", "gown", "halter_dress", "coat_dress", "robe", "long_coat", "chokha", "deel", "armor", "surcoat", "toga", "tunic", "roman_armor")
MALE_SKIRTS = ("toga", "tunic", "roman_armor")  # ancient men's draped/short garments: bare legs + sandals, no heels
COATS = ("long_coat", "chokha", "deel", "armor", "surcoat")  # men's knee/midi coats worn over trousers + boots
SLEEVES = {"dress": "short", "gown": "short", "halter_dress": "none", "coat_dress": "long", "robe": "short",
           "uniform": "long", "suit": "long", "skirt_suit": "long", "long_coat": "long", "chokha": "long", "deel": "long", "armor": "long", "surcoat": "long", "toga": "short", "tunic": "short", "roman_armor": "short", "overalls": "long", "siren_suit": "long", "fatigues": "long", "tshirt": "short", "longsleeve": "long", "bare": "none"}
FLARE = {"gown": 1.0, "robe": 1.0, "halter_dress": 0.8, "dress": 0.66, "coat_dress": 0.56, "long_coat": 0.56, "chokha": 0.62, "deel": 0.62, "armor": 0.6, "surcoat": 0.58, "toga": 0.72, "tunic": 0.56, "roman_armor": 0.58, "uniform": 0.52, "skirt_suit": 0.5}
LENGTH = {"gown": "floor", "robe": "floor", "halter_dress": "midi", "dress": "knee", "coat_dress": "knee", "long_coat": "knee", "chokha": "knee", "deel": "midi", "armor": "knee", "surcoat": "knee", "toga": "floor", "tunic": "knee", "roman_armor": "knee", "uniform": "knee", "skirt_suit": "knee"}
GOLD, GOLD_D = (240, 190, 60, 255), (190, 135, 30, 255)
WHITE = (255, 255, 255, 255)
FRAMING = ("center_part", "shaggy", "wild", "cleo_bob", "big_curls", "set_curls", "curly_bob", "waved_bob", "long_wavy", "pompadour", "updo", "slick_back")
TALL_TOP = 0.55  # head diameters of headroom above the head for crowns / tall hats / buns (cropped away when unused)


def _hat(lk: dict) -> tuple[str | None, str | None]:
    h = lk.get("hat")
    if isinstance(h, dict):
        return h.get("style"), h.get("color")
    return h, lk.get("hat_color")


def _items(lk: dict) -> dict:
    """accessories: ["pearls", {"item": "sash", "color": "#2E5BBA"}, ...] -> {name: colour or None}"""
    out = {}
    for a in lk.get("accessories") or []:
        if isinstance(a, dict):
            out[a.get("item")] = a.get("color")
        else:
            out[a] = None
    return out


def _ermine(d, box, S, ow, radius=None):
    d.rounded_rectangle(box, radius=radius or 14 * S, fill=WHITE, outline=INK, width=ow)
    x0, y0, x1, y1 = box
    i = 0
    x = x0 + 16 * S
    while x < x1 - 10 * S:
        y = y0 + (y1 - y0) * (0.35 if i % 2 else 0.65)
        d.polygon([(x, y - 7 * S), (x - 4 * S, y + 6 * S), (x + 4 * S, y + 6 * S)], fill=INK)
        x += 26 * S
        i += 1


def _open_crown(d, cx, y, hr, S, ow):
    """12th-century gold circlet with fleur points and a few gems; y = middle of the band."""
    w = hr * 0.8
    pts = [(cx - w, y + hr * 0.2)]
    for j in range(5):
        x = cx - w + 2 * w * j / 4
        pts += [(x - (hr * 0.13 if j else 0), y - hr * 0.08), (x + (j - 2) * hr * 0.03, y - hr * (0.5 if j == 2 else 0.4)), (x + (hr * 0.13 if j < 4 else 0), y - hr * 0.08)]
    pts.append((cx + w, y + hr * 0.2))
    d.polygon(pts, fill=GOLD)
    d.line(pts + [pts[0], pts[1]], fill=INK, width=ow, joint="curve")
    d.line([(cx - w + 6 * S, y + hr * 0.1), (cx + w - 6 * S, y + hr * 0.1)], fill=GOLD_D, width=5 * S)
    for j, c in enumerate(((210, 40, 60, 255), (60, 110, 210, 255), (40, 170, 100, 255))):
        x = cx + (j - 1) * w * 0.55
        d.ellipse([x - hr * 0.075, y - hr * 0.03, x + hr * 0.075, y + hr * 0.12], fill=c, outline=INK, width=2 * S)


def _kabalak(d, cx, hy0, hr, S, ow, c, badge=True):
    """Enveriye / kabalak (Ottoman WWI headgear named after Enver Pasha): khaki cloth wound round a tall soft frame, folds crossing in a V, short brim."""
    dk, lt = shade(c, 0.66), shade(c, 1.16)
    body = [(cx + math.copysign(abs(math.cos(a)) ** 0.72, math.cos(a)) * hr, hy0 + (0.36 - 1.34 * math.sin(a) ** 0.95) * hr) for a in [math.pi * j / 40 for j in range(40, -1, -1)]]
    d.polygon(body, fill=c)
    for k in range(5):  # cloth bands from both sides meeting in the middle
        v = 0.22 - k * 0.2
        w = (0.99, 0.98, 0.93, 0.83, 0.68)[k]
        d.line([(cx - w * hr, hy0 + (v - 0.06) * hr), (cx - w * 0.45 * hr, hy0 + (v - 0.1) * hr), (cx, hy0 + (v - 0.27) * hr)], fill=dk, width=5 * S, joint="curve")
        d.line([(cx + w * hr, hy0 + (v - 0.06) * hr), (cx + w * 0.45 * hr, hy0 + (v - 0.1) * hr), (cx, hy0 + (v - 0.27) * hr)], fill=dk, width=5 * S, joint="curve")
    d.line([(cx - hr * 0.74, hy0 - hr * 0.44), (cx - hr * 0.46, hy0 - hr * 0.7)], fill=lt, width=7 * S)
    d.line(body, fill=INK, width=ow, joint="curve")
    brim = [(cx - hr * 1.12, hy0 + hr * 0.4), (cx - hr * 1.0, hy0 + hr * 0.24), (cx, hy0 + hr * 0.16), (cx + hr * 1.0, hy0 + hr * 0.24), (cx + hr * 1.18, hy0 + hr * 0.42), (cx + hr * 0.6, hy0 + hr * 0.45), (cx, hy0 + hr * 0.42), (cx - hr * 0.6, hy0 + hr * 0.45)]
    d.polygon(brim, fill=shade(c, 0.84))
    d.line(brim + brim[:2], fill=INK, width=ow, joint="curve")
    if badge:  # crescent and star
        bx, by = cx, hy0 - hr * 0.02
        d.ellipse([bx - hr * 0.19, by - hr * 0.19, bx + hr * 0.19, by + hr * 0.19], fill=INK)
        d.ellipse([bx - hr * 0.15, by - hr * 0.15, bx + hr * 0.15, by + hr * 0.15], fill=GOLD)
        d.ellipse([bx - hr * 0.05, by - hr * 0.11, bx + hr * 0.17, by + hr * 0.11], fill=INK)
        d.ellipse([bx + hr * 0.02, by - hr * 0.045, bx + hr * 0.11, by + hr * 0.045], fill=GOLD)


def _qizilbash_taj(d, cx, hy0, hr, S, ow, cap, cloth, plume=None, jewel=False):
    """Taj-e Haydari (Safavid Qizilbash crown): tall red baton on a red cap with 12 folds, white turban wound round the base.
    plume=hex adds the shah's heron feathers, jewel=True a gold clasp with a gem and a gold tip."""
    dark, lit = shade(cap, 0.62), shade(cap, 1.25)
    if plume:  # feathers behind the baton
        for side, k in ((-1, 1.0), (1, 1.0), (-1, 0.7), (1, 0.7)):
            x0, y0 = cx + side * hr * 0.42, hy0 - hr * 0.2
            fe = [(x0 - side * hr * 0.06, y0), (x0 - side * hr * 0.02, y0 - hr * 0.55 * k), (x0 + side * hr * 0.12, y0 - hr * 1.0 * k), (x0 + side * hr * 0.4, y0 - hr * 1.32 * k),
                  (x0 + side * hr * 0.74, y0 - hr * 1.36 * k), (x0 + side * hr * 0.56, y0 - hr * 1.02 * k), (x0 + side * hr * 0.42, y0 - hr * 0.6 * k), (x0 + side * hr * 0.24, y0)]
            d.polygon(fe, fill=plume)
            d.line(fe + [fe[0]], fill=INK, width=ow // 2 + 1, joint="curve")
            d.line([(x0 + side * hr * 0.1, y0), (x0 + side * hr * 0.24, y0 - hr * 0.7 * k), (x0 + side * hr * 0.6, y0 - hr * 1.26 * k)], fill=shade(plume, 2.2), width=3 * S)
    # profile of the folded cap flowing into the baton: (half width, height above the head top), in head radii
    prof = [(0.8, 0.16), (0.76, -0.3), (0.62, -0.56), (0.4, -0.74), (0.25, -0.86), (0.2, -1.0), (0.19, -1.4), (0.2, -1.66), (0.15, -1.76), (0.0, -1.79)]
    side_ = [(w, y) for w, y in prof]
    body = [(cx - w * hr, hy0 + y * hr) for w, y in side_] + [(cx + w * hr, hy0 + y * hr) for w, y in reversed(side_[:-1])]
    d.polygon(body, fill=cap)
    for j in range(1, 6):  # the seams of the front 6 of 12 folds
        q = math.sin(math.radians(-90 + j * 30))
        d.line([(cx + w * hr * q, hy0 + y * hr) for w, y in side_[:-2]], fill=dark, width=5 * S, joint="curve")
    d.line([(cx - w * hr * 0.72, hy0 + y * hr) for w, y in side_[1:4]], fill=lit, width=5 * S, joint="curve")
    d.line([(cx - 0.1 * hr, hy0 - 1.05 * hr), (cx - 0.1 * hr, hy0 - 1.6 * hr)], fill=lit, width=5 * S)
    d.line(body + [body[0]], fill=INK, width=ow, joint="curve")
    if jewel:
        d.rounded_rectangle([cx - hr * 0.26, hy0 - hr * 1.02, cx + hr * 0.26, hy0 - hr * 0.9], radius=4 * S, fill=GOLD, outline=INK, width=ow // 2 + 1)
        d.ellipse([cx - hr * 0.11, hy0 - hr * 1.88, cx + hr * 0.11, hy0 - hr * 1.68], fill=GOLD, outline=INK, width=ow // 2 + 1)
    # turban: crossing folds of white cloth
    d.rounded_rectangle([cx - hr * 1.12, hy0 - hr * 0.26, cx + hr * 1.12, hy0 + hr * 0.52], radius=hr * 0.36, fill=cloth, outline=INK, width=ow)
    sh = shade(cloth, 0.78)
    for k in range(4):
        y = hy0 - hr * 0.1 + k * hr * 0.17
        d.line([(cx - hr * (1.02 - 0.05 * k), y + hr * 0.1), (cx - hr * 0.35, y + hr * 0.02), (cx + hr * 0.25, y - hr * 0.09)], fill=sh, width=4 * S, joint="curve")
        d.line([(cx + hr * 1.02, y + hr * 0.08), (cx + hr * 0.6, y + hr * 0.04), (cx + hr * 0.25, y - hr * 0.09)], fill=sh, width=4 * S, joint="curve")
    if jewel:
        d.ellipse([cx - hr * 0.2, hy0 - hr * 0.12, cx + hr * 0.2, hy0 + hr * 0.3], fill=GOLD, outline=INK, width=ow // 2 + 2)
        d.ellipse([cx - hr * 0.1, hy0 - hr * 0.02, cx + hr * 0.1, hy0 + hr * 0.2], fill=(40, 150, 110, 255), outline=INK, width=2 * S)


def _draw_person(lk: dict, pose: str, expression: str, mouth: int, blink: bool, facing: str = "right", look_dir: int = 0) -> Image.Image:

    Hpx, head_ratio = AGE.get(lk["age"], AGE["adult"])
    S = SS
    tall = lk.get("build") == "tall"  # long, lean body with a normal-sized head (Uzun Hasan)
    if tall:
        Hpx, head_ratio = int(Hpx * 1.17), head_ratio / 1.17
    Ht = Hpx * S
    head_d = Ht * head_ratio
    pad = int(head_d * (0.98 if _hat(lk)[0] == "qizilbash_taj" else TALL_TOP))  # the Qizilbash baton is taller than any other hat
    Wd = int(Ht * 0.82)
    im, d = new_layer(Wd, Ht + 20 * S + pad)
    cx = Wd / 2
    ow = 6 * S if lk["age"] != "kid" else 5 * S
    skin = color(lk["skin"])
    body_d = Ht * BODY.get(lk["age"], 0.25)
    head_cy = head_d * 0.55 + 6 * S + pad
    neck_y = head_cy + head_d * 0.42
    torso_top = neck_y + 4 * S
    leg_len = Ht * (0.36 if lk["age"] != "kid" else 0.30)
    hip_y = Ht - leg_len - 8 * S + pad
    torso_w = body_d * (0.98 if lk["age"] != "kid" else 0.9)
    stout = lk.get("build") == "stout"  # round, heavy-set body (e.g. Churchill)
    if stout:
        torso_w *= 1.32
    elif lk.get("build") == "strong":  # broad, muscular boxer
        torso_w *= 1.16
    elif tall:
        torso_w *= 0.78
    outfit = lk.get("outfit") or {}
    ost = outfit.get("style")
    if ost in (None, "", "shirt"):
        ost = None
    items = _items(lk)
    shirt = color(outfit.get("color", "#2B3A67")) if ost else color(lk["shirt"]["color"])
    bare = not ost and lk["shirt"].get("style") == "bare"  # bare-chested boxer: torso in the skin colour
    if bare:
        shirt = skin
    trim = color(outfit.get("trim", "#F4EFE6")) if ost else color(lk["shirt"]["trim"])
    pants = shirt if ost in ("uniform", "suit", "overalls", "siren_suit", "fatigues") else color(lk["pants"]["color"])
    skirt = ost in DRESSES or (ost in ("uniform", "skirt_suit") and outfit.get("bottom", "skirt" if ost == "skirt_suit" else "trousers") == "skirt")
    sleeves = outfit.get("sleeves") or SLEEVES.get(ost or lk["shirt"].get("style", "tshirt"), "short")
    hand_col = WHITE if "gloves" in items else skin
    if "gloves" in items and items["gloves"]:
        hand_col = color(items["gloves"])
    if "bandages" in items:  # linen-wrapped hands (Baldwin IV)
        hand_col = color(items["bandages"] or "#F4ECDA")
    sleeve_c = color(outfit.get("sleeve", "#9AA3B0")) if ost == "surcoat" else shirt  # surcoat: mail (or a tunic) shows on the arms
    limb = torso_w * 0.24
    foot_y = Ht - 2 * S + pad
    tw_top, tw_bot = torso_w * 0.5, torso_w * (0.56 if stout else 0.46)
    sh_y = torso_top + 18 * S
    arm_len = Ht * 0.24
    waist_y = torso_top + (hip_y - torso_top) * 0.62
    hands: dict = {}

    # ---- cape / robe of state behind the body (coronation, kings, superheroes)
    cape = outfit.get("cape") or (("#7A1E3A") if ost == "robe" else None)
    if cape:
        cc = color(cape)
        spread = torso_w * (1.25 if ost == "robe" else 0.95)
        d.polygon([(cx - tw_top * 1.05, sh_y - 14 * S), (cx + tw_top * 1.05, sh_y - 14 * S),
                   (cx + spread, foot_y + 2 * S), (cx - spread, foot_y + 2 * S)], fill=cc, outline=INK)
        d.line([(cx - tw_top * 1.05, sh_y - 14 * S), (cx - spread, foot_y + 2 * S)], fill=INK, width=ow)
        d.line([(cx + tw_top * 1.05, sh_y - 14 * S), (cx + spread, foot_y + 2 * S)], fill=INK, width=ow)
        if ost == "robe":  # gold-embroidered border + ermine hem
            d.line([(cx - spread * 0.9, foot_y - 40 * S), (cx + spread * 0.9, foot_y - 40 * S)], fill=GOLD, width=8 * S)
            _ermine(d, [cx - spread, foot_y - 26 * S, cx + spread, foot_y + 4 * S], S, ow, radius=8 * S)

    # ---- legs
    leg_dx = torso_w * (0.16 if skirt and ost not in COATS else 0.22)
    kick = pose == "kick" and not skirt
    coat_m = ost in COATS  # knee-length coat / cassock / frock coat over trousers (men)
    heels = (skirt and not coat_m and ost not in MALE_SKIRTS) or lk.get("heels")
    for side in (-1, 1):
        x = cx + side * leg_dx
        end = (x + (60 * S if kick and side == 1 else 0), foot_y - (60 * S if kick and side == 1 else 0))
        if not coat_m:  # coat wearers have trousers + boots: no bare leg (it peeked out under the shoes)
            booted = ost in ("suit", "uniform", "overalls", "siren_suit", "fatigues")  # long trousers: the bare foot must not peek out under the shoe
            thick_line(d, [(x, hip_y), (end[0], end[1] - limb * 0.5) if booted else end], limb * (0.85 if skirt else 1.05), skin, INK, ow)
        if coat_m:
            thick_line(d, [(x, hip_y), (end[0], end[1] - limb * 0.5)], limb * 1.3, color(outfit.get("pants", "#2B2B33")), INK, ow)
        if not skirt and ost not in ("suit", "uniform", "overalls", "siren_suit", "fatigues") and not coat_m:
            sock_top = (x + (end[0] - x) * 0.62, hip_y + (end[1] - hip_y) * 0.62)
            thick_line(d, [sock_top, (end[0], end[1] - limb * 0.45)], limb * 1.12, color(lk["socks"]), INK, ow)
        fx = end[0] + 8 * S
        if heels:  # small pointed pump with a heel
            sw = limb * 1.4
            d.polygon([(fx - sw * 0.55, end[1] - limb * 0.55), (fx + sw * 0.25, end[1] - limb * 0.5), (fx + sw * 0.7, end[1] + limb * 0.1),
                       (fx - sw * 0.45, end[1] + limb * 0.1)], fill=color(lk["shoes"]), outline=INK)
        else:
            sw = limb * 1.9
            d.rounded_rectangle([fx - sw * 0.6, end[1] - limb * 0.75, fx + sw * 0.55, end[1] + limb * 0.15], radius=limb * 0.4,
                                fill=color(lk["shoes"]), outline=INK, width=ow)

    # ---- trousers / shorts / skirt
    if skirt:
        length = outfit.get("length") or LENGTH.get(ost, "knee")
        hem_y = {"knee": hip_y + leg_len * 0.45, "midi": hip_y + leg_len * 0.66, "floor": foot_y - limb * 0.35}.get(length, hip_y + leg_len * 0.45)
        half_t, half_b = tw_top * 0.92, torso_w * FLARE.get(ost, 0.6)
        n = 14
        hem = [(cx + half_b - 2 * half_b * i / n, hem_y + math.sin(math.pi * i / n) * limb * 0.3) for i in range(n + 1)]
        poly = [(cx - half_t, waist_y), (cx + half_t, waist_y)] + hem
        d.polygon(poly, fill=shirt, outline=INK)
        d.line(poly + [poly[0]], fill=INK, width=ow, joint="curve")
        if ost == "halter_dress" or outfit.get("pattern") == "pleats":  # sun-ray pleats
            for i in range(1, 8):
                t = i / 8
                d.line([(cx - half_t + 2 * half_t * t, waist_y + 6 * S), (cx - half_b + 2 * half_b * t, hem_y + math.sin(math.pi * t) * limb * 0.3 - 6 * S)],
                       fill=shade(shirt, 0.82), width=3 * S)
        if ost == "gown" or outfit.get("pattern") == "embroidered":  # jewelled embroidery bands
            for k, yy in enumerate((0.55, 0.78)):
                y = waist_y + (hem_y - waist_y) * yy
                w = half_t + (half_b - half_t) * yy
                for j in range(9):
                    px = cx - w * 0.85 + 2 * w * 0.85 * j / 8
                    r = 7 * S if (j + k) % 2 else 5 * S
                    d.ellipse([px - r, y - r, px + r, y + r], fill=GOLD if (j + k) % 2 else (120, 190, 120, 255), outline=GOLD_D)
        if outfit.get("pattern") == "polka":
            for j in range(18):
                t, u = (j * 0.37) % 1, (j * 0.61) % 1
                y = waist_y + (hem_y - waist_y) * (0.12 + 0.8 * u)
                w = half_t + (half_b - half_t) * (0.12 + 0.8 * u)
                px = cx - w * 0.8 + 1.6 * w * t
                d.ellipse([px - 7 * S, y - 7 * S, px + 7 * S, y + 7 * S], fill=trim)
        if ost == "chokha":  # Caucasian coat: open front edges + braided hem in the trim colour
            for side in (-1, 1):
                d.line([(cx + side * 7 * S, waist_y), (cx + side * half_b * 0.16, hem_y + limb * 0.25)], fill=trim, width=7 * S)
            d.polygon([(cx - 3 * S, waist_y), (cx + 3 * S, waist_y), (cx + half_b * 0.1, hem_y + limb * 0.27), (cx - half_b * 0.1, hem_y + limb * 0.27)], fill=color(outfit.get("pants", "#2B2B33")), outline=INK)
            d.line([(x_, y_ - 12 * S) for x_, y_ in hem[1:n]], fill=trim, width=7 * S)
        if ost == "deel":  # Mongol robe: wrap edge runs down the right side in the trim colour
            d.line([(cx + half_t * 0.55, waist_y), (cx + half_b * 0.62, hem_y + limb * 0.1)], fill=trim, width=10 * S)
            d.line([(cx + half_t * 0.55, waist_y), (cx + half_b * 0.62, hem_y + limb * 0.1)], fill=INK, width=2 * S)
            d.line([hem[k] for k in range(2, n - 1)], fill=trim, width=8 * S)
        if ost == "surcoat":  # hem band in the trim colour + riding slit
            d.line([(x_, y_ - 10 * S) for x_, y_ in hem[1:n]], fill=trim, width=8 * S)
            d.line([(cx, waist_y + (hem_y - waist_y) * 0.35), (cx, hem_y + limb * 0.28)], fill=INK, width=ow // 2 + 1)
        if ost == "armor":  # lamellar skirt: rows of small plates, split at the front
            pc = shade(shirt, 0.72)
            for r_ in range(4):
                y = waist_y + (hem_y - waist_y) * (0.1 + 0.22 * r_)
                w = half_t + (half_b - half_t) * (0.1 + 0.22 * r_)
                for j in range(9):
                    px = cx - w * 0.92 + 1.84 * w * (j + 0.5) / 9
                    d.rounded_rectangle([px - w * 0.085, y - 9 * S, px + w * 0.085, y + 9 * S], radius=3 * S, outline=pc, width=2 * S)
            d.line([(cx, waist_y + 8 * S), (cx, hem_y)], fill=INK, width=ow // 2 + 1)
        if ost == "toga":  # draped folds sweeping down from the left hip + coloured border along the hanging edge
            fc_ = shade(shirt, 0.8)
            for k in range(4):  # diagonal folds inside the skirt, from the left hip towards the hanging edge
                t = 0.2 + 0.2 * k
                d.line([(cx - half_t * 0.8 - (half_b - half_t) * t * 0.8, waist_y + (hem_y - waist_y) * t), (cx + half_t * 0.6, waist_y + (hem_y - waist_y) * (t * 0.5))],
                       fill=fc_, width=3 * S)
            d.line([(cx + half_t * 0.7, waist_y), (cx + half_b * 0.55, hem_y + limb * 0.15)], fill=trim, width=9 * S)
        if ost == "roman_armor":  # pteruges: hanging leather strips with metal tips
            lc_ = color(outfit.get("belt", "#7A4A26"))
            n_ = 7
            for j in range(n_):
                t0 = j / n_
                x0_ = cx - half_t + 2 * half_t * t0
                x1_ = x0_ + 2 * half_t / n_
                b0_ = cx - half_b + 2 * half_b * t0
                b1_ = b0_ + 2 * half_b / n_
                yb = hem_y + math.sin(math.pi * (t0 + 0.5 / n_)) * limb * 0.3
                d.polygon([(x0_ + 2 * S, waist_y + 4 * S), (x1_ - 2 * S, waist_y + 4 * S), (b1_ - 3 * S, yb), (b0_ + 3 * S, yb)], fill=lc_, outline=INK)
                d.rectangle([b0_ + 4 * S, yb - 12 * S, b1_ - 4 * S, yb - 2 * S], fill=GOLD_D)
        if ost == "tunic":
            d.line([(cx - half_b * 0.9, hem_y - 14 * S), (cx + half_b * 0.9, hem_y - 14 * S)], fill=trim, width=6 * S)
        if ost in ("coat_dress", "long_coat"):
            for j in range(4):
                y = waist_y + (hem_y - waist_y) * (0.15 + 0.22 * j)
                d.ellipse([cx - 6 * S, y - 6 * S, cx + 6 * S, y + 6 * S], fill=trim, outline=INK, width=2 * S)
    else:
        long_pants = ost in ("suit", "uniform", "overalls", "siren_suit", "fatigues") or lk["pants"]["style"] == "trousers"
        pants_bottom = hip_y + (leg_len * (0.82 if long_pants else 0.30))
        if long_pants:
            for side in (-1, 1):
                x = cx + side * leg_dx
                thick_line(d, [(x, hip_y - 10 * S), (x, pants_bottom)], limb * 1.35, pants, INK, ow)
                if outfit.get("pattern") == "pinstripe":
                    d.line([(x, hip_y), (x, pants_bottom)], fill=shade(pants, 1.5), width=2 * S)
        d.rounded_rectangle([cx - torso_w * 0.48, hip_y - 26 * S, cx + torso_w * 0.48,
                             hip_y + (18 * S if long_pants else leg_len * 0.30)],
                            radius=12 * S, fill=pants, outline=INK, width=ow)

        if lk["pants"].get("band") and not ost:  # wide elastic waistband + side stripe of boxing trunks
            bc_ = color(lk["pants"]["band"])
            for q_ in (-1, 1):
                x = cx + q_ * torso_w * 0.42
                d.rectangle([x - 6 * S, hip_y, x + 6 * S, hip_y + leg_len * 0.28], fill=bc_)

    # ---- arms
    def arm(side: int):
        sx = cx + side * torso_w * 0.47
        if "saz" in items:  # strumming hand on the bowl, the other on the neck
            pts = [(sx, sh_y), (sx - arm_len * 0.22, sh_y + arm_len * 0.5), (cx - torso_w * 0.12, hip_y - 34 * S)] if side == -1 else \
                  [(sx, sh_y), (sx + arm_len * 0.3, sh_y + arm_len * 0.42), (cx + arm_len * 0.72, torso_top + arm_len * 0.22)]
        elif pose == "cheer":
            pts = [(sx, sh_y), (sx + side * arm_len * 0.35, sh_y - arm_len * 0.55), (sx + side * arm_len * 0.45, sh_y - arm_len * 0.95)]
        elif pose == "wave" and side == 1:
            pts = [(sx, sh_y), (sx + arm_len * 0.55, sh_y - arm_len * 0.15), (sx + arm_len * 0.65, sh_y - arm_len * 0.75)]
        elif pose == "talk_a" and side == 1:  # one open hand up, explaining
            pts = [(sx, sh_y), (sx + arm_len * 0.42, sh_y + arm_len * 0.32), (sx + arm_len * 0.62, sh_y - arm_len * 0.12)]
        elif pose == "talk_b":  # both hands out, palms up
            pts = [(sx, sh_y), (sx + side * arm_len * 0.4, sh_y + arm_len * 0.45), (sx + side * arm_len * 0.78, sh_y + arm_len * 0.3)]
        elif pose == "talk_c" and side == -1:  # hand on chest
            pts = [(sx, sh_y), (sx - arm_len * 0.05, sh_y + arm_len * 0.55), (cx + torso_w * 0.05, sh_y + arm_len * 0.35)]
        elif pose == "v_sign" and side == 1:  # arm raised, two fingers in a V (Churchill's victory sign)
            pts = [(sx, sh_y), (sx + arm_len * 0.5, sh_y - arm_len * 0.1), (sx + arm_len * 0.58, sh_y - arm_len * 0.78)]
        elif pose == "guard":  # boxing guard: both fists up in front of the chin
            pts = [(sx, sh_y), (sx + side * arm_len * 0.3, sh_y + arm_len * 0.42), (cx + side * torso_w * 0.36, sh_y - arm_len * 0.02)]
        elif pose == "punch" and side == 1:  # straight right
            pts = [(sx, sh_y), (sx + arm_len * 0.42, sh_y - arm_len * 0.02), (sx + arm_len * 0.74, sh_y - arm_len * 0.08)]
        elif pose == "punch":  # the other fist stays at the chin
            pts = [(sx, sh_y), (sx - arm_len * 0.3, sh_y + arm_len * 0.42), (cx - torso_w * 0.36, sh_y - arm_len * 0.02)]
        elif pose == "point" and side == 1:
            pts = [(sx, sh_y), (sx + arm_len * 0.6, sh_y + arm_len * 0.05), (sx + arm_len * 1.05, sh_y - arm_len * 0.05)]
        else:
            pts = [(sx, sh_y), (sx + side * arm_len * 0.16, sh_y + arm_len * 0.5), (sx + side * arm_len * 0.12, sh_y + arm_len * 0.95)]
        thick_line(d, pts, limb * 0.95, skin, INK, ow)
        if sleeves != "none":
            sl = [(sx, sh_y), (pts[0][0] + (pts[1][0] - pts[0][0]) * 0.45, pts[0][1] + (pts[1][1] - pts[0][1]) * 0.45)]
            if sleeves == "long":
                sl = pts[:2] + [(pts[1][0] + (pts[2][0] - pts[1][0]) * 0.7, pts[1][1] + (pts[2][1] - pts[1][1]) * 0.7)]
            thick_line(d, sl, limb * 1.25, sleeve_c, INK, ow)
            if ost == "surcoat" and not outfit.get("sleeve"):  # rows of mail rings
                for (ax_, ay_), (bx_, by2) in zip(sl, sl[1:]):
                    for k in range(1, 6):
                        px, py = ax_ + (bx_ - ax_) * k / 6, ay_ + (by2 - ay_) * k / 6
                        d.arc([px - limb * 0.4, py - 7 * S, px + limb * 0.4, py + 7 * S], 10, 170, fill=shade(sleeve_c, 0.68), width=3 * S)
            if sleeves == "long" and ost in ("suit", "uniform", "coat_dress", "skirt_suit") and pose not in ("cheer",):
                c = sl[-1]
                d.ellipse([c[0] - limb * 0.62, c[1] - limb * 0.62, c[0] + limb * 0.62, c[1] + limb * 0.62], fill=trim if ost == "suit" else shirt, outline=INK, width=ow // 2)
        if side == 1 and "captain_band" in items:
            t_ = 0.36
            bx_, by2 = pts[0][0] + (pts[1][0] - pts[0][0]) * t_, pts[0][1] + (pts[1][1] - pts[0][1]) * t_
            ux_, uy_ = pts[1][0] - pts[0][0], pts[1][1] - pts[0][1]
            n_ = math.hypot(ux_, uy_) or 1
            ux_, uy_ = ux_ / n_, uy_ / n_
            q, w_ = 13 * S, limb * 0.7
            d.polygon([(bx_ + ux_ * i * q - uy_ * j * w_, by2 + uy_ * i * q + ux_ * j * w_) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                      fill=color(items["captain_band"] or "#F4EFE6"), outline=INK, width=3 * S)
        hx, hy = pts[-1]
        r = limb * 0.62
        if "watches" in items:  # a big wristwatch on each arm
            wx, wy = pts[1][0] + (hx - pts[1][0]) * 0.78, pts[1][1] + (hy - pts[1][1]) * 0.78
            d.ellipse([wx - limb * 0.62, wy - limb * 0.62, wx + limb * 0.62, wy + limb * 0.62], fill=GOLD, outline=INK, width=3 * S)
            d.ellipse([wx - limb * 0.4, wy - limb * 0.4, wx + limb * 0.4, wy + limb * 0.4], fill=WHITE, outline=INK, width=2 * S)
            d.line([(wx, wy - limb * 0.28), (wx, wy), (wx + limb * 0.2, wy)], fill=INK, width=2 * S)
        hands[side] = (hx, hy)
        if side == -1 and "orb" in items:  # Sovereign's Orb in the left hand
            orr = limb * 0.95
            d.ellipse([hx - orr, hy - orr * 1.6, hx + orr, hy + orr * 0.4], fill=GOLD, outline=INK, width=ow)
            d.line([(hx - orr, hy - orr * 0.6), (hx + orr, hy - orr * 0.6)], fill=GOLD_D, width=4 * S)
            d.line([(hx, hy - orr * 1.6), (hx, hy - orr * 2.3)], fill=GOLD_D, width=6 * S)
            d.line([(hx - orr * 0.35, hy - orr * 2.05), (hx + orr * 0.35, hy - orr * 2.05)], fill=GOLD_D, width=6 * S)
        if side == -1 and "bow" in items:  # Mongol composite recurve bow held upright
            bwc = color(items["bow"] or "#7A4A26")
            L = arm_len * 0.95
            top_, bot_ = (hx - limb * 0.2, hy - L), (hx - limb * 0.2, hy + L)
            pts_ = [top_, (hx - limb * 1.2, hy - L * 0.55), (hx - limb * 0.15, hy), (hx - limb * 1.2, hy + L * 0.55), bot_]
            d.line([top_, bot_], fill=(235, 225, 200, 255), width=2 * S)
            d.line(pts_, fill=INK, width=14 * S, joint="curve")
            d.line(pts_, fill=bwc, width=8 * S, joint="curve")
            for e_ in (top_, bot_):
                d.line([e_, (e_[0] + limb * 0.5, e_[1] + (-1 if e_ is top_ else 1) * limb * 0.25)], fill=INK, width=9 * S)
        if side == 1 and "sceptre" in items:
            d.line([(hx, hy + limb * 1.4), (hx + limb * 0.4, hy - arm_len * 0.95)], fill=INK, width=12 * S)
            d.line([(hx, hy + limb * 1.4), (hx + limb * 0.4, hy - arm_len * 0.95)], fill=GOLD, width=7 * S)
            tx, ty = hx + limb * 0.4, hy - arm_len * 0.95
            d.ellipse([tx - 12 * S, ty - 22 * S, tx + 12 * S, ty + 2 * S], fill=GOLD, outline=INK, width=3 * S)
            d.line([(tx, ty - 22 * S), (tx, ty - 44 * S)], fill=GOLD_D, width=6 * S)
            d.line([(tx - 10 * S, ty - 36 * S), (tx + 10 * S, ty - 36 * S)], fill=GOLD_D, width=6 * S)
        if side == -1 and "handbag" in items:  # the famous handbag on the forearm
            bc = color(items["handbag"] or "#1E1A1D")
            d.arc([hx - limb * 0.7, hy - limb * 0.6, hx + limb * 0.7, hy + limb * 0.9], 180, 360, fill=INK, width=4 * S)
            d.rounded_rectangle([hx - limb * 1.0, hy + limb * 0.15, hx + limb * 1.0, hy + limb * 1.6], radius=8 * S, fill=bc, outline=INK, width=ow // 2)
            d.rectangle([hx - 4 * S, hy + limb * 0.15, hx + 4 * S, hy + limb * 0.5], fill=GOLD)
        if side == 1 and "microphone" in items:
            d.line([(hx, hy), (hx + 8 * S, hy - limb * 1.6)], fill=INK, width=8 * S)
            d.ellipse([hx - 2 * S, hy - limb * 2.3, hx + 20 * S, hy - limb * 1.5], fill=(90, 90, 100, 255), outline=INK, width=3 * S)
        if side == 1 and pose == "v_sign":
            for k in (-1, 1):
                tip = (hx + k * limb * 0.75, hy - limb * 2.1)
                thick_line(d, [(hx + k * limb * 0.2, hy - r * 0.5), tip], limb * 0.36, hand_col, INK, max(2, ow // 2))
        if side == -1 and "cane" in items:  # walking stick down to the ground, crook handle
            kc = color(items["cane"] or "#3A2A1E")
            d.line([(hx + limb * 0.2, hy), (hx + limb * 0.9, foot_y)], fill=INK, width=14 * S)
            d.line([(hx + limb * 0.2, hy), (hx + limb * 0.9, foot_y)], fill=kc, width=8 * S)
            d.arc([hx - limb * 0.6, hy - limb * 0.55, hx + limb * 0.4, hy + limb * 0.35], 180, 360, fill=INK, width=12 * S)
            d.arc([hx - limb * 0.6, hy - limb * 0.55, hx + limb * 0.4, hy + limb * 0.35], 180, 360, fill=kc, width=6 * S)
        if "boxing_gloves" in items:
            gc_ = color(items["boxing_gloves"] or "#C8322E")
            gr = limb * 1.05
            ux, uy = hx - pts[1][0], hy - pts[1][1]
            n_ = math.hypot(ux, uy) or 1
            wx, wy = hx - ux / n_ * gr * 0.95, hy - uy / n_ * gr * 0.95
            thick_line(d, [(wx - ux / n_ * limb * 0.25, wy - uy / n_ * limb * 0.25), (wx + ux / n_ * limb * 0.2, wy + uy / n_ * limb * 0.2)], limb * 1.25, WHITE, INK, ow)
            d.ellipse([hx - gr, hy - gr, hx + gr, hy + gr], fill=gc_, outline=INK, width=ow)
            tx_, ty_ = hx - side * gr * 0.62, hy + gr * 0.1  # thumb on the inner side
            d.ellipse([tx_ - gr * 0.42, ty_ - gr * 0.5, tx_ + gr * 0.42, ty_ + gr * 0.5], fill=gc_, outline=INK, width=ow // 2 + 1)
            d.arc([hx - gr * 0.62, hy - gr * 0.68, hx + gr * 0.62, hy + gr * 0.5], 210, 290, fill=tuple(int(c * 0.5 + 127) for c in gc_[:3]) + (255,), width=4 * S)
            return
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=hand_col, outline=INK, width=ow)
        if "bandages" in items:
            for q in (-0.35, 0.0, 0.35):
                d.line([(hx - r * 0.72, hy + r * (q + 0.16)), (hx + r * 0.72, hy + r * (q - 0.16))], fill=shade(hand_col, 0.76), width=3 * S)

    front_arms = pose in ("guard", "punch") or "saz" in items
    if pose != "talk_c" and not front_arms:
        arm(-1)
    # ---- torso
    if ost == "halter_dress":  # bare shoulders, halter straps meeting behind the neck, deep V
        d.rounded_rectangle([cx - tw_top, torso_top, cx + tw_top, waist_y + 6 * S], radius=26 * S, fill=skin, outline=INK, width=ow)
        vy = torso_top + (waist_y - torso_top) * 0.62
        for side in (-1, 1):
            cup = [(cx + side * torso_w * 0.12, torso_top - 4 * S), (cx + side * tw_top * 0.98, torso_top + (waist_y - torso_top) * 0.42),
                   (cx + side * tw_top, waist_y + 6 * S), (cx, waist_y + 6 * S), (cx, vy)]
            d.polygon(cup, fill=shirt, outline=INK)
            d.line(cup + [cup[0]], fill=INK, width=ow // 2 + 2, joint="curve")
    else:
        bottom = waist_y + 6 * S if skirt else hip_y + 6 * S
        d.rounded_rectangle([cx - tw_top, torso_top, cx + tw_top, bottom], radius=26 * S, fill=shirt, outline=INK, width=ow)
        stripes = lk["shirt"].get("stripes") if not ost else None
        if stripes:
            sc = color(stripes)
            n = 4
            for i in range(n):
                x0 = cx - tw_top + (2 * tw_top) * (i + 0.5) / n
                d.rectangle([x0 - 9 * S, torso_top + ow, x0 + 9 * S, hip_y + 6 * S - ow], fill=sc)
            d.rounded_rectangle([cx - tw_top, torso_top, cx + tw_top, hip_y + 6 * S], radius=26 * S, outline=INK, width=ow)
        band = lk["shirt"].get("band") if not ost else None
        if band:  # one wide horizontal chest band (e.g. a blue shirt with a yellow band)
            mid = (torso_top + hip_y) / 2 + 10 * S
            d.rectangle([cx - tw_top + ow, mid - 34 * S, cx + tw_top - ow, mid + 34 * S], fill=color(band))
        if outfit.get("pattern") == "pinstripe":
            for i in range(1, 7):
                x0 = cx - tw_top + 2 * tw_top * i / 7
                d.line([(x0, torso_top + ow), (x0, bottom - ow)], fill=shade(shirt, 1.5), width=2 * S)
        if ost in ("dress", "gown", "robe"):  # scoop neckline
            d.chord([cx - torso_w * 0.28, torso_top - 30 * S, cx + torso_w * 0.28, torso_top + 40 * S], 0, 180, fill=skin, outline=INK, width=ow // 2)
            if skirt:
                d.line([(cx - tw_top + 6 * S, waist_y + 4 * S), (cx + tw_top - 6 * S, waist_y + 4 * S)], fill=shade(shirt, 0.8), width=5 * S)
        elif ost in ("suit", "uniform", "skirt_suit"):  # shirt V + tie + lapels
            shirt_c = color(outfit.get("shirt", "#F4EFE6" if ost != "uniform" else "#C9B98A"))
            tie_c = trim if ost == "suit" else color(outfit.get("tie", "#5A4A32" if ost == "uniform" else "#7A1E3A"))
            vy = torso_top + (hip_y - torso_top) * 0.42
            vest = outfit.get("vest")
            if vest and ost == "suit":  # three-piece suit: waistcoat inside the jacket, shirt V higher (e.g. Lenin)
                vc = color(vest)
                vb = hip_y - 6 * S
                d.polygon([(cx - 34 * S, torso_top + 2 * S), (cx + 34 * S, torso_top + 2 * S), (cx + tw_top * 0.5, vb), (cx - tw_top * 0.5, vb)], fill=vc, outline=INK)
                for j in range(4):
                    y = torso_top + (hip_y - torso_top) * (0.42 + 0.14 * j)
                    d.ellipse([cx - 5 * S, y - 5 * S, cx + 5 * S, y + 5 * S], fill=shade(vc, 0.6), outline=INK, width=2 * S)
                vy = torso_top + (hip_y - torso_top) * 0.33
            d.polygon([(cx - 30 * S, torso_top + 2 * S), (cx + 30 * S, torso_top + 2 * S), (cx, vy)], fill=shirt_c, outline=INK)
            if ost != "skirt_suit" and "bow_tie" not in items:
                d.polygon([(cx - 7 * S, torso_top + 14 * S), (cx + 7 * S, torso_top + 14 * S), (cx + 10 * S, vy - 8 * S), (cx, vy + 4 * S), (cx - 10 * S, vy - 8 * S)],
                          fill=tie_c, outline=INK)
                if outfit.get("tie_pattern") == "polka":  # Lenin's famous polka-dot tie
                    for fy in (0.3, 0.55, 0.8):
                        ty = torso_top + 14 * S + (vy - torso_top - 14 * S) * fy
                        for fx in ((-3, 4) if fy != 0.55 else (0,)):
                            d.ellipse([cx + fx * S - 3 * S, ty - 3 * S, cx + fx * S + 3 * S, ty + 3 * S], fill=WHITE)
            for side in (-1, 1):  # lapels
                d.line([(cx + side * 32 * S, torso_top + 2 * S), (cx + side * 12 * S, vy + 2 * S)], fill=shade(shirt, 0.6), width=5 * S)
            for j in range(2 if ost == "suit" else 3):
                y = vy + 24 * S + j * 30 * S
                if y < (waist_y if skirt else hip_y):
                    d.ellipse([cx - 6 * S, y - 6 * S, cx + 6 * S, y + 6 * S], fill=shade(shirt, 0.6) if ost == "suit" else GOLD, outline=INK, width=2 * S)
            if ost == "uniform" and outfit.get("pattern") == "frogging":  # hussar jacket: rows of gold cords across the chest
                for j in range(5):
                    y = torso_top + (hip_y - torso_top) * (0.2 + 0.14 * j)
                    w = tw_top * (0.62 - 0.04 * j)
                    d.line([(cx - w, y), (cx + w, y)], fill=GOLD, width=5 * S)
                    for e_ in (-1, 1):
                        d.ellipse([cx + e_ * w - 6 * S, y - 6 * S, cx + e_ * w + 6 * S, y + 6 * S], outline=GOLD, width=3 * S)
            elif ost == "uniform":  # breast pockets with flaps + belt
                for side in (-1, 1):
                    px = cx + side * tw_top * 0.52
                    py = torso_top + (hip_y - torso_top) * 0.3
                    d.rectangle([px - 18 * S, py, px + 18 * S, py + 30 * S], outline=shade(shirt, 0.6), width=3 * S)
                    d.rectangle([px - 20 * S, py - 4 * S, px + 20 * S, py + 8 * S], fill=shade(shirt, 0.85), outline=INK, width=2 * S)
                by = waist_y if skirt else hip_y - 18 * S
                d.rectangle([cx - tw_top + 3 * S, by - 9 * S, cx + tw_top - 3 * S, by + 9 * S], fill=shade(shirt, 0.7), outline=INK, width=2 * S)
                d.rectangle([cx - 10 * S, by - 10 * S, cx + 10 * S, by + 10 * S], outline=GOLD, width=3 * S)
        elif ost == "chokha":  # Caucasian chokha (Koroghlu): shirt V, braided edges, short braid bars on the chest, metal belt
            vy_ = torso_top + (waist_y - torso_top) * 0.62
            d.polygon([(cx - 34 * S, torso_top), (cx + 34 * S, torso_top), (cx, vy_)], fill=color(outfit.get("shirt", "#F4EFE6")), outline=INK)
            for side in (-1, 1):
                d.line([(cx + side * 36 * S, torso_top + 2 * S), (cx, vy_ + 3 * S)], fill=INK, width=13 * S)
                d.line([(cx + side * 36 * S, torso_top + 2 * S), (cx, vy_ + 3 * S)], fill=trim, width=8 * S)
                for j in range(3):
                    y = torso_top + (waist_y - torso_top) * (0.44 + 0.15 * j)
                    d.line([(cx + side * tw_top * (0.4 - 0.04 * j), y), (cx + side * tw_top * 0.78, y)], fill=trim, width=6 * S)
            d.line([(cx, vy_), (cx, waist_y)], fill=trim, width=6 * S)
            d.rounded_rectangle([cx - tw_top - 2 * S, waist_y - 13 * S, cx + tw_top + 2 * S, waist_y + 13 * S], radius=6 * S, fill=color(outfit.get("belt", "#4A3020")), outline=INK, width=ow // 2 + 2)
            for j in (-0.72, -0.4, 0.4, 0.72):
                d.ellipse([cx + tw_top * j - 6 * S, waist_y - 6 * S, cx + tw_top * j + 6 * S, waist_y + 6 * S], fill=(214, 218, 224, 255), outline=INK, width=2 * S)
            d.rounded_rectangle([cx - 17 * S, waist_y - 16 * S, cx + 17 * S, waist_y + 16 * S], radius=5 * S, fill=GOLD, outline=INK, width=3 * S)
        elif ost == "deel":  # Mongol deel: diagonal wrap closure from the neck to the right armpit + wide sash belt
            bottom_ = waist_y + 6 * S
            flap = [(cx - 24 * S, torso_top + 2 * S), (cx + 10 * S, torso_top + 2 * S), (cx + tw_top * 0.98, torso_top + (bottom_ - torso_top) * 0.5),
                    (cx + tw_top * 0.98, bottom_), (cx + tw_top * 0.55, bottom_)]
            d.line([flap[0], flap[2]], fill=trim, width=12 * S)
            d.line([(flap[0][0] - 6 * S, flap[0][1] + 8 * S), (flap[2][0] - 6 * S, flap[2][1] + 10 * S)], fill=INK, width=2 * S)
            d.chord([cx - torso_w * 0.26, torso_top - 22 * S, cx + torso_w * 0.26, torso_top + 24 * S], 0, 180, fill=trim, outline=INK, width=ow // 2)
            for j in range(3):  # knot buttons along the wrap
                t = 0.35 + 0.25 * j
                bx_, by2 = flap[0][0] + (flap[2][0] - flap[0][0]) * t, flap[0][1] + (flap[2][1] - flap[0][1]) * t
                d.ellipse([bx_ - 5 * S, by2 - 5 * S, bx_ + 5 * S, by2 + 5 * S], fill=GOLD, outline=INK, width=2 * S)
            belt = color(outfit.get("belt", "#E08A2E"))
            d.rounded_rectangle([cx - tw_top - 2 * S, waist_y - 16 * S, cx + tw_top + 2 * S, waist_y + 14 * S], radius=8 * S, fill=belt, outline=INK, width=ow // 2 + 2)
            d.polygon([(cx - tw_top * 0.55, waist_y + 8 * S), (cx - tw_top * 0.35, waist_y + 8 * S), (cx - tw_top * 0.3, waist_y + 70 * S), (cx - tw_top * 0.62, waist_y + 62 * S)], fill=belt, outline=INK)
        elif ost == "armor":  # lamellar armour: rows of small laced plates, round shoulder guards, leather belt
            pc = shade(shirt, 0.72)
            rows = 6
            for r_ in range(rows):
                y = torso_top + 16 * S + (waist_y - torso_top - 16 * S) * (r_ + 0.5) / rows
                for j in range(7):
                    px = cx - tw_top * 0.86 + 1.72 * tw_top * (j + 0.5) / 7
                    d.rounded_rectangle([px - tw_top * 0.11, y - 10 * S, px + tw_top * 0.11, y + 10 * S], radius=3 * S, outline=pc, width=2 * S)
            d.chord([cx - torso_w * 0.26, torso_top - 22 * S, cx + torso_w * 0.26, torso_top + 26 * S], 0, 180, fill=trim, outline=INK, width=ow // 2)
            for side in (-1, 1):  # pauldrons
                px = cx + side * tw_top * 0.95
                d.chord([px - limb * 1.05, sh_y - limb * 1.0, px + limb * 1.05, sh_y + limb * 1.2], 180, 360, fill=shade(shirt, 0.85), outline=INK, width=ow // 2 + 2)
                for k in range(2):
                    d.arc([px - limb * 0.9, sh_y - limb * 0.75 + k * limb * 0.4, px + limb * 0.9, sh_y + limb * 1.1 + k * limb * 0.4], 200, 340, fill=pc, width=2 * S)
            belt = color(outfit.get("belt", "#5A3A22"))
            d.rectangle([cx - tw_top + 3 * S, waist_y - 12 * S, cx + tw_top - 3 * S, waist_y + 12 * S], fill=belt, outline=INK, width=ow // 2 + 1)
            d.rectangle([cx - 12 * S, waist_y - 13 * S, cx + 12 * S, waist_y + 13 * S], outline=GOLD, width=4 * S)
        elif ost == "surcoat":  # crusader knight's sleeveless coat: mail (or tunic) collar, leather belt, optional chest cross
            d.chord([cx - torso_w * 0.27, torso_top - 22 * S, cx + torso_w * 0.27, torso_top + 28 * S], 0, 180, fill=sleeve_c, outline=INK, width=ow // 2)
            if outfit.get("cross"):
                cc_, q_, my_ = color(outfit["cross"]), tw_top * 0.42, (torso_top + waist_y) / 2 + 6 * S
                for w_, c_ in ((17 * S, INK), (11 * S, cc_)):
                    g_ = 3 * S if c_ == INK else 0
                    d.line([(cx - q_ - g_, my_), (cx + q_ + g_, my_)], fill=c_, width=w_)
                    d.line([(cx, my_ - q_ - g_), (cx, my_ + q_ + g_)], fill=c_, width=w_)
                    for e_ in (-1, 1):  # bars at the ends (cross potent)
                        d.line([(cx + e_ * q_, my_ - q_ * 0.4 - g_), (cx + e_ * q_, my_ + q_ * 0.4 + g_)], fill=c_, width=w_)
                        d.line([(cx - q_ * 0.4 - g_, my_ + e_ * q_), (cx + q_ * 0.4 + g_, my_ + e_ * q_)], fill=c_, width=w_)
            belt = color(outfit.get("belt", "#6A4428"))
            d.rectangle([cx - tw_top + 3 * S, waist_y - 10 * S, cx + tw_top - 3 * S, waist_y + 10 * S], fill=belt, outline=INK, width=ow // 2 + 1)
            d.rectangle([cx - 11 * S, waist_y - 12 * S, cx + 11 * S, waist_y + 12 * S], outline=GOLD, width=4 * S)
        elif ost == "toga":  # Roman toga: white wool drape over the left shoulder, folds across the chest, purple border
            bottom_ = waist_y + 6 * S
            d.chord([cx - torso_w * 0.26, torso_top - 22 * S, cx + torso_w * 0.26, torso_top + 24 * S], 0, 180, fill=shade(shirt, 0.9), outline=INK, width=ow // 2)
            drape = [(cx - tw_top * 1.0, torso_top + 4 * S), (cx - tw_top * 0.45, torso_top), (cx + tw_top * 1.0, bottom_ - 30 * S), (cx + tw_top * 0.98, bottom_ + 4 * S), (cx + tw_top * 0.6, bottom_ + 4 * S)]
            d.polygon(drape, fill=shade(shirt, 0.92), outline=INK)
            d.line([drape[1], drape[2]], fill=trim, width=9 * S)
            for k in range(3):
                t = 0.3 + 0.2 * k
                d.line([(cx - tw_top * (1.0 - 0.6 * t), torso_top + 10 * S + (bottom_ - torso_top) * t * 0.6), (cx + tw_top * (0.2 + 0.5 * t), bottom_ - 4 * S)], fill=shade(shirt, 0.75), width=3 * S)
        elif ost == "tunic":  # simple belted tunic with a round neck
            d.chord([cx - torso_w * 0.24, torso_top - 20 * S, cx + torso_w * 0.24, torso_top + 22 * S], 0, 180, fill=skin, outline=INK, width=ow // 2)
            belt = color(outfit.get("belt", "#6A4428"))
            d.rectangle([cx - tw_top + 3 * S, waist_y - 10 * S, cx + tw_top - 3 * S, waist_y + 10 * S], fill=belt, outline=INK, width=ow // 2)
        elif ost == "roman_armor":  # bronze muscle cuirass: pecs + abs lines, shoulder straps, belt
            mc = shade(shirt, 0.7)
            for side in (-1, 1):
                d.arc([cx + side * tw_top * 0.5 - tw_top * 0.42, torso_top + 30 * S, cx + side * tw_top * 0.5 + tw_top * 0.42, torso_top + (waist_y - torso_top) * 0.55], 20, 160, fill=mc, width=4 * S)
            for k in range(2):
                y = torso_top + (waist_y - torso_top) * (0.65 + 0.15 * k)
                d.line([(cx - tw_top * 0.4, y), (cx + tw_top * 0.4, y)], fill=mc, width=3 * S)
            d.line([(cx, torso_top + (waist_y - torso_top) * 0.45), (cx, waist_y - 6 * S)], fill=mc, width=3 * S)
            d.chord([cx - torso_w * 0.24, torso_top - 20 * S, cx + torso_w * 0.24, torso_top + 22 * S], 0, 180, fill=trim, outline=INK, width=ow // 2)
            for side in (-1, 1):
                px = cx + side * tw_top * 0.95
                d.rounded_rectangle([px - limb * 0.75, sh_y - limb * 0.8, px + limb * 0.75, sh_y + limb * 0.5], radius=limb * 0.4, fill=shade(shirt, 0.88), outline=INK, width=ow // 2 + 1)
            belt = color(outfit.get("belt", "#7A4A26"))
            d.rectangle([cx - tw_top + 3 * S, waist_y - 10 * S, cx + tw_top - 3 * S, waist_y + 10 * S], fill=belt, outline=INK, width=ow // 2)
        elif ost in ("coat_dress", "long_coat"):  # round collar in the trim colour + buttons
            d.chord([cx - torso_w * 0.3, torso_top - 24 * S, cx + torso_w * 0.3, torso_top + 30 * S], 0, 180, fill=trim, outline=INK, width=ow // 2)
            for j in range(3):
                y = torso_top + 44 * S + j * 34 * S
                d.ellipse([cx - 6 * S, y - 6 * S, cx + 6 * S, y + 6 * S], fill=trim, outline=INK, width=2 * S)
        elif ost == "siren_suit":  # one-piece zip-up boiler suit (Churchill's WWII "siren suit"): collar, zip, chest pockets, belt
            for side in (-1, 1):
                d.polygon([(cx, torso_top + 26 * S), (cx + side * 40 * S, torso_top - 2 * S), (cx + side * 46 * S, torso_top + 22 * S)], fill=shade(shirt, 0.85), outline=INK)
                px = cx + side * tw_top * 0.5
                py = torso_top + (hip_y - torso_top) * 0.3
                d.rectangle([px - 18 * S, py, px + 18 * S, py + 26 * S], outline=shade(shirt, 0.6), width=3 * S)
            d.line([(cx, torso_top + 26 * S), (cx, hip_y)], fill=shade(shirt, 0.55), width=4 * S)
            d.line([(cx, torso_top + 26 * S), (cx, hip_y)], fill=(200, 200, 205, 255), width=2 * S)
            by = hip_y - 18 * S
            d.rectangle([cx - tw_top + 3 * S, by - 8 * S, cx + tw_top - 3 * S, by + 8 * S], fill=shade(shirt, 0.75), outline=INK, width=2 * S)
        elif ost == "fatigues":  # guerrilla field uniform: open collar over a T-shirt, two flap pockets, web belt
            d.polygon([(cx - 24 * S, torso_top), (cx + 24 * S, torso_top), (cx, torso_top + 40 * S)], fill=trim, outline=INK)
            for side in (-1, 1):
                pts = [(cx, torso_top + 42 * S), (cx + side * 24 * S, torso_top - 4 * S), (cx + side * 52 * S, torso_top + 8 * S), (cx + side * 30 * S, torso_top + 36 * S)]
                d.polygon(pts, fill=shade(shirt, 1.12))
                d.line(pts + [pts[0]], fill=INK, width=3 * S, joint="curve")
                px, py = cx + side * tw_top * 0.52, torso_top + (hip_y - torso_top) * 0.38
                d.rectangle([px - 21 * S, py, px + 21 * S, py + 36 * S], fill=shade(shirt, 0.92), outline=INK, width=3 * S)
                d.polygon([(px - 23 * S, py - 3 * S), (px + 23 * S, py - 3 * S), (px + 20 * S, py + 12 * S), (px, py + 17 * S), (px - 20 * S, py + 12 * S)], fill=shade(shirt, 0.82), outline=INK)
            d.line([(cx, torso_top + 42 * S), (cx, hip_y - 26 * S)], fill=shade(shirt, 0.6), width=3 * S)
            by = hip_y - 16 * S
            d.rectangle([cx - tw_top + 3 * S, by - 10 * S, cx + tw_top - 3 * S, by + 10 * S], fill=color(outfit.get("belt", "#5A4326")), outline=INK, width=3 * S)
            d.rectangle([cx - 13 * S, by - 12 * S, cx + 13 * S, by + 12 * S], fill=GOLD, outline=INK, width=3 * S)
        elif ost == "overalls":
            d.rectangle([cx - tw_top * 0.6, torso_top + 40 * S, cx + tw_top * 0.6, hip_y], fill=shade(shirt, 0.9), outline=INK, width=3 * S)
        elif bare:  # chest + stomach muscle lines
            mc_ = shade(skin, 0.68)
            py_ = torso_top + (hip_y - torso_top) * 0.4
            for q_ in (-1, 1):
                d.arc([cx + (q_ * tw_top * 0.44) - tw_top * 0.4, py_ - 44 * S, cx + (q_ * tw_top * 0.44) + tw_top * 0.4, py_ + 8 * S], 20, 160, fill=mc_, width=4 * S)
            d.line([(cx, py_ - 24 * S), (cx, hip_y - 34 * S)], fill=mc_, width=3 * S)
            for q_ in (0.62, 0.76):
                y = torso_top + (hip_y - torso_top) * q_
                d.line([(cx - tw_top * 0.32, y), (cx + tw_top * 0.32, y)], fill=mc_, width=3 * S)
        else:  # plain shirt collar
            d.polygon([(cx - 26 * S, torso_top + 2 * S), (cx + 26 * S, torso_top + 2 * S), (cx, torso_top + 34 * S)], fill=trim, outline=INK)
            d.line([(cx - 26 * S, torso_top + 2 * S), (cx, torso_top + 34 * S), (cx + 26 * S, torso_top + 2 * S)], fill=INK, width=ow // 2 + 1)
    # chest accessories
    if "red_bow" in items:  # revolutionary red ribbon bow on the lapel
        bc_ = color(items["red_bow"] or "#D7262E")
        bx, by_ = cx - tw_top * 0.5, torso_top + (hip_y - torso_top) * 0.22
        for side in (-1, 1):
            d.polygon([(bx, by_), (bx + side * 16 * S, by_ - 10 * S), (bx + side * 16 * S, by_ + 10 * S)], fill=bc_, outline=INK)
        d.polygon([(bx - 3 * S, by_), (bx - 10 * S, by_ + 26 * S), (bx - 2 * S, by_ + 22 * S)], fill=bc_, outline=INK)
        d.polygon([(bx + 3 * S, by_), (bx + 10 * S, by_ + 26 * S), (bx + 2 * S, by_ + 22 * S)], fill=bc_, outline=INK)
        d.ellipse([bx - 5 * S, by_ - 5 * S, bx + 5 * S, by_ + 5 * S], fill=shade(bc_, 0.75), outline=INK, width=2 * S)
    if "sling" in items:  # injured arm in a black cloth sling (Che at Santa Clara, 1958)
        slc = color(items["sling"] or "#2A2A30")
        y0_ = torso_top + (hip_y - torso_top) * 0.42
        d.line([(cx + tw_top * 0.45, torso_top + 4 * S), (cx - tw_top * 0.85, y0_ + 8 * S)], fill=INK, width=16 * S)
        d.line([(cx + tw_top * 0.45, torso_top + 4 * S), (cx - tw_top * 0.85, y0_ + 8 * S)], fill=slc, width=11 * S)
        pts = [(cx - tw_top * 1.25, y0_), (cx + tw_top * 0.45, y0_ - 8 * S), (cx + tw_top * 0.5, y0_ + 34 * S), (cx - tw_top * 1.0, y0_ + 60 * S)]
        d.polygon(pts, fill=slc)
        d.line(pts + [pts[0], pts[1]], fill=INK, width=ow, joint="curve")
        d.ellipse([cx + tw_top * 0.38, y0_ - 8 * S, cx + tw_top * 0.38 + limb * 1.2, y0_ - 8 * S + limb * 1.2], fill=skin, outline=INK, width=ow)
    if "longsword" in items:  # straight knight's sword in a scabbard on the left hip, cross-shaped hilt
        by_ = waist_y if skirt else hip_y - 10 * S
        p0_, p1_ = (cx - tw_top * 0.6, by_), (cx - tw_top * 1.35, by_ + arm_len * 1.1)
        ux_, uy_ = p1_[0] - p0_[0], p1_[1] - p0_[1]
        n_ = math.hypot(ux_, uy_)
        ux_, uy_ = ux_ / n_, uy_ / n_
        h_ = (p0_[0] - ux_ * 46 * S, p0_[1] - uy_ * 46 * S)
        for c_, w_ in ((INK, 24 * S), (color(items["longsword"] or "#5A3A22"), 15 * S)):
            d.line([p0_, p1_], fill=c_, width=w_)
        for c_, w_ in ((INK, 18 * S), ((120, 70, 40, 255), 10 * S)):
            d.line([p0_, h_], fill=c_, width=w_)
        for c_, w_, q in ((INK, 16 * S, 30 * S), (GOLD, 9 * S, 27 * S)):
            d.line([(p0_[0] - uy_ * q, p0_[1] + ux_ * q), (p0_[0] + uy_ * q, p0_[1] - ux_ * q)], fill=c_, width=w_)
        d.ellipse([h_[0] - 11 * S, h_[1] - 11 * S, h_[0] + 11 * S, h_[1] + 11 * S], fill=GOLD, outline=INK, width=3 * S)
    if "sword" in items:  # curved sabre in a scabbard on the left hip (hilt above the belt)
        scb = color(items["sword"] or "#6B2A22")
        by_ = waist_y if skirt else hip_y - 10 * S
        p0_, p1_ = (cx - tw_top * 0.62, by_ - 4 * S), (cx - tw_top * 1.55, by_ + arm_len * 0.98)
        mid_ = ((p0_[0] + p1_[0]) / 2 - 20 * S, (p0_[1] + p1_[1]) / 2 + 12 * S)
        curve = [((1 - q) ** 2 * p0_[0] + 2 * q * (1 - q) * mid_[0] + q * q * p1_[0], (1 - q) ** 2 * p0_[1] + 2 * q * (1 - q) * mid_[1] + q * q * p1_[1]) for q in [i / 10 for i in range(11)]]
        d.line(curve, fill=INK, width=25 * S, joint="curve")
        d.line(curve, fill=scb, width=16 * S, joint="curve")
        d.line(curve[-2:], fill=GOLD, width=16 * S)
        d.line(curve[2:4], fill=GOLD, width=16 * S)
        hx_, hy_ = p0_[0] + 24 * S, p0_[1] - 44 * S
        d.line([p0_, (hx_, hy_)], fill=INK, width=19 * S)
        d.line([p0_, (hx_, hy_)], fill=WHITE, width=11 * S)
        d.line([(p0_[0] - 20 * S, p0_[1] - 10 * S), (p0_[0] + 22 * S, p0_[1] + 6 * S)], fill=INK, width=15 * S)
        d.line([(p0_[0] - 20 * S, p0_[1] - 10 * S), (p0_[0] + 22 * S, p0_[1] + 6 * S)], fill=GOLD, width=9 * S)
        d.ellipse([hx_ - 10 * S, hy_ - 10 * S, hx_ + 10 * S, hy_ + 10 * S], fill=GOLD, outline=INK, width=3 * S)
    if "saz" in items:  # long-necked lute held across the body; both arms are drawn on top of it
        wood_ = color(items["saz"] or "#C27A34")
        bx_, by_ = cx - tw_top * 0.45, hip_y - 30 * S
        tip_ = (cx + arm_len * 1.12, torso_top + 2 * S)
        d.line([(bx_, by_), tip_], fill=INK, width=22 * S)
        d.line([(bx_, by_), tip_], fill=shade(wood_, 0.62), width=13 * S)
        for q in (0.45, 0.55, 0.65, 0.75, 0.85):
            fx_, fy_ = bx_ + (tip_[0] - bx_) * q, by_ + (tip_[1] - by_) * q
            d.line([(fx_ - 3 * S, fy_ - 8 * S), (fx_ + 3 * S, fy_ + 8 * S)], fill=(240, 230, 205, 255), width=2 * S)
        ang_ = math.atan2(tip_[1] - by_, tip_[0] - bx_)
        body = []
        for k in range(30):  # pear-shaped bowl
            a = 2 * math.pi * k / 30
            u, v = math.cos(a) * 66 * S, math.sin(a) * 47 * S * (1 - 0.32 * math.cos(a))
            body.append((bx_ + u * math.cos(ang_) - v * math.sin(ang_), by_ + u * math.sin(ang_) + v * math.cos(ang_)))
        d.polygon(body, fill=wood_)
        d.line(body + body[:2], fill=INK, width=ow, joint="curve")
        d.ellipse([bx_ + 8 * S, by_ - 18 * S, bx_ + 28 * S, by_ + 2 * S], fill=shade(wood_, 0.45))
        d.line([(bx_ - 34 * S, by_ + 13 * S), tip_], fill=(250, 240, 215, 255), width=2 * S)
        for k in range(3):
            d.ellipse([tip_[0] - (8 + 17 * k) * S, tip_[1] - (18 - 5 * k) * S, tip_[0] + (4 - 17 * k) * S, tip_[1] - (6 - 5 * k) * S], fill=GOLD, outline=INK, width=2 * S)
    if "sash" in items:  # Garter-style sash over the left shoulder
        sc = color(items["sash"] or "#2E5BBA")
        d.polygon([(cx - tw_top * 0.75, torso_top + 2 * S), (cx - tw_top * 0.35, torso_top), (cx + tw_top, (waist_y if skirt else hip_y) - 20 * S),
                   (cx + tw_top * 0.95, (waist_y if skirt else hip_y) + 8 * S)], fill=sc, outline=INK)
    if "epaulettes" in items:  # braided cord across the chest (the shoulder boards are drawn after the arms)
        for q in (0.0, 0.09):
            d.line([(cx - tw_top * 0.78, torso_top + 20 * S), (cx - tw_top * 0.55, torso_top + (hip_y - torso_top) * (0.42 + q)), (cx - tw_top * 0.1, torso_top + (hip_y - torso_top) * (0.24 + q))], fill=GOLD, width=5 * S, joint="curve")
    if "medals" in items:
        for j in range(3):
            mx_ = cx - tw_top * 0.62 + j * 22 * S
            my_ = torso_top + (hip_y - torso_top) * 0.26
            d.rectangle([mx_ - 8 * S, my_ - 14 * S, mx_ + 8 * S, my_], fill=((200, 40, 50, 255), (40, 90, 180, 255), (40, 150, 80, 255))[j], outline=INK, width=2 * S)
            d.ellipse([mx_ - 9 * S, my_, mx_ + 9 * S, my_ + 18 * S], fill=GOLD, outline=INK, width=2 * S)
    if "brooch" in items:
        bx, by = cx - tw_top * 0.5, torso_top + (hip_y - torso_top) * 0.22
        d.ellipse([bx - 12 * S, by - 12 * S, bx + 12 * S, by + 12 * S], fill=color(items["brooch"] or "#C9D6E8"), outline=INK, width=3 * S)
        d.ellipse([bx - 5 * S, by - 5 * S, bx + 5 * S, by + 5 * S], fill=WHITE)
    if ost == "robe":  # ermine cape collar over the shoulders
        _ermine(d, [cx - tw_top * 1.12, torso_top - 8 * S, cx + tw_top * 1.12, torso_top + 46 * S], S, ow, radius=22 * S)
        d.rectangle([cx - 8 * S, torso_top + 30 * S, cx + 8 * S, torso_top + 60 * S], fill=GOLD, outline=INK, width=2 * S)
    if "usekh" in items:  # Egyptian broad collar: concentric bead bands (gold, turquoise, lapis, red) with teardrop drops
        cy_ = torso_top - 10 * S
        bands = [GOLD, (47, 164, 160, 255), (46, 79, 168, 255), (196, 58, 48, 255), GOLD, (47, 164, 160, 255)]
        if items["usekh"]:
            bands[1] = bands[5] = color(items["usekh"])
        rx0, ry0 = tw_top * 0.98, (waist_y - torso_top) * 0.52
        for k, bc_ in enumerate(bands):
            f_ = 1 - k * 0.12
            d.pieslice([cx - rx0 * f_, cy_ - ry0 * f_, cx + rx0 * f_, cy_ + ry0 * f_], 0, 180, fill=bc_, outline=INK, width=2 * S)
        for j in range(9):  # drops along the outer edge
            a = math.radians(12 + 156 * j / 8)
            px, py = cx + rx0 * math.cos(a), cy_ + ry0 * math.sin(a)
            d.ellipse([px - 7 * S, py - 4 * S, px + 7 * S, py + 12 * S], fill=GOLD, outline=INK, width=2 * S)
        d.pieslice([cx - rx0 * 0.28, cy_ - ry0 * 0.3, cx + rx0 * 0.28, cy_ + ry0 * 0.3], 0, 180, fill=skin)
    if "pearls" in items or "necklace" in items:
        strands = 3 if "pearls" in items else 1
        for k in range(strands):
            ry = (18 + 13 * k) * S
            rx = torso_w * (0.2 + 0.035 * k)
            for j in range(11):
                a = math.radians(15 + 150 * j / 10)
                px, py = cx + rx * math.cos(a), torso_top - 6 * S + ry * math.sin(a)
                rr = 5 * S if "pearls" in items else 4 * S
                d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=WHITE if "pearls" in items else GOLD, outline=(120, 110, 120, 255), width=1 * S)
    num_xy = (cx, (torso_top + hip_y) / 2 + 10 * S)
    if lk["pants"].get("band") and not ost:
        d.rounded_rectangle([cx - torso_w * 0.49, hip_y - 24 * S, cx + torso_w * 0.49, hip_y + 8 * S], radius=6 * S, fill=color(lk["pants"]["band"]), outline=INK, width=ow // 2 + 2)
    if "champ_belt" in items:  # championship belt around the waist: strap + big gold plate
        by_ = hip_y - 10 * S
        d.rectangle([cx - tw_top * 1.0, by_ - 17 * S, cx + tw_top * 1.0, by_ + 17 * S], fill=color(items["champ_belt"] or "#2E8B4F"), outline=INK, width=ow // 2 + 1)
        for q_ in (-1, 1):
            d.ellipse([cx + q_ * tw_top * 0.72 - 15 * S, by_ - 15 * S, cx + q_ * tw_top * 0.72 + 15 * S, by_ + 15 * S], fill=GOLD, outline=INK, width=3 * S)
        d.ellipse([cx - 42 * S, by_ - 33 * S, cx + 42 * S, by_ + 33 * S], fill=GOLD, outline=INK, width=ow // 2 + 2)
        d.ellipse([cx - 25 * S, by_ - 19 * S, cx + 25 * S, by_ + 19 * S], fill=(200, 50, 46, 255), outline=GOLD_D, width=3 * S)
        d.ellipse([cx - 8 * S, by_ - 8 * S, cx + 8 * S, by_ + 8 * S], fill=WHITE)
    if front_arms:
        arm(-1)
    arm(1)
    if pose == "talk_c":
        arm(-1)
    if "epaulettes" in items:  # general's gold shoulder boards, collar tabs and a braided cord
        for side in (-1, 1):
            ex_ = cx + side * torso_w * 0.47
            d.rounded_rectangle([ex_ - 34 * S, (sh_y - limb * 0.95) - 2 * S, ex_ + 34 * S, (sh_y - limb * 0.95) + 20 * S], radius=9 * S, fill=GOLD, outline=INK, width=3 * S)
            for j in range(5):
                x_ = ex_ - 26 * S + j * 13 * S
                d.line([(x_, (sh_y - limb * 0.95) + 20 * S), (x_, (sh_y - limb * 0.95) + 33 * S)], fill=GOLD_D, width=5 * S)

    if "cangue" in items:  # wooden cangue / neck yoke of a captive (young Temujin): square board locked around the neck
        wc = color(items["cangue"] or "#A0703F")
        half = torso_w * 0.95
        y0c, y1c = neck_y - head_d * 0.02, neck_y + head_d * 0.36
        d.rectangle([cx - half, y0c, cx + half, y1c], fill=wc, outline=INK, width=ow)
        d.line([(cx - half, (y0c + y1c) / 2), (cx + half, (y0c + y1c) / 2)], fill=INK, width=ow // 2)
        for k in range(5):  # grain
            gy = y0c + (y1c - y0c) * (0.18 + 0.17 * k)
            d.arc([cx - half * 0.9 + k * 30 * S, gy - 8 * S, cx - half * 0.3 + k * 30 * S, gy + 8 * S], 200, 340, fill=shade(wc, 0.7), width=3 * S)
        for sx_ in (-0.8, 0.8):
            for sy_ in (0.3, 0.7):
                bx_, by2 = cx + half * sx_, y0c + (y1c - y0c) * sy_
                d.ellipse([bx_ - 6 * S, by2 - 6 * S, bx_ + 6 * S, by2 + 6 * S], fill=(70, 66, 70, 255), outline=INK, width=2 * S)
    # ---- neck + head
    d.rectangle([cx - limb * 0.5, neck_y - 10 * S, cx + limb * 0.5, torso_top + 12 * S], fill=skin)
    hr = head_d / 2
    hx0, hy0, hx1, hy1 = cx - hr * 0.95, head_cy - hr, cx + hr * 0.95, head_cy + hr
    hair = color(lk["hair"]["color"])
    style = lk["hair"]["style"]
    if _hat(lk)[0] in ("headscarf", "nemes"):  # the scarf / pharaoh headcloth covers the hair
        style = "close_crop"
    if style == "cleo_bob":  # straight blunt bob behind the head down to the jaw (Cleopatra / Egyptian wig)
        d.rectangle([hx0 - 14 * S, head_cy - hr * 0.5, hx1 + 14 * S, head_cy + hr * 0.62], fill=hair)
    # hair that falls BEHIND the head
    if style in ("long", "long_wavy"):
        d.rounded_rectangle([hx0 - 10 * S, head_cy - hr * 0.6, hx1 + 10 * S, head_cy + hr * (1.25 if style == "long_wavy" else 1.1)], radius=hr * 0.4, fill=hair)
    if style == "braids":  # Mongol men's style: shaved crown, front tuft, braided loops hanging behind the ears
        for side in (-1, 1):
            ex = cx + side * hr * 0.92
            lx, ly = ex + side * hr * 0.1, head_cy + hr * 0.45
            box = [lx - hr * 0.2, ly - hr * 0.32, lx + hr * 0.2, ly + hr * 0.32]
            d.ellipse(box, outline=INK, width=int(hr * 0.2))  # one thick braided loop
            d.ellipse([box[0] + 2 * S, box[1] + 2 * S, box[2] - 2 * S, box[3] - 2 * S], outline=hair, width=int(hr * 0.2) - 4 * S)
            for j in range(10):  # braid strands
                a = math.radians(j * 36)
                px, py = lx + hr * 0.155 * math.cos(a), ly + hr * 0.255 * math.sin(a)
                d.line([(px - hr * 0.04, py - hr * 0.03), (px + hr * 0.04, py + hr * 0.03)], fill=shade(hair, 0.6) if sum(hair[:3]) > 300 else shade(hair, 2.2), width=2 * S)
    if style == "shaggy":  # Che Guevara: uneven dark locks down over the ears and nape
        for k in range(9):
            q_ = -1 + k / 4
            bx_, w_ = cx + q_ * hr * 0.9, hr * 0.2
            tip = head_cy + hr * (0.72 if k % 2 else 0.58)
            d.polygon([(bx_ - w_, head_cy - hr * 0.3), (bx_ + w_, head_cy - hr * 0.3), (bx_ + q_ * hr * 0.2, tip)], fill=hair, outline=INK)
        d.rectangle([hx0 - hr * 0.1, head_cy - hr * 0.5, hx1 + hr * 0.1, head_cy + hr * 0.3], fill=hair)
    if style == "big_curls":  # voluminous 1980s curls down to the nape (young Maradona)
        for deg in range(140, 401, 20):
            a = math.radians(deg)
            px, py, rr = cx + hr * 1.0 * math.cos(a), head_cy - hr * 0.1 + hr * 0.98 * math.sin(a), hr * 0.3
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=hair)
    if style == "wild":  # Einstein: unruly tufts standing out around the head; hair.volume 0.5 (young, wavy) .. 1.0 (old, electric)
        vol = float(lk["hair"].get("volume", 1.0))
        tufts = []
        for k in range(15):
            a = math.radians(148 + k * 244 / 14)
            out_ = hr * (1.0 + vol * (0.42 if k % 2 else 0.24) * (0.8 if 5 <= k <= 9 else 1.0))
            tufts.append((a, out_))
        for pas, grow in ((INK, ow), (hair, 0)):  # outline first, then the fill
            for a, out_ in tufts:
                bx_, by2 = cx + hr * 0.72 * math.cos(a), head_cy - hr * 0.08 + hr * 0.72 * math.sin(a)
                tx, ty = cx + out_ * math.cos(a + 0.1), head_cy - hr * 0.08 + out_ * math.sin(a + 0.1)
                nx_, ny_ = -math.sin(a), math.cos(a)
                w_ = hr * 0.27
                thick = [(bx_ + nx_ * (w_ + grow), by2 + ny_ * (w_ + grow)), (tx + nx_ * w_ * 0.45, ty + ny_ * w_ * 0.45), (tx, ty), (bx_ - nx_ * (w_ + grow), by2 - ny_ * (w_ + grow))]
                d.polygon(thick, fill=pas)
                rr = hr * 0.17 + grow
                mx_, my_ = (bx_ + tx * 2) / 3, (by2 + ty * 2) / 3
                d.ellipse([mx_ - rr, my_ - rr, mx_ + rr, my_ + rr], fill=pas)
    if style == "updo":
        d.ellipse([cx - hr * 0.55, hy0 - hr * 0.62, cx + hr * 0.25, hy0 + hr * 0.15], fill=hair, outline=INK, width=ow // 2)
    for side in (-1, 1):  # ears
        ex = cx + side * hr * 0.92
        d.ellipse([ex - hr * 0.16, head_cy - hr * 0.05, ex + hr * 0.16, head_cy + hr * 0.3], fill=skin, outline=INK, width=ow)
        if "earrings" in items:
            d.ellipse([ex - 7 * S, head_cy + hr * 0.3, ex + 7 * S, head_cy + hr * 0.3 + 14 * S], fill=color(items["earrings"] or "#FFFFFF"), outline=INK, width=2 * S)
    d.ellipse([hx0, hy0, hx1, hy1], fill=skin, outline=INK, width=ow)
    if style == "short_curly":
        for i in range(13):
            a = math.radians(180 + i * 15)
            r = hr * 0.98
            px, py = cx + r * math.cos(a) * 0.95, head_cy - hr * 0.08 + r * math.sin(a) * 0.95
            rr = hr * 0.24
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=hair)
        d.chord([hx0 + 2, hy0 - hr * 0.08, hx1 - 2, head_cy + hr * 0.2], 180, 360, fill=hair)
    elif style == "big_curls":
        d.chord([hx0 - 4 * S, hy0 - hr * 0.16, hx1 + 4 * S, head_cy + hr * 0.12], 180, 360, fill=hair)
        for i in range(7):  # curly fringe
            px = hx0 + hr * 0.16 + i * (hx1 - hx0 - hr * 0.32) / 6
            py, rr = head_cy - hr * (0.5 if i % 2 else 0.42), hr * 0.17
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=hair)
        hi = tuple(min(255, c + 34) for c in hair[:3]) + (255,)
        for i in range(9):  # curl highlights
            a = math.radians(200 + i * 17.5)
            r_ = hr * (0.98 if i % 2 else 0.76)
            px, py, rr = cx + r_ * math.cos(a), head_cy - hr * 0.12 + r_ * math.sin(a), hr * 0.12
            d.arc([px - rr, py - rr, px + rr, py + rr], 170, 380, fill=hi, width=3 * S)
    elif style == "close_crop":
        d.chord([hx0, hy0 - 2, hx1, head_cy + hr * 0.45], 180, 360, fill=hair)
    elif style == "fade":  # very short flat fade: high straight hairline, cut-in temples
        top_, line_ = hy0 - 3 * S, head_cy - hr * 0.42
        d.chord([hx0 + hr * 0.05, top_, hx1 - hr * 0.05, head_cy + hr * 0.6], 197, 343, fill=hair)
        d.polygon([(hx0 + hr * 0.1, line_ + hr * 0.02), (cx - hr * 0.62, line_), (cx - hr * 0.62, line_ - hr * 0.2), (hx0 + hr * 0.26, line_ - hr * 0.3)], fill=hair)
        d.polygon([(hx1 - hr * 0.1, line_ + hr * 0.02), (cx + hr * 0.62, line_), (cx + hr * 0.62, line_ - hr * 0.2), (hx1 - hr * 0.26, line_ - hr * 0.3)], fill=hair)
    elif style == "cleo_bob":  # blunt straight fringe above the brows, straight side panels to the jaw, gold bead tips
        d.chord([hx0 - 14 * S, hy0 - hr * 0.1, hx1 + 14 * S, head_cy + hr * 0.3], 180, 360, fill=hair)
        d.rectangle([hx0 + hr * 0.05, hy0 + hr * 0.2, hx1 - hr * 0.05, head_cy - hr * 0.3], fill=hair)
        for side in (-1, 1):
            xo = hx0 - 14 * S if side == -1 else hx1 + 14 * S
            xi = hx0 + hr * 0.2 if side == -1 else hx1 - hr * 0.2
            d.rectangle([min(xo, xi), head_cy - hr * 0.5, max(xo, xi), head_cy + hr * 0.62], fill=hair)
            for j in range(4):
                bx_ = min(xo, xi) + (abs(xi - xo)) * (j + 0.5) / 4
                d.ellipse([bx_ - 5 * S, head_cy + hr * 0.6 - 2 * S, bx_ + 5 * S, head_cy + hr * 0.6 + 10 * S], fill=GOLD, outline=INK, width=1 * S)
        for k in range(1, 6):  # straight strand lines in the fringe
            x = hx0 + (hx1 - hx0) * k / 6
            d.line([(x, hy0 + hr * 0.25), (x, head_cy - hr * 0.34)], fill=shade(hair, 1.8), width=2 * S)
    elif style == "wild":  # high forehead: hair only along the top edge and temples, combed back, with strand lines
        vol = float(lk["hair"].get("volume", 1.0))
        line_ = head_cy - hr * (0.5 if vol >= 0.8 else 0.4)
        pts = [(cx + hr * 1.0 * math.cos(math.radians(a_)), head_cy + hr * 1.04 * math.sin(math.radians(a_))) for a_ in range(186, 355, 8)]
        pts += [(hx1 - hr * 0.12, head_cy - hr * 0.2), (cx + hr * 0.6, line_ - hr * 0.08), (cx + hr * 0.2, line_ - hr * 0.2), (cx - hr * 0.15, line_ - hr * 0.1),
                (cx - hr * 0.55, line_ - hr * 0.06), (hx0 + hr * 0.12, head_cy - hr * 0.2)]
        d.polygon(pts, fill=hair)
        st_ = shade(hair, 0.8) if sum(hair[:3]) > 380 else shade(hair, 1.7)
        for k in range(7):
            a = math.radians(205 + k * 21.5)
            d.line([(cx + hr * 0.74 * math.cos(a), head_cy + hr * 0.8 * math.sin(a)), (cx + hr * (1.0 + 0.16 * vol) * math.cos(a + 0.06), head_cy - hr * 0.05 + hr * (1.0 + 0.16 * vol) * math.sin(a + 0.06))],
                   fill=st_, width=3 * S)
    elif style == "shaggy":  # parted fringe swept to both sides, locks in front of the ears
        d.chord([hx0 - hr * 0.1, hy0 - hr * 0.14, hx1 + hr * 0.1, head_cy + hr * 0.3], 180, 360, fill=hair)
        for x0_, x1_, tx_, ty_ in ((-0.98, -0.5, -0.86, -0.12), (-0.66, -0.16, -0.62, -0.26), (-0.3, 0.2, -0.3, -0.34), (0.1, 0.6, 0.42, -0.3), (0.5, 0.98, 0.84, -0.12)):
            d.polygon([(cx + hr * x0_, head_cy - hr * 0.5), (cx + hr * x1_, head_cy - hr * 0.5), (cx + hr * tx_, head_cy + hr * ty_)], fill=hair)
        for side in (-1, 1):
            x = cx + side * hr * 0.97
            d.polygon([(x - hr * 0.13, head_cy - hr * 0.5), (x + hr * 0.13, head_cy - hr * 0.5), (x + side * hr * 0.1, head_cy + hr * 0.46), (x - side * hr * 0.1, head_cy + hr * 0.24)], fill=hair)
        for a0_ in (205, 235, 265, 300, 328):  # loose strand lines
            a = math.radians(a0_)
            d.line([(cx + hr * 0.62 * math.cos(a), head_cy + hr * 0.72 * math.sin(a)), (cx + hr * 0.98 * math.cos(a), head_cy + hr * 1.0 * math.sin(a))], fill=shade(hair, 1.9), width=3 * S)
    elif style == "center_part":  # Tesla: dark glossy hair parted in the middle, two smooth wings swept to the temples, high forehead
        for side in (-1, 1):
            xo = cx + side * hr * 1.03
            crown_ = [(cx + side * hr * 1.03 * math.sin(math.radians(a_)), head_cy - hr * 1.09 * math.cos(math.radians(a_))) for a_ in range(0, 73, 8)]
            d.polygon(crown_ + [(xo, head_cy - hr * 0.02),
                       (cx + side * hr * 0.9, head_cy + hr * 0.06), (cx + side * hr * 0.84, head_cy - hr * 0.3), (cx + side * hr * 0.6, head_cy - hr * 0.5), (cx + side * hr * 0.28, head_cy - hr * 0.62), (cx, hy0 + hr * 0.3)], fill=hair)
            for k in range(3):  # combed strands
                d.line([(cx + side * hr * (0.08 + 0.05 * k), hy0 + hr * (0.0 + 0.09 * k)), (cx + side * hr * (0.5 + 0.02 * k), hy0 + hr * (0.13 + 0.09 * k)), (cx + side * hr * (0.88 - 0.02 * k), head_cy - hr * (0.44 - 0.1 * k))], fill=shade(hair, 1.9), width=2 * S, joint="curve")
        d.line([(cx, hy0 - hr * 0.02), (cx, hy0 + hr * 0.3)], fill=shade(skin, 0.86), width=5 * S)
    elif style == "side_part":
        d.chord([hx0 - 4, hy0 - hr * 0.1, hx1 + 4, head_cy + hr * 0.5], 180, 360, fill=hair)
        d.polygon([(cx - hr * 0.2, hy0 + hr * 0.05), (hx1, hy0 + hr * 0.3), (hx1, head_cy - hr * 0.05)], fill=hair)
    elif style == "bowl":  # 1980s shaggy mop with a jagged fringe (e.g. Jackie Chan)
        d.chord([hx0 - 8 * S, hy0 - hr * 0.12, hx1 + 8 * S, head_cy + hr * 0.1], 180, 360, fill=hair)
        for side in (-1, 1):
            ox, ix = (hx0 - 8 * S, hx0 + hr * 0.2) if side == -1 else (hx1 + 8 * S, hx1 - hr * 0.2)
            d.polygon([(ox, head_cy - hr * 0.55), (ix, head_cy - hr * 0.55), (ix, head_cy - hr * 0.05),
                       ((ox + ix) / 2, head_cy + hr * 0.38), (ox, head_cy + hr * 0.12)], fill=hair)
        n = 7
        for i in range(n):
            x0 = hx0 + hr * 0.1 + i * (hx1 - hx0 - hr * 0.2) / n
            x1 = x0 + (hx1 - hx0 - hr * 0.2) / n
            tip = head_cy - hr * (0.3 if i % 2 else 0.36)
            d.polygon([(x0 - hr * 0.03, head_cy - hr * 0.56), (x1 + hr * 0.03, head_cy - hr * 0.56), ((x0 + x1) / 2 + hr * 0.03, tip)], fill=hair)
    elif style == "long":
        d.chord([hx0 - 10 * S, hy0 - 6 * S, hx1 + 10 * S, head_cy + hr * 0.6], 180, 360, fill=hair)
        d.rectangle([hx0 - 10 * S, head_cy - 4, hx0 + hr * 0.2, head_cy + hr * 1.1], fill=hair)
        d.rectangle([hx1 - hr * 0.2, head_cy - 4, hx1 + 10 * S, head_cy + hr * 1.1], fill=hair)
    elif style == "long_wavy":
        d.chord([hx0 - 10 * S, hy0 - 8 * S, hx1 + 10 * S, head_cy + hr * 0.5], 180, 360, fill=hair)
        for side in (-1, 1):
            for j in range(4):
                y = head_cy - hr * 0.1 + j * hr * 0.36
                x = (hx0 + hr * 0.02) if side == -1 else (hx1 - hr * 0.02)
                d.ellipse([x - hr * 0.2, y - hr * 0.2, x + hr * 0.2, y + hr * 0.2], fill=hair)
    elif style in ("set_curls", "curly_bob"):
        # set_curls: compact set waves hugging the head (e.g. Queen Elizabeth II); curly_bob: big fluffy platinum curls (e.g. Marilyn)
        big = style == "curly_bob"
        d.chord([hx0 - (14 if big else 6) * S, hy0 - hr * (0.2 if big else 0.1), hx1 + (14 if big else 6) * S, head_cy + hr * 0.25], 180, 360, fill=hair)
        rr = hr * (0.3 if big else 0.22)
        for a_deg in range(152, 392, 16 if big else 13):
            a = math.radians(a_deg)
            rad = hr * (1.04 if big else 0.98)
            px, py = cx + rad * math.cos(a), head_cy - hr * 0.05 + rad * math.sin(a) * (0.98 if big else 0.95)
            if py > head_cy + hr * (0.5 if big else 0.4):
                continue
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=hair, outline=shade(hair, 0.78), width=2 * S)
        d.chord([hx0 - (14 if big else 6) * S + rr * 0.6, hy0 - hr * (0.2 if big else 0.1) + rr * 0.4, hx1 + (14 if big else 6) * S - rr * 0.6, head_cy + hr * 0.1], 180, 360, fill=hair)
        for k in range(3):  # wave lines
            y = hy0 + hr * (0.05 + 0.16 * k)
            d.arc([cx - hr * 0.6 + k * hr * 0.12, y - hr * 0.1, cx + hr * 0.2 + k * hr * 0.12, y + hr * 0.12], 200, 340, fill=shade(hair, 0.75), width=3 * S)
        if big:  # forehead curl sweeping to one side
            d.ellipse([cx - hr * 0.15, hy0 + hr * 0.08, cx + hr * 0.62, hy0 + hr * 0.55], fill=hair, outline=shade(hair, 0.78), width=2 * S)
            d.arc([cx + hr * 0.02, hy0 + hr * 0.18, cx + hr * 0.45, hy0 + hr * 0.48], 120, 420, fill=shade(hair, 0.75), width=3 * S)
    elif style == "waved_bob":  # 1940s side-parted waves rolled at the jaw
        d.chord([hx0 - 6 * S, hy0 - hr * 0.1, hx1 + 6 * S, head_cy + hr * 0.35], 180, 360, fill=hair)
        d.polygon([(cx - hr * 0.35, hy0 + hr * 0.02), (hx1 + 4 * S, hy0 + hr * 0.4), (hx1 + 4 * S, head_cy - hr * 0.1)], fill=hair)
        for side in (-1, 1):
            x = (hx0 + hr * 0.05) if side == -1 else (hx1 - hr * 0.05)
            d.rounded_rectangle([x - hr * 0.2, head_cy - hr * 0.5, x + hr * 0.2, head_cy + hr * 0.25], radius=hr * 0.18, fill=hair)
            d.ellipse([x - hr * 0.27, head_cy + hr * 0.12, x + hr * 0.27, head_cy + hr * 0.52], fill=hair, outline=shade(hair, 0.75), width=2 * S)
    elif style == "updo":
        d.chord([hx0 - 4 * S, hy0 - hr * 0.08, hx1 + 4 * S, head_cy + hr * 0.2], 180, 360, fill=hair)
    elif style == "slick_back":  # combed-back gangster / 1920s gloss
        d.chord([hx0 - 2 * S, hy0 - hr * 0.06, hx1 + 2 * S, head_cy + hr * 0.15], 180, 360, fill=hair)
        d.arc([cx - hr * 0.55, hy0 + hr * 0.05, cx + hr * 0.4, hy0 + hr * 0.5], 200, 300, fill=shade(hair, 1.8), width=4 * S)
    elif style == "pompadour":
        d.chord([hx0 - 4 * S, hy0 - hr * 0.05, hx1 + 4 * S, head_cy + hr * 0.3], 180, 360, fill=hair)
        d.ellipse([cx - hr * 0.55, hy0 - hr * 0.45, cx + hr * 0.95, hy0 + hr * 0.35], fill=hair, outline=INK, width=ow // 2)
    elif style == "braids":
        for side in (-1, 1):  # short hair left above the ears
            x = hx0 if side == -1 else hx1
            d.chord([x - hr * 0.18, head_cy - hr * 0.45, x + hr * 0.18, head_cy + hr * 0.22], 90 if side == -1 else 270, 270 if side == -1 else 450, fill=hair)
        d.polygon([(cx - hr * 0.12, hy0 + hr * 0.02), (cx + hr * 0.3, hy0 + hr * 0.02), (cx + hr * 0.24, hy0 + hr * 0.42), (cx + hr * 0.08, hy0 + hr * 0.5), (cx - hr * 0.06, hy0 + hr * 0.4)],
                  fill=hair)  # forelock tuft
    elif style == "receding":  # bald top, hair at the sides and back
        for side in (-1, 1):
            x = hx0 if side == -1 else hx1
            d.chord([x - hr * 0.2, head_cy - hr * 0.55, x + hr * 0.2, head_cy + hr * 0.2], 90 if side == -1 else 270, 270 if side == -1 else 450, fill=hair)
    # head outline again over hair edge (styles with volume keep the outline on the face only, no line through the hair)
    if style in FRAMING:
        d.arc([hx0, hy0, hx1, hy1], 22, 158, fill=INK, width=ow)
    else:
        d.arc([hx0, hy0, hx1, hy1], 0, 360, fill=INK, width=ow)

    if lk.get("hair_line"):  # razor line shaved into a short fade (young Tyson)
        d.line([(cx - hr * 0.52, hy0 + hr * 0.24), (cx - hr * 0.3, head_cy - hr * 0.36)], fill=skin, width=int(hr * 0.055))

    # ---- face
    ey = head_cy + hr * 0.06
    edx = hr * 0.36
    er = hr * 0.17
    my = ey + hr * 0.52
    mx = cx + hr * 0.08
    beard = lk.get("beard")
    if beard:
        bstyle = beard if isinstance(beard, str) else "full"
        if bstyle in ("full", "long"):
            d.chord([hx0 + hr * 0.06, head_cy - hr * 0.2, hx1 - hr * 0.02, hy1 + hr * 0.3], 0, 180, fill=hair, outline=INK, width=ow // 2)
            if bstyle == "long":
                d.polygon([(cx - hr * 0.55, hy1), (cx + hr * 0.65, hy1), (cx + hr * 0.1, hy1 + hr * 1.3)], fill=hair, outline=INK)
            d.ellipse([mx - hr * 0.3, my - hr * 0.16, mx + hr * 0.3, my + hr * 0.2], fill=skin)  # lips area stays readable
        elif bstyle == "pointed":  # short trimmed beard along the lower jaw ending in a small point under the chin (Lenin)
            pts = []
            for j in range(13):
                ang = math.radians(28 + 124 * j / 12)
                pts.append((cx + hr * 0.04 + hr * 0.9 * math.cos(ang), head_cy + hr * 0.92 * math.sin(ang)))
                if j == 6:
                    pts.append((mx, hy1 + hr * 0.24))
            top = my - hr * 0.08
            pts = [(x, max(y, top)) for x, y in pts]
            pts += [(cx - hr * 0.55, top), (cx + hr * 0.65, top)]
            pts = pts[:-2] + [(cx - hr * 0.62, top), (mx - hr * 0.2, top - hr * 0.04), (mx + hr * 0.2, top - hr * 0.04), (cx + hr * 0.66, top)]
            d.polygon(pts, fill=hair, outline=INK)
            d.ellipse([mx - hr * 0.22, my - hr * 0.1, mx + hr * 0.22, my + hr * 0.12], fill=skin)
        elif bstyle == "wispy":  # thin long chin beard (Genghis Khan portrait), turns white with age
            d.polygon([(mx - hr * 0.14, my + hr * 0.12), (mx + hr * 0.14, my + hr * 0.12), (mx + hr * 0.1, hy1 + hr * 0.25), (mx + hr * 0.02, hy1 + hr * 0.62),
                       (mx - hr * 0.06, hy1 + hr * 0.3)], fill=hair, outline=INK)
            d.line([(mx, my + hr * 0.2), (mx + hr * 0.02, hy1 + hr * 0.45)], fill=shade(hair, 0.8), width=2 * S)
        elif bstyle == "patchy":  # thin uneven beard along the jaw, fuller on the chin (Che Guevara)
            outer = [(cx + hr * 0.01 + hr * 0.96 * math.cos(math.radians(a_)), head_cy + hr * (1.0 + (0.1 if 65 <= a_ <= 115 else 0.0)) * math.sin(math.radians(a_))) for a_ in range(14, 167, 8)]
            inner = [(cx + hr * 0.04 + hr * (0.8 if (a_ // 8) % 2 else 0.74) * math.cos(math.radians(a_)), head_cy + hr * (0.84 if (a_ // 8) % 2 else 0.78) * math.sin(math.radians(a_))) for a_ in range(158, 13, -8)]
            d.polygon(outer + inner, fill=hair)
            d.line(outer, fill=INK, width=ow // 2 + 1, joint="curve")
            d.polygon([(mx - hr * 0.2, my + hr * 0.24), (mx - hr * 0.05, my + hr * 0.16), (mx + hr * 0.05, my + hr * 0.16), (mx + hr * 0.2, my + hr * 0.24), (mx + hr * 0.26, hy1 + hr * 0.02), (mx - hr * 0.3, hy1 + hr * 0.02)], fill=hair)
        elif bstyle == "whiskers":  # 19th-century side whiskers with a clean chin (Alexander II)
            for s_ in (-1, 1):
                q = [(cx + s_ * hr * 0.98, head_cy - hr * 0.2), (cx + s_ * hr * 1.06, head_cy + hr * 0.45), (cx + s_ * hr * 0.82, head_cy + hr * 0.95), (cx + s_ * hr * 0.42, head_cy + hr * 1.0), (cx + s_ * hr * 0.6, my), (cx + s_ * hr * 0.76, head_cy + hr * 0.15)]
                d.polygon(q, fill=hair)
                d.line(q + q[:2], fill=INK, width=ow // 2, joint="curve")
        elif bstyle == "goatee":
            d.ellipse([mx - hr * 0.2, my + hr * 0.08, mx + hr * 0.2, hy1 + hr * 0.12], fill=hair)
        elif bstyle == "stubble":
            for j in range(40):
                a = math.radians(20 + 140 * ((j * 0.618) % 1))
                rr_ = hr * (0.75 + 0.2 * ((j * 0.37) % 1))
                px, py = cx + hr * 0.05 + rr_ * math.cos(a), head_cy + hr * 0.1 + rr_ * math.sin(a) * 0.9
                d.ellipse([px - 2 * S, py - 2 * S, px + 2 * S, py + 2 * S], fill=shade(hair, 1.0))
    if lk.get("face_tattoo"):  # tribal curves around the outer side of one eye (Tyson, 2003); drawn under the eye
        tc_ = (28, 34, 42, 255)
        q_ = -1 if facing == "left" else 1  # left-facing sprites are mirrored later: keep the tattoo on the same eye
        tx_ = cx + q_ * edx + hr * 0.06
        for (x0_, y0_, x1_, y1_, a0_, a1_, w_) in ((-0.30, -0.42, 0.34, 0.36, 280, 95, 0.075), (0.02, -0.72, 0.4, -0.2, 40, 200, 0.06), (0.0, 0.12, 0.38, 0.62, 170, 330, 0.06)):
            if q_ < 0:
                x0_, x1_, a0_, a1_ = -x1_, -x0_, 180 - a1_, 180 - a0_
            d.arc([tx_ + hr * x0_, ey + hr * y0_, tx_ + hr * x1_, ey + hr * y1_], a0_, a1_, fill=tc_, width=int(hr * w_))
        d.polygon([(tx_ + q_ * hr * 0.02, ey - hr * 0.34), (tx_ + q_ * hr * 0.12, ey - hr * 0.7), (tx_ + q_ * hr * 0.2, ey - hr * 0.3)], fill=tc_)
        d.polygon([(tx_ + q_ * hr * 0.0, ey + hr * 0.28), (tx_ + q_ * hr * 0.08, ey + hr * 0.62), (tx_ + q_ * hr * 0.2, ey + hr * 0.24)], fill=tc_)
    for side in (-1, 1):
        ex = cx + side * edx + hr * 0.06
        if blink or expression == "happy" and mouth == 0:
            d.arc([ex - er, ey - er * 0.5, ex + er, ey + er * 0.9], 200, 340, fill=INK, width=int(ow * 1.1))
        else:
            rr = er * (1.18 if expression == "surprised" else 1.0)
            almond = lk.get("eyes") == "almond"
            eh = 0.6 if almond else 1.0
            d.ellipse([ex - rr * (1.0 if almond else 0.85), ey - rr * eh, ex + rr * (1.0 if almond else 0.85), ey + rr * eh * (0.85 if almond else 1)],
                      fill=(255, 255, 255, 255), outline=INK, width=int(ow * 0.8))
            pr = rr * (0.42 if expression != "surprised" else 0.34) * (0.88 if almond else 1)
            px = ex + look_dir * rr * 0.38 + rr * 0.08
            py = ey + rr * (0.12 if expression == "sad" else 0.05)
            iris = lk.get("eye_color")
            if iris:
                d.ellipse([px - pr * 1.35, py - pr * 1.4, px + pr * 1.35, py + pr * 1.4], fill=color(iris))
            d.ellipse([px - pr, py - pr * 1.1, px + pr, py + pr * 1.1], fill=INK)
            d.ellipse([px - pr * 0.15, py - pr * 0.75, px + pr * 0.4, py - pr * 0.25], fill=(255, 255, 255, 255))
            if almond:
                d.arc([ex - rr * 1.05, ey - rr * eh * 1.05, ex + rr * 1.05, ey + rr * eh * 1.2], 195, 345, fill=INK, width=int(ow * 1.3))
            if lk.get("eyeshadow"):  # coloured lid (e.g. Egyptian malachite green / lapis blue)
                d.arc([ex - rr * 1.0, ey - rr * 1.55, ex + rr * 1.0, ey + rr * 0.3], 200, 340, fill=color(lk["eyeshadow"]), width=int(ow * 1.6))
            if lk.get("kohl"):  # thick Egyptian kohl liner: heavy upper lid + long wing past the outer corner
                d.arc([ex - rr * 0.95, ey - rr * 1.0, ex + rr * 0.95, ey + rr * 0.7], 190, 350, fill=INK, width=int(ow * 1.4))
                ox_ = ex + side * rr * 0.9
                d.line([(ox_, ey - rr * 0.2), (ox_ + side * rr * 0.75, ey - rr * 0.55)], fill=INK, width=int(ow * 1.2))
                d.arc([ex - rr * 0.8, ey - rr * 0.2, ex + rr * 0.8, ey + rr * 1.05], 30, 150, fill=INK, width=int(ow * 0.6))
            if lk.get("lashes"):  # long lashes / eyeliner flick on the outer corner
                d.arc([ex - rr * 0.9, ey - rr * 1.0, ex + rr * 0.9, ey + rr * 0.6], 200, 340, fill=INK, width=int(ow * 1.2))
                ox_ = ex + side * rr * 0.85
                for k in range(3):
                    d.line([(ox_ - side * k * rr * 0.28, ey - rr * (0.5 + 0.18 * k)), (ox_ + side * rr * 0.3 - side * k * rr * 0.25, ey - rr * (0.95 + 0.2 * k))], fill=INK, width=int(ow * 0.6))
            if expression == "determined":
                d.chord([ex - rr * 0.9, ey - rr * 1.05, ex + rr * 0.9, ey + rr * 0.2], 180 + (20 if side == 1 else 0), 360 - (20 if side == -1 else 0), fill=skin, outline=INK, width=int(ow * 0.8))
        by = ey - er * 1.55 - (hr * 0.06 if expression == "surprised" else 0)
        tilt = {"sad": 1, "determined": -1}.get(expression, 0) * side * hr * 0.07
        bw = 0.9 if lk.get("lashes") else 1.4  # thin arched brows on made-up faces
        brow_c = shade(hair, 0.9) if style not in ("bald", "receding") else INK
        if lk.get("brow_color"):
            brow_c = color(lk["brow_color"])
        if lk.get("lashes"):
            d.arc([ex - er * 1.05, by - er * 0.35 - tilt, ex + er * 1.05, by + er * 0.6 + tilt], 200, 340, fill=brow_c, width=int(ow * bw))
        else:
            d.line([(ex - er * 1.0, by - tilt), (ex + er * 1.0, by + tilt)], fill=brow_c, width=int(ow * (2.0 if lk.get("brows") == "bushy" else bw)))
    blush = tuple(int(skin[k] * 0.66 + (235, 120, 110)[k] * 0.34) for k in range(3)) + (255,)  # opaque: a see-through cheek showed the background
    for side in (-1, 1):  # cheeks
        chx = cx + side * hr * 0.55 + hr * 0.08
        d.ellipse([chx - hr * 0.12, ey + hr * 0.2, chx + hr * 0.12, ey + hr * 0.34], fill=blush)
    nx, ny = cx + hr * 0.14, ey + hr * 0.22
    if lk.get("nose") == "wide":
        d.arc([nx - hr * 0.17, ny - hr * 0.02, nx - hr * 0.01, ny + hr * 0.12], 90, 270, fill=shade(skin, 0.55), width=int(ow * 0.8))
        d.arc([nx + hr * 0.01, ny - hr * 0.02, nx + hr * 0.17, ny + hr * 0.12], 270, 90, fill=shade(skin, 0.55), width=int(ow * 0.8))
        d.line([(nx - hr * 0.08, ny + hr * 0.12), (nx + hr * 0.08, ny + hr * 0.12)], fill=shade(skin, 0.55), width=int(ow * 0.7))
    elif lk.get("nose") == "long":
        d.line([(nx - hr * 0.02, ny - hr * 0.2), (nx + hr * 0.1, ny + hr * 0.06), (nx - hr * 0.04, ny + hr * 0.1)], fill=shade(skin, 0.55), width=int(ow * 0.8), joint="curve")
    else:
        d.arc([nx - hr * 0.1, ny - hr * 0.12, nx + hr * 0.1, ny + hr * 0.08], 300, 120, fill=shade(skin, 0.6), width=int(ow * 0.8))
    if lk.get("mustache"):
        ms = lk["mustache"] if isinstance(lk["mustache"], str) else "classic"
        if ms == "pencil":
            d.line([(mx - hr * 0.22, ny + hr * 0.16), (mx + hr * 0.22, ny + hr * 0.16)], fill=hair, width=int(ow * 0.9))
        elif ms == "drooping":  # long thin mustache hanging past the mouth corners (Mongol khan)
            for side in (-1, 1):
                pts_ = [(mx, ny + hr * 0.12), (mx + side * hr * 0.2, ny + hr * 0.15), (mx + side * hr * 0.32, ny + hr * 0.3), (mx + side * hr * 0.36, my + hr * 0.32)]
                d.line(pts_, fill=INK, width=int(ow * 2.1), joint="curve")
                d.line(pts_, fill=hair, width=int(ow * 1.3), joint="curve")
        elif ms == "handlebar":  # thick epic-hero moustache sweeping out over the cheeks, tips curled up (Koroghlu)
            for side in (-1, 1):
                top_ = [(mx, ny + hr * 0.1), (mx + side * hr * 0.2, ny + hr * 0.09), (mx + side * hr * 0.42, ny + hr * 0.2), (mx + side * hr * 0.6, ny + hr * 0.16), (mx + side * hr * 0.7, ny - hr * 0.02)]
                low_ = [(mx + side * hr * 0.74, ny + hr * 0.14), (mx + side * hr * 0.6, ny + hr * 0.32), (mx + side * hr * 0.38, ny + hr * 0.37), (mx + side * hr * 0.16, ny + hr * 0.28), (mx, ny + hr * 0.24)]
                d.polygon(top_ + low_, fill=hair)
                d.line(top_ + low_, fill=INK, width=int(ow * 0.6), joint="curve")
                d.line([(mx + side * hr * 0.1, ny + hr * 0.18), (mx + side * hr * 0.4, ny + hr * 0.28), (mx + side * hr * 0.6, ny + hr * 0.24)], fill=shade(hair, 0.75) if sum(hair[:3]) > 380 else shade(hair, 2.0), width=2 * S, joint="curve")
        elif ms == "kaiser":  # waxed moustache with the tips turned straight up (Enver Pasha, Kaiser Wilhelm II)
            for side in (-1, 1):
                pts_ = [(mx, ny + hr * 0.12), (mx + side * hr * 0.18, ny + hr * 0.12), (mx + side * hr * 0.33, ny + hr * 0.13), (mx + side * hr * 0.43, ny + hr * 0.02), (mx + side * hr * 0.49, ny - hr * 0.06), (mx + side * hr * 0.6, ny - hr * 0.2),
                        (mx + side * hr * 0.6, ny - hr * 0.02), (mx + side * hr * 0.52, ny + hr * 0.13), (mx + side * hr * 0.37, ny + hr * 0.23), (mx + side * hr * 0.18, ny + hr * 0.25), (mx, ny + hr * 0.2)]
                d.polygon(pts_, fill=hair)
                d.line(pts_, fill=INK, width=int(ow * 0.5), joint="curve")
        elif ms == "thin":  # sparse moustache with a gap in the middle, drooping to the mouth corners (Che Guevara)
            for side in (-1, 1):
                d.polygon([(mx + side * hr * 0.04, ny + hr * 0.13), (mx + side * hr * 0.22, ny + hr * 0.12), (mx + side * hr * 0.38, ny + hr * 0.3), (mx + side * hr * 0.33, ny + hr * 0.33), (mx + side * hr * 0.18, ny + hr * 0.21), (mx + side * hr * 0.05, ny + hr * 0.2)], fill=hair)
        elif ms == "walrus":  # big bushy moustache covering the upper lip (Einstein)
            pts_ = [(mx, ny + hr * 0.1), (mx + hr * 0.2, ny + hr * 0.1), (mx + hr * 0.4, ny + hr * 0.26), (mx + hr * 0.36, ny + hr * 0.36), (mx + hr * 0.2, ny + hr * 0.32),
                    (mx, ny + hr * 0.3), (mx - hr * 0.2, ny + hr * 0.32), (mx - hr * 0.36, ny + hr * 0.36), (mx - hr * 0.4, ny + hr * 0.26), (mx - hr * 0.2, ny + hr * 0.1)]
            d.polygon(pts_, fill=hair)
            d.line(pts_ + [pts_[0]], fill=INK, width=int(ow * 0.6), joint="curve")
            for k_ in (-0.24, -0.12, 0.0, 0.12, 0.24):
                d.line([(mx + hr * k_ * 0.8, ny + hr * 0.15), (mx + hr * k_, ny + hr * 0.28)], fill=shade(hair, 0.75) if sum(hair[:3]) > 380 else shade(hair, 1.7), width=2 * S)
        elif ms == "neat":  # full but trimmed moustache, parted in the middle, tapering to level tips (Tesla, 1890s)
            for side in (-1, 1):
                pts_ = [(mx, ny + hr * 0.13), (mx + side * hr * 0.12, ny + hr * 0.07), (mx + side * hr * 0.27, ny + hr * 0.12), (mx + side * hr * 0.42, ny + hr * 0.25), (mx + side * hr * 0.25, ny + hr * 0.28), (mx + side * hr * 0.1, ny + hr * 0.26), (mx, ny + hr * 0.21)]
                d.polygon(pts_, fill=hair)
                d.line([(mx + side * hr * 0.08, ny + hr * 0.14), (mx + side * hr * 0.3, ny + hr * 0.22)], fill=shade(hair, 1.9), width=2 * S)
        elif ms == "toothbrush":
            d.rectangle([mx - hr * 0.09, ny + hr * 0.08, mx + hr * 0.09, ny + hr * 0.22], fill=hair)
        else:
            d.chord([cx - hr * 0.3 + hr * 0.08, ny + hr * 0.02, cx + hr * 0.3 + hr * 0.08, ny + hr * 0.26], 180, 360, fill=hair)
    mw = hr * 0.26
    red, tongue = (110, 28, 38, 255), (230, 100, 110, 255)
    lips = color(lk["lips"]) if lk.get("lips") else None
    if expression == "tongue":  # tongue stuck out at the photographers (Einstein, 1951); wins over lip-sync
        d.chord([mx - mw * 0.8, my - hr * 0.12, mx + mw * 0.8, my + hr * 0.16], 0, 180, fill=red, outline=INK, width=int(ow * 0.8))
        d.rounded_rectangle([mx - mw * 0.42, my + hr * 0.03, mx + mw * 0.42, my + hr * 0.36], radius=mw * 0.4, fill=tongue, outline=INK, width=int(ow * 0.7))
        d.line([(mx, my + hr * 0.06), (mx, my + hr * 0.24)], fill=shade(tongue, 0.75), width=3 * S)
    elif mouth == 3:
        d.ellipse([mx - mw * 0.45, my - hr * 0.06, mx + mw * 0.45, my + hr * 0.2], fill=red, outline=lips or INK, width=int(ow * (1.2 if lips else 0.8)))
    elif mouth:
        mh = hr * (0.12 if mouth == 1 else 0.24)
        top = my - hr * 0.04
        d.chord([mx - mw, top - mh * 0.6, mx + mw, top + mh], 0, 180, fill=red, outline=lips or INK, width=int(ow * (1.3 if lips else 0.8)))
        d.rectangle([mx - mw * 0.7, top + mh * 0.18, mx + mw * 0.7, top + mh * 0.32], fill=(255, 255, 255, 255))
        d.chord([mx - mw * 0.45, top + mh * 0.55, mx + mw * 0.45, top + mh * 1.05], 180, 360, fill=tongue)
    elif lips:  # closed painted lips
        w = mw * (0.75 if expression != "happy" else 0.95)
        lift = {"sad": hr * 0.04, "happy": -hr * 0.02}.get(expression, 0)
        d.ellipse([mx - w, my - hr * 0.06 + lift, mx + w, my + hr * 0.1 + lift], fill=lips, outline=INK, width=int(ow * 0.6))
        d.arc([mx - w * 0.9, my - hr * 0.12 + lift, mx + w * 0.9, my + hr * 0.04 + lift], 20 if expression == "happy" else 200, 160 if expression == "happy" else 340, fill=shade(lips, 0.6), width=int(ow * 0.5))
    elif expression in ("happy",):
        d.chord([mx - mw, my - hr * 0.12, mx + mw, my + hr * 0.2], 0, 180, fill=red, outline=INK, width=int(ow * 0.8))
        d.rectangle([mx - mw * 0.7, my + hr * 0.02, mx + mw * 0.7, my + hr * 0.07], fill=(255, 255, 255, 255))
    elif expression in ("neutral", "determined"):
        w = mw * (0.8 if expression == "neutral" else 0.6)
        d.arc([mx - w, my - hr * 0.12, mx + w, my + hr * 0.1], 20, 160, fill=INK, width=int(ow * 1.0))
    elif expression == "sad":
        d.arc([mx - mw * 0.7, my, mx + mw * 0.7, my + hr * 0.2], 200, 340, fill=INK, width=int(ow * 1.0))
    elif expression == "surprised":
        d.ellipse([mx - hr * 0.09, my - hr * 0.04, mx + hr * 0.09, my + hr * 0.18], fill=red, outline=INK, width=int(ow * 0.8))
    if stout:  # round heavy cheeks / jowls
        for side in (-1, 1):
            jx = cx + side * hr * 0.55 + hr * 0.06
            d.arc([jx - hr * 0.3, my - hr * 0.35, jx + hr * 0.3, my + hr * 0.22], 30 if side == 1 else 70, 110 if side == 1 else 150, fill=shade(skin, 0.75), width=int(ow * 0.6))
    if lk.get("beauty_mark"):  # e.g. Marilyn's mole above the lip
        d.ellipse([mx + hr * 0.26, my - hr * 0.2, mx + hr * 0.34, my - hr * 0.12], fill=INK)
    if lk.get("wrinkles") or lk["age"] == "elder":
        for side in (-1, 1):
            ex = cx + side * edx + hr * 0.06
            d.arc([ex + side * er * 0.9 - er * 0.5, ey - er * 0.3, ex + side * er * 0.9 + er * 0.5, ey + er * 0.6], 300 if side == 1 else 120, 60 if side == 1 else 240, fill=shade(skin, 0.7), width=int(ow * 0.5))
        d.arc([mx - mw * 1.5, my - hr * 0.3, mx - mw * 0.9, my + hr * 0.1], 100, 200, fill=shade(skin, 0.75), width=int(ow * 0.5))
    if "pipe" in items:  # curved tobacco pipe
        pc_ = color(items["pipe"] or "#6B3F22")
        stem = [(mx + mw * 0.5, my + hr * 0.03), (mx + mw * 1.5, my + hr * 0.12), (mx + mw * 1.95, my + hr * 0.2)]
        d.line(stem, fill=INK, width=int(hr * 0.11), joint="curve")
        d.line(stem, fill=shade(pc_, 0.6), width=int(hr * 0.06), joint="curve")
        d.rounded_rectangle([mx + mw * 1.6, my - hr * 0.1, mx + mw * 2.5, my + hr * 0.27], radius=hr * 0.1, fill=pc_, outline=INK, width=int(ow * 0.8))
        d.rectangle([mx + mw * 1.6, my - hr * 0.14, mx + mw * 2.5, my - hr * 0.05], fill=shade(pc_, 0.7), outline=INK, width=int(ow * 0.6))
    if "cigar" in items:
        d.line([(mx + mw * 0.6, my + hr * 0.02), (mx + mw * 2.0, my + hr * 0.1)], fill=(110, 70, 40, 255), width=int(hr * 0.09))
        d.ellipse([mx + mw * 1.9, my + hr * 0.04, mx + mw * 2.1, my + hr * 0.16], fill=(240, 120, 60, 255))
    if lk.get("glasses"):
        gs = lk["glasses"] if isinstance(lk["glasses"], str) else "round"
        for side in (-1, 1):
            ex = cx + side * edx + hr * 0.08
            if gs == "square":
                d.rounded_rectangle([ex - er * 2, ey - er * 1.5, ex + er * 2, ey + er * 1.5], radius=er * 0.5, outline=INK, width=int(ow * 0.8))
            elif gs == "sunglasses":
                d.rounded_rectangle([ex - er * 2, ey - er * 1.3, ex + er * 2, ey + er * 1.4], radius=er * 0.8, fill=(30, 30, 40, 235), outline=INK, width=int(ow * 0.8))
            else:
                d.ellipse([ex - er * 2, ey - er * 1.7, ex + er * 2, ey + er * 1.7], outline=INK, width=int(ow * 0.7))
        d.line([(cx - edx + hr * 0.08 + er * 2, ey), (cx + edx + hr * 0.08 - er * 2, ey)], fill=INK, width=int(ow * 0.6))

    if "bow_tie" in items:  # bow tie just under the chin (drawn over the head's lower edge); bow_tie_pattern "polka" = Churchill's spotted bow tie
        btc = color(items["bow_tie"] or "#1F3C88")
        bw_, bh_ = torso_w * 0.17, torso_w * 0.085
        bx, by_ = cx + 4 * S, head_cy + head_d * 0.5 + bh_ * 0.7
        for side in (-1, 1):
            wing = [(bx, by_), (bx + side * bw_, by_ - bh_), (bx + side * bw_ * 0.92, by_ + bh_)]
            d.polygon(wing, fill=btc)
            d.line(wing + [wing[0]], fill=INK, width=4 * S, joint="curve")
            if lk.get("bow_tie_pattern") == "polka":
                dr = max(3 * S, bh_ * 0.16)
                for (u, v) in ((0.5, -0.38), (0.78, 0.3), (0.42, 0.42), (0.8, -0.55)):
                    px_, py_ = bx + side * bw_ * u, by_ + bh_ * v
                    d.ellipse([px_ - dr, py_ - dr, px_ + dr, py_ + dr], fill=WHITE)
        d.rounded_rectangle([bx - bh_ * 0.45, by_ - bh_ * 0.55, bx + bh_ * 0.45, by_ + bh_ * 0.55], radius=4 * S, fill=shade(btc, 0.8), outline=INK, width=3 * S)

    if "blindfold" in items:  # white cloth over the eyes (Ali kishi, Koroghlu's blinded father)
        bc_ = color(items["blindfold"] or "#F1EADB")
        d.polygon([(hx0 - 2 * S, ey - hr * 0.3), (hx1 + 2 * S, ey - hr * 0.3), (hx1 + 2 * S, ey + hr * 0.2), (hx0 - 2 * S, ey + hr * 0.2)], fill=bc_)
        d.line([(hx0 - 2 * S, ey - hr * 0.3), (hx1 + 2 * S, ey - hr * 0.3), (hx1 + 2 * S, ey + hr * 0.2), (hx0 - 2 * S, ey + hr * 0.2), (hx0 - 2 * S, ey - hr * 0.3)], fill=INK, width=ow // 2 + 2, joint="curve")
        for q in (-0.12, 0.04):
            d.line([(hx0 + hr * 0.15, ey + hr * q), (hx1 - hr * 0.2, ey + hr * (q + 0.05))], fill=shade(bc_, 0.8), width=3 * S)
    if "flour" in items:  # face and clothes dusted with flour (Hamza at the mill)
        for k in range(26):
            a, q = k * 2.4, ((k * 0.618) % 1) ** 0.5
            fx_, fy_ = cx + hr * 0.82 * q * math.cos(a), head_cy + hr * (0.18 + 0.68 * q * math.sin(a))
            rr_ = hr * (0.05 + 0.05 * ((k * 0.37) % 1))
            if abs(fy_ - ey) > hr * 0.24 and not (abs(fx_ - mx) < hr * 0.36 and abs(fy_ - my) < hr * 0.3):  # eyes and mouth stay clear
                d.ellipse([fx_ - rr_, fy_ - rr_, fx_ + rr_, fy_ + rr_], fill=(250, 247, 238, 255))
        for k in range(16):
            fx_, fy_ = cx + tw_top * 0.85 * (2 * ((k * 0.618) % 1) - 1), torso_top + (hip_y - torso_top) * (0.1 + 0.85 * ((k * 0.7549 + 0.3) % 1))
            rr_ = (5 + 7 * ((k * 0.53) % 1)) * S
            d.ellipse([fx_ - rr_, fy_ - rr_, fx_ + rr_, fy_ + rr_], fill=(250, 247, 238, 255))
    if "silver_mask" in items:  # the smooth film mask over the whole face (never historical: only for the "Hollywood" gag)
        mc_ = color(items["silver_mask"] or "#CBD3DD")
        d.ellipse([cx - hr * 0.78, head_cy - hr * 0.72, cx + hr * 0.9, head_cy + hr * 1.02], fill=mc_, outline=INK, width=ow)
        d.arc([cx - hr * 0.66, head_cy - hr * 0.6, cx + hr * 0.5, head_cy + hr * 0.6], 185, 250, fill=WHITE, width=9 * S)
        for side in (-1, 1):
            ex = cx + side * edx + hr * 0.06
            d.ellipse([ex - er * 1.05, ey - er * 0.62, ex + er * 1.05, ey + er * 0.62], fill=INK)
            d.ellipse([ex - er * 0.3, ey - er * 0.38, ex + er * 0.4, ey + er * 0.32], fill=WHITE)
            d.arc([ex - er * 1.4, ey - er * 1.7, ex + er * 1.4, ey + er * 0.7], 200, 340, fill=shade(mc_, 0.62), width=6 * S)
        d.line([(nx - hr * 0.02, ey - hr * 0.08), (nx + hr * 0.09, ny + hr * 0.1), (nx - hr * 0.06, ny + hr * 0.13)], fill=shade(mc_, 0.6), width=6 * S, joint="curve")
        d.ellipse([mx - hr * 0.2, my - hr * 0.05, mx + hr * 0.2, my + hr * 0.12], fill=shade(mc_, 0.8), outline=INK, width=3 * S)
        d.line([(mx - hr * 0.17, my + hr * 0.035), (mx + hr * 0.17, my + hr * 0.035)], fill=INK, width=3 * S)
    # ---- hats
    hat, hat_c = _hat(lk)
    hc = color(hat_c) if hat_c else (shirt if ost else trim)
    if hat == "cap":
        d.chord([hx0, hy0 - 8 * S, hx1, head_cy + hr * 0.2], 180, 360, fill=hc, outline=INK, width=ow)
        d.rounded_rectangle([cx, head_cy - hr * 0.28, cx + hr * 1.25, head_cy - hr * 0.1], radius=8 * S, fill=hc, outline=INK, width=ow)
    elif hat == "crown":  # Imperial-State-style crown: velvet cap, jewelled band, two arches, cross
        top = hy0 - hr * 0.08
        band_y0, band_y1 = top + hr * 0.12, top + hr * 0.36
        velvet = color(hat_c) if hat_c else (120, 30, 90, 255)
        d.ellipse([cx - hr * 0.62, top - hr * 0.6, cx + hr * 0.62, band_y1], fill=velvet, outline=INK, width=ow)
        for sx_ in (-1, 1):
            d.arc([cx - hr * 0.66, top - hr * 0.7, cx + hr * 0.66, band_y0 + hr * 0.6], 180 if sx_ == -1 else 270, 270 if sx_ == -1 else 360, fill=GOLD, width=int(hr * 0.09))
        d.line([(cx, top - hr * 0.7), (cx, band_y0)], fill=GOLD, width=int(hr * 0.08))
        d.rounded_rectangle([cx - hr * 0.7, band_y0, cx + hr * 0.7, band_y1], radius=6 * S, fill=GOLD, outline=INK, width=ow // 2 + 2)
        for j, gc in enumerate(((210, 40, 60, 255), (60, 110, 210, 255), (40, 170, 100, 255), (60, 110, 210, 255), (210, 40, 60, 255))):
            gx = cx - hr * 0.5 + j * hr * 0.25
            d.ellipse([gx - hr * 0.07, (band_y0 + band_y1) / 2 - hr * 0.07, gx + hr * 0.07, (band_y0 + band_y1) / 2 + hr * 0.07], fill=gc, outline=INK, width=2 * S)
        for j in range(5):  # crosses / fleurs on the rim
            gx = cx - hr * 0.6 + j * hr * 0.3
            d.polygon([(gx - hr * 0.07, band_y0), (gx + hr * 0.07, band_y0), (gx, band_y0 - hr * 0.16)], fill=GOLD, outline=INK)
        oy_ = top - hr * 0.7
        d.ellipse([cx - hr * 0.1, oy_ - hr * 0.18, cx + hr * 0.1, oy_ + hr * 0.02], fill=GOLD, outline=INK, width=2 * S)
        d.line([(cx, oy_ - hr * 0.18), (cx, oy_ - hr * 0.42)], fill=GOLD, width=int(hr * 0.07))
        d.line([(cx - hr * 0.1, oy_ - hr * 0.32), (cx + hr * 0.1, oy_ - hr * 0.32)], fill=GOLD, width=int(hr * 0.07))
    elif hat == "tiara":
        y = hy0 + hr * 0.14
        pts = [(cx - hr * 0.6, y + hr * 0.08)]
        for j in range(9):
            x = cx - hr * 0.6 + hr * 1.2 * j / 8
            pts.append((x, y - hr * (0.26 if j == 4 else 0.16 if j % 2 == 0 else 0.04)))
        pts.append((cx + hr * 0.6, y + hr * 0.08))
        tc = color(hat_c) if hat_c else (225, 230, 240, 255)
        d.polygon(pts, fill=tc, outline=INK)
        for j in range(3):
            gx = cx - hr * 0.3 + j * hr * 0.3
            d.ellipse([gx - 5 * S, y - 8 * S, gx + 5 * S, y + 2 * S], fill=(140, 190, 240, 255))
    elif hat == "military_cap":  # peaked service cap
        d.rounded_rectangle([cx - hr * 0.88, hy0 + hr * 0.08, cx + hr * 0.88, hy0 + hr * 0.38], radius=6 * S, fill=shade(hc, 0.75), outline=INK, width=ow // 2 + 2)
        d.ellipse([cx - hr * 1.05, hy0 - hr * 0.3, cx + hr * 1.05, hy0 + hr * 0.18], fill=hc, outline=INK, width=ow)
        d.polygon([(cx - hr * 0.1, hy0 + hr * 0.36), (cx + hr * 1.12, hy0 + hr * 0.4), (cx + hr * 0.9, hy0 + hr * 0.56), (cx - hr * 0.05, hy0 + hr * 0.5)], fill=(40, 34, 30, 255), outline=INK)
        d.ellipse([cx - hr * 0.1, hy0 + hr * 0.1, cx + hr * 0.1, hy0 + hr * 0.32], fill=GOLD, outline=INK, width=2 * S)
    elif hat == "side_cap":  # garrison cap
        d.polygon([(cx - hr * 0.75, hy0 + hr * 0.25), (cx + hr * 0.6, hy0 + hr * 0.12), (cx + hr * 0.45, hy0 - hr * 0.15), (cx - hr * 0.6, hy0 - hr * 0.05)], fill=hc, outline=INK)
    elif hat == "headscarf":  # silk scarf over the hair, framing the face, knotted under the chin
        d.chord([hx0 - 12 * S, hy0 - 12 * S, hx1 + 12 * S, head_cy + hr * 0.75], 180, 360, fill=hc, outline=INK, width=ow)
        for side in (-1, 1):
            xo = hx0 - 12 * S if side == -1 else hx1 + 12 * S
            xi = xo + side * -hr * 0.24
            d.polygon([(xo, head_cy - hr * 0.3), (xi, head_cy - hr * 0.3), (xi, head_cy + hr * 0.55), (cx + side * hr * 0.12, hy1 + hr * 0.08), (xo, head_cy + hr * 0.55)],
                      fill=hc, outline=INK)
        d.chord([hx0 + hr * 0.05, hy0 + hr * 0.12, hx1 - hr * 0.05, head_cy - hr * 0.2], 180, 360, fill=hair)  # fringe
        d.polygon([(cx - hr * 0.05, hy1 + hr * 0.02), (cx + hr * 0.3, hy1 + hr * 0.08), (cx + hr * 0.18, hy1 + hr * 0.42), (cx - hr * 0.2, hy1 + hr * 0.34)], fill=shade(hc, 0.85), outline=INK)
        d.ellipse([cx - hr * 0.08, hy1 - hr * 0.02, cx + hr * 0.12, hy1 + hr * 0.16], fill=shade(hc, 0.75), outline=INK, width=2 * S)
        pc = color(lk.get("hat_pattern") or "#FFFFFF")
        for j in range(9):
            a = math.radians(200 + 140 * j / 8)
            px, py = cx + hr * 0.92 * math.cos(a), head_cy - hr * 0.05 + hr * 0.92 * math.sin(a)
            d.ellipse([px - 6 * S, py - 6 * S, px + 6 * S, py + 6 * S], fill=pc)
    elif hat == "fedora":
        d.ellipse([cx - hr * 1.35, hy0 + hr * 0.12, cx + hr * 1.35, hy0 + hr * 0.42], fill=hc, outline=INK, width=ow)
        d.rounded_rectangle([cx - hr * 0.78, hy0 - hr * 0.45, cx + hr * 0.78, hy0 + hr * 0.3], radius=hr * 0.3, fill=hc, outline=INK, width=ow)
        d.line([(cx - hr * 0.2, hy0 - hr * 0.42), (cx, hy0 - hr * 0.25), (cx + hr * 0.2, hy0 - hr * 0.42)], fill=INK, width=4 * S)
        d.rectangle([cx - hr * 0.77, hy0 + hr * 0.08, cx + hr * 0.77, hy0 + hr * 0.24], fill=(30, 28, 32, 255))
    elif hat == "kabalak":
        _kabalak(d, cx, hy0, hr, S, ow, color(hat_c) if hat_c else color("#A79A6A"))
    elif hat == "fez":
        fc = color(hat_c) if hat_c else color("#B3262B")
        fz = [(cx - hr * 0.86, hy0 + hr * 0.36), (cx - hr * 0.64, hy0 - hr * 0.6), (cx + hr * 0.64, hy0 - hr * 0.6), (cx + hr * 0.86, hy0 + hr * 0.36), (cx, hy0 + hr * 0.28)]
        d.polygon(fz, fill=fc)
        d.line(fz + fz[:2], fill=INK, width=ow, joint="curve")
        d.ellipse([cx - hr * 0.64, hy0 - hr * 0.7, cx + hr * 0.64, hy0 - hr * 0.5], fill=shade(fc, 1.15), outline=INK, width=ow // 2 + 2)
        d.line([(cx, hy0 - hr * 0.6), (cx + hr * 0.62, hy0 - hr * 0.5), (cx + hr * 0.8, hy0 - hr * 0.05)], fill=INK, width=6 * S, joint="curve")
        d.polygon([(cx + hr * 0.8, hy0 - hr * 0.12), (cx + hr * 0.68, hy0 + hr * 0.2), (cx + hr * 0.94, hy0 + hr * 0.18)], fill=INK)
    elif hat == "kalpak":  # Ottoman officer's lambskin kalpak (1909-1913): tapered, flat cloth top with gold braid, crescent badge
        fc = color(hat_c) if hat_c else color("#4A3A30")
        kp = [(cx - hr * 0.98, hy0 + hr * 0.36), (cx - hr * 0.74, hy0 - hr * 0.72), (cx + hr * 0.74, hy0 - hr * 0.72), (cx + hr * 0.98, hy0 + hr * 0.36), (cx, hy0 + hr * 0.29)]
        d.polygon(kp, fill=fc)
        for j in range(30):
            v = (j * 0.37 + 0.1) % 1
            fx_, fy_ = cx + hr * (0.68 + 0.18 * v) * (2 * ((j * 0.618) % 1) - 1), hy0 + hr * (-0.52 + 0.74 * v)
            d.arc([fx_ - hr * 0.08, fy_ - hr * 0.06, fx_ + hr * 0.08, fy_ + hr * 0.06], 190 if j % 2 else 20, 380 if j % 2 else 200, fill=shade(fc, 1.6), width=3 * S)
        d.line(kp + kp[:2], fill=INK, width=ow, joint="curve")
        d.ellipse([cx - hr * 0.74, hy0 - hr * 0.84, cx + hr * 0.74, hy0 - hr * 0.6], fill=color("#B3262B"), outline=INK, width=ow // 2 + 2)
        d.line([(cx - hr * 0.6, hy0 - hr * 0.72), (cx + hr * 0.6, hy0 - hr * 0.72)], fill=GOLD, width=4 * S)
        d.ellipse([cx - hr * 0.2, hy0 - hr * 0.34, cx + hr * 0.2, hy0 + hr * 0.06], fill=GOLD, outline=INK, width=3 * S)
        d.ellipse([cx - hr * 0.08, hy0 - hr * 0.26, cx + hr * 0.18, hy0 - hr * 0.02], fill=fc)
    elif hat == "aviator":  # 1919 leather flying helmet with goggles pushed up
        lc = color(hat_c) if hat_c else color("#7A4B2C")
        for side in (-1, 1):
            xo = cx + side * hr * 0.98
            fl = [(xo + side * hr * 0.04, hy0 + hr * 0.3), (cx + side * hr * 0.74, hy0 + hr * 0.4), (cx + side * hr * 0.8, head_cy + hr * 0.4), (xo + side * hr * 0.02, head_cy + hr * 0.34)]
            d.polygon(fl, fill=lc)
            d.line(fl + [fl[0]], fill=INK, width=ow // 2 + 2, joint="curve")
        d.chord([cx - hr * 1.03, hy0 - hr * 0.2, cx + hr * 1.03, hy0 + hr * 1.06], 180, 360, fill=lc, outline=INK, width=ow)
        d.line([(cx, hy0 - hr * 0.18), (cx, hy0 + hr * 0.38)], fill=shade(lc, 0.65), width=4 * S)
        d.line([(cx - hr * 0.98, hy0 + hr * 0.24), (cx + hr * 0.98, hy0 + hr * 0.24)], fill=INK, width=int(hr * 0.14))
        for side in (-1, 1):
            gx = cx + side * hr * 0.36
            d.ellipse([gx - hr * 0.31, hy0 - hr * 0.04, gx + hr * 0.31, hy0 + hr * 0.46], fill=GOLD, outline=INK, width=ow // 2 + 2)
            d.ellipse([gx - hr * 0.21, hy0 + hr * 0.05, gx + hr * 0.21, hy0 + hr * 0.37], fill=(176, 216, 232, 255), outline=INK, width=3 * S)
            d.line([(gx - hr * 0.1, hy0 + hr * 0.26), (gx + hr * 0.04, hy0 + hr * 0.11)], fill=WHITE, width=5 * S)
    elif hat == "top_hat":
        d.ellipse([cx - hr * 1.15, hy0 + hr * 0.12, cx + hr * 1.15, hy0 + hr * 0.38], fill=hc, outline=INK, width=ow)
        d.rectangle([cx - hr * 0.62, hy0 - hr * 0.9, cx + hr * 0.62, hy0 + hr * 0.26], fill=hc, outline=INK, width=ow)
        d.rectangle([cx - hr * 0.62, hy0 + hr * 0.02, cx + hr * 0.62, hy0 + hr * 0.18], fill=(150, 30, 40, 255))
    elif hat == "ladies_hat":  # matching day hat with a small brim and a flower (Queen's later-life style)
        d.ellipse([cx - hr * 1.12, hy0 + hr * 0.05, cx + hr * 1.12, hy0 + hr * 0.32], fill=hc, outline=INK, width=ow)
        d.rounded_rectangle([cx - hr * 0.7, hy0 - hr * 0.5, cx + hr * 0.7, hy0 + hr * 0.22], radius=hr * 0.35, fill=hc, outline=INK, width=ow)
        d.rectangle([cx - hr * 0.69, hy0 + hr * 0.02, cx + hr * 0.69, hy0 + hr * 0.14], fill=shade(hc, 0.75))
        fx_, fy_ = cx + hr * 0.5, hy0 - hr * 0.02
        for j in range(5):
            a = math.radians(j * 72)
            d.ellipse([fx_ + hr * 0.12 * math.cos(a) - hr * 0.09, fy_ + hr * 0.12 * math.sin(a) - hr * 0.09,
                       fx_ + hr * 0.12 * math.cos(a) + hr * 0.09, fy_ + hr * 0.12 * math.sin(a) + hr * 0.09], fill=shade(hc, 1.35), outline=INK, width=2 * S)
        d.ellipse([fx_ - hr * 0.06, fy_ - hr * 0.06, fx_ + hr * 0.06, fy_ + hr * 0.06], fill=GOLD)
    elif hat == "bicorne":  # Napoleonic black half-moon hat worn sideways, tricolour cockade
        bc = color(hat_c) if hat_c else (28, 26, 30, 255)
        base = hy0 + hr * 0.52  # sits low on the head, over the forehead hair
        d.chord([cx - hr * 1.5, hy0 - hr * 0.45, cx + hr * 1.5, base + hr * 0.95], 180, 360, fill=bc, outline=INK, width=ow)
        d.chord([cx - hr * 0.95, base - hr * 0.22, cx + hr * 0.95, base + hr * 0.12], 180, 360, fill=shade(bc, 0.7))
        d.arc([cx - hr * 1.36, hy0 - hr * 0.32, cx + hr * 1.36, base + hr * 0.8], 195, 345, fill=GOLD, width=int(3 * S))
        kx, ky = cx + hr * 0.55, hy0 + hr * 0.02
        for rr, cc in ((0.2, (40, 70, 170, 255)), (0.13, (255, 255, 255, 255)), (0.06, (200, 30, 40, 255))):
            d.ellipse([kx - hr * rr, ky - hr * rr, kx + hr * rr, ky + hr * rr], fill=cc, outline=INK, width=2 * S)
    elif hat in ("uraeus", "nemes", "isis_crown", "diadem"):
        if hat == "nemes":  # pharaoh's striped headcloth: tight over the brow, flaring lappets down to the shoulders
            nc = color(hat_c) if hat_c else (46, 79, 168, 255)
            d.chord([hx0 - 8 * S, hy0 - hr * 0.12, hx1 + 8 * S, head_cy + hr * 0.25], 180, 360, fill=GOLD, outline=INK, width=ow)
            for k in range(1, 7):  # stripes over the crown
                x = hx0 + (hx1 - hx0) * k / 7
                d.line([(x, hy0 + hr * 0.02 + abs(k - 3.5) * hr * 0.06), (x, head_cy - hr * 0.38)], fill=nc, width=int(hr * 0.09))
            for side in (-1, 1):
                xo = hx0 - 8 * S if side == -1 else hx1 + 8 * S
                lap = [(xo, head_cy - hr * 0.4), (xo + side * -hr * 0.22, head_cy - hr * 0.4), (xo + side * -hr * 0.12, hy1 + hr * 0.55),
                       (xo + side * hr * 0.32, hy1 + hr * 0.62), (xo + side * hr * 0.18, head_cy - hr * 0.1)]
                d.polygon(lap, fill=GOLD, outline=INK)
                d.line(lap + [lap[0]], fill=INK, width=ow // 2 + 1)
                for k in range(5):
                    y = head_cy - hr * 0.25 + k * (hy1 + hr * 0.55 - head_cy) / 5
                    d.line([(xo + side * -hr * 0.18, y), (xo + side * hr * 0.26, y + hr * 0.05)], fill=nc, width=int(hr * 0.08))
            d.rectangle([hx0 - 2 * S, head_cy - hr * 0.42, hx1 + 2 * S, head_cy - hr * 0.32], fill=GOLD, outline=INK, width=2 * S)
        elif hat == "diadem":  # Hellenistic royal diadem: plain white ribbon band, two tails hanging behind
            dc = color(hat_c) if hat_c else (250, 248, 240, 255)
            y = hy0 + hr * 0.3
            d.arc([hx0 - 6 * S, y - hr * 0.1, hx1 + 6 * S, y + hr * 0.9], 190, 350, fill=INK, width=int(hr * 0.16))
            d.arc([hx0 - 6 * S, y - hr * 0.1, hx1 + 6 * S, y + hr * 0.9], 192, 348, fill=dc, width=int(hr * 0.1))
            for k in (0, 1):
                tx0 = hx0 + hr * 0.05
                d.polygon([(tx0, y + hr * 0.12), (tx0 - hr * (0.22 + 0.14 * k), y + hr * (0.9 + 0.2 * k)), (tx0 - hr * (0.08 + 0.14 * k), y + hr * (0.95 + 0.2 * k)), (tx0 + hr * 0.1, y + hr * 0.2)],
                          fill=dc, outline=INK)
        if hat == "isis_crown":  # Isis: cow horns cradling a red sun disk on a gold base (Cleopatra as the "New Isis")
            top = hy0 + hr * 0.02
            d.rounded_rectangle([cx - hr * 0.42, top - hr * 0.22, cx + hr * 0.42, top + hr * 0.08], radius=5 * S, fill=GOLD, outline=INK, width=ow // 2 + 1)
            dr = hr * 0.42
            dcy = top - hr * 0.22 - dr * 0.95
            for side in (-1, 1):
                pts_ = [(cx + side * hr * 0.25, top - hr * 0.18), (cx + side * hr * 0.75, dcy + dr * 0.2), (cx + side * hr * 0.62, dcy - dr * 1.05)]
                d.line(pts_, fill=INK, width=int(hr * 0.17), joint="curve")
                d.line(pts_, fill=(60, 52, 48, 255), width=int(hr * 0.1), joint="curve")
            d.ellipse([cx - dr, dcy - dr, cx + dr, dcy + dr], fill=(214, 52, 40, 255), outline=INK, width=ow)
            d.ellipse([cx - dr * 0.6, dcy - dr * 0.7, cx - dr * 0.1, dcy - dr * 0.25], fill=(240, 120, 90, 255))
        if hat in ("uraeus", "nemes", "isis_crown"):  # gold brow band with a rearing cobra at the front (royal uraeus)
            y = hy0 + hr * 0.28
            if hat == "uraeus":
                d.arc([hx0 - 6 * S, y - hr * 0.1, hx1 + 6 * S, y + hr * 0.9], 190, 350, fill=INK, width=int(hr * 0.16))
                d.arc([hx0 - 6 * S, y - hr * 0.1, hx1 + 6 * S, y + hr * 0.9], 192, 348, fill=GOLD, width=int(hr * 0.1))
            ux, uy = cx + hr * 0.12, (head_cy - hr * 0.42 if hat == "nemes" else y - hr * 0.08)
            hood = color(lk.get("uraeus_color") or "#2FA4A0")
            d.ellipse([ux - hr * 0.13, uy - hr * 0.42, ux + hr * 0.13, uy + hr * 0.02], fill=GOLD, outline=INK, width=3 * S)
            d.ellipse([ux - hr * 0.07, uy - hr * 0.34, ux + hr * 0.07, uy - hr * 0.06], fill=hood)
            d.ellipse([ux - hr * 0.07, uy - hr * 0.56, ux + hr * 0.07, uy - hr * 0.38], fill=GOLD, outline=INK, width=3 * S)
            d.ellipse([ux + hr * 0.01, uy - hr * 0.5, ux + hr * 0.04, uy - hr * 0.47], fill=(200, 30, 30, 255))
    elif hat == "laurel":  # golden laurel wreath (Roman-style coronation)
        lc = color(hat_c) if hat_c else GOLD
        for side in (-1, 1):
            for j in range(6):
                a = math.radians(200 + j * 14) if side == -1 else math.radians(340 - j * 14)
                px, py = cx + hr * 0.92 * math.cos(a), head_cy - hr * 0.1 + hr * 0.92 * math.sin(a)
                d.ellipse([px - hr * 0.16, py - hr * 0.08, px + hr * 0.16, py + hr * 0.08], fill=lc, outline=INK, width=2 * S)
    elif hat == "flat_cap":  # worker's peaked cap / kepka (Lenin 1917): soft crown leaning forward, band, short visor over the brow
        fc = color(hat_c) if hat_c else (52, 50, 56, 255)
        by0, by1 = hy0 + hr * 0.2, hy0 + hr * 0.44
        d.ellipse([cx - hr * 1.0, hy0 - hr * 0.18, cx + hr * 1.08, by0 + hr * 0.16], fill=fc, outline=INK, width=ow)
        d.rounded_rectangle([cx - hr * 0.92, by0, cx + hr * 0.92, by1], radius=6 * S, fill=shade(fc, 0.8), outline=INK, width=ow // 2 + 2)
        d.line([(cx - hr * 0.05, hy0 - hr * 0.16), (cx + hr * 0.2, by0)], fill=shade(fc, 0.7), width=3 * S)
        d.ellipse([cx - hr * 0.08, hy0 - hr * 0.22, cx + hr * 0.08, hy0 - hr * 0.1], fill=shade(fc, 0.7), outline=INK, width=2 * S)
        d.chord([cx - hr * 0.1, by1 - hr * 0.16, cx + hr * 1.12, by1 + hr * 0.18], 0, 180, fill=shade(fc, 0.55), outline=INK, width=ow // 2 + 2)
    elif hat == "fur_hat":  # round fur hat / papaq (winter, Siberian exile, Soviet leaders)
        fc = color(hat_c) if hat_c else (95, 70, 50, 255)
        d.rounded_rectangle([cx - hr * 0.98, hy0 - hr * 0.42, cx + hr * 0.98, hy0 + hr * 0.42], radius=hr * 0.3, fill=fc, outline=INK, width=ow)
        for j in range(14):
            fx_ = cx - hr * 0.85 + hr * 1.7 * ((j * 0.618) % 1)
            fy_ = hy0 - hr * 0.3 + hr * 0.6 * ((j * 0.37) % 1)
            d.arc([fx_ - hr * 0.1, fy_ - hr * 0.06, fx_ + hr * 0.1, fy_ + hr * 0.06], 200, 340, fill=shade(fc, 0.7), width=3 * S)
    elif hat == "papaq":  # tall shaggy sheepskin hat (Koroghlu, Caucasus)
        fc = color(hat_c) if hat_c else (52, 42, 38, 255)
        lit = shade(fc, 1.7) if sum(fc[:3]) < 300 else shade(fc, 0.78)
        rim = []
        ctl = [(-0.94, 0.42), (-1.06, 0.1), (-1.1, -0.3), (-0.98, -0.62), (-0.55, -0.8), (0.0, -0.84), (0.55, -0.8), (0.98, -0.62), (1.1, -0.3), (1.06, 0.1), (0.94, 0.42), (0.5, 0.34), (0.0, 0.3), (-0.5, 0.34)]
        for j, (u, v) in enumerate(ctl):  # woolly, bumpy outline
            u2, v2 = ctl[(j + 1) % len(ctl)]
            for q in (0.0, 0.5):
                bump = 0.05 if q else -0.01
                uu, vv = u + (u2 - u) * q, v + (v2 - v) * q
                n_ = math.hypot(uu, vv + 0.2) or 1
                rim.append((cx + hr * (uu + uu / n_ * bump), hy0 + hr * (vv + (vv + 0.2) / n_ * bump)))
        d.polygon(rim, fill=fc)
        d.line(rim + [rim[0], rim[1]], fill=INK, width=ow, joint="curve")
        for j in range(34):  # curls
            fx_ = cx + hr * 0.92 * (2 * ((j * 0.618) % 1) - 1)
            fy_ = hy0 + hr * (-0.68 + 0.94 * ((j * 0.37 + 0.13) % 1))
            d.arc([fx_ - hr * 0.09, fy_ - hr * 0.07, fx_ + hr * 0.09, fy_ + hr * 0.07], 190 if j % 2 else 20, 380 if j % 2 else 200, fill=lit, width=3 * S)
    elif hat == "khan_hat":  # Genghis Khan portrait hat: pale felt dome, thick turned-up fur brim, knob on top
        kc = color(hat_c) if hat_c else (238, 232, 218, 255)
        fur = (110, 78, 52, 255)
        d.ellipse([cx - hr * 0.86, hy0 - hr * 0.62, cx + hr * 0.86, hy0 + hr * 0.45], fill=kc, outline=INK, width=ow)
        for k in range(3):
            d.arc([cx - hr * (0.7 - 0.2 * k), hy0 - hr * 0.55, cx + hr * (0.7 - 0.2 * k), hy0 + hr * 0.4], 200, 340, fill=shade(kc, 0.85), width=3 * S)
        d.rounded_rectangle([cx - hr * 1.02, hy0 + hr * 0.08, cx + hr * 1.02, hy0 + hr * 0.46], radius=hr * 0.18, fill=fur, outline=INK, width=ow)
        for j in range(16):
            fx_ = cx - hr * 0.92 + hr * 1.84 * ((j * 0.618) % 1)
            fy_ = hy0 + hr * 0.14 + hr * 0.26 * ((j * 0.37) % 1)
            d.arc([fx_ - hr * 0.09, fy_ - hr * 0.05, fx_ + hr * 0.09, fy_ + hr * 0.05], 200, 340, fill=shade(fur, 0.65), width=3 * S)
        d.ellipse([cx - hr * 0.1, hy0 - hr * 0.8, cx + hr * 0.1, hy0 - hr * 0.58], fill=(200, 40, 45, 255), outline=INK, width=2 * S)
    elif hat in ("coif", "nasal_helm"):  # crusader knight: mail hood around the face; nasal_helm = the same under a conical steel helmet
        ml_ = (154, 163, 176, 255)
        outer = [(cx + hr * 1.12 * math.cos(math.radians(a)), head_cy - hr * 0.02 + hr * 1.1 * math.sin(math.radians(a))) for a in range(150, 391, 8)]
        outer += [(cx + hr * 0.95, hy1 + hr * 0.2), (cx, hy1 + hr * 0.34), (cx - hr * 0.95, hy1 + hr * 0.2)]
        inner = [(cx + hr * 0.04 + hr * 0.82 * math.cos(math.radians(a)), head_cy + hr * 0.12 + hr * 0.8 * math.sin(math.radians(a))) for a in range(0, 361, 10)]
        lay = Image.new("L", im.size, 0)
        ld = ImageDraw.Draw(lay)
        ld.polygon(outer, fill=255)
        ld.polygon(inner, fill=0)
        mail = Image.new("RGBA", im.size, ml_)
        md_ = ImageDraw.Draw(mail)
        yy, k = int(hy0 - hr * 0.3), 0
        while yy < hy1 + hr * 0.5:
            xx = cx - hr * 1.3 + (k % 2) * hr * 0.08
            while xx < cx + hr * 1.3:
                md_.arc([xx - hr * 0.08, yy - hr * 0.07, xx + hr * 0.08, yy + hr * 0.07], 0, 180, fill=shade(ml_, 0.7), width=3 * S)
                xx += hr * 0.16
            yy += int(hr * 0.12)
            k += 1
        im.paste(mail, (0, 0), lay)
        d.line(outer + outer[:2], fill=INK, width=ow, joint="curve")
        d.line(inner + inner[:2], fill=INK, width=ow // 2 + 2, joint="curve")
        if hat == "nasal_helm":
            mc = color(hat_c) if hat_c else (196, 204, 214, 255)
            dome = [(cx - hr * 1.0, hy0 + hr * 0.44), (cx - hr * 0.86, hy0 - hr * 0.02), (cx - hr * 0.45, hy0 - hr * 0.42), (cx, hy0 - hr * 0.66), (cx + hr * 0.45, hy0 - hr * 0.42), (cx + hr * 0.86, hy0 - hr * 0.02), (cx + hr * 1.0, hy0 + hr * 0.44)]
            d.polygon(dome, fill=mc)
            d.line(dome + [dome[0]], fill=INK, width=ow, joint="curve")
            d.line([(cx - hr * 0.55, hy0 - hr * 0.1), (cx - hr * 0.3, hy0 - hr * 0.36)], fill=WHITE, width=7 * S)
            d.rounded_rectangle([cx - hr * 1.03, hy0 + hr * 0.34, cx + hr * 1.03, hy0 + hr * 0.52], radius=5 * S, fill=GOLD if isinstance(lk.get("hat"), dict) and lk["hat"].get("gold") else shade(mc, 0.8), outline=INK, width=ow // 2 + 2)
            d.rounded_rectangle([cx + hr * 0.0, hy0 + hr * 0.44, cx + hr * 0.13, ny + hr * 0.02], radius=4 * S, fill=mc, outline=INK, width=ow // 2 + 1)
        elif isinstance(lk.get("hat"), dict) and lk["hat"].get("crown"):
            _open_crown(d, cx, hy0 + hr * 0.02, hr, S, ow)
    elif hat == "open_crown":  # simple medieval gold crown with points
        _open_crown(d, cx, hy0 + hr * 0.06, hr, S, ow)
    elif hat == "mongol_helmet":  # steel dome helmet with a spike, plume and hanging leather neck flaps
        mc = color(hat_c) if hat_c else (150, 156, 166, 255)
        flap = (120, 80, 50, 255)
        for side in (-1, 1):
            xo = cx + side * hr * 1.0
            d.polygon([(xo, hy0 + hr * 0.25), (cx + side * hr * 0.7, hy0 + hr * 0.25), (cx + side * hr * 0.78, head_cy + hr * 0.55), (xo + side * hr * 0.08, head_cy + hr * 0.5)],
                      fill=flap, outline=INK)
            for k in range(3):
                yy = hy0 + hr * 0.45 + k * hr * 0.3
                d.line([(cx + side * hr * 0.74, yy), (xo + side * hr * 0.04, yy)], fill=shade(flap, 0.7), width=3 * S)
        d.chord([cx - hr * 0.98, hy0 - hr * 0.5, cx + hr * 0.98, hy0 + hr * 0.75], 180, 360, fill=mc, outline=INK, width=ow)
        d.line([(cx - hr * 0.5, hy0 - hr * 0.25), (cx - hr * 0.2, hy0 - hr * 0.42)], fill=shade(mc, 1.3), width=5 * S)
        d.rounded_rectangle([cx - hr * 1.02, hy0 + hr * 0.14, cx + hr * 1.02, hy0 + hr * 0.32], radius=5 * S, fill=GOLD, outline=INK, width=ow // 2 + 2)
        d.polygon([(cx - hr * 0.08, hy0 - hr * 0.48), (cx + hr * 0.08, hy0 - hr * 0.48), (cx, hy0 - hr * 0.85)], fill=mc, outline=INK)
        d.ellipse([cx - hr * 0.1, hy0 - hr * 0.55, cx + hr * 0.1, hy0 - hr * 0.42], fill=GOLD, outline=INK, width=2 * S)
        for k in range(5):  # red horsehair plume
            d.line([(cx, hy0 - hr * 0.82), (cx + hr * (0.1 + 0.06 * k), hy0 - hr * (0.62 - 0.05 * k))], fill=(200, 40, 45, 255), width=4 * S)
    elif hat == "homburg":  # stiff felt hat with a single dent down the crown, curled brim, ribbon band (Churchill, 1930s-40s)
        hc_ = color(hat_c) if hat_c else (40, 40, 46, 255)
        d.ellipse([cx - hr * 1.3, hy0 + hr * 0.1, cx + hr * 1.3, hy0 + hr * 0.42], fill=hc_, outline=INK, width=ow)
        d.arc([cx - hr * 1.3, hy0 + hr * 0.06, cx + hr * 1.3, hy0 + hr * 0.36], 160, 380, fill=shade(hc_, 1.5), width=3 * S)
        d.rounded_rectangle([cx - hr * 0.78, hy0 - hr * 0.5, cx + hr * 0.78, hy0 + hr * 0.3], radius=hr * 0.26, fill=hc_, outline=INK, width=ow)
        d.line([(cx, hy0 - hr * 0.48), (cx, hy0 - hr * 0.1)], fill=INK, width=4 * S)
        d.rectangle([cx - hr * 0.77, hy0 + hr * 0.06, cx + hr * 0.77, hy0 + hr * 0.22], fill=shade(hc_, 0.55))
    elif hat == "bowler":  # round-domed hard felt hat with a narrow curled brim
        hc_ = color(hat_c) if hat_c else (32, 30, 34, 255)
        d.ellipse([cx - hr * 1.18, hy0 + hr * 0.12, cx + hr * 1.18, hy0 + hr * 0.38], fill=hc_, outline=INK, width=ow)
        d.chord([cx - hr * 0.82, hy0 - hr * 0.62, cx + hr * 0.82, hy0 + hr * 0.62], 180, 360, fill=hc_, outline=INK, width=ow)
        d.rectangle([cx - hr * 0.8, hy0 + hr * 0.02, cx + hr * 0.8, hy0 + hr * 0.16], fill=shade(hc_, 0.55))
        d.arc([cx - hr * 0.5, hy0 - hr * 0.5, cx + hr * 0.1, hy0 + hr * 0.1], 200, 260, fill=shade(hc_, 1.8), width=4 * S)
    elif hat == "pillbox":  # small round hussar/army pillbox cap worn tilted, gold band
        pc_ = color(hat_c) if hat_c else (30, 40, 80, 255)
        d.rounded_rectangle([cx - hr * 0.25, hy0 - hr * 0.28, cx + hr * 0.6, hy0 + hr * 0.12], radius=6 * S, fill=pc_, outline=INK, width=ow)
        d.rectangle([cx - hr * 0.24, hy0 - hr * 0.02, cx + hr * 0.59, hy0 + hr * 0.06], fill=GOLD)
    elif hat == "beret":
        if isinstance(lk.get("hat"), dict) and lk["hat"].get("star"):  # guerrilla beret: soft crown falling to one side, band, metal star (Che Guevara)
            ctl = [(0.9, 0.62), (0.99, 0.42), (0.86, 0.1), (0.42, -0.14), (-0.2, -0.24), (-0.85, -0.16), (-1.26, 0.1), (-1.24, 0.36), (-0.95, 0.5), (-0.8, 0.6)]
            crown = []
            for j in range(1, len(ctl) - 2):  # smooth (Catmull-Rom) felt outline
                p0_, p1_, p2_, p3_ = ctl[j - 1:j + 3]
                for q in (0, 0.2, 0.4, 0.6, 0.8, 1.0):
                    crown.append(tuple(o_ + hr * 0.5 * (2 * p1_[i] + (p2_[i] - p0_[i]) * q + (2 * p0_[i] - 5 * p1_[i] + 4 * p2_[i] - p3_[i]) * q * q + (3 * p1_[i] - p0_[i] - 3 * p2_[i] + p3_[i]) * q ** 3)
                                       for i, o_ in enumerate((cx, hy0))))
            d.polygon(crown, fill=hc)
            d.line(crown, fill=INK, width=ow, joint="curve")
            band = [(cx - hr * 0.97 + j * hr * 0.196, hy0 + hr * (0.52 - 0.13 * math.sin(math.pi * j / 10))) for j in range(11)]
            d.line(band, fill=INK, width=int(hr * 0.17), joint="curve")
            d.line(band, fill=shade(hc, 0.62), width=int(hr * 0.1), joint="curve")
            sx_, sy_ = cx + hr * 0.12, hy0 + hr * 0.12
            star = [(sx_ + hr * (0.19 if j % 2 == 0 else 0.08) * math.sin(math.pi * j / 5), sy_ - hr * (0.19 if j % 2 == 0 else 0.08) * math.cos(math.pi * j / 5)) for j in range(10)]
            d.polygon(star, fill=GOLD)
            d.line(star + [star[0]], fill=INK, width=3 * S, joint="curve")
        else:
            d.ellipse([cx - hr * 1.0, hy0 - hr * 0.25, cx + hr * 0.9, hy0 + hr * 0.3], fill=hc, outline=INK, width=ow)
    elif hat == "qizilbash_taj":
        ho = lk["hat"] if isinstance(lk.get("hat"), dict) else {}
        _qizilbash_taj(d, cx, hy0, hr, S, ow, color(ho.get("color") or "#D3242B"), color(ho.get("cloth") or "#FBF7EC"), color(ho["plume"]) if ho.get("plume") else None, bool(ho.get("jewel")))
    elif hat == "turban":
        d.ellipse([cx - hr * 1.0, hy0 - hr * 0.45, cx + hr * 1.0, hy0 + hr * 0.5], fill=hc, outline=INK, width=ow)
        for k in range(3):
            d.arc([cx - hr * 0.9, hy0 - hr * 0.35 + k * hr * 0.2, cx + hr * 0.9, hy0 + hr * 0.25 + k * hr * 0.2], 200, 340, fill=shade(hc, 0.75), width=3 * S)
        if isinstance(lk.get("hat"), dict) and lk["hat"].get("plume"):  # pasha's / sultan's jewelled aigrette
            fe = [(cx, hy0 - hr * 0.1), (cx - hr * 0.16, hy0 - hr * 0.6), (cx + hr * 0.12, hy0 - hr * 0.98), (cx + hr * 0.24, hy0 - hr * 0.55)]
            d.polygon(fe, fill=color(lk["hat"]["plume"]) if isinstance(lk["hat"]["plume"], str) else (200, 50, 46, 255))
            d.line(fe + [fe[0]], fill=INK, width=3 * S, joint="curve")
            d.ellipse([cx - hr * 0.15, hy0 - hr * 0.16, cx + hr * 0.15, hy0 + hr * 0.14], fill=GOLD, outline=INK, width=3 * S)
            d.ellipse([cx - hr * 0.07, hy0 - hr * 0.08, cx + hr * 0.07, hy0 + hr * 0.06], fill=(40, 150, 110, 255))

    if facing == "left":
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        d = ImageDraw.Draw(im)
        num_xy = (im.width - num_xy[0], num_xy[1])
    num = lk["shirt"].get("number") if not ost else None
    if num is not None:
        f = font("display", int(torso_w * 0.42))
        d.text(num_xy, str(num), font=f, fill=trim, anchor="mm", stroke_width=2 * S, stroke_fill=INK)
    if lk.get("riding"):  # sitting on a horse: nothing below the thighs (the horse prop is drawn in front)
        im.paste((0, 0, 0, 0), (0, int(hip_y + leg_len * 0.5), im.width, im.height))
    out = downsample(im)
    return out.crop(out.getbbox())
