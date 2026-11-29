"""Scoreboard, timeline, labels/tags and burned-in captions."""
from __future__ import annotations

from functools import lru_cache

from PIL import Image, ImageDraw

from .draw import INK, SS, back_out, clamp01, downsample, font, new_layer, shade
from .style import P, style


@lru_cache(maxsize=256)
def _headline(text: str) -> Image.Image:
    """Big poster headline: two-tone mustard letters, thick ink outline, hard drop shadow."""
    from PIL import ImageChops

    S = SS
    f = font("display", 132 * S)
    l, t, r, b = f.getbbox(text, stroke_width=12 * S)
    w, h = r - l + 60 * S, b - t + 60 * S
    ox, oy = 30 * S - l, 30 * S - t
    shadow, sd = new_layer(w, h)
    sd.text((ox + 10 * S, oy + 12 * S), text, font=f, fill=P("ink"), stroke_width=12 * S, stroke_fill=P("ink"))
    im, d = new_layer(w, h)
    im.alpha_composite(shadow)
    d.text((ox, oy), text, font=f, fill=P("ink"), stroke_width=12 * S, stroke_fill=P("ink"))
    mask = Image.new("L", (w, h), 0)
    from PIL import ImageDraw as _D

    _D.Draw(mask).text((ox, oy), text, font=f, fill=255)
    fill, fd = new_layer(w, h)
    mid = oy + (b - t) * 0.55
    fd.rectangle([0, 0, w, mid], fill=P("mustard"))
    fd.rectangle([0, mid, w, h], fill=P("mustard_dark"))
    fd.rectangle([0, oy + (b - t) * 0.12, w, oy + (b - t) * 0.2], fill=P("cream"))  # highlight band
    fill.putalpha(ImageChops.multiply(fill.getchannel("A"), mask))
    im.alpha_composite(fill)
    out = downsample(im)
    return out.crop(out.getbbox())


def _ribbon(text: str) -> Image.Image:
    """Fact ribbon (e.g. 'ATASI: DONDİNYO'): banner with notched ends."""
    S = SS
    f = font("display", 54 * S)
    l, t, r, b = f.getbbox(text)
    tw, th = r - l, b - t
    padx, pady, notch = 46 * S, 16 * S, 26 * S
    w, h = tw + 2 * padx + 20 * S, th + 2 * pady + 20 * S
    im, d = new_layer(w, h)
    x0, y0, x1, y1 = 4 * S, 4 * S, 4 * S + tw + 2 * padx, 4 * S + th + 2 * pady
    cy = (y0 + y1) / 2
    poly = [(x0, y0), (x1, y0), (x1 - notch, cy), (x1, y1), (x0, y1), (x0 + notch, cy)]
    d.polygon([(x + 8 * S, y + 10 * S) for x, y in poly], fill=P("ink"))
    d.polygon(poly, fill=P("red"), outline=P("ink"), width=6 * S)
    d.text(((x0 + x1) / 2, cy), text, font=f, fill=P("cream"), anchor="mm")
    out = downsample(im)
    return out.crop(out.getbbox())


@lru_cache(maxsize=256)
def _wrap(text: str, f, max_w: int) -> list[str]:
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getbbox(t)[2] > max_w and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    return lines + ([cur] if cur else [])


def _interview(text: str) -> Image.Image:
    """Newspaper clipping with an interview question: masthead, rule lines, bold question, torn edge."""
    import random

    S = SS
    rnd = random.Random(text)
    w = 900 * S
    fq = font("display", 64 * S)
    fm = font("display", 40 * S)
    lines = _wrap(text, fq, w - 120 * S)
    lh = fq.getbbox("ÇƏĞy")[3] + 10 * S
    h = 210 * S + lh * len(lines) + 70 * S
    im, d = new_layer(w + 40 * S, h + 40 * S)
    # torn-edge paper polygon
    pts = [(10 * S, 10 * S), (w, 10 * S)]
    y = 10 * S
    while y < h:
        y += rnd.randint(18, 34) * S
        pts.append((w + rnd.randint(-10, 6) * S, min(y, h)))
    x = w
    while x > 10 * S:
        x -= rnd.randint(22, 40) * S
        pts.append((max(x, 10 * S), h + rnd.randint(-10, 6) * S))
    shadow = [(px + 12 * S, py + 14 * S) for px, py in pts]
    d.polygon(shadow, fill=P("ink"))
    d.polygon(pts, fill=P("cream"), outline=P("ink"), width=5 * S)
    d.text((60 * S, 40 * S), "MÜSAHİBƏ", font=fm, fill=P("red"))
    d.line([(60 * S, 100 * S), (w - 60 * S, 100 * S)], fill=P("ink"), width=6 * S)
    d.line([(60 * S, 114 * S), (w - 60 * S, 114 * S)], fill=P("ink"), width=2 * S)
    d.text((60 * S, 140 * S), "SUAL:", font=fm, fill=P("ink"))
    for i, ln in enumerate(lines):
        d.text((60 * S, 200 * S + i * lh), ln, font=fq, fill=P("ink"))
    # fake column text lines under the question
    yb = 200 * S + lh * len(lines) + 16 * S
    for k in range(2):
        d.line([(60 * S, yb + k * 22 * S), (w - (60 + rnd.randint(0, 260)) * S, yb + k * 22 * S)], fill=P("cream_dark"), width=8 * S)
    out = downsample(im)
    out = out.crop(out.getbbox())
    return out.rotate(2.5, resample=Image.BICUBIC, expand=True)


