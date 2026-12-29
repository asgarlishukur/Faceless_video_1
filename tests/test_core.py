import copy
import datetime as dt
import json
from pathlib import Path

import pytest

from studio.costs import BudgetExceeded, CostLedger
from studio.pipeline import week_slots
from studio.publish.metadata import build_metadata
from studio.render.engine import SceneTiming, resolve_actions
from studio.schema import validate
from studio.state import ChannelState, Episode
from studio.text_norm import az_cardinal, az_ordinal, build_spoken, normalize_numbers_az, tokenize, upper_az

ROOT = Path(__file__).resolve().parents[1]
PILOT = json.loads((ROOT / "episodes" / "pele-pilot" / "scenes.json").read_text())


def test_numbers_az():
    assert az_cardinal(1958) == "min doqquz yüz əlli səkkiz"
    assert az_ordinal(1940) == "min doqquz yüz qırxıncı"
    assert az_ordinal(3) == "üçüncü"
    assert normalize_numbers_az("1958-ci il, 17 yaş") == "min doqquz yüz əlli səkkizinci il, on yeddi yaş"


def test_upper_az():
    assert upper_az("çempion") == "ÇEMPİON"


def test_spoken_map_keeps_token_alignment():
    m = build_spoken("Três Corações şəhərində 1940-cı ildə", {"Corações": "Korasoyns", "Três": "Tres"}, True, "az")
    assert m.spoken.startswith("Tres Korasoyns")
    assert len(m.spans) == len(tokenize("Três Corações şəhərində 1940-cı ildə"))
    a, b = m.spans[3]
    assert m.spoken[a:b] == "min doqquz yüz qırxıncı"


def test_pilot_is_valid():
    rep = validate(PILOT)
    assert rep.ok, rep.errors


def test_validator_rejects_unsupported_things():
    d = copy.deepcopy(PILOT)
    d["scenes"][0]["actions"].append({"do": "explode", "target": "pele", "at": {"word": "Mənim"}})
    d["scenes"][1]["actions"].append({"do": "enter", "target": "father", "at": {"word": "notinnarration"}})
    d["scenes"][2]["elements"].append({"id": "x", "kind": "prop", "ref": "spaceship"})
    rep = validate(d)
    assert not rep.ok
    d = copy.deepcopy(PILOT)
    d["scenes"][1]["actions"].append({"do": "enter", "target": "father", "at": {"word": "notinnarration"}})
    d["scenes"][2]["elements"].append({"id": "x", "kind": "prop", "ref": "spaceship"})
    d["scenes"][0]["actions"].append({"do": "score_set", "target": "pele", "at": {"word": "Mənim"}, "params": {"score": [1, 0]}})
    errs = "\n".join(validate(d).errors)
    assert "not found in narration" in errs and "spaceship" in errs and "cannot apply to character" in errs


def test_anchor_resolves_to_word_time():
    sc = PILOT["scenes"][1]
    toks = tokenize(sc["narration"]["text"])
    words = [{"text": t.text, "start": 0.5 + i * 0.4, "end": 0.8 + i * 0.4} for i, t in enumerate(toks)]
    acts = resolve_actions(sc, SceneTiming(duration=20, words=words))
    father = next(a for a in acts if a.target == "father" and a.do == "enter")
    idx = [t.norm for t in toks].index("atam")
    assert abs(father.t0 - (words[idx]["start"] - 0.08)) < 1e-6


def test_budget_guard(tmp_path):
    led = CostLedger(tmp_path / "c.json", "ep", episode_limit_usd=1.0)
    led.add("llm", 0.9, {})
    with pytest.raises(BudgetExceeded):
        led.check(0.2, "next call")


def test_week_slots_baku_time():
    cfg = {"channel": {"timezone": "Asia/Baku", "publish_time": "19:00", "publish_days": ["mon", "wed", "fri"]}}
    slots = week_slots(cfg, dt.date(2026, 11, 30))
    assert slots == ["2026-11-30T15:00:00.000Z", "2026-12-02T15:00:00.000Z", "2026-12-04T15:00:00.000Z"]


def test_story_dedupe(tmp_path):
    st = ChannelState(tmp_path)
    ep = Episode(id="e1", person="Pelé", qid="Q12897", angle="Sock ball to world champion", question="?", category="footballer", slot=None,
                 youtube_video_id="abc")
    st.mark_used(ep)
    assert st.is_used("Q12897", "sock ball to world champion!")
    assert not st.is_used("Q12897", "The 1970 World Cup")


