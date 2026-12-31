"""Preflight: one tiny real call to every external service, so a missing/wrong key shows up in ~1 minute
instead of halfway through a video. `python -m studio.preflight` (exit 1 if a required service fails)."""
from __future__ import annotations

import os
import shutil
import tempfile
import time
import traceback
from pathlib import Path

from . import config


def _short(e: Exception) -> str:
    s = f"{type(e).__name__}: {e}"
    for k in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "AZURE_SPEECH_KEY", "S3_SECRET_ACCESS_KEY", "YT_CLIENT_SECRET", "TELEGRAM_BOT_TOKEN"):
        v = os.environ.get(k)
        if v and len(v) > 6:
            s = s.replace(v, "***")
    return s[:300]


def check_r2(cfg):
    from .publish.youtube import _s3

    s3, b, key = _s3(), os.environ["S3_BUCKET"], f"preflight/{int(time.time())}.txt"
    s3.put_object(Bucket=b, Key=key, Body=b"ok")
    assert s3.get_object(Bucket=b, Key=key)["Body"].read() == b"ok"
    s3.delete_object(Bucket=b, Key=key)
    return "yazma/oxuma OK"


def check_claude(cfg):
    from . import llm

    if llm.disabled():
        return "söndürülüb (llm.provider: none — ssenari çatda yazılır, API-yə pul getmir)"

    out = llm.ask_json("You are a health check. Reply with JSON only.", 'Return exactly {"ok": true}', model=cfg["llm"]["model"],
                       effort="low", max_tokens=200, purpose="preflight")
    assert out.get("ok") is True, out
    return cfg["llm"]["model"]


def check_gemini(cfg):
    if str(cfg["video_qa"].get("provider", "gemini")).lower() in ("none", "off", ""):
        return "söndürülüb (video_qa.provider: none)"
    from google import genai

    model = cfg["video_qa"].get("model", "gemini-3.5-flash-lite")
    client = genai.Client()  # keep a reference: a temporary client is closed before the request is sent
    r = client.models.generate_content(model=model, contents="Reply with the single word OK.")
    assert r.text and "OK" in r.text.upper(), r.text
    return model


def check_azure(cfg):
    from .tts.azure_engine import AzureEngine

    v = cfg["voice"]
    voices = [v.get("azure_voice", "az-AZ-BabekNeural")] + [r["azure_voice"] for r in (v.get("roles") or {}).values() if r.get("azure_voice")]
    with tempfile.TemporaryDirectory() as d:
        for name in voices:
            res = AzureEngine(voice=name).synthesize("Salam, bu bir səs testidir.", Path(d) / f"{name}.wav")
            assert res.words, f"{name}: no word timings"
    return ", ".join(voices)


def needs_azure(cfg) -> bool:
    """Azure is only the spare voice (and the extra role voices): when nothing in this episode speaks with it, its failure
    must not stop the video (2026-12-31: Azure had been refusing calls since 12-30, Napoleon needed ElevenLabs only)."""
    if cfg["voice"].get("engine") != "elevenlabs":
        return True
    f = Path("episodes") / os.environ.get("EP_DIR", "") / "scenes.json"
    if not os.environ.get("EP_DIR") or not f.exists():
        return False
    import json

    roles = {k for k, r in (cfg["voice"].get("roles") or {}).items() if r.get("engine") == "azure"}
    return any((s.get("narration") or {}).get("voice") in roles for s in json.loads(f.read_text())["scenes"])


def check_elevenlabs(cfg):
    v = cfg["voice"]
    if v.get("engine") != "elevenlabs":
        return "istifadə olunmur"
    import requests

    from .tts.elevenlabs_engine import _key, resolve_voice

    vid = resolve_voice(v.get("elevenlabs_voice", "Abbas"))
    left = ""
    r = requests.get("https://api.elevenlabs.io/v1/user/subscription", headers={"xi-api-key": _key()}, timeout=30)
    if r.status_code == 200:
        sub = r.json()
        rem = sub.get("character_limit", 0) - sub.get("character_count", 0)
        left = f", qalan kredit {rem} (~{rem // 7000} video)"
        if rem < 7000:
            raise RuntimeError(f"ElevenLabs krediti azdır: {rem} simvol qalıb, bir video ~7000 tələb edir")
    return f"{v.get('elevenlabs_voice')} ({vid[:6]}…){left}"


def check_youtube(cfg):
    from .publish import youtube

    if not youtube.available():
        raise RuntimeError("YouTube token tapılmadı (youtube-auth workflow-unu işə salın)")
    items = youtube.client().channels().list(part="snippet", mine=True).execute().get("items", [])
    assert items, "bu hesabın kanalı yoxdur"
    return items[0]["snippet"]["title"]


def check_tools(cfg):
    missing = [t for t in ("ffmpeg", "ffprobe") if not shutil.which(t)]
    assert not missing, f"missing: {missing}"
    return "ffmpeg OK"


CHECKS = [  # (name, function, required)
    ("Yaddaş (Cloudflare R2)", check_r2, True),
    ("Claude (ssenari)", check_claude, True),
    ("Azure (səs)", check_azure, True),
    ("ElevenLabs (səs)", check_elevenlabs, True),
    ("Gemini (video yoxlanışı)", check_gemini, False),
    ("YouTube", check_youtube, True),
    ("ffmpeg", check_tools, True),
]


def run(log=print) -> bool:
    from . import notify

    cfg = config.channel()
    ok_all, lines = True, ["🩺 <b>Yoxlama (preflight)</b>"]
    for name, fn, required in CHECKS:
        required = required and (fn is not check_azure or needs_azure(cfg))
        try:
            info = fn(cfg)
            lines.append(f"✅ {name}: {info}")
            log(f"OK   {name}: {info}")
        except Exception as e:
            ok_all = ok_all and not required
            lines.append(f"{'❌' if required else '⚠️'} {name}: {_short(e)}")
            log(f"FAIL {name}: {_short(e)}")
            log("".join(traceback.format_exception(e)[-3:]))
    if not ok_all:
        from html import escape

        notify.send("\n".join(lines[:1] + [escape(l) if i else l for i, l in enumerate(lines[1:], 1)]) +
                    "\nVideo hazırlanması başlamadı.", log=log)
    return ok_all


def main():
    raise SystemExit(0 if run() else 1)


if __name__ == "__main__":
    main()