def text_label(text: str, style_name: str) -> Image.Image:
    """Title/label/tag sprites. `tag` = tilted sticker like the reference's name tags."""
    if style_name == "interview":
        return _interview(text)
    if style_name == "headline":
        return _headline(text)
    if style_name == "fact":
        return _ribbon(text)
    S = SS
    st = style()["tags"]
    cfg = {
        "title": ("display", 120, "cream", "ink", None),
        "subtitle": ("display", 70, "ink", "cream", "cream"),
        "label": ("display", 56, "cream", "ink", "ink"),
        "year": ("display", 220, "mustard", "ink", None),
        "question": ("display", 84, "ink", "cream", "cream"),
        "tag": ("display", 58, st.get("text", "ink"), "ink", st.get("fill", "cream")),
    }[style_name]
    fname, size, fg, stroke, box = cfg
    f = font(fname, size * S)
    l, t, r, b = f.getbbox(text)
    tw, th = r - l, b - t
    padx, pady = 34 * S, 18 * S
    im, d = new_layer(tw + 2 * padx + 40 * S, th + 2 * pady + 40 * S)
    if box:
        x0, y0, x1, y1 = 14 * S, 14 * S, 14 * S + tw + 2 * padx, 14 * S + th + 2 * pady
        d.rounded_rectangle([x0 + 8 * S, y0 + 10 * S, x1 + 8 * S, y1 + 10 * S], radius=14 * S, fill=P("ink"))  # hard shadow
        d.rounded_rectangle([x0, y0, x1, y1], radius=14 * S, fill=P(box), outline=P("ink"), width=6 * S)
        if style_name == "tag":
            d.rectangle([x0 + 6 * S, y0 + 6 * S, x0 + 20 * S, y1 - 6 * S], fill=P(st.get("accent", "red")))
        d.text(((x0 + x1) / 2 + (6 * S if style_name == "tag" else 0), (y0 + y1) / 2), text, font=f, fill=P(fg), anchor="mm")
    else:
        d.text((im.width / 2, im.height / 2), text, font=f, fill=P(fg), anchor="mm", stroke_width=(10 if style_name == "year" else 8) * S, stroke_fill=P(stroke))
    out = downsample(im)
    out = out.crop(out.getbbox())
    tilt = st.get("tilt_deg", -4) if style_name in ("tag", "question") else 0
    if tilt:
        out = out.rotate(-tilt, resample=Image.BICUBIC, expand=True)
    return out


