from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class WordTiming:
    text: str
    char_start: int  # offset inside the *spoken* string
    char_end: int
    start: float  # seconds
    end: float


@dataclass
class SynthesisResult:
    wav_path: Path
    duration: float
    words: list[WordTiming] = field(default_factory=list)
    engine: str = ""
    voice: str = ""
    characters: int = 0

    def to_json(self) -> dict:
        d = asdict(self)
        d["wav_path"] = str(self.wav_path)
        return d


class TTSEngine:
    name = "base"
    needs_number_normalization = False

    def synthesize(self, text: str, out_wav: Path) -> SynthesisResult:  # pragma: no cover
        raise NotImplementedError
