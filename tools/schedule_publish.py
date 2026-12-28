"""Schedule uploaded private videos: python tools/schedule_publish.py ID1,ID2 2026-12-29T08:00:00Z
YouTube makes them public by itself at that time (UTC), never earlier. Prints what YouTube stored for every video;
exit 1 when a video was not scheduled (e.g. API uploads locked to private until the audit), so the owner must do it by hand."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.publish import youtube  # noqa: E402

KEEP = ("selfDeclaredMadeForKids", "license", "embeddable", "publicStatsViewable", "containsSyntheticMedia")


def main():
    ids, at = [v.strip() for v in sys.argv[1].split(",") if v.strip()], sys.argv[2]
    when = dt.datetime.fromisoformat(at.replace("Z", "+00:00"))
    if when < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=5):
        raise SystemExit(f"{at} is not in the future")  # a past publishAt would make the video public at once
    yt = youtube.client()
    ok = True
    for v in yt.videos().list(part="status,snippet", id=",".join(ids)).execute()["items"]:
        if v["status"]["privacyStatus"] == "public":
            print(v["id"], "already public, left alone")
            continue
        status = {k: v["status"][k] for k in KEEP if k in v["status"]}
        status.update(privacyStatus="private", publishAt=at)
        try:
            yt.videos().update(part="status", body={"id": v["id"], "status": status}).execute()
        except Exception as e:  # noqa: BLE001
            print(v["id"], "refused:", str(e)[:300])
        now = yt.videos().list(part="status", id=v["id"]).execute()["items"][0]["status"]
        print(v["id"], v["snippet"]["title"], "->", now)
        ok = ok and bool(now.get("publishAt"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
