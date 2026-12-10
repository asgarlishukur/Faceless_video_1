"""One-off sample for a possible second channel ("Dad, how do I?" style, Azerbaijani).

Makes a ~1-1.5 min video: AI photoreal stills (Gemini) with slow camera motion, narration in the owner's cloned
ElevenLabs voice, on-screen step numbers and tool names. Every paid result (mp3, png) is written to OUT and
committed back by the workflow, so a re-run never pays twice.
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
FONTS = HERE.parent.parent / "assets" / "fonts"
W, H, FPS = 1920, 1080, 30


def sh(*a):
    subprocess.run(a, check=True)


def duration(p: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def voice(sc, cfg):
    mp3 = OUT / f"{sc['id']}.mp3"
    if mp3.exists():
        return mp3
    for attempt in range(3):
        r = requests.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{cfg['voice_id']}?output_format=mp3_44100_128",
            headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"].strip()},
            json={"text": sc["text"], "model_id": "eleven_v3", "language_code": "az",
                  "voice_settings": {"stability": cfg["stability"]}}, timeout=180)
        if r.ok:
            mp3.write_bytes(r.content)
            print("voiced", sc["id"], len(sc["text"]), "chars")
            return mp3
        print("elevenlabs", r.status_code, r.text[:300])
        if r.status_code < 500:
            break
        time.sleep(5)
    raise SystemExit(f"voice failed for {sc['id']}")


def image(sc, cfg):
    png = OUT / f"{sc['id']}.png"
    if png.exists():
        return png
    prompt = f"{sc['image']}. {cfg['style']}."
    for model in ("gemini-2.5-flash-image", "gemini-3-pro-image-preview"):
        r = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"].strip()},
            json={"contents": [{"parts": [{"text": prompt}]}],
                  "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "16:9"}}},
            timeout=180)
        if not r.ok:
            print(model, r.status_code, r.text[:300])
            continue
        for part in r.json()["candidates"][0]["content"]["parts"]:
            data = (part.get("inlineData") or part.get("inline_data") or {}).get("data")
            if data:
                png.write_bytes(base64.b64decode(data))
                print("image", sc["id"], model)
                return png
        print(model, "no image in reply", str(r.json())[:300])
    raise SystemExit(f"image failed for {sc['id']}")


def overlay(sc, path: Path):
    """Transparent PNG: step badge + title (top left), tool line (bottom)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    big = ImageFont.truetype(str(FONTS / "Nunito-ExtraBold.ttf"), 64)
    mid = ImageFont.truetype(str(FONTS / "Nunito-ExtraBold.ttf"), 46)
    small = ImageFont.truetype(str(FONTS / "Nunito-SemiBold.ttf"), 40)
    x, y = 80, 70
    if sc["step"]:
        r = 62
        d.ellipse((x, y, x + 2 * r, y + 2 * r), fill=(245, 166, 35, 255))
        d.text((x + r, y + r), sc["step"], font=big, fill=(255, 255, 255, 255), anchor="mm")
        tx = x + 2 * r + 30
        label = f"{sc['step']}-ci addım" if sc["step"] in "125" else f"{sc['step']}-cü addım"
        d.text((tx, y + 18), label.upper(), font=small, fill=(245, 166, 35, 255),
               stroke_width=3, stroke_fill=(0, 0, 0, 160))
        d.text((tx, y + 62), sc["title"], font=mid, fill=(255, 255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0, 180))
    else:
        d.text((x, y + 30), sc["title"], font=big, fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0, 180))
    if sc["tool"]:
        txt = sc["tool"]
        tw = d.textlength(txt, font=small)
        bx, by = 80, H - 150
        pad = 26
        box = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bd = ImageDraw.Draw(box)
        bd.rounded_rectangle((bx, by, bx + tw + 2 * pad + 60, by + 80), radius=40, fill=(20, 20, 20, 170))
        im = Image.alpha_composite(box, im)
        d = ImageDraw.Draw(im)
        cx, cy = bx + pad + 18, by + 40
        d.ellipse((cx - 14, cy - 14, cx + 14, cy + 14), fill=(245, 166, 35, 255))
        d.text((bx + pad + 52, cy), txt, font=small, fill=(255, 255, 255, 255), anchor="lm")
    im.save(path)


def clip(sc, png, mp3, k):
    dur = duration(mp3) + 0.5
    frames = int(dur * FPS)
    ov = OUT / f"{sc['id']}_ov.png"
    overlay(sc, ov)
    mp4 = OUT / f"_{sc['id']}.mp4"
    zin = k % 2 == 0  # alternate slow push-in / pull-out
    z = f"1+0.08*on/{frames}" if zin else f"1.08-0.08*on/{frames}"
    vf = (f"[0:v]scale=3840:2160:force_original_aspect_ratio=increase,crop=3840:2160,"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
          f"eq=saturation=1.05[bg];[bg][1:v]overlay=0:0:enable='gte(t,0.3)'[v]")
    sh("ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(png), "-i", str(ov), "-i", str(mp3),
       "-filter_complex", vf, "-map", "[v]", "-map", "2:a", "-af", "apad=pad_dur=0.5",
       "-t", f"{dur:.2f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", str(mp4))
    return mp4


def video_clip(sc, mp3, picks):
    """Pexels clips for one scene: joined, cut to the narration, slowed (up to 1.6x) if too short."""
    dur = duration(mp3) + 0.5
    ov = OUT / f"{sc['id']}_ov.png"
    overlay(sc, ov)
    srcs = []
    for k, link in enumerate(picks):
        f = OUT / f"_{sc['id']}_src{k}.mp4"
        if not f.exists():
            f.write_bytes(requests.get(link, timeout=300).content)
        srcs.append(f)
    total = sum(duration(f) for f in srcs)
    slow = min(1.6, max(1.0, dur / total))
    ins, chain = [], []
    for k, f in enumerate(srcs):
        ins += ["-i", str(f)]
        chain.append(f"[{k}:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},setsar=1,setpts={slow:.3f}*(PTS-STARTPTS)[v{k}]")
    n = len(srcs)
    vf = ";".join(chain) + ";" + "".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0,tpad=stop_mode=clone:stop_duration=10,eq=saturation=1.05[bg];[bg][{n}:v]overlay=0:0:enable='gte(t,0.3)'[v]"
    mp4 = OUT / f"_{sc['id']}.mp4"
    sh("ffmpeg", "-y", "-loglevel", "error", *ins, "-i", str(ov), "-i", str(mp3),
       "-filter_complex", vf, "-map", "[v]", "-map", f"{n + 1}:a", "-af", "apad=pad_dur=0.5",
       "-t", f"{dur:.2f}", "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "20",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", str(mp4))
    for f in srcs:
        f.unlink()
    return mp4


def main():
    cfg = json.loads((HERE / os.environ.get("SCENES", "scenes.json")).read_text())
    OUT.mkdir(exist_ok=True)
    if sys.argv[1:] == ["voice"]:
        for sc in cfg["scenes"]:
            voice(sc, cfg)
        return
    picks = json.loads((HERE / "picks.json").read_text())
    clips = []
    for k, sc in enumerate(cfg["scenes"]):
        clips.append(video_clip(sc, voice(sc, cfg), picks[sc["id"]]))
    lst = OUT / "_list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips))
    final = OUT / "kran-numune.mp4"
    sh("ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
       "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p",
       "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final))
    for c in clips:
        c.unlink()
    lst.unlink()
    print("done", final, f"{duration(final):.1f}s", final.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    sys.exit(main())
