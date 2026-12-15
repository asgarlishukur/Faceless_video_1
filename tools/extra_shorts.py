"""Free: cut EXTRA Shorts from chosen moments of a finished episode and upload them (private, no AI label).
No Claude, no voice, no render: only ffmpeg on the final mp4 cached in R2.

env: SOURCE (episode id substring), WINDOWS, FIRST_K (number of the first extra Short, default 4), UPLOAD (true/false)
WINDOWS = "start words..end words|TITLE ; start words..end words|TITLE"  (words = a piece of the scene's narration;
          "..end words" may be left out for a one-scene run)
"""
from __future__ import annotations

import json
import os
import sys
from html import escape
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402
from studio.config import channel as load_cfg  # noqa: E402
from studio.shorts import make_shorts, short_metadata  # noqa: E402

SOURCE = os.environ["SOURCE"].lower()
FIRST_K = int(os.environ.get("FIRST_K") or 4)
UPLOAD = (os.environ.get("UPLOAD") or "true").lower() == "true"
s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
bucket, prefix = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
eps = set()
for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix + "episodes/"):
    for o in page.get("Contents", []):
        parts = o["Key"][len(prefix):].split("/")
        if len(parts) == 3 and parts[2] == "build_report.json" and SOURCE in parts[1].lower():
            eps.add(parts[1])
if len(eps) != 1:
    raise SystemExit(f"need exactly one finished episode for {SOURCE!r}, found {sorted(eps)}")
ep = eps.pop()
st = json.loads(s3.get_object(Bucket=bucket, Key=prefix + "channel_state.json")["Body"].read())
main_id = st.get("episodes", {}).get(ep, {}).get("youtube_video_id")
print("episode:", ep, "main video:", main_id)
work = Path("work") / ep
work.mkdir(parents=True, exist_ok=True)
for name in ("scenes.json", "build_report.json"):
    s3.download_file(bucket, f"{prefix}episodes/{ep}/{name}", str(work / name))
doc = json.loads((work / "scenes.json").read_text())
report = json.loads((work / "build_report.json").read_text())
tl = report["timeline"]
text = {s["id"]: s["narration"]["text"] for s in doc["scenes"]}
for t in tl:
    print(f"  {t['id']:28s} {t['start']:6.1f}s {t['duration']:5.1f}s  {text.get(t['id'], '')[:90]}")


def find(words: str, after: int = 0) -> int:
    w = words.strip().lower()
    for idx in range(after, len(tl)):
        if w in text.get(tl[idx]["id"], "").lower() or w == tl[idx]["id"].lower():
            return idx
    raise SystemExit(f"no scene with {words!r} (from scene {after})")


windows = []
for part in [p for p in os.environ["WINDOWS"].split(";") if p.strip()]:
    span, _, title = part.partition("|")
    a, _, b = span.partition("..")
    i = find(a)
    j = find(b, i) if b.strip() else i
    windows.append((i, j, title.strip()))
    print(f"window: {tl[i]['id']}..{tl[j]['id']} = {sum(t['duration'] for t in tl[i:j + 1]):.0f}s  {title.strip()!r}")

mp4 = f"{doc['episode_id']}.mp4"
s3.download_file(bucket, f"{prefix}episodes/{ep}/{mp4}", str(work / mp4))
shorts = make_shorts(work, len(windows), print, windows=windows, first_k=FIRST_K, manifest="extra_shorts.json")
cfg = load_cfg()
out = {}
for info in shorts:
    s3.upload_file(info["mp4"], bucket, f"{prefix}episodes/{ep}/shorts/{Path(info['mp4']).name}")
    meta = short_metadata(doc, info, main_id, cfg["channel"]["language"])
    print(f"short {info['n']}: {info['duration']:.0f}s  title: {meta['title']}\n  ends: ...{info['text'][-160:]}")
    if not UPLOAD or not main_id:
        continue
    from studio.publish import youtube

    vid = youtube.upload_short(Path(info["mp4"]), meta, cfg, f"{ep}-short{info['n']}", print)
    out[str(info["n"])] = vid
    print(f"UPLOADED short {info['n']}: {vid}")
    youtube.comment_link(vid, f"👉 Davamı tam videoda: https://youtu.be/{main_id}", print)
    notify.send(f"🎬 <b>Əlavə Short {info['n']}</b> yükləndi (private): {escape(meta['title'])}\nhttps://youtube.com/shorts/{vid} "
                f"({info['duration']:.0f} san)\n🔗 Related video: https://studio.youtube.com/video/{vid}/edit → https://youtu.be/{main_id}")
if out:
    key = f"{prefix}episodes/{ep}/shorts/extra_uploaded.json"
    try:
        old = json.loads(s3.get_object(Bucket=bucket, Key=key)["Body"].read())
    except Exception:  # noqa: BLE001
        old = {}
    old.update(out)
    s3.put_object(Bucket=bucket, Key=key, Body=json.dumps(old).encode())
print("done", out)
