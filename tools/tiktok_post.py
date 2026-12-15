"""Post one finished video from the bucket to TikTok (run by .github/workflows/tiktok-post.yml). Free: no Claude/voice.

python tools/tiktok_post.py <episode> <short1|short2|short3|main> <private|draft> [caption]

<episode> is any part of the episode folder name (e.g. "capone"). Nothing is rendered; the file comes from R2.
Unaudited TikTok apps can only post privately (SELF_ONLY); the owner makes the post public in the TikTok app.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio.publish import tiktok  # noqa: E402


TT_TAGS = ["#tarix", "#azərbaycan", "#maraqlı", "#bilirdinmi", "#fyp", "#keşfet"]
CHANNEL_HINT = "Tam video YouTube-da: FunHistory"


def tt_cfg() -> dict:
    import yaml

    p = Path(__file__).resolve().parents[1] / "config" / "tiktok.yaml"
    return yaml.safe_load(p.read_text()) if p.exists() else {}


def tt_caption(doc: dict, info: dict, main_id: str | None) -> str:
    """Short hook title + where the full video is + hashtags (TikTok captions: links are NOT clickable)."""
    from studio.publish.metadata import build_metadata
    from studio.shorts import short_metadata

    title = short_metadata(doc, info, None)["title"].replace(" #shorts", "")
    cfg = tt_cfg()
    for a, b in {**(cfg.get("name_fix") or {}), **(cfg.get("text_fix") or {})}.items():
        title = title.replace(a, b)
    base = build_metadata(doc, {"timeline": [{"id": x["id"], "start": 0.0} for x in doc["scenes"]]}, "az")
    tags = list(dict.fromkeys(base["hashtags"][:3] + TT_TAGS))[:8]
    hint = CHANNEL_HINT + (f" (youtu.be/{main_id})" if main_id else "")
    return f"{title}\n{hint}\n{' '.join(tags)}"


def plan():
    """Lists every episode's Shorts, oldest first, with the TikTok caption. Posts nothing (free)."""
    import yaml

    s3, bucket = tiktok._s3(), os.environ["S3_BUCKET"]
    pre = os.environ.get("S3_PREFIX", "studio/")
    state = json.loads(s3.get_object(Bucket=bucket, Key=f"{pre}channel_state.json")["Body"].read())
    rejected = set((yaml.safe_load(Path("config/channel.yaml").read_text()).get("production") or {}).get("rejected_videos", []))
    eps = [e for e in state["episodes"].values() if e.get("youtube_video_id") and e["youtube_video_id"] not in rejected
           and (e.get("meta") or {}).get("shorts")]
    def uploaded_at(e):  # when the main video went to YouTube (falls back to the last history entry)
        h = [x for x in e.get("history") or [] if isinstance(x, dict)]
        up = [x["ts"] for x in h if str(x.get("stage", "")).startswith(("upload", "schedul", "publish"))]
        return (up or [x.get("ts", "") for x in h[-1:]] or [""])[0]

    eps.sort(key=uploaded_at)
    rows, out = [], ["| # | Epizod | Short | YouTube | TikTok yazısı |", "|---|---|---|---|---|"]
    for e in eps:
        base = f"{pre}episodes/{e['id']}/"
        try:
            doc = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}scenes.json")["Body"].read())
            infos = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}shorts/shorts.json")["Body"].read())
        except Exception as ex:
            print(f"skip {e['id']}: {type(ex).__name__}")
            continue
        for info in infos:
            if str(info["n"]) not in e["meta"]["shorts"]:
                continue
            cap = tt_caption(doc, info, e["youtube_video_id"])
            rows.append({"episode": e["id"], "which": f"short{info['n']}", "caption": cap,
                         "file": Path(info.get("mp4") or f"short{info['n']}-teaser.mp4").name})
            out.append(f"| {len(rows)} | {e['person']} | {info['n']} | youtu.be/{e['youtube_video_id']} | {cap.replace(chr(10), ' / ')} |")
    s3.put_object(Bucket=bucket, Key="tiktok/plan.json", Body=json.dumps(rows, ensure_ascii=False, indent=1).encode())
    text = "\n".join(out)
    print(text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text("## TikTok plan (nothing posted)\n\n" + text + "\n")
    return rows


POSTED_KEY = "tiktok/posted.json"


def daily(n: int | None = None):
    """Posts the next N Shorts of the plan (oldest first) that are not posted yet. Resumable: posted.json in R2."""
    from html import escape

    from studio import notify

    cfg = tt_cfg()
    n = n or int(cfg.get("per_day", 3))
    mode = cfg.get("mode", "private")
    s3, bucket = tiktok._s3(), os.environ["S3_BUCKET"]
    try:
        posted = json.loads(s3.get_object(Bucket=bucket, Key=POSTED_KEY)["Body"].read())
    except Exception:
        posted = {}
    rows = plan()
    todo = [r for r in rows if f"{r['episode']}/{r['which']}" not in posted][:n]
    if not todo:
        print("Nothing left to post")
        return
    pre = os.environ.get("S3_PREFIX", "studio/")
    work = Path("tiktok_work")
    work.mkdir(exist_ok=True)
    lines = []
    for r in todo:
        key = f"{pre}episodes/{r['episode']}/shorts/{r.get('file') or r['which'] + '-teaser.mp4'}"
        mp4 = work / f"{r['episode']}-{r['which']}.mp4"
        s3.download_file(bucket, key, str(mp4))
        print(f"== {r['episode']} {r['which']} ({mp4.stat().st_size / 1e6:.1f} MB)\n{r['caption']}")
        pid = tiktok.post_video(mp4, r["caption"], mode)
        st = tiktok.wait_status(pid)
        ok = st.get("status") in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX")
        if ok:
            posted[f"{r['episode']}/{r['which']}"] = {"publish_id": pid, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
            s3.put_object(Bucket=bucket, Key=POSTED_KEY, Body=json.dumps(posted, indent=1).encode())
        lines.append(f"{'✅' if ok else '❌'} {'' if ok else st.get('fail_reason') or st.get('status')}\n<code>{escape(r['caption'])}</code>")
        if not ok:
            break
    left = sum(1 for r in rows if f"{r['episode']}/{r['which']}" not in posted)
    notify.send("🎵 <b>TikTok</b>: videolar tətbiqdə bildirişdə gözləyir. Yazını kopyalayıb (üstünə basın) paylaşın:\n\n" + "\n\n".join(lines) + f"\n\nNövbədə qalıb: {left}")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("\n## Posted today\n\n" + "\n".join(f"- {x}" for x in lines) + "\n")
    if any(x.startswith("❌") for x in lines):
        raise SystemExit(1)


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "plan":
        plan()
        return
    if len(sys.argv) >= 2 and sys.argv[1] == "daily":
        return daily(int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].strip() else None)
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    want, which, mode = sys.argv[1].strip().lower(), sys.argv[2].strip().lower(), sys.argv[3].strip().lower()
    caption = (sys.argv[4] if len(sys.argv) > 4 else "").strip()
    s3, bucket = tiktok._s3(), os.environ["S3_BUCKET"]
    prefix = os.environ.get("S3_PREFIX", "studio/") + "episodes/"
    keys, token = [], None
    while True:
        kw = {"Bucket": bucket, "Prefix": prefix, **({"ContinuationToken": token} if token else {})}
        r = s3.list_objects_v2(**kw)
        keys += [o["Key"] for o in r.get("Contents", [])]
        if not r.get("IsTruncated"):
            break
        token = r["NextContinuationToken"]
    eps = sorted({k[len(prefix):].split("/")[0] for k in keys if want in k[len(prefix):].split("/")[0].lower()})
    if len(eps) != 1:
        raise SystemExit(f"Episode '{want}' matched {len(eps)} folders: {eps[:20]}")
    ep = eps[0]
    base = f"{prefix}{ep}/"
    work = Path("tiktok_work")
    work.mkdir(exist_ok=True)
    if which == "main":
        cands = [k for k in keys if k.startswith(base) and k.count("/") == base.count("/") and k.endswith(".mp4")]
        key = max(cands, key=len) if cands else None
    else:
        n = which.replace("short", "")
        key = f"{base}shorts/short{n}-teaser.mp4"
        key = key if key in keys else None
    if not key:
        raise SystemExit(f"No {which} video found for {ep}")
    mp4 = work / Path(key).name
    s3.download_file(bucket, key, str(mp4))
    print(f"Episode {ep}: {key} ({mp4.stat().st_size / 1e6:.1f} MB)")
    if not caption:
        doc = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}scenes.json")["Body"].read())
        caption = f"{doc.get('title', ep)}\n{CHANNEL_HINT}\n{' '.join(TT_TAGS)}"
        if which != "main" and f"{base}shorts/shorts.json" in keys:
            infos = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}shorts/shorts.json")["Body"].read())
            info = next((i for i in infos if str(i["n"]) == which.replace("short", "")), None)
            state = json.loads(s3.get_object(Bucket=bucket, Key=f"{os.environ.get('S3_PREFIX', 'studio/')}channel_state.json")["Body"].read())
            main_id = (state["episodes"].get(ep) or {}).get("youtube_video_id")
            if info:
                caption = tt_caption(doc, info, main_id)
    print("Caption:\n" + caption)
    pid = tiktok.post_video(mp4, caption, mode)
    st = tiktok.wait_status(pid)
    msg = f"TikTok {mode}: **{ep} / {which}** → status {st.get('status')} {st.get('fail_reason') or ''}"
    print(msg)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text(msg + "\n\nCaption:\n\n" + caption + "\n")
    if st.get("status") == "FAILED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
