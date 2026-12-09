"""Re-make an episode's thumbnail with a custom hook text (free), save it to R2, try to set it on YouTube and send it
to Telegram. Custom thumbnails need a phone-verified channel (youtube.com/verify).
env: EPISODE, TEXT (hook, 2-4 words), NUMERAL (optional big number)"""
import json
import os
import sys
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import config, notify  # noqa: E402
from studio.thumbnail import make_thumbnail  # noqa: E402

ep, text, numeral = os.environ["EPISODE"], os.environ.get("TEXT") or None, os.environ.get("NUMERAL") or None
s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
b, pre = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
doc = json.loads(s3.get_object(Bucket=b, Key=pre + f"episodes/{ep}/scenes.json")["Body"].read())
state = json.loads(s3.get_object(Bucket=b, Key=pre + "channel_state.json")["Body"].read())
doc.setdefault("theme", config.channel()["render"].get("theme"))
out = Path("samples/thumbnail.jpg")
out.parent.mkdir(exist_ok=True)
make_thumbnail(doc, out, text=text, numeral=numeral)
if os.environ.get("APPLY", "true") == "true":
    s3.upload_file(str(out), b, pre + f"episodes/{ep}/thumbnail.jpg")
vid = state["episodes"].get(ep, {}).get("youtube_video_id")
note = "Önizləmə (YouTube-a qoyulmayıb)" if os.environ.get("APPLY", "true") != "true" else "YouTube-a qoyulmadı (video hələ yüklənməyib)"
if vid and os.environ.get("APPLY", "true") == "true":
    from googleapiclient.http import MediaFileUpload

    from studio.publish import youtube

    try:
        youtube.client().thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(out), mimetype="image/jpeg")).execute()
        note = f"YouTube-a qoyuldu: https://youtu.be/{vid}"
    except Exception as e:  # noqa: BLE001
        note = "YouTube-a qoyulmadı: kanal telefonla təsdiqlənməlidir (youtube.com/verify)" if "permission" in str(e) else f"YouTube xətası: {e}"
print(note)
notify.send(f"🖼 Thumbnail: {ep}\n{note}", photo=out)
