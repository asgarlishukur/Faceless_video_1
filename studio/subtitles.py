from __future__ import annotations

from pathlib import Path

from .render.widgets import chunk_words


def _ts(t: float) -> str:
    h, rem = divmod(max(0.0, t), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{int(round((s - int(s)) * 1000)):03d}"


def write_srt(scene_words: list[tuple[float, list[dict]]], out: Path) -> int:
    """scene_words: [(scene_start, words)] with scene-relative word times."""
    lines, k = [], 0
    for start, words in scene_words:
        chunks = chunk_words(words)
        for ci, ch in enumerate(chunks):
            a = start + words[ch[0]]["start"]
            b = start + (words[chunks[ci + 1][0]]["start"] - 0.02 if ci + 1 < len(chunks) else words[ch[-1]]["end"] + 0.4)
            k += 1
            lines += [str(k), f"{_ts(a)} --> {_ts(b)}", " ".join(words[i]["text"] for i in ch), ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    return k
