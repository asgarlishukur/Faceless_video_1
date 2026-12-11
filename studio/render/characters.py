"""Code-drawn 2D characters ("rig" = look parameters).

A character's look is fixed in the episode cast, so every frame of every scene
draws the same person. Sprites are cached per (look, pose, expression, mouth, blink).
An `asset` PNG (e.g. from an image generator) can replace the drawn body later.
"""
from __future__ import annotations

import hashlib
import json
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


def _draw_person(lk: dict, pose: str, expression: str, mouth: int, blink: bool, facing: str = "right", look_dir: int = 0) -> Image.Image:
    Hpx, head_ratio = AGE.get(lk["age"], AGE["adult"])
    S = SS
    Ht = Hpx * S
    Wd = int(Ht * 0.75)
    im, d = new_layer(Wd, Ht + 20 * S)
    cx = Wd / 2
    ow = 6 * S if lk["age"] != "kid" else 5 * S
    skin = color(lk["skin"])
    head_d = Ht * head_ratio
    body_d = Ht * BODY.get(lk["age"], 0.25)
    head_cy = head_d * 0.55 + 6 * S
    neck_y = head_cy + head_d * 0.42
    torso_top = neck_y + 4 * S
    leg_len = Ht * (0.36 if lk["age"] != "kid" else 0.30)
    hip_y = Ht - leg_len - 8 * S
    torso_w = body_d * (0.98 if lk["age"] != "kid" else 0.9)
    shirt = color(lk["shirt"]["color"])
    trim = color(lk["shirt"]["trim"])
    pants = color(lk["pants"]["color"])
    limb = torso_w * 0.24

    # ---- legs
    leg_dx = torso_w * 0.22
    foot_y = Ht - 2 * S
    kick = pose == "kick"
    for side in (-1, 1):
        x = cx + side * leg_dx
        end = (x + (side * 0.0) + (60 * S if kick and side == 1 else 0), foot_y - (60 * S if kick and side == 1 else 0))
        thick_line(d, [(x, hip_y), end], limb * 1.05, skin, INK, ow)
        sock_top = (x + (end[0] - x) * 0.62, hip_y + (end[1] - hip_y) * 0.62)
        thick_line(d, [sock_top, (end[0], end[1] - limb * 0.45)], limb * 1.12, color(lk["socks"]), INK, ow)
        sw = limb * 1.9
        fx = end[0] + 8 * S
        d.rounded_rectangle([fx - sw * 0.6, end[1] - limb * 0.75, fx + sw * 0.55, end[1] + limb * 0.15], radius=limb * 0.4,
                            fill=color(lk["shoes"]), outline=INK, width=ow)

    # ---- shorts / trousers
    pants_bottom = hip_y + (leg_len * (0.30 if lk["pants"]["style"] == "shorts" else 0.82))
    if lk["pants"]["style"] == "trousers":
        for side in (-1, 1):
            x = cx + side * leg_dx
            thick_line(d, [(x, hip_y - 10 * S), (x, pants_bottom)], limb * 1.35, pants, INK, ow)
    d.rounded_rectangle([cx - torso_w * 0.48, hip_y - 26 * S, cx + torso_w * 0.48,
                         hip_y + (leg_len * 0.30 if lk["pants"]["style"] == "shorts" else 18 * S)],
                        radius=12 * S, fill=pants, outline=INK, width=ow)

    # ---- arms (behind torso for down pose: draw after torso for visibility)
    sh_y = torso_top + 18 * S
    arm_len = Ht * 0.24

    def arm(side: int, front: bool):
        sx = cx + side * torso_w * 0.47
        if pose == "cheer":
            pts = [(sx, sh_y), (sx + side * arm_len * 0.35, sh_y - arm_len * 0.55), (sx + side * arm_len * 0.45, sh_y - arm_len * 0.95)]
        elif pose == "wave" and side == 1:
            pts = [(sx, sh_y), (sx + arm_len * 0.55, sh_y - arm_len * 0.15), (sx + arm_len * 0.65, sh_y - arm_len * 0.75)]
        elif pose == "talk_a" and side == 1:  # one open hand up, explaining
            pts = [(sx, sh_y), (sx + arm_len * 0.42, sh_y + arm_len * 0.32), (sx + arm_len * 0.62, sh_y - arm_len * 0.12)]
        elif pose == "talk_b":  # both hands out, palms up
            pts = [(sx, sh_y), (sx + side * arm_len * 0.4, sh_y + arm_len * 0.45), (sx + side * arm_len * 0.78, sh_y + arm_len * 0.3)]
        elif pose == "talk_c" and side == -1:  # hand on chest
            pts = [(sx, sh_y), (sx - arm_len * 0.05, sh_y + arm_len * 0.55), (cx + torso_w * 0.05, sh_y + arm_len * 0.35)]
        elif pose == "point" and side == 1:
            pts = [(sx, sh_y), (sx + arm_len * 0.6, sh_y + arm_len * 0.05), (sx + arm_len * 1.05, sh_y - arm_len * 0.05)]
        else:
            pts = [(sx, sh_y), (sx + side * arm_len * 0.16, sh_y + arm_len * 0.5), (sx + side * arm_len * 0.12, sh_y + arm_len * 0.95)]
        thick_line(d, pts, limb * 0.95, skin, INK, ow)
        # sleeve
        sl = [(sx, sh_y), (pts[0][0] + (pts[1][0] - pts[0][0]) * 0.45, pts[0][1] + (pts[1][1] - pts[0][1]) * 0.45)]
        if lk["shirt"]["style"] == "longsleeve":
            sl = pts[:2] + [(pts[1][0] + (pts[2][0] - pts[1][0]) * 0.7, pts[1][1] + (pts[2][1] - pts[1][1]) * 0.7)]
        thick_line(d, sl, limb * 1.25, shirt, INK, ow)
        hx, hy = pts[-1]
        r = limb * 0.62
        d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=skin, outline=INK, width=ow)

    if pose != "talk_c":
        arm(-1, False)
    # ---- torso
    tw_top, tw_bot = torso_w * 0.5, torso_w * 0.46
    body = [(cx - tw_top, torso_top + 10 * S), (cx + tw_top, torso_top + 10 * S), (cx + tw_bot, hip_y + 4 * S), (cx - tw_bot, hip_y + 4 * S)]
    d.rounded_rectangle([cx - tw_top, torso_top, cx + tw_top, hip_y + 6 * S], radius=26 * S, fill=shirt, outline=INK, width=ow)
    stripes = lk["shirt"].get("stripes")
    if stripes:
        sc = color(stripes)
        n = 4
        for i in range(n):
            x0 = cx - tw_top + (2 * tw_top) * (i + 0.5) / n
            d.rectangle([x0 - 9 * S, torso_top + ow, x0 + 9 * S, hip_y + 6 * S - ow], fill=sc)
        d.rounded_rectangle([cx - tw_top, torso_top, cx + tw_top, hip_y + 6 * S], radius=26 * S, outline=INK, width=ow)
    # collar
    d.polygon([(cx - 26 * S, torso_top + 2 * S), (cx + 26 * S, torso_top + 2 * S), (cx, torso_top + 34 * S)], fill=trim, outline=INK)
    d.line([(cx - 26 * S, torso_top + 2 * S), (cx, torso_top + 34 * S), (cx + 26 * S, torso_top + 2 * S)], fill=INK, width=ow // 2 + 1)
    num_xy = (cx, (torso_top + hip_y) / 2 + 10 * S)
    arm(1, True)
    if pose == "talk_c":
        arm(-1, True)

    # ---- neck + head
    d.rectangle([cx - limb * 0.5, neck_y - 10 * S, cx + limb * 0.5, torso_top + 12 * S], fill=skin)
    hr = head_d / 2
    hx0, hy0, hx1, hy1 = cx - hr * 0.95, head_cy - hr, cx + hr * 0.95, head_cy + hr
    # ears
    for side in (-1, 1):
        ex = cx + side * hr * 0.92
        d.ellipse([ex - hr * 0.16, head_cy - hr * 0.05, ex + hr * 0.16, head_cy + hr * 0.3], fill=skin, outline=INK, width=ow)
    d.ellipse([hx0, hy0, hx1, hy1], fill=skin, outline=INK, width=ow)
    hair = color(lk["hair"]["color"])
    style = lk["hair"]["style"]
    if style == "short_curly":
        import math
        for i in range(13):
            a = math.radians(180 + i * 15)
            r = hr * 0.98
            px, py = cx + r * math.cos(a) * 0.95, head_cy - hr * 0.08 + r * math.sin(a) * 0.95
            rr = hr * 0.24
            d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=hair)
        d.chord([hx0 + 2, hy0 - hr * 0.08, hx1 - 2, head_cy + hr * 0.2], 180, 360, fill=hair)
    elif style == "close_crop":
        d.chord([hx0, hy0 - 2, hx1, head_cy + hr * 0.45], 180, 360, fill=hair)
    elif style == "side_part":
        d.chord([hx0 - 4, hy0 - hr * 0.1, hx1 + 4, head_cy + hr * 0.5], 180, 360, fill=hair)
        d.polygon([(cx - hr * 0.2, hy0 + hr * 0.05), (hx1, hy0 + hr * 0.3), (hx1, head_cy - hr * 0.05)], fill=hair)
    elif style == "bowl":  # 1980s shaggy mop with a jagged fringe (e.g. Jackie Chan)
        d.chord([hx0 - 8 * S, hy0 - hr * 0.12, hx1 + 8 * S, head_cy + hr * 0.1], 180, 360, fill=hair)
        for side in (-1, 1):  # shaggy sides over the ears, tapering to a point
            ox, ix = (hx0 - 8 * S, hx0 + hr * 0.2) if side == -1 else (hx1 + 8 * S, hx1 - hr * 0.2)
            d.polygon([(ox, head_cy - hr * 0.55), (ix, head_cy - hr * 0.55), (ix, head_cy - hr * 0.05),
                       ((ox + ix) / 2, head_cy + hr * 0.38), (ox, head_cy + hr * 0.12)], fill=hair)
        n = 7
        for i in range(n):  # fringe spikes down to the brows
            x0 = hx0 + hr * 0.1 + i * (hx1 - hx0 - hr * 0.2) / n
            x1 = x0 + (hx1 - hx0 - hr * 0.2) / n
            tip = head_cy - hr * (0.3 if i % 2 else 0.36)
            d.polygon([(x0 - hr * 0.03, head_cy - hr * 0.56), (x1 + hr * 0.03, head_cy - hr * 0.56), ((x0 + x1) / 2 + hr * 0.03, tip)], fill=hair)
    elif style == "bald":
        pass
    elif style == "long":
        d.chord([hx0 - 10 * S, hy0 - 6 * S, hx1 + 10 * S, head_cy + hr * 0.6], 180, 360, fill=hair)
        d.rectangle([hx0 - 10 * S, head_cy - 4, hx0 + hr * 0.2, head_cy + hr * 1.1], fill=hair)
        d.rectangle([hx1 - hr * 0.2, head_cy - 4, hx1 + 10 * S, head_cy + hr * 1.1], fill=hair)
    # head outline again over hair edge
    d.arc([hx0, hy0, hx1, hy1], 0, 360, fill=INK, width=ow)

    # ---- face (big readable eyes: white + pupil, expressive brows)
    ey = head_cy + hr * 0.06
    edx = hr * 0.36
    er = hr * 0.17
    for side in (-1, 1):
        ex = cx + side * edx + hr * 0.06
        if blink or expression == "happy" and mouth == 0:
            d.arc([ex - er, ey - er * 0.5, ex + er, ey + er * 0.9], 200, 340, fill=INK, width=int(ow * 1.1))
        else:
            rr = er * (1.18 if expression == "surprised" else 1.0)
            almond = lk.get("eyes") == "almond"  # East Asian heroes: narrower almond eyes with a lid line (respectful, not a slit)
            eh = 0.6 if almond else 1.0
            d.ellipse([ex - rr * (1.0 if almond else 0.85), ey - rr * eh, ex + rr * (1.0 if almond else 0.85), ey + rr * eh * (0.85 if almond else 1)],
                      fill=(255, 255, 255, 255), outline=INK, width=int(ow * 0.8))
            pr = rr * (0.42 if expression != "surprised" else 0.34) * (0.88 if almond else 1)
            px = ex + look_dir * rr * 0.38 + rr * 0.08
            py = ey + rr * (0.12 if expression == "sad" else 0.05)
            d.ellipse([px - pr, py - pr * 1.1, px + pr, py + pr * 1.1], fill=INK)
            d.ellipse([px - pr * 0.15, py - pr * 0.75, px + pr * 0.4, py - pr * 0.25], fill=(255, 255, 255, 255))
            if almond:  # heavier upper lid, outer corner slightly raised
                d.arc([ex - rr * 1.05, ey - rr * eh * 1.05, ex + rr * 1.05, ey + rr * eh * 1.2], 195, 345, fill=INK, width=int(ow * 1.3))
            if expression == "determined":  # upper lid
                d.chord([ex - rr * 0.9, ey - rr * 1.05, ex + rr * 0.9, ey + rr * 0.2], 180 + (20 if side == 1 else 0), 360 - (20 if side == -1 else 0), fill=skin, outline=INK, width=int(ow * 0.8))
        # brows
        by = ey - er * 1.55 - (hr * 0.06 if expression == "surprised" else 0)
        tilt = {"sad": 1, "determined": -1}.get(expression, 0) * side * hr * 0.07
        d.line([(ex - er * 1.0, by - tilt), (ex + er * 1.0, by + tilt)], fill=shade(hair, 0.9) if style != "bald" else INK, width=int(ow * 1.4))
    # cheeks
    for side in (-1, 1):
        chx = cx + side * hr * 0.55 + hr * 0.08
        d.ellipse([chx - hr * 0.12, ey + hr * 0.2, chx + hr * 0.12, ey + hr * 0.34], fill=(235, 120, 110, 90))
    # nose
    nx, ny = cx + hr * 0.14, ey + hr * 0.22
    if lk.get("nose") == "wide":  # broad nose: wider base with two nostril curves
        d.arc([nx - hr * 0.17, ny - hr * 0.02, nx - hr * 0.01, ny + hr * 0.12], 90, 270, fill=shade(skin, 0.55), width=int(ow * 0.8))
        d.arc([nx + hr * 0.01, ny - hr * 0.02, nx + hr * 0.17, ny + hr * 0.12], 270, 90, fill=shade(skin, 0.55), width=int(ow * 0.8))
        d.line([(nx - hr * 0.08, ny + hr * 0.12), (nx + hr * 0.08, ny + hr * 0.12)], fill=shade(skin, 0.55), width=int(ow * 0.7))
    else:
        d.arc([nx - hr * 0.1, ny - hr * 0.12, nx + hr * 0.1, ny + hr * 0.08], 300, 120, fill=shade(skin, 0.6), width=int(ow * 0.8))
    if lk.get("mustache"):
        d.chord([cx - hr * 0.3 + hr * 0.08, ny + hr * 0.02, cx + hr * 0.3 + hr * 0.08, ny + hr * 0.26], 180, 360, fill=hair)
    my = ey + hr * 0.52
    mx = cx + hr * 0.08
    mw = hr * 0.26
    red, tongue = (110, 28, 38, 255), (230, 100, 110, 255)
    if mouth == 3:  # round "o"
        d.ellipse([mx - mw * 0.45, my - hr * 0.06, mx + mw * 0.45, my + hr * 0.2], fill=red, outline=INK, width=int(ow * 0.8))
    elif mouth:
        mh = hr * (0.12 if mouth == 1 else 0.24)
        top = my - hr * 0.04
        d.chord([mx - mw, top - mh * 0.6, mx + mw, top + mh], 0, 180, fill=red, outline=INK, width=int(ow * 0.8))
        d.line([(mx - mw * 0.9, top + mh * 0.2 - mh * 0.0), (mx + mw * 0.9, top + mh * 0.2)], fill=red, width=1)
        d.rectangle([mx - mw * 0.7, top + mh * 0.18, mx + mw * 0.7, top + mh * 0.32], fill=(255, 255, 255, 255))  # teeth
        d.chord([mx - mw * 0.45, top + mh * 0.55, mx + mw * 0.45, top + mh * 1.05], 180, 360, fill=tongue)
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
    if lk.get("glasses"):
        for side in (-1, 1):
            ex = cx + side * edx + hr * 0.08
            d.ellipse([ex - er * 2, ey - er * 1.7, ex + er * 2, ey + er * 1.7], outline=INK, width=int(ow * 0.7))
    if lk.get("hat") == "cap":
        d.chord([hx0, hy0 - 8 * S, hx1, head_cy + hr * 0.2], 180, 360, fill=trim, outline=INK, width=ow)
        d.rounded_rectangle([cx, head_cy - hr * 0.28, cx + hr * 1.25, head_cy - hr * 0.1], radius=8 * S, fill=trim, outline=INK, width=ow)

    if facing == "left":  # mirror the body, then draw text so shirt numbers stay readable
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
        d = ImageDraw.Draw(im)
        num_xy = (im.width - num_xy[0], num_xy[1])
    num = lk["shirt"].get("number")
    if num is not None:
        f = font("display", int(torso_w * 0.42))
        d.text(num_xy, str(num), font=f, fill=trim, anchor="mm", stroke_width=2 * S, stroke_fill=INK)
    out = downsample(im)
    return out.crop(out.getbbox())
