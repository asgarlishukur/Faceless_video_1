"""Rewrite an uploaded episode's YouTube title/description/tags with the current metadata template (free, no LLM).
python tools/update_metadata.py EPISODE_ID"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import boto3  # noqa: E402

from studio import config, notify  # noqa: E402
from studio.publish import youtube  # noqa: E402
from studio.publish.metadata import build_metadata  # noqa: E402

ep_id = sys.argv[1]
s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"])
b, pre = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
get = lambda key: json.loads(s3.get_object(Bucket=b, Key=pre + key)["Body"].read())  # noqa: E731
state = get("channel_state.json")["episodes"][ep_id]
vid = state["youtube_video_id"]
doc, report = get(f"episodes/{ep_id}/scenes.json"), get(f"episodes/{ep_id}/build_report.json")
cfg = config.channel()
meta = build_metadata(doc, report, cfg["channel"]["language"])

yt = youtube.client()
v = yt.videos().list(part="snippet", id=vid).execute()["items"][0]
sn = v["snippet"]
sn.update({"title": meta["title"], "description": meta["description"], "tags": meta["tags"]})
sn.pop("thumbnails", None), sn.pop("localized", None)
yt.videos().update(part="snippet", body={"id": vid, "snippet": sn}).execute()
print(meta["description"])
notify.send(f"✏️ Açıqlama və heşteqlər yeniləndi: {meta['title']}\nhttps://youtu.be/{vid}")
