"""Change a video's privacy: python tools/youtube_privacy.py VIDEO_ID public|unlisted|private"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402
from studio.publish import youtube  # noqa: E402

vid, privacy = sys.argv[1], sys.argv[2]
yt = youtube.client()
v = yt.videos().list(part="status,snippet", id=vid).execute()["items"][0]
status = {k: v["status"][k] for k in ("privacyStatus", "selfDeclaredMadeForKids", "license", "embeddable", "publicStatsViewable") if k in v["status"]}
status["privacyStatus"] = privacy
status.pop("publishAt", None)
yt.videos().update(part="status", body={"id": vid, "status": status}).execute()
now = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
print("now:", now)
ok = now["privacyStatus"] == privacy
notify.send(("✅" if ok else "⚠️") + f" {v['snippet']['title']}: {now['privacyStatus']}\nhttps://youtu.be/{vid}"
            + ("" if ok else f"\n{now.get('rejectionReason') or now.get('failureReason') or ''}"))
sys.exit(0 if ok else 1)
