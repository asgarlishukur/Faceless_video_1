"""Azure Speech neural TTS with real word-boundary timings (production voice).

Needs: AZURE_SPEECH_KEY, AZURE_SPEECH_REGION. pip: azure-cognitiveservices-speech
Azerbaijani voices: az-AZ-BabekNeural (male), az-AZ-BanuNeural (female).
"""
from __future__ import annotations

import os
from pathlib import Path
from xml.sax.saxutils import escape

from .base import SynthesisResult, TTSEngine, WordTiming


class AzureEngine(TTSEngine):
    name = "azure"
    needs_number_normalization = False

    def __init__(self, voice: str = "az-AZ-BabekNeural", rate: str = "+0%", pitch: str = "+0%", style: str | None = None):
        self.voice, self.rate, self.pitch, self.style = voice, rate, pitch, style
        self.key = os.environ.get("AZURE_SPEECH_KEY")
        self.region = os.environ.get("AZURE_SPEECH_REGION")
        if not (self.key and self.region):
            raise RuntimeError("AZURE_SPEECH_KEY / AZURE_SPEECH_REGION not set")

    def synthesize(self, text: str, out_wav: Path) -> SynthesisResult:
        import azure.cognitiveservices.speech as speechsdk

        lang = "-".join(self.voice.split("-")[:2])
        prefix = (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="{lang}">'
                  f'<voice name="{self.voice}"><prosody rate="{self.rate}" pitch="{self.pitch}">')
        body = escape(text)
        ssml = prefix + body + "</prosody></voice></speak>"
        cfg = speechsdk.SpeechConfig(subscription=self.key, region=self.region)
        cfg.set_speech_synthesis_output_format(speechsdk.SpeechSynthesisOutputFormat.Riff48Khz16BitMonoPcm)
        cfg.set_property(speechsdk.PropertyId.SpeechServiceResponse_RequestWordBoundary, "true")
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        audio = speechsdk.audio.AudioOutputConfig(filename=str(out_wav))
        synth = speechsdk.SpeechSynthesizer(speech_config=cfg, audio_config=audio)
        events = []
        synth.synthesis_word_boundary.connect(lambda e: events.append(e))
        res = synth.speak_ssml_async(ssml).get()
        if res.reason != speechsdk.ResultReason.SynthesizingAudioCompleted:
            raise RuntimeError(f"Azure TTS failed: {res.reason} {getattr(getattr(res, 'cancellation_details', None), 'error_details', '')}")
        words = []
        # text_offset is relative to the SSML string; map back to the plain text via the escaped body
        unesc = _escaped_to_plain_map(text)
        for e in events:
            if str(e.boundary_type).endswith("Word"):
                off = e.text_offset - len(prefix)
                if 0 <= off < len(unesc):
                    a = unesc[off]
                    b = unesc[min(off + e.word_length, len(unesc) - 1)] if off + e.word_length < len(unesc) else len(text)
                    start = e.audio_offset / 1e7
                    words.append(WordTiming(e.text, a, b, start, start + e.duration.total_seconds()))
        return SynthesisResult(out_wav, res.audio_duration.total_seconds(), words, self.name, self.voice, len(text))


def _escaped_to_plain_map(text: str) -> list[int]:
    """index in escape(text) -> index in text."""
    m = []
    for i, ch in enumerate(text):
        m.extend([i] * len(escape(ch)))
    m.append(len(text))
    return m
