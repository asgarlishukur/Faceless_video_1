"""FREE re-render of a finished episode with a character look change (no Claude, no Gemini, no new voice-over).
Reuses scenes.json + the paid voice cache from R2, patches the cast look, re-renders, deletes the old private
uploads (main + Shorts) only after the new render passed, then uploads the new main video + Shorts.
env: EPISODE (episode id), LOOK_JSON (hero look overrides), EYES (e.g. almond; applied to the hero = first cast entry), DELETE_OLD (true)"""
import json
import os
import shutil
import sys
from pathlib import Path

os.environ["STUDIO_NO_PAID"] = "1"
EP = os.environ["EPISODE"]
os.environ["STUDIO_FOCUS_EP"] = EP
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402
from studio.pipeline import Studio  # noqa: E402
from studio.qa.autofix import qa_loop  # noqa: E402

if os.environ.get("DRY_RUN") != "true":
    notify.send(f"🔁 Pulsuz yenidən render başladı: {EP} (Claude/səs xərci yoxdur)")
s = Studio()
ep = s.state.episode(EP)
d = s.ep_dir(ep)
sp = d / "scenes.json"
doc = json.loads(sp.read_text())
hero_key = next(iter(doc["cast"]))
match = (os.environ.get("HERO_MATCH") or hero_key.split("_")[0]).casefold()  # every cast entry of the hero (kid, adult, old)
over = json.loads(os.environ.get("LOOK_JSON") or "{}")
if os.environ.get("EYES"):
    over["eyes"] = os.environ["EYES"]
eyes_only = [t.strip().casefold() for t in (os.environ.get("EYES_ONLY_MATCH") or "").split(",") if t.strip()]
for key, c in doc["cast"].items():
    if over.get("eyes") and any(t in key.casefold() for t in eyes_only) and match not in key.casefold():
        c.setdefault("look", {})["eyes"] = over["eyes"]  # other East Asian characters: same eye shape, own look
        print("cast (eyes):", key, c.get("name"))
        continue
    if match not in key.casefold() and match not in (c.get("name") or "").casefold():
        print("cast (unchanged):", key, c.get("name"))
        continue
    look = c.setdefault("look", {})
    for k, v in over.items():
        look[k] = {**look.get(k, {}), **v} if isinstance(v, dict) and isinstance(look.get(k), dict) else v
    print("cast (patched):", key, c.get("name"), look)
if os.environ.get("DRY_RUN") == "true":
    raise SystemExit("dry run: nothing changed")
sp.write_text(json.dumps(doc, ensure_ascii=False, indent=1))

old = [v for v in [ep.youtube_video_id, *ep.meta.get("shorts", {}).values()] if v]
print("old uploads:", old)
shutil.rmtree(d / "shorts", ignore_errors=True)  # old cuts have the old look

notify.send("🎨 Yeni personajla render gedir (~30-40 dəq)...")
try:
    rep = qa_loop(sp, s.cfg, s.ledger(ep), print)
except Exception as e:  # noqa: BLE001
    notify.send(f"❌ Render alınmadı, köhnə videolar toxunulmadı: {str(e)[:200]}")
    raise  # renders; voice comes from the cache only (STUDIO_NO_PAID)
if not rep.get("qa_passed"):
    raise SystemExit(f"QA failed: {rep.get('qa_issues', [])[:3]}")
s.sync()

notify.send("✅ Render hazırdır. Köhnə gizli videolar silinir, yeniləri yüklənir...")
ep.meta.setdefault("replaced_videos", []).extend(old)
ep.youtube_video_id, ep.upload_token, ep.meta["shorts"] = None, None, {}
ep.stage, ep.error, ep.attempts = "qa_passed", None, {}
s.state.put(ep)
s.sync()
s._publish(ep, print)  # new main video first: if YouTube refuses (daily limit), the old uploads stay untouched
s.state.put(ep)
s.sync()
if not ep.youtube_video_id:
    notify.send("⚠️ Yeni video yüklənmədi (YouTube limiti?). Köhnə videolar yerində qalır; sabah təkrar edin.")
    raise SystemExit("main upload failed")
notify.send(f"📤 Yeni əsas video yükləndi: https://studio.youtube.com/video/{ep.youtube_video_id}/edit")
if old and os.environ.get("DELETE_OLD", "true") == "true":
    from studio.publish import youtube
    yt = youtube.client()
    for vid in old:
        try:
            yt.videos().delete(id=vid).execute()
            print("deleted old", vid)
        except Exception as e:  # noqa: BLE001
            print("could not delete", vid, e)
s._shorts(ep, print)
s.sync()
print(f"{ep.id}: {ep.stage} main={ep.youtube_video_id} shorts={ep.meta.get('shorts')}")
# owner-made Shorts thumbnail on the new Shorts (upload_short does not set one)
from studio.publish.youtube import CUSTOM_THUMBS, client, custom_thumbnail  # noqa: E402
from googleapiclient.http import MediaFileUpload  # noqa: E402
lines = []
main_thumb = custom_thumbnail(ep.person)
if main_thumb:
    short_thumb = main_thumb.with_name(main_thumb.stem + "-short.jpg")
    if short_thumb.exists():
        for vid in ep.meta.get("shorts", {}).values():
            try:
                client().thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(short_thumb), mimetype="image/jpeg")).execute()
                lines.append(f"🖼 Shorts thumbnail ✅ https://youtube.com/shorts/{vid}")
            except Exception as e:  # noqa: BLE001
                lines.append(f"🖼 Shorts thumbnail ❌ {vid}: {str(e)[:120]}")
n_sh = len(ep.meta.get("shorts", {}))
notify.send(f"🏁 Hazırdır (pulsuz): {ep.person}\nƏsas video: https://studio.youtube.com/video/{ep.youtube_video_id}/edit\n"
            f"Shorts: {n_sh}/3" + ("" if n_sh >= 3 else " (qalanı YouTube limiti səbəbindən sabah)") + "\n" + "\n".join(lines))
