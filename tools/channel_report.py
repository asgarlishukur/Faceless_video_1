"""Read-only channel report: every upload (long + Shorts) with title, description, tags, privacy, duration,
public stats and YouTube Analytics (views, avg view %, impressions CTR where available, traffic sources).
Downloads current thumbnails into out/thumbs/. Changes NOTHING on YouTube.
python tools/channel_report.py [out_dir]"""
import datetime as dt
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.publish.youtube import credentials  # noqa: E402

from googleapiclient.discovery import build  # noqa: E402
from googleapiclient.errors import HttpError  # noqa: E402

out = Path(sys.argv[1] if len(sys.argv) > 1 else "channel_report")
(out / "thumbs").mkdir(parents=True, exist_ok=True)
creds = credentials()
yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
ya = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)

ch = yt.channels().list(part="snippet,statistics,contentDetails,brandingSettings", mine=True).execute()["items"][0]
uploads = ch["contentDetails"]["relatedPlaylists"]["uploads"]
ids, tok = [], None
while True:
    r = yt.playlistItems().list(part="contentDetails", playlistId=uploads, maxResults=50, pageToken=tok).execute()
    ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
    tok = r.get("nextPageToken")
    if not tok:
        break

videos = []
for i in range(0, len(ids), 50):
    r = yt.videos().list(part="snippet,statistics,contentDetails,status", id=",".join(ids[i:i + 50])).execute()
    videos += r.get("items", [])

end = dt.date.today().isoformat()


def q(**kw):
    try:
        return ya.reports().query(ids="channel==MINE", startDate="2024-01-01", endDate=end, **kw).execute()
    except HttpError as e:
        return {"error": str(e)[:300]}


rows = []
for v in videos:
    sn, st = v["snippet"], v.get("statistics", {})
    thumbs = sn.get("thumbnails", {})
    best = (thumbs.get("maxres") or thumbs.get("standard") or thumbs.get("high") or {}).get("url")
    if best:
        try:
            (out / "thumbs" / f"{v['id']}.jpg").write_bytes(requests.get(best, timeout=30).content)
        except Exception as ex:  # noqa: BLE001
            print("thumb fail", v["id"], ex)
    vid = v["id"]
    a = q(metrics="views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,likes,shares,subscribersGained",
          filters=f"video=={vid}")
    src = q(metrics="views", dimensions="insightTrafficSourceType", filters=f"video=={vid}", sort="-views")
    rows.append({
        "id": vid, "url": f"https://youtu.be/{vid}", "published": sn.get("publishedAt"), "title": sn.get("title"),
        "description": sn.get("description"), "tags": sn.get("tags"), "duration": v["contentDetails"].get("duration"),
        "privacy": v["status"].get("privacyStatus"), "views": st.get("viewCount"), "likes": st.get("likeCount"),
        "comments": st.get("commentCount"), "thumb": best,
        "analytics": dict(zip([h["name"] for h in a.get("columnHeaders", [])], (a.get("rows") or [[]])[0])) or a.get("error"),
        "traffic": src.get("rows") or src.get("error"),
    })

report = {"channel": {"title": ch["snippet"]["title"], "description": ch["snippet"].get("description"),
                      "stats": ch.get("statistics"), "keywords": ch.get("brandingSettings", {}).get("channel", {}).get("keywords")},
          "videos": sorted(rows, key=lambda r: r["published"] or "")}
(out / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1))
print("=== REPORT JSON START ===")
print(json.dumps(report, ensure_ascii=False))
print("=== REPORT JSON END ===")

# Contact sheet of current thumbnails (long videos first, then Shorts), so they can be reviewed side by side.
try:
    from PIL import Image, ImageDraw

    vids = [r for r in report["videos"] if r["privacy"] == "public"] + [r for r in report["videos"] if r["privacy"] != "public"]
    W, H = 640, 360
    sheet = Image.new("RGB", (W * 4, H * ((len(vids) + 3) // 4)), "white")
    for k, r in enumerate(vids):
        p = out / "thumbs" / f"{r['id']}.jpg"
        if not p.exists():
            continue
        im = Image.open(p).convert("RGB").resize((W, H))
        ImageDraw.Draw(im).text((8, 8), f"{r['views']}v {r['privacy'][:3]} {r['title'][:40]}", fill="red")
        sheet.paste(im, ((k % 4) * W, (k // 4) * H))
    sheet.save(out / "sheet.jpg", quality=85)
except Exception as ex:  # noqa: BLE001
    print("sheet failed", ex)
