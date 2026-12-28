"""Free: a light copy of a finished episode that opens on any phone (720p, H.264 Main 3.1, about 2.5 Mbit/s, AAC, faststart).
R2 is only read. env: SOURCE (episode id substring). Writes phone/<episode>-telefon.mp4."""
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
name = json.loads(s3.get_object(Bucket=bucket, Key=base + "scenes.json")["Body"].read())["episode_id"]
s3.download_file(bucket, f"{base}{name}.mp4", "/tmp/full.mp4")
Path("phone").mkdir(exist_ok=True)
out = f"phone/{name}-telefon.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/full.mp4", "-vf", "scale=1280:720", "-c:v", "libx264", "-profile:v", "main",
                "-level", "3.1", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "21", "-maxrate", "2500k", "-bufsize", "5000k",
                "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-movflags", "+faststart", out], check=True)
print(f"{out}: {Path(out).stat().st_size / 1e6:.1f} MB")
