"""Per-scene voice-over with caching. Re-voicing one scene (e.g. a mispronounced name)
only re-synthesises that scene: the cache key is (engine, voice, spoken text)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from .costs import CostLedger
from .render.engine import SceneTiming
from .text_norm import build_spoken, map_timings_to_tokens
from .tts import get_engine

LEAD, TAIL = 0.12, 0.22  # tight: fast pacing, no dead air between scenes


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
    if meta_p.exists() and wav.exists() and not force:
        meta = json.loads(meta_p.read_text())
    else:
        res = engine.synthesize(spoken, wav)
        meta = res.to_json()
        meta_p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        if ledger:
            ledger.record_tts(engine.name, res.characters, scene_id=scene["id"])
    from .tts.base import WordTiming

    words = [WordTiming(**{k: w[k] for k in ("text", "char_start", "char_end", "start", "end")}) for w in meta["words"]]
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


def _extend_punct(text: str, end: int) -> int:
    while end < len(text) and text[end] in ".,!?;:…»\"”)":
        end += 1
    return end
