"""Clone the channel owner's own voice in ElevenLabs (Instant Voice Clone) and make test samples.

python tools/voice_clone.py   (needs ELEVENLABS_API_KEY)
Idempotent: if a voice named VOICE_NAME already exists it is reused, never re-created.
Stops early (exit 2) when the subscription cannot do instant voice cloning.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import requests

API = "https://api.elevenlabs.io/v1"
KEY = os.environ["ELEVENLABS_API_KEY"].strip()
H = {"xi-api-key": KEY}
VOICE_NAME = os.environ.get("VOICE_NAME", "Shukur (owner clone)")
SRC = sorted(Path("assets/voice_clone").glob("owner_*.m4a"))
OUT = Path(os.environ.get("OUT_DIR", "voice_clone_out"))
CLEAN = os.environ.get("CLEAN") == "1"  # isolate the voice (strip room echo/noise) before cloning
OUT.mkdir(exist_ok=True)

TEXT = ("[excited] Mən Fernan Magellanam, okeana adını qoyan adam! [casual] Telefonu kənara qoyun, çayınızı süzün. "
        "[confident] Bu gün dünyanın ilk dövrəsini danışıram. [frustrated] Kral Manuel planımı dəfələrlə rədd etdi. "
        "[shouts] İçinə bəhməz! [serious] La-Platada boğaz tapdığımı sandım. [sighs] Çay çıxdı... [shouts] ay pox! "
        "[sad] Ərzaq bitdi, su bitdi. Siçovul yedik, öküz dərisi yedik. "
        "[laughs] Amma okeana adını mən qoydum, brendinq mənlikdir!")


def main() -> int:
    sub = requests.get(f"{API}/user/subscription", headers=H, timeout=30)
    print("subscription status", sub.status_code)
    s = sub.json() if sub.ok else {}
    info = {k: s.get(k) for k in ("tier", "status", "can_use_instant_voice_cloning", "voice_limit", "voice_slots_used",
                                  "voice_add_edit_counter", "max_voice_add_edits", "character_count", "character_limit")}
    print("SUBSCRIPTION", json.dumps(info))
    if sub.ok and not s.get("can_use_instant_voice_cloning"):
        print("RESULT no_ivc: plan does not include instant voice cloning")
        return 2

    voices = requests.get(f"{API}/voices", headers=H, timeout=30).json().get("voices", [])
    vid = next((v["voice_id"] for v in voices if v["name"] == VOICE_NAME), None)
    if vid:
        print("reusing existing voice", vid)
    else:
        files = []
        for p in SRC:
            mp3 = OUT / (p.stem + ".mp3")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(p), "-ac", "1", "-ar", "44100", "-b:a", "192k", str(mp3)], check=True)
            if CLEAN:
                r = requests.post(f"{API}/audio-isolation", headers=H, timeout=180,
                                  files={"audio": (mp3.name, mp3.read_bytes(), "audio/mpeg")})
                print("audio-isolation", r.status_code, "" if r.ok else r.text[:300])
                if not r.ok:
                    return 1
                iso = OUT / (p.stem + "_isolated.mp3")
                iso.write_bytes(r.content)
                # gentle cleanup: cut rumble, tame boomy room low-mids, normalise loudness
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(iso), "-af",
                                "highpass=f=80,equalizer=f=300:t=q:w=1.2:g=-3,loudnorm=I=-16:TP=-1.5",
                                "-ac", "1", "-ar", "44100", "-b:a", "192k", str(mp3)], check=True)
            files.append(("files", (mp3.name, mp3.read_bytes(), "audio/mpeg")))
        r = requests.post(f"{API}/voices/add", headers=H, timeout=180, files=files,
                          data={"name": VOICE_NAME, "remove_background_noise": "false",
                                "description": "Channel owner's own voice (instant clone) for first-person narration",
                                "labels": json.dumps({"gender": "male", "use_case": "narration"})})
        print("voices/add", r.status_code, r.text[:400])
        if not r.ok:
            return 1
        vid = r.json()["voice_id"]
    print("VOICE_ID", vid)
    (OUT / "voice_id.txt").write_text(vid)

    for label, stab in (("natural", 0.5), ("creative", 0.0)):
        r = requests.post(f"{API}/text-to-speech/{vid}?output_format=mp3_44100_128", headers=H, timeout=180,
                          json={"text": TEXT, "model_id": "eleven_v3", "language_code": "az",
                                "voice_settings": {"stability": stab}})
        print("tts", label, r.status_code, "" if r.ok else r.text[:300])
        if r.ok:
            (OUT / f"magellan_clone_{label}.mp3").write_bytes(r.content)
    return 0


if __name__ == "__main__":
    sys.exit(main())
