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
CHANNEL_HINT = "Tam video YouTube-da: Men Filankes"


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
    names = []
    for t in base["hashtags"][:1]:  # only the hero's famous name, not the childhood ones ("Balaca Nikola", "İsgəndər, 12 yaş")
        for a, b in (cfg.get("name_fix") or {}).items():
            t = t.replace(a.replace(" ", ""), b.replace(" ", ""))
        names.append(t)
    tags = list(dict.fromkeys(names + TT_TAGS))[:8]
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


GAP_S = 90  # seconds between uploads, so the TikTok inbox order matches the numbering


def cover_file(e: dict, which: str) -> Path | None:
    """The owner-made cover of this Short (assets/custom_thumbnails, mapped by its YouTube id), if there is one."""
    v = ((e.get("meta") or {}).get("shorts") or {}).get(which.replace("short", ""))
    vid = v.get("id") or v.get("video_id") if isinstance(v, dict) else v
    d = Path(__file__).resolve().parents[1] / "assets" / "custom_thumbnails"
    name = json.loads((d / "map.json").read_text()).get("_by_id", {}).get(vid)
    return d / name if name and (d / name).exists() else None


def guide(idx: int, tag: str, cap: str, mp4: Path, log=print, cover: Path | None = None):
    """Telegram: one message per video with its first frame (what the TikTok inbox shows), number and caption."""
    import subprocess
    from html import escape

    from studio import notify

    png = mp4.with_suffix(".jpg")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", str(mp4), "-frames:v", "1", "-vf", "scale=540:-2", str(png)],
                   check=False)
    ep, which = tag.split("/")
    text = (f"🎵 <b>TikTok #{idx}</b>: {escape(ep.replace('manual-', '').replace('-', ' ').title())}, Short {which[-1]}\n"
            f"TikTok inbox-da bu kadrla açılan video. Yazını kopyalayın:\n\n<code>{escape(cap)}</code>")
    notify.send(text, photo=png if png.exists() else None, log=log)
    if cover:
        ok = notify.send(f"🖼 Yuxarıdakı videonun (#{idx}) üzlüyü budur. Şəkli yadda saxlayın, TikTok-da üzlük kimi seçin.",
                         photo=cover, log=log)
        print(f"   cover {cover.name}: {'sent' if ok else 'NOT sent'}")


def _short_file(s3, bucket, pre, tag):
    ep, which = tag.split("/")
    base = f"{pre}episodes/{ep}/"
    doc = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}scenes.json")["Body"].read())
    infos = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}shorts/shorts.json")["Body"].read())
    info = next(i for i in infos if f"short{i['n']}" == which)
    return doc, info, f"{base}shorts/{Path(info['mp4']).name}"


def resend_guides():
    """Re-sends the Telegram guide for everything already sent to TikTok, in sending order (no upload)."""
    s3, bucket = tiktok._s3(), os.environ["S3_BUCKET"]
    pre = os.environ.get("S3_PREFIX", "studio/")
    posted = json.loads(s3.get_object(Bucket=bucket, Key=POSTED_KEY)["Body"].read())
    state = json.loads(s3.get_object(Bucket=bucket, Key=f"{pre}channel_state.json")["Body"].read())
    work = Path("tiktok_work")
    work.mkdir(exist_ok=True)
    for idx, (tag, v) in enumerate(sorted(posted.items(), key=lambda kv: kv[1].get("ts", "")), 1):
        if v.get("skipped"):
            continue
        doc, info, key = _short_file(s3, bucket, pre, tag)
        cap = v.get("caption") or tt_caption(doc, info, (state["episodes"].get(tag.split("/")[0]) or {}).get("youtube_video_id"))
        mp4 = work / f"{tag.replace('/', '-')}.mp4"
        s3.download_file(bucket, key, str(mp4))
        guide(idx, tag, cap, mp4)
        print(f"guide #{idx} {tag}")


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
        if lines:
            time.sleep(GAP_S)
        pid = tiktok.post_video(mp4, r["caption"], mode)
        st = tiktok.wait_status(pid)
        ok = st.get("status") in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX")
        if ok:
            posted[f"{r['episode']}/{r['which']}"] = {"publish_id": pid, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                      "caption": r["caption"]}
            s3.put_object(Bucket=bucket, Key=POSTED_KEY, Body=json.dumps(posted, indent=1).encode())
            guide(len(posted), f"{r['episode']}/{r['which']}", r["caption"], mp4)
        lines.append(f"{'✅' if ok else '❌'} {'' if ok else st.get('fail_reason') or st.get('status')}\n<code>{escape(r['caption'])}</code>")
        if not ok:
            break
    left = sum(1 for r in rows if f"{r['episode']}/{r['which']}" not in posted)
    print(f"TikTok: {len(lines)} tried today, {left} left in the queue")
    failed = [x for x in lines if x.startswith("❌")]
    if failed:  # each sent video already has its own guide message: no extra daily summary
        notify.send("🎵 TikTok-a göndərilmədi:\n" + "\n".join(failed))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write("\n## Posted today\n\n" + "\n".join(f"- {x}" for x in lines) + "\n")
    if any(x.startswith("❌") for x in lines):
        raise SystemExit(1)


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "plan":
        plan()
        return
    if len(sys.argv) >= 2 and sys.argv[1] == "guides":
        return resend_guides()
    if len(sys.argv) >= 2 and sys.argv[1] == "daily":
        return daily(int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2].strip() else None)
    if len(sys.argv) < 4:
        raise SystemExit(__doc__)
    want, which, mode = sys.argv[1].strip().lower(), sys.argv[2].strip().lower(), sys.argv[3].strip().lower()
    caption_in = (sys.argv[4] if len(sys.argv) > 4 else "").strip()
    for w in want.split(","):  # several episodes in one run, oldest first; the first refusal stops the run
        if w.strip():
            post_one_episode(w.strip(), which, mode, caption_in)


