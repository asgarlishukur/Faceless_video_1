"""Tokenisation, pronunciation lexicon and Azerbaijani number normalisation.

The narration has two forms:
  * display text  -> what subtitles show and what action anchors refer to
  * spoken text   -> what the TTS engine actually reads (lexicon + numbers applied)
`build_spoken()` keeps a char-span map so engine word timings can be mapped
back to display-word indices.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

WORD_RE = re.compile(r"[\wəƏ'’-]+", re.UNICODE)


def norm_token(s: str) -> str:
    s = unicodedata.normalize("NFC", s).replace("’", "'")
    s = s.replace("İ", "i").replace("I", "ı").lower()
    return s.strip("'-.,!?;:«»\"“”()")


@dataclass
class Token:
    text: str  # as written
    norm: str
    start: int  # char offsets in display text
    end: int


def tokenize(text: str) -> list[Token]:
    return [Token(m.group(0), norm_token(m.group(0)), m.start(), m.end()) for m in WORD_RE.finditer(text)]


# ---------------------------------------------------------------- numbers (az)
_ONES = ["", "bir", "iki", "üç", "dörd", "beş", "altı", "yeddi", "səkkiz", "doqquz"]
_TENS = ["", "on", "iyirmi", "otuz", "qırx", "əlli", "altmış", "yetmiş", "səksən", "doxsan"]
_VOWELS = "aıoueəiöü"
_HARMONY = {"a": "ı", "ı": "ı", "o": "u", "u": "u", "e": "i", "ə": "i", "i": "i", "ö": "ü", "ü": "ü"}


def az_cardinal(n: int) -> str:
    if n == 0:
        return "sıfır"
    parts: list[str] = []
    if n >= 1_000_000:
        parts += [az_cardinal(n // 1_000_000), "milyon"]
        n %= 1_000_000
    if n >= 1000:
        th = n // 1000
        parts += (["min"] if th == 1 else [az_cardinal(th), "min"])
        n %= 1000
    if n >= 100:
        h = n // 100
        parts += (["yüz"] if h == 1 else [_ONES[h], "yüz"])
        n %= 100
    if n >= 10:
        parts.append(_TENS[n // 10])
        n %= 10
    if n:
        parts.append(_ONES[n])
    return " ".join(p for p in parts if p)


def az_ordinal(n: int) -> str:
    words = az_cardinal(n).split()
    last = words[-1]
    v = next((c for c in reversed(last) if c in _VOWELS), "i")
    h = _HARMONY[v]
    words[-1] = last + ("" if last[-1] in _VOWELS else h) + "nc" + h
    return " ".join(words)


_NUM_RE = re.compile(r"\b(\d{1,7})(?:-(c[iıuü]|nc[iıuü]))?\b")


def normalize_numbers_az(text: str) -> str:
    def rep(m: re.Match) -> str:
        n = int(m.group(1))
        return az_ordinal(n) if m.group(2) else az_cardinal(n)

    text = re.sub(r"(\d+)\s*[:–-]\s*(\d+)(?=\s*(hesab|qələbə|məğlub))", lambda m: f"{m.group(1)} {m.group(2)}", text)
    return _NUM_RE.sub(rep, text)


# ---------------------------------------------------------------- spoken text
@dataclass
class SpokenMap:
    spoken: str
    tokens: list[Token]  # display tokens
    spans: list[tuple[int, int]]  # spoken char span per display token


def build_spoken(display: str, lexicon: dict[str, str], normalize_numbers: bool, language: str) -> SpokenMap:
    """Replace words via lexicon (keys matched case-insensitively, multiword allowed)."""
    tokens = tokenize(display)
    lex = {norm_token(k): v for k, v in lexicon.items()}
    out: list[str] = []
    spans: list[tuple[int, int]] = []
    cursor = 0
    pos = 0
    for t in tokens:
        gap = display[cursor:t.start]
        out.append(gap)
        pos += len(gap)
        spoken = lex.get(t.norm, t.text)
        if normalize_numbers and language == "az" and any(ch.isdigit() for ch in spoken):
            spoken = normalize_numbers_az(spoken)
        out.append(spoken)
        spans.append((pos, pos + len(spoken)))
        pos += len(spoken)
        cursor = t.end
    out.append(display[cursor:])
    return SpokenMap("".join(out), tokens, spans)


def map_timings_to_tokens(smap: SpokenMap, words) -> list[tuple[float, float]]:
    """Return (start, end) per display token, using engine word timings (spoken char offsets)."""
    res: list[tuple[float, float] | None] = []
    for (a, b) in smap.spans:
        hits = [w for w in words if w.char_start < b and w.char_end > a]
        res.append((min(w.start for w in hits), max(w.end for w in hits)) if hits else None)
    # interpolate tokens the engine did not report (punctuation-only, merged words)
    for i, r in enumerate(res):
        if r is None:
            prev = next((res[j] for j in range(i - 1, -1, -1) if res[j]), None)
            nxt = next((res[j] for j in range(i + 1, len(res)) if res[j]), None)
            s = prev[1] if prev else (nxt[0] if nxt else 0.0)
            e = nxt[0] if nxt else s + 0.2
            res[i] = (s, max(s + 0.05, e))
    return res  # type: ignore[return-value]


def upper_az(s: str) -> str:
    """Azerbaijani/Turkish-aware uppercase: i -> İ, ı -> I."""
    return s.replace("i", "İ").replace("ı", "I").upper()
