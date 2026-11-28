"""Procedural SFX + music bed + final mix. Everything is synthesised (no licensing risk).
A licensed music library can be plugged in via channel.yaml `music.files`."""
from __future__ import annotations

import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

SR = 48000


def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / max(r, 1e-4))
    return e.astype(np.float32)


def _noise(n, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, n).astype(np.float32)


def _lowpass(x, k):
    if k <= 1:
        return x
    c = np.cumsum(np.concatenate([[0], x]))
    y = (c[k:] - c[:-k]) / k
    return np.concatenate([y, np.zeros(len(x) - len(y), np.float32)]).astype(np.float32)


@lru_cache(maxsize=32)
def sfx(name: str) -> np.ndarray:
    if name == "pop":
        n = int(SR * 0.16)
        t = np.arange(n) / SR
        f = 900 * np.exp(-t * 25) + 300
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.05) * 0.55).astype(np.float32)
    if name == "whoosh":
        n = int(SR * 0.5)
        x = _noise(n, 1)
        t = np.linspace(0, 1, n)
        out = np.zeros(n, np.float32)
        for i, k in enumerate((40, 18, 8)):
            out += _lowpass(x, k) * (np.sin(np.pi * t) ** (2 + i))
        return (out / np.abs(out).max() * 0.35).astype(np.float32)
    if name == "ding":
        n = int(SR * 1.2)
        t = np.arange(n) / SR
        y = sum(a * np.sin(2 * np.pi * f * t) for f, a in ((1318, 0.5), (2637, 0.2), (3951, 0.08)))
        return (y * _env(n, 0.002, 0.35) * 0.45).astype(np.float32)
    if name == "click":
        n = int(SR * 0.03)
        return (_noise(n, 2) * _env(n, 0.0005, 0.006) * 0.5).astype(np.float32)
    if name == "tick":
        n = int(SR * 0.08)
        t = np.arange(n) / SR
        return (np.sin(2 * np.pi * 2000 * t) * _env(n, 0.001, 0.015) * 0.35).astype(np.float32)
    if name == "cheer":
        n = int(SR * 2.5)
        x = _lowpass(_noise(n, 3), 6) - _lowpass(_noise(n, 3), 60)
        t = np.linspace(0, 1, n)
        mod = 0.7 + 0.3 * np.sin(2 * np.pi * 3.1 * t * 2.5)
        shape = np.minimum(1, t * 6) * np.exp(-np.maximum(0, t - 0.4) * 2.2)
        y = x * mod * shape
        return (y / np.abs(y).max() * 0.4).astype(np.float32)
    if name == "whistle":
        n = int(SR * 0.6)
        t = np.arange(n) / SR
        f = 2900 + 120 * np.sign(np.sin(2 * np.pi * 28 * t))
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.01, 0.5) * 0.25).astype(np.float32)
    if name == "thud":
        n = int(SR * 0.25)
        t = np.arange(n) / SR
        return (np.sin(2 * np.pi * (90 * np.exp(-t * 8) + 40) * t) * _env(n, 0.001, 0.08) * 0.8).astype(np.float32)
    if name == "paper":
        n = int(SR * 0.35)
        return (_lowpass(_noise(n, 4), 3) * _env(n, 0.01, 0.12) * 0.25).astype(np.float32)
    if name == "suitcase":
        a = sfx("thud")
        b = sfx("click")
        out = np.zeros(int(SR * 0.4), np.float32)
        out[: len(a)] += a
        o = int(SR * 0.18)
        out[o:o + len(b)] += b * 1.5
        return out
    return np.zeros(1, np.float32)


def crowd_bed(seconds: float, seed=9) -> np.ndarray:
    n = int(SR * seconds)
    x = _lowpass(_noise(n, seed), 10) - _lowpass(_noise(n, seed), 120)
    t = np.arange(n) / SR
    y = x * (0.8 + 0.2 * np.sin(2 * np.pi * 0.13 * t))
    return (y / (np.abs(y).max() + 1e-6) * 0.10).astype(np.float32)


def music_bed(seconds: float, bpm=96, seed=1) -> np.ndarray:
    """Gentle pluck arpeggio over I–V–vi–IV; quiet under the voice."""
    n = int(SR * seconds)
    out = np.zeros(n + SR * 2, np.float32)
    beat = 60 / bpm / 2
    roots = [261.63, 392.0, 440.0, 349.23]  # C G A F
    chords = [[0, 4, 7, 12], [0, 4, 7, 11], [0, 3, 7, 12], [0, 4, 7, 9]]
    k = 0
    t0 = 0.0
    while t0 < seconds:
        bar = int(t0 / (beat * 8)) % 4
        note = roots[bar] * 2 ** (chords[bar][k % 4] / 12)
        m = int(SR * 0.9)
        tt = np.arange(m) / SR
        tone = (np.sin(2 * np.pi * note * tt) + 0.3 * np.sin(2 * np.pi * note * 2 * tt)) * np.exp(-tt * 4)
        s = int(t0 * SR)
        out[s:s + m] += tone.astype(np.float32) * 0.12
        if k % 8 == 0:  # soft bass
            bt = np.arange(int(SR * beat * 8)) / SR
            bass = np.sin(2 * np.pi * roots[bar] / 2 * bt) * np.exp(-bt * 0.9) * 0.10
            out[s:s + len(bass)] += bass.astype(np.float32)[: len(out) - s]
        k += 1
        t0 += beat
    out = out[:n]
    fade = int(SR * 1.5)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out


def load_wav(path: Path) -> np.ndarray:
    """Any input -> mono float32 at SR, via ffmpeg (handles 22.05k espeak or 48k Azure)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def write_wav(path: Path, x: np.ndarray):
    x = np.clip(x, -1, 1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())


def mix_episode(scenes: list[dict], out_wav: Path, music: bool = True, music_db: float = -24.0) -> dict:
    """scenes: [{start, duration, voice_wav, lead, sfx:[(t, name)], ambience}] -> mixed mono wav."""
    total = sum(s["duration"] for s in scenes)
    n = int(total * SR) + SR
    voice = np.zeros(n, np.float32)
    fx = np.zeros(n, np.float32)
    for s in scenes:
        v = load_wav(s["voice_wav"])
        a = int((s["start"] + s["lead"]) * SR)
        voice[a:a + len(v)] += v[: n - a] * 0.95
        for t, name in s["sfx"]:
            e = sfx(name)
            b = int((s["start"] + t) * SR)
            if b < n:
                fx[b:b + len(e)] += e[: n - b] * 0.8
        if s.get("ambience") == "crowd":
            bed = crowd_bed(s["duration"])
            b = int(s["start"] * SR)
            fx[b:b + len(bed)] += bed[: n - b]
    mix = voice + fx
    if music:
        bed = music_bed(total + 0.5)[:n]
        g = 10 ** (music_db / 20) / 0.25
        # side-chain style ducking: lower music under speech
        env = _lowpass(np.abs(voice), int(SR * 0.25))
        duck = 1 - 0.6 * np.clip(env / (env.max() + 1e-6) * 4, 0, 1)
        mix[: len(bed)] += bed * g * duck[: len(bed)]
    peak = float(np.abs(mix).max() + 1e-9)
    if peak > 0.98:
        mix *= 0.98 / peak
    write_wav(out_wav, mix[: int(total * SR)])
    return {"duration": total, "peak": peak}
