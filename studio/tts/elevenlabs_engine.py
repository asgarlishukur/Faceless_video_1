"""ElevenLabs TTS (eleven_v3) with character-level timestamps -> word timings.

Needs: ELEVENLABS_API_KEY (permissions: text_to_speech, voices_read; voices_write only to add library voices).
The narrator voice is found by name among the account's voices (e.g. "Abbas", a native Azerbaijani voice from the
ElevenLabs Voice Library, chosen by the user on 2026-12-03).
"""
from __future__ import annotations

import base64
import os
import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import requests

from .base import SynthesisResult, TTSEngine, WordTiming

API = "https://api.elevenlabs.io/v1"


def _key() -> str:
    k = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
    if not k:
        raise RuntimeError("ELEVENLABS_API_KEY not set")
    return k


@lru_cache(maxsize=None)
def resolve_voice(name_or_id: str) -> str:
    r = requests.get(f"{API}/voices", headers={"xi-api-key": _key()}, timeout=30)
    r.raise_for_status()
    voices = r.json().get("voices", [])
    for v in voices:
        if v["voice_id"] == name_or_id:
            return v["voice_id"]
    want = name_or_id.lower()
    for v in voices:  # library voices are added as "az-<Name> - <tagline>"
        n = v["name"].lower()
        if n == want or n.startswith(want) or n.startswith("az-" + want):
            return v["voice_id"]
    raise RuntimeError(f"ElevenLabs voice {name_or_id!r} not in account: {[v['name'] for v in voices]}")


class ElevenLabsEngine(TTSEngine):
    name = "elevenlabs"
    needs_number_normalization = True  # numbers are spelled out in Azerbaijani before synthesis

    def __init__(self, voice: str = "Abbas", model: str = "eleven_v3", language: str = "az", stability: float = 0.5):
        self.voice, self.model, self.language, self.stability = voice, model, language, stability
        self.rate = f"{model}:{stability}"  # part of the voice cache key

    def synthesize(self, text: str, out_wav: Path) -> SynthesisResult:
        vid = resolve_voice(self.voice)
        body = {"text": text, "model_id": self.model, "language_code": self.language,
                "voice_settings": {"stability": self.stability}}
        last = None
        for attempt in range(3):
            r = requests.post(f"{API}/text-to-speech/{vid}/with-timestamps?output_format=mp3_44100_128",
                              headers={"xi-api-key": _key()}, json=body, timeout=180)
            if r.status_code == 200:
                break
            last = f"{r.status_code} {r.text[:300]}"
            if r.status_code in (400, 401, 402, 403, 422):  # quota / permission / bad input: retrying will not help
                break
        else:
            r = None
        if r is None or r.status_code != 200:
            raise RuntimeError(f"ElevenLabs TTS failed: {last}")
        data = r.json()
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(base64.b64decode(data["audio_base64"]))
            mp3 = f.name
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(out_wav)], check=True)
        os.unlink(mp3)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out_wav)],
                                   capture_output=True, text=True, check=True).stdout.strip())
        words = _words(text, data.get("alignment") or data.get("normalized_alignment"), dur)
        if words and words[-1].end > dur - 0.05:  # never let the last word touch the end of the file: pad with silence
            pad = words[-1].end - dur + 0.15
            tmp = out_wav.with_suffix(".pad.wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out_wav), "-af", f"apad=pad_dur={pad:.3f}", str(tmp)], check=True)
            tmp.replace(out_wav)
            dur += pad
        return SynthesisResult(out_wav, dur, words, self.name, self.voice, len(text))


def _words(text: str, al: dict | None, dur: float) -> list[WordTiming]:
    spans = [(m.start(), m.end()) for m in re.finditer(r"\S+", text)]
    if al and len(al.get("characters", [])) == len(text):
        st, en = al["character_start_times_seconds"], al["character_end_times_seconds"]
        return [WordTiming(text[a:b], a, b, float(st[a]), float(en[b - 1])) for a, b in spans]
    # alignment missing or not char-for-char: spread words by length over the audio
    total = sum(b - a + 1 for a, b in spans) or 1
    out, t = [], 0.05
    usable = max(dur - 0.15, 0.1)
    for a, b in spans:
        d = usable * (b - a + 1) / total
        out.append(WordTiming(text[a:b], a, b, round(t, 3), round(t + d - 0.02, 3)))
        t += d
    return out
