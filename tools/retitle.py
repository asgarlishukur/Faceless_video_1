"""Change video titles only: python tools/retitle.py "ID=New title;;ID2=Other title". Everything else stays."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402
from studio.publish import youtube  # noqa: E402

yt = youtube.client()
lines = []
for pair in [p for p in sys.argv[1].split(";;") if "=" in p]:
    vid, title = (x.strip() for x in pair.split("=", 1))
    sn = yt.videos().list(part="snippet", id=vid).execute()["items"][0]["snippet"]
    body = {k: sn[k] for k in ("title", "description", "tags", "categoryId", "defaultLanguage", "defaultAudioLanguage") if k in sn}
    body["title"] = title[:100]
    yt.videos().update(part="snippet", body={"id": vid, "snippet": body}).execute()
    lines.append(f"✏️ {title}\nhttps://youtu.be/{vid}")
print("\n".join(lines))
notify.send("\n".join(lines) or "no titles")