def post_one_episode(want: str, which: str, mode: str, caption_in: str = ""):
    """which: main | short1 | short2,short3 | shorts (= every cut Short). Marks posted.json, reports captions to Telegram."""
    from html import escape

    from studio import notify

    s3, bucket = tiktok._s3(), os.environ["S3_BUCKET"]
    pre = os.environ.get("S3_PREFIX", "studio/")
    state = json.loads(s3.get_object(Bucket=bucket, Key=f"{pre}channel_state.json")["Body"].read())
    eps = [e for e in state["episodes"].values() if want in e["id"].lower() or want in (e.get("person") or "").lower()]
    if len(eps) != 1:
        raise SystemExit(f"Episode '{want}' matched {len(eps)}: {[e['id'] for e in eps][:20]}")
    e = eps[0]
    base = f"{pre}episodes/{e['id']}/"
    doc = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}scenes.json")["Body"].read())
    try:
        infos = json.loads(s3.get_object(Bucket=bucket, Key=f"{base}shorts/shorts.json")["Body"].read())
    except Exception:
        infos = []
    try:
        posted = json.loads(s3.get_object(Bucket=bucket, Key=POSTED_KEY)["Body"].read())
    except Exception:
        posted = {}
    # An episode that was remade (e.g. 2D -> 3D) must never go to TikTok again, not even from tiktok-daily
    old = [f"{x}/short{n}" for x in tt_cfg().get("replaced_episodes") or [] for n in (1, 2, 3)]
    new = {t: {"skipped": "replaced by a remake", "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
           for t in old if t not in posted}
    if new:
        posted.update(new)
        s3.put_object(Bucket=bucket, Key=POSTED_KEY, Body=json.dumps(posted, indent=1).encode())
        print(f"marked as replaced: {sorted(new)}")
    if which == "shorts":
        items = [f"short{i['n']}" for i in infos]
    else:
        items = [w.strip() for w in which.split(",") if w.strip()]
    work = Path("tiktok_work")
    work.mkdir(exist_ok=True)
    lines = []
    for w in items:
        tag = f"{e['id']}/{w}"
        if tag in posted and os.environ.get("RESEND") != "true":
            print(f"skip {tag}: already sent to TikTok")
            continue
        if w == "main":
            key, cap = f"{base}{e['id']}.mp4", f"{doc.get('title', e['person'])}\n{' '.join(TT_TAGS)}"
        else:
            info = next((i for i in infos if f"short{i['n']}" == w), None)
            if not info:
                raise SystemExit(f"No {w} for {e['id']}")
            key, cap = f"{base}shorts/{Path(info['mp4']).name}", tt_caption(doc, info, e.get("youtube_video_id"))
        cap = caption_in or cap
        mp4 = work / f"{e['id']}-{w}.mp4"
        s3.download_file(bucket, key, str(mp4))
        print(f"== {tag} ({mp4.stat().st_size / 1e6:.1f} MB)\n{cap}")
        if post_one_episode.sent:
            time.sleep(GAP_S)
        post_one_episode.sent += 1
        pid = tiktok.post_video(mp4, cap, mode)
        st = tiktok.wait_status(pid)
        ok = st.get("status") in ("PUBLISH_COMPLETE", "SEND_TO_USER_INBOX")
        if ok:
            posted[tag] = {"publish_id": pid, "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "caption": cap}
            s3.put_object(Bucket=bucket, Key=POSTED_KEY, Body=json.dumps(posted, indent=1).encode())
            guide(list(posted).index(tag) + 1, tag, cap, mp4, cover=cover_file(e, w))
        lines.append(f"{'✅' if ok else '❌ ' + str(st.get('fail_reason') or st.get('status'))}\n<code>{escape(cap)}</code>")
        if not ok:
            break
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"## {e['id']}\n\n" + ("\n\n".join(lines) or "nothing sent") + "\n\n")
    if any(x.startswith("❌") for x in lines):
        raise SystemExit(1)


post_one_episode.sent = 0  # uploads tried in this run


if __name__ == "__main__":
    main()
