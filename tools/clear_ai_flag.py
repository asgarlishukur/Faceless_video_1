"""Turn off YouTube's "altered or synthetic content" label on uploaded videos (owner, 2026-12-11: our videos are
code-drawn flat animation, not realistic, so the label is not required).
python tools/clear_ai_flag.py ID1,ID2,...   Privacy and everything else stay as they are."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402
from studio.publish import youtube  # noqa: E402

ids = [i.strip() for i in sys.argv[1].replace(" ", ",").split(",") if i.strip()]
yt = youtube.client()
bad, lines = 0, []
for vid in ids:
    items = yt.videos().list(part="status,snippet", id=vid).execute().get("items", [])
    if not items:
        print(vid, "not found"); bad += 1; continue
    v = items[0]
    status = {k: v["status"][k] for k in ("privacyStatus", "selfDeclaredMadeForKids", "license", "embeddable",
                                          "publicStatsViewable", "publishAt") if k in v["status"]}
    status["containsSyntheticMedia"] = False
    yt.videos().update(part="status", body={"id": vid, "status": status}).execute()
    now = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
    ok = not now.get("containsSyntheticMedia", False)
    bad += not ok
    print(vid, "now:", now)
    lines.append(("✅" if ok else "⚠️") + f" {v['snippet']['title'][:60]} — AI label {'off' if ok else 'still on'}")
notify.send("\n".join(lines) or "no videos")
sys.exit(1 if bad else 0)
