from __future__ import annotations

import os

from .base import SynthesisResult, TTSEngine, WordTiming  # noqa: F401


def get_engine(cfg: dict, role: str | None = None) -> TTSEngine:
    """cfg = channel.yaml `voice` section. engine: auto | elevenlabs | azure | espeak.

    role = a narration voice role (e.g. "reporter" for interview questions); its settings in
    `voice.roles.<role>` override the main narrator's."""
    if role and role != "hero":
        cfg = {**cfg, **(cfg.get("roles", {}).get(role) or {})}
    engine = cfg.get("engine", "auto")
    if engine == "auto":
        engine = "azure" if os.environ.get("AZURE_SPEECH_KEY") else "espeak"
    if engine == "elevenlabs" and not os.environ.get("ELEVENLABS_API_KEY"):
        engine = "azure" if os.environ.get("AZURE_SPEECH_KEY") else "espeak"
    if engine == "elevenlabs":
        from .elevenlabs_engine import ElevenLabsEngine

        return ElevenLabsEngine(cfg.get("elevenlabs_voice", "Abbas"), cfg.get("elevenlabs_model", "eleven_v3"),
                                cfg.get("language", "az"), float(cfg.get("elevenlabs_stability", 0.5)))
    if engine == "azure":
        from .azure_engine import AzureEngine

        return AzureEngine(cfg.get("azure_voice", "az-AZ-BabekNeural"), cfg.get("rate", "+0%"), cfg.get("pitch", "+0%"))
    from .espeak_engine import EspeakEngine

    return EspeakEngine(cfg.get("espeak_voice", "az"), int(cfg.get("espeak_wpm", 150)), int(cfg.get("espeak_pitch", 45)))
