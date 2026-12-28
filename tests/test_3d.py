"""The 3D puppet style: names, checks and one real render (the render needs Node, see render3d/README.md)."""
import copy
import json
import shutil
from pathlib import Path

import pytest

from studio.render import three_d
from studio.render.engine import SceneTiming
from studio.schema import validate

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = json.loads((ROOT / "episodes" / "style-3d-sample" / "scenes.json").read_text())
PILOT = json.loads((ROOT / "episodes" / "pele-pilot" / "scenes.json").read_text())
needs_renderer = pytest.mark.skipif(not (shutil.which("node") and (three_d.CODE / "node_modules" / "three").exists()),
                                    reason="3D renderer not installed")


def test_sample_is_valid_3d():
    rep = validate(SAMPLE)
    assert rep.ok, rep.errors
    assert three_d.is_3d(SAMPLE) and not three_d.is_3d(PILOT)


def test_names_are_checked_per_style():
    d = copy.deepcopy(SAMPLE)
    d["style"] = "2d"  # a 3D place does not exist in 2D
    assert any("machine_hall" in e for e in validate(d).errors)
    d = copy.deepcopy(SAMPLE)
    d["scenes"][0]["background"] = {"type": "tesla_lab"}  # and a 2D one not in 3D
    assert any("tesla_lab" in e for e in validate(d).errors)


def test_new_episode_must_name_its_style(tmp_path):
    import subprocess
    import sys

    d = copy.deepcopy(SAMPLE)
    d.pop("style")
    d["scenes"] = d["scenes"][:1]
    folder = tmp_path / "new-person"
    folder.mkdir()
    (folder / "scenes.json").write_text(json.dumps(d, ensure_ascii=False))
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "chat_check.py"), str(folder)], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode != 0 and 'no "style"' in r.stdout + r.stderr


def test_segment_hash_follows_the_scene():
    s, t = SAMPLE["scenes"][0], SceneTiming(duration=30.0, words=[], lead=0.0)
    s = {**s, "actions": []}
    a = three_d.segment_hash(SAMPLE, s, t, True)
    assert a == three_d.segment_hash(SAMPLE, s, t, True)
    assert a != three_d.segment_hash(SAMPLE, {**s, "background": {"type": "office"}}, t, True)


@needs_renderer
def test_catalog_lists_what_the_renderer_can_draw(tmp_path):
    (tmp_path / "job.json").write_text("{}")
    names, cat = json.loads(three_d._node(["names", str(tmp_path)], 60)), three_d.catalog()
    for key in ("places", "times", "props", "poses", "expressions"):
        assert sorted(names[key]) == sorted(cat[key]), key


@needs_renderer
def test_3d_episode_end_to_end(tmp_path):
    """One tiny scene through voice -> 3D render -> mix -> mux -> technical QA (preview resolution)."""
    from studio.build import build_episode

    d = copy.deepcopy(SAMPLE)
    d["episode_id"] = "test-3d"
    s = d["scenes"][-1]
    s["narration"], s["actions"] = {"text": "Mən arx qazıram, maşın isə işləyir."}, []
    d["scenes"], d["claims"] = [s], []
    p = tmp_path / "scenes.json"
    p.write_text(json.dumps(d, ensure_ascii=False))
    rep = build_episode(p, preview=True, workers=1, log=lambda *a: None)
    assert Path(rep["mp4"]).exists()
    assert rep["qa_passed"], rep["qa_issues"]
