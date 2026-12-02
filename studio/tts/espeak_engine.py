"""Offline test voice using libespeak-ng via ctypes.

Gives real word timings (espeakEVENT_WORD carries audio_position in ms),
so the whole word-sync pipeline can be tested without any API key.
The voice is robotic: it is for development only, never for publishing.
"""
from __future__ import annotations

import ctypes
import ctypes.util
import threading
import wave
from pathlib import Path

import numpy as np

from .base import SynthesisResult, TTSEngine, WordTiming


class _EventId(ctypes.Union):
    _fields_ = [("number", ctypes.c_int), ("name", ctypes.c_char_p), ("string", ctypes.c_char * 8)]


class _Event(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_int),
        ("unique_identifier", ctypes.c_uint),
        ("text_position", ctypes.c_int),
        ("length", ctypes.c_int),
        ("audio_position", ctypes.c_int),
        ("sample", ctypes.c_int),
        ("user_data", ctypes.c_void_p),
        ("id", _EventId),
    ]


_CALLBACK = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.POINTER(ctypes.c_short), ctypes.c_int, ctypes.POINTER(_Event))
_EVENT_WORD, _EVENT_LIST_TERMINATED = 1, 0
_lock = threading.Lock()
_lib = None
_rate = 22050


def _load():
    global _lib, _rate
    if _lib is None:
        name = ctypes.util.find_library("espeak-ng") or "libespeak-ng.so.1"
        _lib = ctypes.CDLL(name)
        _rate = _lib.espeak_Initialize(2, 0, None, 0)  # AUDIO_OUTPUT_SYNCHRONOUS
        if _rate <= 0:
            raise RuntimeError("espeak-ng init failed")
    return _lib


class EspeakEngine(TTSEngine):
    name = "espeak"
    needs_number_normalization = True

    def __init__(self, voice: str = "az", rate_wpm: int = 150, pitch: int = 45):
        self.voice, self.rate_wpm, self.pitch = voice, rate_wpm, pitch

    def synthesize(self, text: str, out_wav: Path) -> SynthesisResult:
        with _lock:
            lib = _load()
            samples: list[np.ndarray] = []
            events: list[tuple[int, int, int]] = []  # (char_pos0, length, ms)

            def cb(wav, n, ev):
                if n > 0:
                    samples.append(np.ctypeslib.as_array(wav, shape=(n,)).copy())
                i = 0
                while ev[i].type != _EVENT_LIST_TERMINATED:
                    if ev[i].type == _EVENT_WORD:
                        events.append((ev[i].text_position - 1, ev[i].length, ev[i].audio_position))
                    i += 1
                return 0

            c_cb = _CALLBACK(cb)
            lib.espeak_SetSynthCallback(c_cb)
            lib.espeak_SetVoiceByName(self.voice.encode())
            lib.espeak_SetParameter(1, self.rate_wpm, 0)  # espeakRATE
            lib.espeak_SetParameter(3, self.pitch, 0)  # espeakPITCH
            data = text.encode("utf-8")
            lib.espeak_Synth(data, len(data) + 1, 0, 1, 0, 1, None, None)  # POS_CHARACTER, espeakCHARS_UTF8
            lib.espeak_Synchronize()
            rate = _rate

        audio = np.concatenate(samples) if samples else np.zeros(1, dtype=np.int16)
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(out_wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(audio.astype(np.int16).tobytes())
        duration = len(audio) / rate
        # espeak positions are in characters of the UTF-8 decoded text
        words: list[WordTiming] = []
        for k, (pos, length, ms) in enumerate(events):
            end_ms = events[k + 1][2] if k + 1 < len(events) else int(duration * 1000)
            words.append(WordTiming(text=text[pos:pos + length], char_start=pos, char_end=pos + length,
                                    start=ms / 1000.0, end=float(max(ms, end_ms - 40)) / 1000.0))
        return SynthesisResult(wav_path=out_wav, duration=duration, words=_trim_silence_ends(audio, rate, words),
                               engine=self.name, voice=self.voice, characters=len(text))


def _trim_silence_ends(audio: np.ndarray, rate: int, words: list[WordTiming]) -> list[WordTiming]:
    """espeak word events mark word starts; shorten each word end to where energy drops."""
    if not words:
        return words
    win = int(rate * 0.01)
    env = np.abs(audio.astype(np.float32))
    n = len(env) // win
    frames = env[: n * win].reshape(n, win).mean(axis=1)
    thr = max(frames.max() * 0.04, 1.0)
    for w in words:
        a, b = int(w.start * 100), int(w.end * 100)
        seg = frames[a:b]
        voiced = np.nonzero(seg > thr)[0]
        if len(voiced):
            w.end = float(max(w.start + 0.08, (a + voiced[-1] + 1) / 100.0))
    return words
