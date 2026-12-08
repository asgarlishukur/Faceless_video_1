"""Free-ish style sample: re-cut an already written episode (no Claude/Gemini calls) into a ~45 s clip with a
different look/voice, to judge pace and transitions before changing the channel defaults.

Picks the contiguous run of scenes with the most swearing/energy (!!!) that fits SECONDS, sets the scene theme
(default: paper), hard cuts only, and re-voices with VOICE (ElevenLabs id or name; uses the prepaid char quota).
Writes samples/style-sample.mp4 and sends it to Telegram. Channel config is NOT changed.

env: SOURCE (substring of the episode id, default magellan), SECONDS (45), THEME (paper), VOICE, STABILITY (0.0)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

import boto3
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import config, notify  # noqa: E402

SOURCE = os.environ.get("SOURCE") or "magellan"
SECONDS = float(os.environ.get("SECONDS") or 45)
THEME = os.environ.get("THEME") or ""
VOICE = os.environ.get("VOICE") or ""
STAB = float(os.environ.get("STABILITY") or 0.0)
CHARS_PER_S = 16.0  # measured on our tightened ElevenLabs narration (~150-165 wpm, tempo 1.15)
SWEAR = re.compile(r"!!!|bəhməz|skim|pox|ayda+|bla+|siktir|orospu|amk|göt|pətənəy|şəlpəqulaq|zibil|cındır|gic|qancıq|"
                   r"peysər|əclaf|it oğlu|eşşək|sik|amcıq|dalyok|gijdıllaq", re.I)

s3 = boto3.client("s3", endpoint_url=os.environ["S3_ENDPOINT_URL"], aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                  aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name="auto")
bucket, prefix = os.environ["S3_BUCKET"], os.environ.get("S3_PREFIX", "studio/")
cands = []
for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefix + "episodes/"):
    for o in page.get("Contents", []):
        k = o["Key"]
        if k.endswith("/scenes.json") and SOURCE.lower() in k.lower() and "/build/" not in k:
            cands.append((o["LastModified"], k))
if not cands:
    raise SystemExit(f"no scenes.json for {SOURCE!r}")
key = sorted(cands)[-1][1]
ep_src = key.split("/")[-2]
print("source:", key)
work = Path("samples/work")
work.mkdir(parents=True, exist_ok=True)
doc = json.loads(s3.get_object(Bucket=bucket, Key=key)["Body"].read())

# re-use already paid voice-overs: the episode's own (channel voice) and earlier samples (any voice)
VOICE_CACHE = prefix + "samples/voice/"
for pre in ([] if VOICE else [prefix + f"episodes/{ep_src}/build/voice/"]) + [VOICE_CACHE]:
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=pre):
        for o in page.get("Contents", []):
            dst = work / "build" / "voice" / o["Key"].split("/")[-1]
            dst.parent.mkdir(parents=True, exist_ok=True)
            s3.download_file(bucket, o["Key"], str(dst))

scenes = doc["scenes"]
lens = [len(s["narration"]["text"]) for s in scenes]
score = [len(SWEAR.findall(s["narration"]["text"])) for s in scenes]
budget = SECONDS * CHARS_PER_S
best = (-1, 0, 0)
for i in range(len(scenes)):
    tot = sc = 0
    for j in range(i, len(scenes)):
        if tot + lens[j] > budget and j > i:
            break
        tot += lens[j]
        sc += score[j]
        if (sc, -i) > (best[0], -best[1]):
            best = (sc, i, j)
_, i0, i1 = best
keep = scenes[i0:i1 + 1]
print(f"scenes {i0}..{i1} ({sum(lens[i0:i1 + 1])} chars, swear score {best[0]}):")
for s in keep:
    print("  ", s["id"], "|", s["narration"]["text"])

ids = {s["id"] for s in keep}
for s in keep:
    s["transition_in"] = "cut"
keep[0]["transition_in"] = "cut"
doc["scenes"] = keep
doc["claims"] = [c | {"scenes": [x for x in c["scenes"] if x in ids]} for c in doc.get("claims", []) if set(c["scenes"]) & ids]
doc["episode_id"] = "style-sample"
cfg = config.channel()
THEME = THEME or cfg["render"].get("theme") or ""  # empty = exactly what the automation would use
doc["theme"] = THEME or None
from studio.render.style import THEMES  # noqa: E402

# the theme's colours win, but custom colour names the episode invented (e.g. "sea") must stay defined
doc["palette"] = {k: v for k, v in (doc.get("palette") or {}).items() if k not in THEMES.get(THEME, {}).get("palette", {})}
(work / "scenes.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1))

if VOICE:
    cfg["voice"]["engine"] = "elevenlabs"
    cfg["voice"]["elevenlabs_voice"] = VOICE
    cfg["voice"]["elevenlabs_stability"] = STAB
cfg["budget"]["per_episode_usd"] = 1.0  # ElevenLabs only; Claude is never called here

from studio.build import build_episode  # noqa: E402

rep = build_episode(work / "scenes.json", work, workers=4)
for f in (work / "build" / "voice").glob("*"):
    s3.upload_file(str(f), bucket, VOICE_CACHE + f.name)
out = Path("samples/style-sample.mp4")
shutil.copy(rep["mp4"], out)
print("done:", out, out.stat().st_size, "bytes; qa issues:", rep.get("qa_issues"))
if os.environ.get("SHORTS"):
    from studio.shorts import make_shorts, short_metadata  # noqa: E402

    for info in make_shorts(work, int(os.environ["SHORTS"]), print):
        shutil.copy(info["mp4"], f"samples/short{info['n']}.mp4")
        print("short meta:", short_metadata(doc, info, None))
if notify.enabled() and notify.chat_id():
    with open(out, "rb") as f:
        r = requests.post(notify._api("sendVideo"), data={"chat_id": notify.chat_id(), "caption": f"Stil nümunəsi ({THEME}, {SOURCE})",
                                                          "supports_streaming": "true"}, files={"video": f}, timeout=300)
    print("telegram:", r.status_code, r.text[:200])
