"""Free Shorts sample: re-cut the Shorts of an already finished episode (no Claude, no voice, no YouTube upload).
Downloads scenes.json, build_report.json and the final mp4 from R2, runs studio.shorts.make_shorts, copies the
Shorts to samples/ and sends them to Telegram.

env: SOURCE (substring of the episode id, default chapo), SHORTS (3)
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path

import boto3
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402
from studio.shorts import make_shorts, short_metadata  # noqa: E402

SOURCE = (os.environ.get("SOURCE") or "chapo").lower()
N = int(os.environ.get("SHORTS") or 3)
s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
bucket, prefix = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
reports = []
for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix + "episodes/"):
    for o in page.get("Contents", []):
        parts = o["Key"][len(prefix):].split("/")
        if len(parts) == 3 and parts[2] == "build_report.json" and SOURCE in parts[1].lower():
            reports.append((o["LastModified"], parts[1]))
if not reports:
    raise SystemExit(f"no finished episode for {SOURCE!r}")
ep = sorted(reports)[-1][1]
print("episode:", ep)
work = Path("samples/work") / ep
work.mkdir(parents=True, exist_ok=True)
for name in ("scenes.json", "build_report.json"):
    s3.download_file(bucket, f"{prefix}episodes/{ep}/{name}", str(work / name))
doc = json.loads((work / "scenes.json").read_text())
mp4 = f"{doc['episode_id']}.mp4"
s3.download_file(bucket, f"{prefix}episodes/{ep}/{mp4}", str(work / mp4))

Path("samples").mkdir(exist_ok=True)
for info in make_shorts(work, N, print):
    dst = Path(f"samples/short{info['n']}-teaser.mp4")
    shutil.copy(info["mp4"], dst)
    meta = short_metadata(doc, info, "MAIN_VIDEO_ID")
    print(f"short {info['n']}: {info['duration']:.0f}s {info['scenes'][0]}..{info['scenes'][-1]}\n  title: {meta['title']}\n"
          f"  ends: ...{info['text'][-160:]}")
    if notify.enabled() and notify.chat_id():
        with open(dst, "rb") as f:
            r = requests.post(notify._api("sendVideo"), data={"chat_id": notify.chat_id(), "supports_streaming": "true",
                                                              "caption": f"Short nümunəsi {info['n']}/{N} (yeni qayda): {meta['title']}"},
                              files={"video": f}, timeout=300)
        print("telegram:", r.status_code, r.text[:120])