def scoreboard(left: str, right: str, score: tuple, prev: tuple, flip: float, label: str | None) -> Image.Image:
    S = SS
    w, h = 760 * S, 230 * S
    im, d = new_layer(w, h)
    top = 60 * S if label else 10 * S
    d.rounded_rectangle([18 * S, top + 12 * S, w - 2 * S, h - 4 * S], radius=22 * S, fill=P("ink"))
    d.rounded_rectangle([10 * S, top, w - 10 * S, h - 14 * S], radius=22 * S, fill=P("cream"), outline=INK, width=6 * S)
    fteam = font("display", 76 * S)
    fnum = font("display", 110 * S)
    cy = (top + h - 14 * S) / 2 + 4 * S
    d.text((120 * S, cy), left, font=fteam, fill=P("ink"), anchor="mm")
    d.text((w - 120 * S, cy), right, font=fteam, fill=P("ink"), anchor="mm")
    for i, x in enumerate((300 * S, w - 300 * S)):
        d.rounded_rectangle([x - 62 * S, top + 18 * S, x + 62 * S, h - 32 * S], radius=12 * S, fill=P("red"), outline=INK, width=5 * S)
        changing = score[i] != prev[i] and flip < 1
        val = score[i] if (not changing or flip >= 0.5) else prev[i]
        sy = abs(1 - 2 * flip) if changing else 1.0
        digit, dd = new_layer(124 * S, 160 * S)
        dd.text((62 * S, 80 * S), str(val), font=fnum, fill=P("cream"), anchor="mm")
        if sy < 1:
            digit = digit.resize((digit.width, max(1, int(digit.height * sy))))
        im.alpha_composite(digit, (int(x - 62 * S), int(cy - digit.height / 2)))
    d.text((w / 2, cy), "–", font=fteam, fill=P("ink"), anchor="mm")
    if label:
        fl = font("display", 44 * S)
        tw = fl.getbbox(label)[2]
        d.rounded_rectangle([w / 2 - tw / 2 - 26 * S, 0, w / 2 + tw / 2 + 26 * S, 70 * S], radius=14 * S, fill=P("red"), outline=INK, width=5 * S)
        d.text((w / 2, 36 * S), label, font=fl, fill=P("cream"), anchor="mm")
    return downsample(im)


def timeline(start: int, end: int, marks: list[tuple[int, str, float]], width=1500) -> Image.Image:
    S = SS
    w, h = (width + 120) * S, 300 * S
    im, d = new_layer(w, h)
    y = 190 * S
    x0, x1 = 60 * S, (width + 60) * S
    d.line([(x0, y), (x1, y)], fill=INK, width=12 * S)
    fy = font("display", 40 * S)
    for yr in (start, end):
        x = x0 + (x1 - x0) * (yr - start) / max(1, end - start)
        d.ellipse([x - 14 * S, y - 14 * S, x + 14 * S, y + 14 * S], fill=P("cream"), outline=INK, width=5 * S)
        d.text((x, y + 50 * S), str(yr), font=fy, fill=P("ink"), anchor="mm")
    fl = font("display", 44 * S)
    for yr, label, p in marks:
        x = x0 + (x1 - x0) * (yr - start) / max(1, end - start)
        q = back_out(clamp01(p))
        r = 22 * S * q
        d.ellipse([x - r, y - r, x + r, y + r], fill=P("red"), outline=INK, width=5 * S)
        if p > 0.3:
            tw = fl.getbbox(label)[2]
            d.rounded_rectangle([x - tw / 2 - 20 * S, y - 120 * S, x + tw / 2 + 20 * S, y - 50 * S], radius=12 * S, fill=P("mustard"), outline=INK, width=5 * S)
            d.text((x, y - 85 * S), label, font=fl, fill=P("ink"), anchor="mm")
            d.text((x, y + 50 * S), str(yr), font=fy, fill=P("red"), anchor="mm")
    return downsample(im)


# ---------------------------------------------------------------- captions
def chunk_words(words: list[dict], max_chars=26, max_words=4) -> list[list[int]]:
    """Group word indices into caption chunks, breaking at punctuation."""
    chunks, cur, n = [], [], 0
    for i, w in enumerate(words):
        cur.append(i)
        n += len(w["text"]) + 1
        end_punct = w["text"][-1:] in ".!?;:,"
        if n >= max_chars or len(cur) >= max_words or end_punct:
            chunks.append(cur)
            cur, n = [], 0
    if cur:
        chunks.append(cur)
    return chunks


@lru_cache(maxsize=512)
def caption_image(texts: tuple, highlight: int) -> Image.Image:
    cfg = style()["captions"]
    S = SS
    f = font("body", cfg.get("font_px", 60) * S)
    space = f.getbbox(" ")[2] or 16 * S
    widths = [f.getbbox(t)[2] for t in texts]
    tw = sum(widths) + space * (len(texts) - 1)
    lh = f.getbbox("ÇƏĞ")[3]
    padx, pady = 30 * S, 16 * S
    im, d = new_layer(tw + 2 * padx, lh + 2 * pady + 12 * S)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], radius=18 * S, fill=P(cfg.get("box", "ink"), 215))
    x = padx
    for i, t in enumerate(texts):
        fill = P(cfg.get("highlight", "mustard")) if i == highlight else P(cfg.get("color", "white")) if cfg.get("color") != "white" else (255, 255, 255, 255)
        d.text((x, pady), t, font=f, fill=fill)
        x += widths[i] + space
    return downsample(im)
