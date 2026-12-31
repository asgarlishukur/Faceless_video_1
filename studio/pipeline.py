"""Automated operation: weekly planning + production, daily resume/analytics. Safe to re-run at any time."""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import traceback
from pathlib import Path
from zoneinfo import ZoneInfo

from . import config, llm
from .costs import BudgetExceeded, CostLedger
from .state import STAGES, ChannelState, Episode, run_lock

DAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def week_slots(cfg: dict, week_start: dt.date) -> list[str]:
    tz = ZoneInfo(cfg["channel"]["timezone"])
    hh, mm = map(int, cfg["channel"]["publish_time"].split(":"))
    out = []
    for d in cfg["channel"]["publish_days"]:
        local = dt.datetime.combine(week_start + dt.timedelta(days=DAYS[d]), dt.time(hh, mm), tz)
        out.append(local.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z"))
    return sorted(out)


def next_monday(today: dt.date | None = None) -> dt.date:
    t = today or dt.date.today()
    return t + dt.timedelta(days=(7 - t.weekday()) % 7 or 7)


class Studio:
    def __init__(self, log=print):
        self.cfg = config.channel()
        self.root = config.data_root()
        from .storage import get_storage

        self.storage = get_storage(self.cfg)
        self.log = log
        self.storage.pull(self.root)
        self.state = ChannelState(self.root)

    def sync(self):
        self.state.save()
        self.storage.push(self.root)

    def duplicate_of(self, ep: Episode) -> str | None:
        """Another episode about the same person that already has a script or a video: never make a second one."""
        me = (ep.person or "").casefold().replace("_", " ")
        for o in self.state.episodes():
            if o.id == ep.id or (o.person or "").casefold().replace("_", " ") != me:
                continue
            if o.youtube_video_id or (o.at_least("scripted")):
                return o.id
        return None

    def ep_dir(self, ep: Episode) -> Path:
        return self.root / "episodes" / ep.id

    def real_month_spend(self, exclude: str | None = None) -> float:
        """This month's spend from the cost ledgers themselves (the state counter double-counted resumed runs)."""
        import glob
        import time as _t

        month, tot = _t.strftime("%Y-%m"), 0.0
        files = glob.glob(str(self.root / "episodes" / "*" / "costs.json")) + glob.glob(str(self.root / "weekly_costs" / "*.json"))
        for f in files:
            if exclude and Path(f).parent.name == exclude:
                continue
            try:
                d = json.loads(Path(f).read_text())
            except Exception:
                continue
            tot += sum(e.get("usd", 0) for e in (d if isinstance(d, list) else d.get("entries", [])) if str(e.get("ts", "")).startswith(month))
        return round(tot, 2)

    def ledger(self, ep: Episode) -> CostLedger:
        return CostLedger(self.ep_dir(ep) / "costs.json", ep.id, self.cfg["budget"]["per_episode_usd"],
                          self.real_month_spend(exclude=ep.id), self.cfg["budget"]["per_month_usd"])

    # ------------------------------------------------------------------ planning
    def plan_week(self, week_start: dt.date) -> list[Episode]:
        wk = week_start.isoformat()
        if wk in self.state.data["weeks"]:
            return self.state.episodes(wk)
        from .analytics import load
        from .topics import select_week, slug

        self.log(f"Planning week of {wk}")
        led = CostLedger(self.root / "weekly_costs" / f"{wk}.json", f"week-{wk}", 1.0, self.state.month_spend(), self.cfg["budget"]["per_month_usd"])
        picked = select_week(self.state, load(self.root), self.cfg, week_start, led, self.log)
        slots = week_slots(self.cfg, week_start)
        eps = []
        for i, c in enumerate(picked):
            main = i < len(slots)
            ep = Episode(id=f"{wk}-{slug(c['person'])}", person=c.get("wiki", c["person"]), qid=c.get("qid"), angle=c["angle"],
                         question=c.get("question", c["angle"]), category=c["category"], slot=slots[i] if main else None,
                         role="main" if main else "backup", meta={"score": c["score"], "trending": c.get("trending"),
                                                                    "anniversary": c.get("anniversary_note")})
            self.state.put(ep)
            eps.append(ep)
        self.state.data["weeks"][wk] = [e.id for e in eps]
        self.state.add_month_spend(led.total())
        self.sync()
        from html import escape

        from . import notify

        lines = [f"🗓 <b>{wk} həftəsi üçün mövzular seçildi</b>"]
        lines += [f"{'▶️' if e.role == 'main' else '↪️ ehtiyat:'} {escape(e.person)} — {escape(e.angle or '')}" for e in eps]
        notify.send("\n".join(lines), log=self.log)
        return eps

    # ------------------------------------------------------------------ one video at a time
    def refresh_published(self):
        """Mark episodes whose YouTube video is now public as published (cheap videos.list call)."""
        try:
            from .publish import youtube

            if not youtube.available():
                self.log("   publish-status check skipped: YouTube credentials not available")
                return
            ids = [e.youtube_video_id for e in self.state.episodes() if e.youtube_video_id and e.stage != "published"]
            st = youtube.video_status(ids) if ids else {}
            self.log(f"   publish status: " + ", ".join(f"{i}={st.get(i, {}).get('privacy', 'missing')}" for i in ids))
            for e in self.state.episodes():
                if e.youtube_video_id and st.get(e.youtube_video_id, {}).get("privacy") == "public" and e.stage != "published":
                    e.advance("published")
                    self.state.put(e)
        except Exception as e:  # never block production on a status check failure; the gate below stays closed
            self.log(f"   publish-status check failed: {e}")

    def awaiting_post(self, exclude: str | None = None) -> Episode | None:
        """Owner's rule (2026-12-07): no new video is made until the previous finished one is posted publicly."""
        if not self.cfg.get("production", {}).get("wait_until_previous_published", True):
            return None
        if os.environ.get("STUDIO_IGNORE_WAIT") == "true":  # owner explicitly approved this one run despite waiting videos
            return None
        waiting = self.waiting_videos(exclude)
        return waiting[0] if waiting else None

    def waiting_videos(self, exclude: str | None = None) -> list[Episode]:
        """Every finished video that is not public yet: rendered, or on YouTube but still private/scheduled."""
        eps = self.state.episodes()
        rejected = set(self.cfg.get("production", {}).get("rejected_videos", []))
        posted = {e.person for e in eps if e.stage == "published"}
        out = []
        for e in eps:
            if e.id == exclude or e.stage == "published":
                continue
            if e.youtube_video_id in rejected or e.id in rejected:  # owner disliked it and made it private on purpose
                continue
            if not (e.stage in ("built", "qa_passed", "uploaded", "scheduled") or e.youtube_video_id):
                continue
            if e.person in posted:  # a copy of a person whose video is already public (e.g. the Newton duplicate)
                continue
            out.append(e)
        return out

    # ------------------------------------------------------------------ production
    def run_episode(self, ep: Episode) -> Episode:
        if ep.stage == "failed":  # nothing to do here (resume is explicit); also avoids a ghost Telegram heartbeat (2026-12-16)
            return ep
        if ep.at_least("built") and os.environ.get("STUDIO_STOP_AFTER") == "voice":
            return ep  # nothing to voice or render any more
        if not ep.at_least("built"):
            blocker = self.awaiting_post(exclude=ep.id)
            if blocker:  # checked before any paid step (script, voice, render)
                self.log(f"   paused: waiting until {blocker.id} ({blocker.person}, stage {blocker.stage}, video {blocker.youtube_video_id}) is posted publicly")
                return ep
        dup = self.duplicate_of(ep) if not ep.at_least("scripted") else None
        if dup:
            self.log(f"   skipped: duplicate of {dup} (same person already has a script/video)")
            ep.stage, ep.error = "failed", f"duplicate of {dup}"
            self.state.put(ep)
            return ep
        if getattr(self, "no_new_writing", False) and ep.stage in ("planned", "researched"):
            # daily maintenance never starts Claude work: scripts are written only by the weekly run (or by hand)
            self.log(f"   skipped: needs a new script (only the weekly run writes scripts)")
            return ep
        d = self.ep_dir(ep)
        d.mkdir(parents=True, exist_ok=True)
        led = self.ledger(ep)
        before = led.total()
        from .notify import Progress

        prog = Progress(ep.person, self.log)  # pinned in Telegram, so keep it short (the angle can be 2000 chars)
        plog = prog.wrap_log(self.log)
        resume_at = {"planned": "research", "researched": "script", "scripted": "voice", "built": "voice", "qa_passed": "upload"}
        prog.done_until(resume_at.get(ep.stage, "research"))
        try:
            prog.render_total = len(json.loads((d / "scenes.json").read_text())["scenes"])
        except Exception:  # not written yet
            pass
        try:
            if ep.stage == "planned":
                from .research import research

                prog.set("research", "run")
                res = research(ep.person, d)
                if not res["quality"]["ok"]:
                    raise RuntimeError(f"not enough reliable sources: {res['quality']}")
                ep.qid = ep.qid or res["qid"]
                ep.advance("researched")
                self._save(ep, led, before)
            if ep.stage == "researched":
                scenes = d / "scenes.json"
                if not scenes.exists():
                    if not llm.available():
                        raise RuntimeError("ANTHROPIC_API_KEY missing: cannot write the script")
                    from .writer import write_scenes, write_script

                    res = json.loads((d / "research.json").read_text())
                    prog.set("script", "run")
                    if (d / "script.json").exists():  # written in an earlier run: reuse, never pay for it twice
                        script = json.loads((d / "script.json").read_text())
                        self.log("   script already written: reusing script.json")
                    else:
                        script = write_script(res, ep, self.cfg, led, d / "script.json")
                    prog.set("scenes", "run")
                    write_scenes(script, res, ep, self.cfg, led, scenes, on_piece=lambda f: self.storage.push(self.root, [f]))
                ep.advance("scripted")
                self._save(ep, led, before)
                if os.environ.get("STUDIO_STOP_AFTER") == "scripted":
                    self.log(f"   STUDIO_STOP_AFTER=scripted: stopping ({len(json.loads(scenes.read_text())['scenes'])} scenes)")
                    return ep
            if ep.stage == "scripted" and os.environ.get("STUDIO_STOP_AFTER") == "voice":  # the 3D render then runs on several machines
                from .build import build_episode

                build_episode(d / "scenes.json", log=plog, voice_only=True)
                self._save(ep, led, before)
                prog.set("render", "run", "paralel maşınlarda")  # else the pinned message says "voice" during the whole 3D render (2026-12-29)
                return ep
            if ep.stage in ("scripted", "built"):
                from .qa.autofix import qa_loop

                rep = qa_loop(d / "scenes.json", self.cfg, led, plog)
                ep.advance("built")
                if not rep["qa_passed"]:
                    raise RuntimeError(f"QA failed after fixes: {rep.get('blocking_issues', rep['qa_issues'])[:3]}")
                ep.advance("qa_passed")
                self._save(ep, led, before)
            if ep.stage == "qa_passed":
                prog.set("upload", "run")
                self._publish(ep, plog)
                if prog.state["upload"] == "run":
                    prog.set("upload", "done", "private" if ep.stage == "uploaded" else ("planlaşdırıldı" if ep.stage == "scheduled" else None))
                self._save(ep, led, before)
                self._notify_ready(ep)
            if ep.stage in ("uploaded", "scheduled") or (ep.stage == "qa_passed" and ep.meta.get("dry_run")):
                self._shorts(ep, plog)
                if prog.state["shorts"] == "run":
                    made = len(ep.meta.get("shorts") or {})
                    prog.set("shorts", "done", f"{made} ədəd yükləndi" if made else "alınmadı")
        except BudgetExceeded as e:
            prog.fail(f"büdcə limiti: {e}")
            ep.stage, ep.error = "failed", f"budget: {e}"
            self._notify_failed(ep)
            self._save(ep, led, before)
        except Exception as e:
            ep.attempts[ep.stage] = ep.attempts.get(ep.stage, 0) + 1
            ep.error = f"{type(e).__name__}: {e}"
            prog.fail(ep.error)
            self.log(f"   ! {ep.id} at {ep.stage}: {ep.error}")
            (d / "last_error.txt").write_text(traceback.format_exc())
            self.log("     " + "     ".join(traceback.format_exc().splitlines(True)[-6:]))
            if ep.attempts[ep.stage] >= self.cfg.get("max_attempts_per_stage", 2):
                ep.stage = "failed"
                self._notify_failed(ep)
            self._save(ep, led, before)
        return ep

    def _shorts(self, ep: Episode, log=None):
        """N vertical Shorts from the finished video (ffmpeg only, free). Never fails the episode; resumes where it stopped."""
        log = log or self.log
        n = int(os.environ.get("STUDIO_SHORTS_N") or self.cfg.get("shorts", {}).get("per_episode", 0))  # owner may ask for fewer per episode
        done = ep.meta.setdefault("shorts", {})
        if n <= 0 or len(done) >= n:
            return
        from html import escape

        from . import notify
        from .shorts import make_shorts, short_metadata

        d = self.ep_dir(ep)
        import faulthandler
        import sys as _sys
        faulthandler.dump_traceback_later(600, repeat=True, file=_sys.stderr)  # a silent 50-min hang happened here (2026-12-15): show where
        try:
            log("   shorts: cutting...")
            shorts = make_shorts(d, n, log)
            if ep.meta.get("dry_run") or not ep.youtube_video_id:
                log(f"   {len(shorts)} shorts made (not uploaded: main video was not uploaded)")
                return
            from .publish import youtube

            doc = json.loads((d / "scenes.json").read_text())
            for info in shorts:
                key = str(info["n"])
                if key in done:
                    continue
                meta = short_metadata(doc, info, ep.youtube_video_id, self.cfg["channel"]["language"])
                done[key] = youtube.upload_short(Path(info["mp4"]), meta, self.cfg, f"{ep.id}-short{info['n']}", log)
                self.state.put(ep)
                self.sync()
                youtube.comment_link(done[key], f"👉 Davamı tam videoda: https://youtu.be/{ep.youtube_video_id}", log)
                notify.send(f"🎬 <b>Short {info['n']}/{n}</b> yükləndi (private): {escape(meta['title'])}\n"
                            f"https://youtube.com/shorts/{done[key]} ({info['duration']:.0f} san)\n"
                            f"🔗 Related video (əl ilə, 10 san): https://studio.youtube.com/video/{done[key]}/edit → "
                            f"\"Related video\" → https://youtu.be/{ep.youtube_video_id}", log=log)
        except Exception as e:
            log(f"   ! shorts: {type(e).__name__}: {e}")
            notify.send(f"⚠️ Shorts alınmadı ({escape(ep.person)}): {escape(str(e)[:200])}. Növbəti işə salınmada davam edəcək.", log=log)
        finally:
            faulthandler.cancel_dump_traceback_later()
        self.state.put(ep)
        self.sync()

    def _notify_ready(self, ep: Episode):
        from html import escape

        from . import notify

        if not notify.enabled() or ep.meta.get("notified_ready"):
            return
        d = self.ep_dir(ep)
        try:
            title = json.loads((d / "youtube_metadata.json").read_text())["title"]
        except Exception:
            title = ep.person
        lines = [f"✅ <b>Video hazırdır</b>", escape(title), f"Xərc: ${ep.cost_usd:.2f}"]
        if ep.youtube_video_id:
            when = f"yayım vaxtı {ep.slot}" if ep.stage == "scheduled" else "private (yalnız siz görürsünüz)"
            lines.append(f"YouTube: https://youtu.be/{ep.youtube_video_id} — {when}")
        else:
            lines.append("YouTube-a yüklənməyib (test rejimi). Videonu run səhifəsindən yükləyə bilərsiniz.")
        if notify.run_url():
            lines.append(notify.run_url())
        if notify.send("\n".join(lines), d / "thumbnail.jpg", self.log):
            ep.meta["notified_ready"] = True
            self.state.put(ep)

    def _notify_failed(self, ep: Episode):
        from html import escape

        from . import notify

        msg = f"❌ <b>Video alınmadı</b>: {escape(ep.person)}\nSəbəb: {escape((ep.error or '')[:300])}"
        if notify.run_url():
            msg += "\n" + notify.run_url()
        notify.send(msg, log=self.log)

    def _save(self, ep, led, before):
        ep.cost_usd = led.total()
        self.state.put(ep)
        self.state.add_month_spend(led.total() - before)
        self.state.data["month_spend"]  # noqa
        self.sync()

    def _publish(self, ep: Episode, log=None):
        log = log or self.log
        from .publish import youtube
        from .publish.metadata import build_metadata

        d = self.ep_dir(ep)
        doc = json.loads((d / "scenes.json").read_text())
        report = json.loads((d / "build_report.json").read_text())
        trending = [ep.person.replace(" ", "")] if ep.meta.get("trending") else []
        meta = build_metadata(doc, report, self.cfg["channel"]["language"], trending)
        (d / "youtube_metadata.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        production = self.cfg["mode"] == "production"
        if not youtube.available():
            log("   YouTube credentials missing: dry-run (metadata written, nothing uploaded)")
            ep.meta["dry_run"] = True
            return
        if not production and not self.cfg["youtube"].get("upload_in_test_mode", False):
            log("   test mode: not uploading (set youtube.upload_in_test_mode: true to upload as private)")
            ep.meta["dry_run"] = True
            return
        publish_at = ep.slot if production else None
        if production and ep.slot and dt.datetime.fromisoformat(ep.slot.replace("Z", "+00:00")) < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=30):
            publish_at = None  # slot already passed: upload private, the daily job will flag it
        youtube.upload(ep, self.state, Path(report["mp4"]), Path(report["thumbnail"]), Path(report["srt"]), meta, self.cfg, publish_at, self.log,
                       saved=lambda: self.storage.push(self.root, [self.state.path]))
        ep.advance("scheduled" if publish_at else "uploaded")
        self.state.mark_used(ep)

    def produce_week(self, week_start: dt.date):
        self.refresh_published()
        blocker = self.awaiting_post()
        if blocker and week_start.isoformat() not in self.state.data["weeks"]:
            # do not even plan topics (an LLM call) while a finished video waits to be posted
            names = ", ".join(dict.fromkeys(e.person for e in self.waiting_videos()))
            msg = f"⏸ Yeni video hazırlanmır. Əvvəlcə hazır videolar public olmalıdır: {names}."
            self.log(msg)
            if not getattr(self, "no_new_writing", False):
                from . import notify
                notify.send(msg, log=self.log)
            return
        eps = self.plan_week(week_start)
        mains = [e for e in eps if e.role == "main"]
        backups = [e for e in eps if e.role == "backup"]
        for ep in mains:
            ep = self.state.episode(ep.id)
            if ep.stage in ("scheduled", "uploaded", "published"):
                continue
            self.log(f"Episode {ep.id} [{ep.stage}]")
            ep = self.run_episode(ep)
            while ep.stage == "failed" and backups:
                b = self.state.episode(backups.pop(0).id)
                self.log(f"   -> switching slot {ep.slot} to backup {b.id}")
                b.slot, b.role = ep.slot, "main"
                ep.slot = None
                self.state.put(ep)
                self.state.put(b)
                ep = self.run_episode(b)


# ---------------------------------------------------------------------- CLI
def cmd_weekly(a):
    s = Studio()
    with run_lock(s.root):
        week = dt.date.fromisoformat(a.week) if a.week else next_monday()
        if getattr(a, "retry_failed", False):
            for ep in s.state.episodes(week.isoformat()):
                if ep.stage != "failed":
                    continue
                d = s.ep_dir(ep)  # resume from the last finished step, never redo it
                to = "scripted" if (d / "scenes.json").exists() else "researched" if (d / "research.json").exists() else "planned"
                s.log(f"retry: {ep.id} -> {to} (was: {ep.error})")
                ep.stage, ep.error, ep.attempts = to, None, {}
                s.state.put(ep)
            s.sync()
        s.produce_week(week)
        _report(s, week)
        s.sync()


def cmd_daily(a):
    s = Studio()
    s.no_new_writing = True
    with run_lock(s.root):
        # finish (render/upload) anything already scripted for the current and next week; never write new scripts here
        today = dt.date.today()
        for wk in sorted(s.state.data["weeks"])[-2:]:
            if dt.date.fromisoformat(wk) + dt.timedelta(days=7) < today:
                continue  # stale week: its slots are in the past
            s.produce_week(dt.date.fromisoformat(wk))
        from .publish import youtube

        if youtube.available():
            ids = [e.youtube_video_id for e in s.state.episodes() if e.youtube_video_id]
            st = youtube.video_status(ids) if ids else {}
            for e in s.state.episodes():
                if e.youtube_video_id and st.get(e.youtube_video_id, {}).get("privacy") == "public" and e.stage != "published":
                    e.advance("published")
                    s.state.put(e)
            from .analytics import refresh

            refresh(s.root, s.state, s.log)
        s.sync()


def _report(s: Studio, week: dt.date):
    from .analytics import load, weekly_report

    upcoming = [{"person": e.person, "question": e.question, "score": e.meta.get("score")} for e in s.state.episodes(week.isoformat())]
    p = weekly_report(s.root, s.state, load(s.root), upcoming, s.root / "reports" / f"{dt.date.today().isoformat()}.md")
    print(p.read_text())
    import os

    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(p.read_text())


def cmd_report(a):
    s = Studio()
    _report(s, next_monday())


def cmd_status(a):
    s = Studio()
    for e in sorted(s.state.episodes(), key=lambda e: (e.slot or "~", e.id)):
        print(f"{e.slot or '(backup)':26} {e.stage:10} ${e.cost_usd:5.2f} {e.youtube_video_id or '-':12} {e.id}  {e.error or ''}")


def cmd_episode(a):
    """Produce one episode for a person/angle right now (outside the weekly plan)."""
    from .topics import slug

    if getattr(a, "from_dir", None):  # owner 2026-12-19: script + scenes written in the chat, committed to episodes/<dir>/
        src = Path(a.from_dir)
        info = json.loads((src / "episode.json").read_text())
        a.person, a.angle = info["person"], info.get("angle") or info["person"]
        a.question, a.category = info.get("question") or a.question, info.get("category") or a.category
        a.id = a.id or info.get("id") or f"chat-{src.name}"
        a.scenes = str(src / "scenes.json")
    if not a.person or not a.angle:
        raise SystemExit("episode: give PERSON --angle ..., or --from-dir episodes/<dir>")
    os.environ.setdefault("STUDIO_FOCUS_EP", a.id or f"manual-{slug(a.person)}")
    import faulthandler
    import sys as _sys
    faulthandler.dump_traceback_later(1500, repeat=True, file=_sys.stderr)  # silent hangs (2026-12-15): print where every 25 min
    print("   loading state from storage...", flush=True)
    s = Studio()
    ep = Episode(id=a.id or f"manual-{slug(a.person)}", person=a.person, qid=None, angle=a.angle, question=a.question or a.angle,
                 category=a.category, slot=None)
    if ep.id in s.state.data["episodes"]:
        ep = s.state.episode(ep.id)
        if ep.stage == "failed":  # resume from the last finished step, never redo (or re-pay for) it
            d = s.ep_dir(ep)
            to = "scripted" if (d / "scenes.json").exists() else "researched" if (d / "research.json").exists() else "planned"
            s.log(f"resume: {ep.id} -> {to} (was: {ep.error})")
            ep.stage, ep.error, ep.attempts = to, None, {}
    if a.scenes:
        d = s.ep_dir(ep)
        d.mkdir(parents=True, exist_ok=True)
        shutil.copy(a.scenes, d / "scenes.json")
        for extra in ("script.json", "episode.json"):  # kept next to the video for later Shorts/retitles (no API use)
            if (Path(a.scenes).parent / extra).exists() and getattr(a, "from_dir", None):
                shutil.copy(Path(a.scenes).parent / extra, d / extra)
        if ep.stage == "planned":
            ep.advance("scripted", "scenes.json supplied")
    s.state.put(ep)
    s.refresh_published()
    ep = s.state.episode(ep.id)
    if ep.stage == "published":  # owner already made the main video public, but its Shorts are missing: finish only those (free)
        s._shorts(ep)
        s.sync()
        print(f"{ep.id}: published, shorts {ep.meta.get('shorts', {})}")
        return
    ep.error = None  # a resumed run must not end "failed" because of the previous run's error (Che, 2026-12-26)
    ep = s.run_episode(ep)
    s.sync()
    print(f"{ep.id}: {ep.stage} {ep.error or ''}")
    if ep.stage == "failed" or ep.error:  # let the workflow's auto-resume step see it
        Path("last_error.txt").write_text(f"{ep.stage}: {ep.error or ''}"[:400])
        raise SystemExit(1)


def cmd_estimate(a):
    from .costs import pricing

    pr = pricing()
    A = pr["assumptions"]
    cfg = config.channel()
    model = cfg["llm"]["model"]
    p = pr["llm"].get(model, pr["llm"]["default"])
    rows = []
    llm_usd = sum((c["input"] * p["input_per_1m"] + c["output"] * p["output_per_1m"]) / 1e6 for c in A["llm_calls"])
    rows.append(("Text (Claude %s: research notes, script, scenes.json, repair, metadata)" % model, llm_usd))
    tts_paid = A["narration_chars"] * pr["tts"]["azure"]["usd_per_1m_chars"] / 1e6
    rows.append(("Voice (Azure neural, %d chars; repeats for fixes ~10%%)" % A["narration_chars"], tts_paid * 1.1))
    img = A["new_images"] * pr["image"]["fal"]["usd_per_image"]
    rows.append(("Images (%d new assets; code-drawn catalog is free)" % A["new_images"], img))
    vq = pr["video_qa"]["gemini-3.5-flash-lite"]
    qa = A["qa_passes"] * (A["minutes"] * 60 * vq["tokens_per_second"] * vq["input_per_1m"] + 2000 * vq["output_per_1m"]) / 1e6
    rows.append(("Video QA (Gemini 2.5 Flash, %d passes)" % A["qa_passes"], qa))
    rows.append(("Render (GitHub Actions, %d min; free on public repo)" % A["render_minutes"], A["render_minutes"] * pr["compute"]["github_actions"]["usd_per_minute"]))
    rows.append(("Storage (R2, %.1f GB; first 10 GB free)" % A["storage_gb_per_episode"], 0.0))
    per_ep = sum(r[1] for r in rows)
    n = A["episodes_per_month"]
    print(f"Per episode ({A['minutes']} min):")
    for name, usd in rows:
        print(f"  {usd:7.3f} $  {name}")
    print(f"  {per_ep:7.3f} $  TOTAL per episode (list prices)")
    free_chars = pr["tts"]["azure"]["free_chars_per_month"]
    tts_month_paid = max(0, n * A["narration_chars"] * 1.1 - free_chars) * pr["tts"]["azure"]["usd_per_1m_chars"] / 1e6
    month = (per_ep - tts_paid * 1.1) * n + tts_month_paid + pr["llm"][model]["input_per_1m"] * 0  # weekly topic scoring included in llm_calls
    priv = max(0, n * A["render_minutes"] + 30 * 4 - 2000) * pr["compute"]["github_actions_private_overage"]["usd_per_minute"]
    print(f"\nPer month ({n} episodes): {month:.2f} $  (Azure F0 free tier covers {free_chars:,} chars/month)")
    print(f"  private GitHub repo extra: {priv:.2f} $ (2,000 free minutes/month)")
    print(f"  worst case with every episode needing 2 full re-renders + 3 repair rounds: ~{month * 1.8:.2f} $")
    print(f"  budget limits in config: {cfg['budget']['per_episode_usd']} $/episode, {cfg['budget']['per_month_usd']} $/month")


def cmd_youtube_auth(a):
    from .publish.youtube import auth_flow

    auth_flow(a.client_secrets)


def register(sub):
    s = sub.add_parser("weekly", help="plan next week (3+2 topics) and produce/schedule episodes")
    s.add_argument("--week", help="week start date YYYY-MM-DD (Monday); default next Monday")
    s.add_argument("--retry-failed", action="store_true", help="resume failed episodes of the week from their last finished step")
    s.set_defaults(fn=cmd_weekly)
    s = sub.add_parser("daily", help="resume unfinished episodes, update publish status + analytics")
    s.set_defaults(fn=cmd_daily)
    s = sub.add_parser("status", help="list episodes and their stage")
    s.set_defaults(fn=cmd_status)
    s = sub.add_parser("report", help="write the weekly report")
    s.set_defaults(fn=cmd_report)
    s = sub.add_parser("estimate", help="cost estimate per episode and per month")
    s.set_defaults(fn=cmd_estimate)
    s = sub.add_parser("episode", help="produce one episode now")
    s.add_argument("person", nargs="?")
    s.add_argument("--angle")
    s.add_argument("--from-dir", help="episodes/<dir> with episode.json + scenes.json written in the chat (no Claude API)")
    s.add_argument("--question")
    s.add_argument("--category", default="other")
    s.add_argument("--id")
    s.add_argument("--scenes", help="use this scenes.json instead of asking Claude (test material)")
    s.set_defaults(fn=cmd_episode)
    s = sub.add_parser("youtube-auth", help="one-time: get a YouTube refresh token (run on your computer)")
    s.add_argument("client_secrets")
    s.set_defaults(fn=cmd_youtube_auth)
