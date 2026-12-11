"""Set the owner-made thumbnails (assets/custom_thumbnails/) on matching MAIN videos already on the channel.
Free (thumbnails.set costs 50 quota units). Files named *-short.jpg go on the Shorts (<= 3 min); the rest on main videos.
A thumbnail with no matching video yet is reported; the normal upload step will use it later.
env: APPLY=true|false (false = only list what would change)"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402
from studio.publish.youtube import CUSTOM_THUMBS, client  # noqa: E402

from googleapiclient.http import MediaFileUpload  # noqa: E402

apply = os.environ.get("APPLY", "true") == "true"
yt = client()
uploads = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
ids, tok = [], None
while True:
    r = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=50, pageToken=tok).execute()
    ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
    tok = r.get("nextPageToken")
    if not tok:
        break
videos = []
for i in range(0, len(ids), 50):
    videos += yt.videos().list(part="snippet,contentDetails,status", id=",".join(ids[i:i + 50])).execute().get("items", [])


def seconds(iso):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    h, mi, s = (int(x or 0) for x in m.groups())
    return h * 3600 + mi * 60 + s


print(f"{len(videos)} uploads on the channel")
for v in videos:
    print(f"  {v['id']}  {seconds(v['contentDetails']['duration']):>5}s  {v['status']['privacyStatus']:<8} {v['snippet']['title']}")

mapping = {k: v for k, v in json.loads((CUSTOM_THUMBS / "map.json").read_text()).items() if not k.startswith("_")}
lines = []
for name, words in mapping.items():
    is_short = "-short" in name
    hits = [v for v in videos if (seconds(v["contentDetails"]["duration"]) <= 180) == is_short
            and any(w in (v["snippet"]["title"] + " " + " ".join(v["snippet"].get("tags", []))).lower() for w in words)]
    if not hits:
        lines.append(f"⏳ {name}: video hələ kanalda yoxdur — yüklənəndə avtomatik qoyulacaq")
        continue
    for v in hits:
        if apply:
            try:
                yt.thumbnails().set(videoId=v["id"], media_body=MediaFileUpload(str(CUSTOM_THUMBS / name), mimetype="image/jpeg")).execute()
                lines.append(f"✅ {name} → https://youtu.be/{v['id']} ({v['snippet']['title']})")
            except Exception as e:  # noqa: BLE001
                lines.append(f"❌ {name} → {v['id']}: {str(e)[:200]}")
        else:
            lines.append(f"👀 {name} → {v['id']} ({v['snippet']['title']}) [preview only]")
msg = "🖼 Öz thumbnail-ləriniz:\n" + "\n".join(lines)
print(msg)
Path("thumbs_result.txt").write_text(msg)
notify.send(msg)
if any(x.startswith("❌") for x in lines):
    sys.exit(1)
