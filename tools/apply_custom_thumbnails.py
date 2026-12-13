"""Set the owner-made thumbnails (assets/custom_thumbnails/) on matching MAIN videos already on the channel.
Free (thumbnails.set costs 50 quota units). Files named *-short.jpg go on the Shorts (<= 3 min); the rest on main videos.
A thumbnail with no matching video yet is reported; the normal upload step will use it later.
map.json "_by_id" {video_id: file} sets an exact file on one video (wins over keywords).
env: APPLY=true|false (false = only list what would change); ONLY_BY_ID=true skips the keyword pass."""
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

raw = json.loads((CUSTOM_THUMBS / "map.json").read_text())
mapping = {k: v for k, v in raw.items() if not k.startswith("_")}
by_id = {k: v for k, v in raw.get("_by_id", {}).items() if not k.startswith("_")}
only_by_id = os.environ.get("ONLY_BY_ID", "false") == "true"
titles = {v["id"]: v["snippet"]["title"] for v in videos}
lines = []


def set_thumb(vid, name):
    if not apply:
        lines.append(f"👀 {name} → {vid} ({titles.get(vid, '?')}) [preview only]")
        return
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(CUSTOM_THUMBS / name), mimetype="image/jpeg")).execute()
        lines.append(f"✅ {name} → https://youtu.be/{vid} ({titles.get(vid, '?')})")
    except Exception as e:  # noqa: BLE001
        lines.append(f"❌ {name} → {vid}: {str(e)[:200]}")


for vid, name in by_id.items():
    if vid not in titles:
        lines.append(f"⏳ {name}: {vid} kanalda tapılmadı")
    else:
        set_thumb(vid, name)
for name, words in ({} if only_by_id else mapping).items():
    is_short = "-short" in name
    hits = [v for v in videos if v["id"] not in by_id and (seconds(v["contentDetails"]["duration"]) <= 180) == is_short
            and any(w in (v["snippet"]["title"] + " " + " ".join(v["snippet"].get("tags", []))).lower() for w in words)]
    if not hits:
        lines.append(f"⏳ {name}: video hələ kanalda yoxdur — yüklənəndə avtomatik qoyulacaq")
        continue
    for v in hits:
        set_thumb(v["id"], name)
msg = "🖼 Öz thumbnail-ləriniz:\n" + "\n".join(lines)
print(msg)
Path("thumbs_result.txt").write_text(msg)
notify.send(msg)
if any(x.startswith("❌") for x in lines):
    sys.exit(1)
