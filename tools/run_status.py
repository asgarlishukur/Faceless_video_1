"""Where is an episode right now? Reads R2 (state + episode files) and sends a short status to Telegram.
python tools/run_status.py EPISODE_ID"""
import json
import os
import sys
from html import escape
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402

ep = sys.argv[1]
s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
b, pre = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
st = json.loads(s3.get_object(Bucket=b, Key=pre + "channel_state.json")["Body"].read())
e = st.get("episodes", {}).get(ep, {})
files = []
for page in s3.get_paginator("list_objects_v2").paginate(Bucket=b, Prefix=pre + f"episodes/{ep}/"):
    files += [(o["LastModified"], o["Key"].split(f"{ep}/", 1)[1]) for o in page.get("Contents", []) if "/build/" not in o["Key"]]
files.sort()
print("stage:", e.get("stage"), "error:", e.get("error"), "cost:", e.get("cost_usd"))
for t, k in files:
    print(t.isoformat(), k)
msg = f"ℹ️ <b>{escape(ep)}</b>: mərhələ <b>{escape(str(e.get('stage')))}</b>, xərc ${e.get('cost_usd') or 0:.2f}"
if e.get("error"):
    msg += f"\nXəta: {escape(e['error'][:200])}"
if files:
    msg += "\nSon fayl: " + escape(files[-1][1]) + " (" + files[-1][0].strftime("%H:%M UTC") + ")"
vid = e.get("youtube_video_id")
if vid and os.environ.get("YT_CLIENT_ID"):
    try:
        from studio.publish import youtube

        print("youtube:", vid, youtube.video_status([vid]).get(vid))
    except Exception as ex:  # noqa: BLE001
        print("youtube status failed:", ex)
if os.environ.get("SEND", "0") == "1":  # off by default: state is only saved between stages, so it can look stale
    notify.send(msg)