def test_upload_is_idempotent(tmp_path, monkeypatch):
    """A re-run after an interrupted upload adopts the existing video instead of uploading twice."""
    from studio.publish import youtube

    st = ChannelState(tmp_path)
    ep = Episode(id="e1", person="Pelé", qid=None, angle="a", question="q", category="c", slot=None, upload_token="t-from-crashed-run")
    st.put(ep)
    calls = {"insert": 0}

    class Fake:
        def channels(self): return self
        def playlistItems(self): return self
        def videos(self): return self
        def list(self, **kw):
            self.kw = kw
            return self
        def insert(self, **kw):
            calls["insert"] += 1
            raise AssertionError("must not upload again")
        def execute(self):
            if "mine" in self.kw:
                return {"items": [{"contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}
            if "playlistId" in self.kw:
                return {"items": [{"contentDetails": {"videoId": "VID123"}}]}
            return {"items": [{"id": "VID123", "snippet": {"tags": ["x", "ep-e1"]}}]}

    monkeypatch.setattr(youtube, "client", lambda: Fake())
    vid = youtube.upload(ep, st, Path("x.mp4"), Path("t.jpg"), None, {}, {"mode": "production", "youtube": {}}, None, log=lambda *a: None)
    assert vid == "VID123" and calls["insert"] == 0
    assert st.episode("e1").youtube_video_id == "VID123"
    # and once a video id is recorded, upload() is a no-op
    assert youtube.upload(st.episode("e1"), st, Path("x"), Path("t"), None, {}, {"mode": "production", "youtube": {}}, None, log=lambda *a: None) == "VID123"


def test_metadata_has_sources_disclosure_and_marker():
    report = {"timeline": [{"id": s["id"], "start": i * 10.0, "duration": 10.0} for i, s in enumerate(PILOT["scenes"])]}
    m = build_metadata(PILOT, report, "az")
    assert "wikipedia.org" in m["description"] and "süni intellekt" not in m["description"]
    assert 3 < len(m["hashtags"]) <= 15
    assert "ep-pele-pilot" in m["tags"] and len(m["title"]) <= 100


def test_short_render_end_to_end(tmp_path):
    """One tiny scene through voice -> render -> mix -> mux -> technical QA (preview resolution)."""
    from studio.build import build_episode

    d = copy.deepcopy(PILOT)
    d["episode_id"] = "test-tiny"
    d["scenes"] = [d["scenes"][1]]
    d["claims"] = [c for c in d["claims"] if c["scenes"] == ["s02_father"]]
    p = tmp_path / "scenes.json"
    p.write_text(json.dumps(d, ensure_ascii=False))
    rep = build_episode(p, preview=True, workers=1, log=lambda *a: None)
    assert Path(rep["mp4"]).exists()
    assert rep["qa_passed"], rep["qa_issues"]
    assert any(a["do"] == "enter" and a["target"] == "father" for a in rep["timeline"][0]["render"]["actions"])


def test_finished_video_is_reused(tmp_path):
    import json

    from studio.build import finished_report, scenes_sha

    doc = {"episode_id": "ep1", "scenes": [{"id": "s1"}, {"id": "s2"}]}
    sp = tmp_path / "scenes.json"
    sp.write_text(json.dumps(doc))
    assert finished_report(tmp_path, doc, scenes_sha(sp)) is None
    (tmp_path / "ep1.mp4").write_bytes(b"0" * 2_000_000)
    (tmp_path / "build_report.json").write_text(json.dumps({"timeline": [{"id": "s1"}, {"id": "s2"}], "preview": False}))
    assert finished_report(tmp_path, doc, scenes_sha(sp))["scenes_sha"] == scenes_sha(sp)  # legacy report
    (tmp_path / "build_report.json").write_text(json.dumps({"timeline": [], "scenes_sha": "other"}))
    assert finished_report(tmp_path, doc, scenes_sha(sp)) is None  # scenes changed -> rebuild


def test_one_video_at_a_time(tmp_path, monkeypatch):
    from studio.pipeline import Studio
    from studio.state import ChannelState, Episode

    monkeypatch.delenv("STUDIO_IGNORE_WAIT", raising=False)  # the one-episode workflow may set it for the real run
    s = Studio.__new__(Studio)
    s.cfg, s.log = {"production": {"wait_until_previous_published": True}}, lambda *a: None
    s.state = ChannelState(tmp_path)
    s.state.put(Episode(id="a", person="Napoleon", qid=None, angle="", question="", category="x", slot=None, stage="uploaded"))
    new = Episode(id="b", person="Gandhi", qid=None, angle="", question="", category="x", slot=None, stage="planned")
    s.state.put(new)
    assert s.awaiting_post(exclude="b").id == "a"
    assert s.run_episode(new).stage == "planned"  # paused before any paid step
    a = s.state.episode("a"); a.stage = "published"; s.state.put(a)
    assert s.awaiting_post(exclude="b") is None


def test_reuse_voice_finds_missing_scenes():
    from tools.reuse_voice import missing_scenes
    h = "0123456789abcdef"
    assert missing_scenes(["s01_open", "s02_x", "s03"], [f"s01_open_{h}.wav", f"s01_open_{h}.json", f"s02_x_{h}.wav"]) == ["s02_x", "s03"]


def test_render_progress_counts_only_render_jobs():
    from tools.render_progress import count, text
    jobs = [{"name": "voice", "status": "completed"}, {"name": "render (0)", "status": "completed"},
            {"name": "render (1)", "status": "in_progress"}, {"name": "progress", "status": "in_progress"}]
    assert count(jobs) == (1, 2)
    assert "1/2" in text("Nikola Tesla", 1, 2, 10)
