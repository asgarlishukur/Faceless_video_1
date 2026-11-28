from __future__ import annotations

import os

from .base import SynthesisResult, TTSEngine, WordTiming  # noqa: F401


def get_engine(cfg: dict) -> TTSEngine:
    """cfg = channel.yaml `voice` section. engine: auto | azure | espeak."""
    engine = cfg.get("engine", "auto")
    if engine == "auto":
        engine = "azure" if os.environ.get("AZURE_SPEECH_KEY") else "espeak"
    if engine == "azure":
        from .azure_engine import AzureEngine

        return AzureEngine(cfg.get("azure_voice", "az-AZ-BabekNeural"), cfg.get("rate", "+0%"), cfg.get("pitch", "+0%"))
    from .espeak_engine import EspeakEngine

    return EspeakEngine(cfg.get("espeak_voice", "az"), int(cfg.get("espeak_wpm", 150)))
