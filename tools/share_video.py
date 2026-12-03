"""Send a 7-day download link for an episode's mp4 (and thumbnail) to Telegram: python tools/share_video.py EPISODE_ID"""
import os
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402

ep = sys.argv[1]
s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
pre = os.environ.get("S3_PREFIX", "studio/") + f"episodes/{ep}/"


def link(key):
    return s3.generate_presigned_url("get_object", Params={"Bucket": os.environ["S3_BUCKET"], "Key": pre + key}, ExpiresIn=7 * 24 * 3600)


s3.head_object(Bucket=os.environ["S3_BUCKET"], Key=pre + f"{ep}.mp4")
notify.send(f"⬇️ <b>{ep}</b> (link 7 gün işləyir)\nVideo: {link(ep + '.mp4')}\nŞəkil: {link('thumbnail.jpg')}\nAltyazı: {link(ep + '.az.srt')}")
print("sent")
