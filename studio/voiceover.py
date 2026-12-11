"""Per-scene voice-over with caching. Re-voicing one scene (e.g. a mispronounced name)
only re-synthesises that scene: the cache key is (engine, voice, spoken text)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

from .costs import CostLedger
from .render.engine import SceneTiming
from .text_norm import build_spoken, map_timings_to_tokens
from .tts import get_engine

LEAD, TAIL = 0.06, 0.10  # tight: fast pacing, no dead air between scenes


def voice_scene(doc: dict, scene: dict, voice_cfg: dict, lexicon: dict, cache_dir: Path, ledger: CostLedger | None = None,
                force: bool = False) -> tuple[SceneTiming, Path, dict]:
    engine = get_engine(voice_cfg, scene["narration"].get("voice"))
    lang = doc.get("language", "az")
    display = scene["narration"]["text"]
    lex = {**lexicon, **doc.get("lexicon", {})}
    if scene["narration"].get("say"):
        # explicit pronunciation for the whole scene: timings are spread over display tokens
        smap = build_spoken(display, lex, engine.needs_number_normalization, lang)
        spoken_override = scene["narration"]["say"]
    else:
        smap = build_spoken(display, lex, engine.needs_number_normalization, lang)
        spoken_override = None
    spoken = spoken_override or smap.spoken
    key = hashlib.sha256(json.dumps([engine.name, getattr(engine, "voice", ""), getattr(engine, "rate_wpm", getattr(engine, "rate", "")), getattr(engine, "pitch", ""), spoken]).encode()).hexdigest()[:16]
    wav = cache_dir / f"{scene['id']}_{key}.wav"
    meta_p = wav.with_suffix(".json")
    old = None if force or meta_p.exists() else _reuse_cached(cache_dir, scene["id"], engine.name, spoken)
    if old:  # same text voiced earlier with other settings (e.g. stability): reuse it, re-voicing costs money
        wav, meta_p = old
        meta = json.loads(meta_p.read_text())
    elif meta_p.exists() and wav.exists() and not force:
        meta = json.loads(meta_p.read_text())
    else:
        if os.environ.get("STUDIO_NO_PAID") == "1":  # free re-render: never pay for a new voice-over
            raise RuntimeError(f"no-paid mode: voice for {scene['id']} is not cached (would cost money)")
        res = engine.synthesize(spoken, wav)
        meta = res.to_json()
        meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        if ledger:
            ledger.record_tts(engine.name, res.characters, scene_id=scene["id"])
    from .tts.base import WordTiming

    words = [WordTiming(**{k: w[k] for k in ("text", "char_start", "char_end", "start", "end")}) for w in meta["words"]]
    # pacing pass (free: runs on cached audio too): cut long pauses, then speed up a little
    pace = voice_cfg.get("pacing") or {}
    if pace and words:
        wav, words, new_dur = tighten(wav, words, meta["duration"], float(pace.get("max_gap", 0.16)),
                                      float(pace.get("max_sentence_gap", 0.28)), float(pace.get("tempo", 1.0)), spoken)
        meta = {**meta, "duration": new_dur}
    if spoken_override:
        # proportional spread when the spoken text is not char-aligned with the display text
        total = (words[-1].end if words else meta["duration"])
        start0 = words[0].start if words else 0
        lens = [len(t.text) + 2 for t in smap.tokens]
        acc, spans = 0.0, []
        for L in lens:
            a = start0 + (total - start0) * acc / sum(lens)
            acc += L
            spans.append((a, start0 + (total - start0) * acc / sum(lens) - 0.03))
    else:
        spans = map_timings_to_tokens(smap, words)
    tok_words = [{"text": display[t.start:_extend_punct(display, t.end)], "start": s + LEAD, "end": e + LEAD}
                 for t, (s, e) in zip(smap.tokens, spans)]
    expected = len(smap.tokens)
    reported = len(words)
    hold = float(scene.get("hold", 0))
    timing = SceneTiming(duration=round(LEAD + meta["duration"] + TAIL + hold, 3), words=tok_words, lead=LEAD)
    qa = {"scene": scene["id"], "engine": meta["engine"], "voice": meta["voice"], "spoken": spoken,
          "display_tokens": expected, "engine_words": reported, "audio_duration": meta["duration"],
          "last_word_end": words[-1].end if words else 0}
    return timing, wav, qa


def _reuse_cached(cache_dir: Path, scene_id: str, engine: str, spoken: str):
    want = " ".join(spoken.split())
    for mp in sorted(cache_dir.glob(f"{scene_id}_*.json")):
        if ".pace" in mp.name:
            continue
        try:
            m = json.loads(mp.read_text())
        except Exception:
            continue
        w = mp.with_suffix(".wav")
        if m.get("engine") == engine and w.exists() and " ".join(x["text"] for x in m.get("words", [])) == want:
            return w, mp
    return None


def tighten(wav: Path, words, dur: float, max_gap: float, max_sentence_gap: float, tempo: float, text: str = ""):
    """Remove silence between words beyond max_gap (max_sentence_gap after . ! ?), trim lead-in/out,
    then apply tempo (pitch kept). Word timings are remapped exactly. Output cached next to the source."""
    import subprocess

    from .tts.base import WordTiming

    tag = f"{max_gap:.2f}_{max_sentence_gap:.2f}_{tempo:.2f}"
    out = wav.with_name(f"{wav.stem}.pace{tag}.wav")
    keep = []  # (a, b) segments of the source to keep
    cur = max(0.0, words[0].start - 0.04)
    for i, w in enumerate(words[:-1]):
        nxt = words[i + 1]
        gap = nxt.start - w.end
        after = text[w.char_end:w.char_end + 3] if text else w.text[-1:]
        lim = max_sentence_gap if any(c in ".!?…" for c in after + w.text[-1:]) else max_gap
        if gap > lim:
            keep.append((cur, w.end + lim / 2))
            cur = nxt.start - lim / 2
    keep.append((cur, min(dur, words[-1].end + 0.12)))

    def remap(t: float) -> float:
        acc = 0.0
        for a, b in keep:
            if t <= b:
                return (acc + max(0.0, t - a)) / tempo
            acc += b - a
        return acc / tempo

    new_words = [WordTiming(w.text, w.char_start, w.char_end, round(remap(w.start), 3), round(remap(w.end), 3)) for w in words]
    new_dur = sum(b - a for a, b in keep) / tempo
    if not out.exists():
        sel = "+".join(f"between(t,{a:.4f},{b:.4f})" for a, b in keep)
        af = f"aselect='{sel}',asetpts=N/SR/TB"
        if abs(tempo - 1) > 0.001:
            af += f",atempo={tempo:.3f}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(wav), "-af", af, "-ac", "1", "-ar", "48000", str(out)], check=True)
    return out, new_words, round(new_dur, 3)


def _extend_punct(text: str, end: int) -> int:
    while end < len(text) and text[end] in ".,!?;:…»\"”)":
        end += 1
    return end
