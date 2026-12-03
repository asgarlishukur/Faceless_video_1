"""Transcribe reference narration clips (ref_audio/*.mp3) with word timings and describe delivery with Gemini."""
import json
import os
import sys
from pathlib import Path

from faster_whisper import WhisperModel

files = sorted(Path(sys.argv[1] if len(sys.argv) > 1 else "ref_audio").glob("*.mp3"))
m = WhisperModel("medium", device="cpu", compute_type="int8")
for f in files:
    import subprocess

    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    segs, info = m.transcribe(np.frombuffer(raw, np.float32), word_timestamps=True, language=None)
    segs = list(segs)
    words = [w for s in segs for w in s.words]
    dur = info.duration
    speech = sum(w.end - w.start for w in words)
    print(f"\n===== {f.name} lang={info.language} dur={dur:.1f}s words={len(words)} wpm={len(words) / dur * 60:.0f}")
    for s in segs:
        print(f"[{s.start:5.1f}-{s.end:5.1f}] {s.text.strip()}")
    gaps = [round(b.start - a.end, 2) for a, b in zip(words, words[1:]) if b.start - a.end > 0.25]
    print("pauses>0.25s:", gaps)

if os.environ.get("GEMINI_API_KEY"):
    from google import genai

    c = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    for model in ("gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-pro"):
        try:
            parts = [c.files.upload(file=str(f)) for f in files]
            r = c.models.generate_content(model=model, contents=parts + [
                "These are 3 clips of one first-person animated history narration (a historical figure tells his own story). "
                "Describe in English, concretely, for a voice director and a script writer: the narrator's voice (age, pitch, timbre), "
                "intonation and emotion changes, speed, pauses, emphasis, how jokes/sarcasm/mild swearing are delivered, sentence length, "
                "sentence types (statements vs questions), recurring devices, how each beat is structured, and background music/SFX use. "
                "Then give 10 concrete rules to reproduce this style in another language."])
            print(f"\n===== Gemini analysis ({model})\n" + r.text)
            break
        except Exception as e:
            print("gemini", model, "failed:", str(e)[:300])
