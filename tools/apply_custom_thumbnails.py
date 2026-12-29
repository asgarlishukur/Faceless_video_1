"""Set the owner-made thumbnails (assets/custom_thumbnails/) on matching MAIN videos already on the channel.
Free (thumbnails.set costs 50 quota units). Files named *-short.jpg go on the Shorts (<= 3 min); the rest on main videos.
A thumbnail with no matching video yet is reported; the normal upload step will use it later.
map.json "_by_id" {video_id: file} sets an exact file on one video (wins over keywords).
env: APPLY=true|false (false = only list what would change); ONLY_BY_ID=true skips the keyword pass.
Owner rule 2026-12-15: a thumbnail is set ONCE per video. A ledger in R2 (custom_thumbs_applied.json: video_id -> file@md5)
remembers what is already on each video; those videos are skipped and not even listed. Only new videos (or a changed
image file) are touched. FORCE=true re-sets everything (never use without the owner asking).
ONLY_FILES=prefix limits the run to thumbnail files starting with that prefix (e.g. "einstein"); nothing else is touched."""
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
force = os.environ.get("FORCE", "false") == "true"
seed = os.environ.get("SEED", "false") == "true"  # one-time: record what is on the channel now as already set, touch nothing
LEDGER_KEY = os.environ.get("S3_PREFIX", "studio/") + "custom_thumbs_applied.json"


def _s3():
    if not os.environ.get("S3_BUCKET"):
        return None
    import boto3
    return boto3.client("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL"), aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                        aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name=os.environ.get("S3_REGION", "auto"))


s3 = _s3()
try:
    ledger = json.loads(s3.get_object(Bucket=os.environ["S3_BUCKET"], Key=LEDGER_KEY)["Body"].read()) if s3 else {}
except Exception:  # noqa: BLE001  (first run: no ledger yet)
    ledger = {}


def _md5(name):
    import hashlib
    return hashlib.md5((CUSTOM_THUMBS / name).read_bytes()).hexdigest()


def save_ledger():
    if s3 and apply:
        s3.put_object(Bucket=os.environ["S3_BUCKET"], Key=LEDGER_KEY, Body=json.dumps(ledger, indent=1).encode())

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
# notes also start with "_", but a real video id may too (e.g. _XzBUpCdP3s): keep every 11-character YouTube id
by_id = {k: v for k, v in raw.get("_by_id", {}).items() if re.fullmatch(r"[A-Za-z0-9_-]{11}", k)}
only_files = os.environ.get("ONLY_FILES", "").strip()
only_by_id = os.environ.get("ONLY_BY_ID", "false") == "true"
titles = {v["id"]: v["snippet"]["title"] for v in videos}
lines = []


def set_thumb(vid, name):
    if only_files and not name.startswith(only_files):
        return
    tag = f"{name}@{_md5(name)}"
    if ledger.get(vid) == tag and not force:
        return  # already on this video: do not touch it again (no new edit on old videos)
    if seed:
        ledger[vid] = tag
        return
    if not apply:
        lines.append(f"👀 {name} → {vid} ({titles.get(vid, '?')}) [preview only]")
        return
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(CUSTOM_THUMBS / name), mimetype="image/jpeg")).execute()
        ledger[vid] = tag
        save_ledger()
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
if seed and s3:
    s3.put_object(Bucket=os.environ["S3_BUCKET"], Key=LEDGER_KEY, Body=json.dumps(ledger, indent=1).encode())
    lines = [f"Qeyd edildi: {len(ledger)} video artıq thumbnail-li sayılır, heç nəyə toxunulmadı."]
if not lines:
    lines.append("Yeni video yoxdur: bütün thumbnail-lər artıq qoyulub, köhnə videolara toxunulmadı.")
msg = "🖼 Öz thumbnail-ləriniz:\n" + "\n".join(lines)
print(msg)
Path("thumbs_result.txt").write_text(msg)
# Telegram only gets news (set now / failed). "Not on the channel", "nothing new" and previews stay in the run log
# (owner, 2026-12-29: the same waiting list arrived on every run).
news = [x for x in lines if x.startswith(("✅", "❌"))]
if news:
    notify.send("🖼 Öz thumbnail-ləriniz:\n" + "\n".join(news))
if any(x.startswith("❌") for x in lines):
    sys.exit(1)
