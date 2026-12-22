"""Read-only: prints every uploaded Short of every episode (video id, headline, scenes, full narration) from R2.
Used to write thumbnail prompts from what a Short really says. Spends nothing, changes nothing."""
import json
import os

import boto3

s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"])
bucket, pre = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")


def load(key):
    try:
        return json.loads(s3.get_object(Bucket=bucket, Key=key)["Body"].read())
    except s3.exceptions.NoSuchKey:
        return None


for ep in (load(f"{pre}channel_state.json") or {}).get("episodes", {}).values():
    base = f"{pre}episodes/{ep['id']}/shorts/"
    infos = (load(base + "shorts.json") or []) + (load(base + "extra_shorts.json") or [])
    if not infos:
        continue
    print(f"##### {ep['id']} | main {ep.get('youtube_video_id')} | uploaded {json.dumps((ep.get('meta') or {}).get('shorts'))}")
    for i in infos:
        print(f"--- short{i['n']} | {i.get('headline')} | {', '.join(i.get('scenes', []))}\n{i.get('text', '')}")
