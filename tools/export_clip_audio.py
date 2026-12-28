"""Free: copy a finished episode's own audio (voice + music) and word timings for a run of scenes out of R2.
Used for style samples that reuse an already paid voice-over. No Claude, no voice, no upload, R2 is only read.

env: SOURCE (episode id substring), START_SCENE, END_SCENE. Writes samples/clip.m4a and samples/clip.json."""
import json
import os
import subprocess
from pathlib import Path

import boto3

s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
bucket, prefix = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
state = json.loads(s3.get_object(Bucket=bucket, Key=prefix + "channel_state.json")["Body"].read())
eps = [e for e in state.get("episodes", {}) if os.environ["SOURCE"].lower() in e.lower()]
if len(eps) != 1:
    raise SystemExit(f"need exactly one episode for {os.environ['SOURCE']!r}, found {eps}")
base = f"{prefix}episodes/{eps[0]}/"
report = json.loads(s3.get_object(Bucket=bucket, Key=base + "build_report.json")["Body"].read())
doc = json.loads(s3.get_object(Bucket=bucket, Key=base + "scenes.json")["Body"].read())
ids = [t["id"] for t in report["timeline"]]
run = report["timeline"][ids.index(os.environ["START_SCENE"]):ids.index(os.environ["END_SCENE"]) + 1]
t0, t1 = run[0]["start"], run[-1]["start"] + run[-1]["duration"]
out = Path("samples")
out.mkdir(exist_ok=True)
s3.download_file(bucket, f"{base}{doc['episode_id']}.mp4", "/tmp/full.mp4")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t0), "-t", str(t1 - t0), "-i", "/tmp/full.mp4", "-vn",
                "-c:a", "aac", "-b:a", "192k", str(out / "clip.m4a")], check=True)
clip = [{"id": t["id"], "start": round(t["start"] - t0, 3), "duration": t["duration"], "words": t["words"]} for t in run]
(out / "clip.json").write_text(json.dumps(clip, ensure_ascii=False, indent=1))
print(f"{eps[0]}: {ids.index(run[0]['id'])}..{ids.index(run[-1]['id'])}, {t1 - t0:.1f}s")
