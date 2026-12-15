"""Post one finished video from the bucket to TikTok (run by .github/workflows/tiktok-post.yml). Free: no Claude/voice.

python tools/tiktok_post.py <episode> <short1|short2|short3|main> <private|draft> [caption]

<episode> is any part of the episode folder name (e.g. "capone"). Nothing is rendered; the file comes from R2.
Unaudited TikTok apps can only post privately (SELF_ONLY); the owner makes the post public in the TikTok app.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.publish import tiktok  # noqa: E402


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    want, which, mode = sys.argv[1].strip().lower(), sys.argv[2].strip().lower(), sys.argv[3].strip().lower()
    caption = (sys.argv[4] if len(sys.argv) > 4 else "").strip()
    s3, bucket = tiktok._s3(), os.environ["S3_BUCKET"]
    prefix = os.environ.get("S3_PREFIX", "studio/") + "episodes/"
    keys, token = [], None
    while True:
        kw = {"Bucket": bucket, "Prefix": prefix, **({"ContinuationToken": token} if token else {})}
        r = s3.list_objects_v2(**kw)
        keys += [o["Key"] for o in r.get("Contents", [])]
        if not r.get("IsTruncated"):
            break
        token = r["NextContinuationToken"]
    eps = sorted({k[len(prefix):].split("/")[0] for k in keys if want in k[len(prefix):].split("/")[0].lower()})
    if len(eps) != 1:
        raise SystemExit(f"Episode '{want}' matched {len(eps)} folders: {eps[:20]}")
    ep = eps[0]
    base = f"{prefix}{ep}/"
    work = Path("tiktok_work")
    work.mkdir(exist_ok=True)
    if which == "main":
        cands = [k for k in keys if k.startswith(base) and k.count("/") == base.count("/") and k.endswith(".mp4")]
        key = max(cands, key=len) if cands else None
    else:
        n = which.replace("short", "")
        key = f"{base}shorts/short{n}-teaser.mp4"
        key = key if key in keys else None
    if not key:
        raise SystemExit(f"No {which} video found for {ep}")
    mp4 = work / Path(key).name
    s3.download_file(bucket, key, str(mp4))
    print(f"Episode {ep}: {key} ({mp4.stat().st_size / 1e6:.1f} MB)")
    if not caption:
        doc = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}scenes.json")["Body"].read())
        title = doc.get("title", ep)
        if which != "main" and f"{base}shorts/shorts.json" in keys:
            from studio.shorts import short_metadata

            infos = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}shorts/shorts.json")["Body"].read())
            info = next((i for i in infos if str(i["n"]) == which.replace("short", "")), None)
            if info:
                title = short_metadata(doc, info, None).get("title", title).replace(" #shorts", "")
        caption = f"{title}\n#tarix #azərbaycan #fyp #history"
    print("Caption:\n" + caption)
    pid = tiktok.post_video(mp4, caption, mode)
    st = tiktok.wait_status(pid)
    msg = f"TikTok {mode}: **{ep} / {which}** → status {st.get('status')} {st.get('fail_reason') or ''}"
    print(msg)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(msg + "\n\nCaption:\n\n" + caption + "\n")
    if st.get("status") == "FAILED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
