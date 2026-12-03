"""Make short narration samples with several voices and send them to Telegram to compare by ear.

python tools/voice_samples.py      (needs AZURE_SPEECH_*, optional GEMINI_API_KEY, TELEGRAM_BOT_TOKEN)
"""
from __future__ import annotations

import os
import subprocess
import sys
import wave
from pathlib import Path
from xml.sax.saxutils import escape

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402

TEXT = ("Mənim adım İsaak Nyutondur. Bir gün universitetimizi bağladılar, çünki şəhərə taun gəlmişdi. "
        "Mən də kəndə, anamın yanına qayıtdım. Hamı qorxu içindəydi... amma mən? Mən düşünürdüm. "
        "Və bir səhər bağda oturmuşdum ki, başımın üstündən bir alma düşdü.")

# same story, written for the ear: short lines, questions, exclamations, a cliffhanger
TEXT_DRAMA = ("Mənim adım İsaak Nyutondur. Və bir gün... universitetimizi bağladılar! Niyə? Çünki şəhərə taun gəlmişdi. "
              "İnsanlar küçələrdə ölürdü! Mən qaçıb kəndə, anamın yanına qayıtdım. Hamı qorxudan titrəyirdi. Amma mən? "
              "Mən düşünürdüm. Gecə-gündüz düşünürdüm! Və bir səhər, bağda oturmuşdum ki... başımın üstündən bir alma düşdü. "
              "Bax, hər şey o an başladı!")

# eleven_v3 audio tags steer emotion; they are not spoken
TEXT_V3 = ("[confident] Mənim adım İsaak Nyutondur. [pause] Və bir gün... [dramatic] universitetimizi bağladılar! "
           "[curious] Niyə? [serious] Çünki şəhərə taun gəlmişdi. İnsanlar küçələrdə ölürdü! "
           "[sad] Mən kəndə, anamın yanına qayıtdım. Hamı qorxudan titrəyirdi. [mischievously] Amma mən? "
           "[whispers] Mən düşünürdüm. [excited] Gecə-gündüz düşünürdüm! [slowly] Və bir səhər, bağda oturmuşdum ki... "
           "[gasps] başımın üstündən bir alma düşdü. [laughs] Bax, hər şey o an başladı!")

# reference-style sample (user's favourite channel: cocky, deadpan, fact-fact-punchline, ~130 wpm)
TEXT_STYLE = ("Mən Napoleon Bonapart. Oturun, telefonu kənara qoyun, bu gün Yüz Günü danışıram. "
              "1814-cü ildə Avropanın kralları yığışıb məni Elba adasına sürgün etdi. Kiçik ada, böyük mən. "
              "Bir il dözdüm, sonra cana doydum. "
              "1815-in fevralında gizlicə gəmiyə minib Fransaya üzdüm. "
              "Kral Lüdovik isə elə bilirdi ki, mən adada balıq tuturam. Gicbəsər. "
              "Məni tutmağa bir alay göndərdilər. Qabaqlarına çıxdım, dedim: imperatorunu vurmaq istəyən varsa, buyursun, buradayam. "
              "Heç kim atmadı. Hamısı mənə qoşuldu. "
              "Kral isə Parisdən elə qaçdı ki, dalınca toz qalxdı.")

TEXT_STYLE_V3 = ("[confident] Mən Napoleon Bonapart. [casual] Oturun, telefonu kənara qoyun, bu gün Yüz Günü danışıram. "
                 "[serious] 1814-cü ildə Avropanın kralları yığışıb məni Elba adasına sürgün etdi. [smug] Kiçik ada, böyük mən. "
                 "[sighs] Bir il dözdüm, sonra cana doydum. "
                 "[mischievously] 1815-in fevralında gizlicə gəmiyə minib Fransaya üzdüm. "
                 "[sarcastic] Kral Lüdovik isə elə bilirdi ki, mən adada balıq tuturam. [laughs] Gicbəsər. "
                 "[serious] Məni tutmağa bir alay göndərdilər. [dramatic] Qabaqlarına çıxdım, dedim: imperatorunu vurmaq istəyən varsa, buyursun, buradayam. "
                 "[pause] Heç kim atmadı. [proud] Hamısı mənə qoşuldu. "
                 "[laughs] Kral isə Parisdən elə qaçdı ki, dalınca toz qalxdı.")

OUT = Path("voice_samples")


def azure(name: str, voice: str, rate="+0%", pitch="+0%", lang_wrap=False, breaks=False, text=None, params=None):
    import azure.cognitiveservices.speech as sdk

    body = escape(text or TEXT)
    if breaks:  # short natural pauses after sentences, longer at the ellipsis
        body = body.replace("... ", '<break time="450ms"/> ').replace(". ", '.<break time="250ms"/> ')
    inner = f'<prosody rate="{rate}" pitch="{pitch}">{body}</prosody>'
    if lang_wrap:
        inner = f'<lang xml:lang="az-AZ">{inner}</lang>'
    loc = "-".join(voice.split(":")[0].split("-")[:2])
    ssml = (f'<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xmlns:mstts="https://www.w3.org/2001/mstts" '
            f'xml:lang="{loc}"><voice name="{voice}"' + (f' parameters="{params}"' if params else "") + f'>{inner}</voice></speak>')
    cfg = sdk.SpeechConfig(subscription=os.environ["AZURE_SPEECH_KEY"], region=os.environ["AZURE_SPEECH_REGION"])
    cfg.set_speech_synthesis_output_format(sdk.SpeechSynthesisOutputFormat.Riff48Khz16BitMonoPcm)
    wav = OUT / f"{name}.wav"
    audio = sdk.audio.AudioOutputConfig(filename=str(wav))
    synth = sdk.SpeechSynthesizer(speech_config=cfg, audio_config=audio)  # keep a reference: a freed synthesizer segfaults
    r = synth.speak_ssml_async(ssml).get()
    del synth
    if r.reason != sdk.ResultReason.SynthesizingAudioCompleted:
        raise RuntimeError(f"{r.reason} {getattr(r, 'cancellation_details', None) and r.cancellation_details.error_details}")
    return wav


def gemini(name: str, voice: str):
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    models = [m.name.split("/")[-1] for m in client.models.list() if "tts" in m.name]
    print("gemini tts models:", models)
    model = next((m for m in models if "pro" not in m), None) or (models[0] if models else "gemini-2.5-flash-preview-tts")
    prompt = ("Say in Azerbaijani, as a warm, lively storyteller telling his own life story to a friend, "
              "natural pace with real pauses and emotion, not like a robot: " + TEXT)
    r = client.models.generate_content(model=model, contents=prompt, config=types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(voice_config=types.VoiceConfig(prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)))))
    pcm = r.candidates[0].content.parts[0].inline_data.data
    wav = OUT / f"{name}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(24000), w.writeframes(pcm)
    return wav, model


def eleven(name: str, voice_id: str, model: str, text: str | None = None):
    r = requests.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128",
                      headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"].strip()},
                      json={"text": text or TEXT, "model_id": model, "language_code": "az"}, timeout=120)
    if r.status_code != 200:
        raise RuntimeError(f"{r.status_code} {r.text[:300]}")
    mp3 = OUT / f"{name}.mp3"
    mp3.write_bytes(r.content)
    return mp3


def eleven_voices(n=3) -> list[tuple[str, str]]:
    r = requests.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"].strip()}, timeout=30)
    vs = r.json().get("voices", [])
    male = [v for v in vs if (v.get("labels") or {}).get("gender") == "male"] or vs
    return [(v["voice_id"], v["name"]) for v in male[:n]]


def eleven_az_library(n=4) -> list[tuple[str, str]]:
    """Voices native Azerbaijani speakers shared in the ElevenLabs Voice Library, added to this account so the API can use them."""
    h = {"xi-api-key": os.environ["ELEVENLABS_API_KEY"].strip()}
    r = requests.get("https://api.elevenlabs.io/v1/shared-voices", headers=h,
                     params={"language": "az", "page_size": 30, "sort": "usage_character_count_1y"}, timeout=30)
    if r.status_code != 200:
        print("shared-voices failed", r.status_code, r.text[:300])
    vs = r.json().get("voices", [])
    print("az library voices:", [(v.get("name"), v.get("gender"), v.get("accent")) for v in vs][:15])
    male = [v for v in vs if v.get("gender") == "male"] or vs
    out = []
    for v in male[:n]:
        a = requests.post(f"https://api.elevenlabs.io/v1/voices/add/{v['public_owner_id']}/{v['voice_id']}", headers=h,
                          json={"new_name": f"az-{v['name']}"[:40]}, timeout=30)
        if a.status_code == 200:
            out.append((a.json()["voice_id"], v["name"]))
        else:
            print("could not add", v["name"], a.status_code, a.text[:200])
    return out


def send(path: Path, caption: str):
    mp3 = path.with_suffix(".mp3")
    if path.suffix != ".mp3":
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(path), "-b:a", "128k", str(mp3)], check=True)
    cid = notify.chat_id()
    with open(mp3, "rb") as f:
        r = requests.post(notify._api("sendAudio"), data={"chat_id": cid, "caption": caption, "title": caption.split(":")[0]},
                          files={"audio": (mp3.name, f, "audio/mpeg")}, timeout=60)
    print(caption, r.status_code, r.text[:200])


def main():
    OUT.mkdir(exist_ok=True)
    notify.send("🎙 <b>Səs nümunələri</b>: hər birini dinlə, ən təbiisinin nömrəsini yaz."
                + ("\n\n<b>Mətn:</b>\n" + TEXT_STYLE if os.environ.get("SAMPLES", "").startswith("style") else ""))
    only = os.environ.get("SAMPLES", "all")
    jobs = [
        ("1", "1) İndiki səs (Babək)", lambda n: azure(n, "az-AZ-BabekNeural", rate="+8%")),
        ("2", "2) Babək, yavaş + fasilələr", lambda n: azure(n, "az-AZ-BabekNeural", rate="-4%", pitch="-3%", breaks=True)),
        ("3", "3) Andrew (çoxdilli)", lambda n: azure(n, "en-US-AndrewMultilingualNeural", lang_wrap=True, breaks=True)),
        ("4", "4) Brian (çoxdilli)", lambda n: azure(n, "en-US-BrianMultilingualNeural", lang_wrap=True, breaks=True)),
        ("5", "5) Florian (çoxdilli)", lambda n: azure(n, "de-DE-FlorianMultilingualNeural", lang_wrap=True, breaks=True)),
        ("6", "6) Andrew HD", lambda n: azure(n, "en-US-Andrew:DragonHDLatestNeural", lang_wrap=True)),
    ]
    if only in ("eleven",):
        jobs = []
    if only == "engine":  # exactly what the pipeline does: production engine + Azerbaijani number spelling + word timings
        from studio import config
        from studio.text_norm import build_spoken
        from studio.tts import get_engine

        eng = get_engine(config.channel()["voice"])
        spoken = build_spoken(TEXT_STYLE, {}, eng.needs_number_normalization, "az").spoken
        res = eng.synthesize(spoken, OUT / "engine.wav")
        print(f"engine={res.engine} voice={res.voice} dur={res.duration:.1f}s words={len(res.words)} first={res.words[:3]} last={res.words[-1:]}")
        send(res.wav_path, f"Videoda belə olacaq: {res.voice} ({res.engine})")
        return
    if only in ("style", "style_eleven"):
        T = TEXT_STYLE
        jobs = [] if only == "style_eleven" else [
            ("s1", "Üslub 1) Andrew HD", lambda n: azure(n, "en-US-Andrew:DragonHDLatestNeural", lang_wrap=True, text=T, breaks=True)),
            ("s2", "Üslub 2) Andrew HD, daha canlı", lambda n: azure(n, "en-US-Andrew:DragonHDLatestNeural", lang_wrap=True, text=T, breaks=True, params="temperature=1.2")),
            ("s3", "Üslub 3) Brian HD", lambda n: azure(n, "en-US-Brian:DragonHDLatestNeural", lang_wrap=True, text=T, breaks=True, params="temperature=1.1")),
            ("s4", "Üslub 4) Babək (azərbaycanlı)", lambda n: azure(n, "az-AZ-BabekNeural", rate="-3%", text=T, breaks=True)),
        ]
        if os.environ.get("ELEVENLABS_API_KEY"):
            for k, (vid, vname) in enumerate(eleven_az_library(5)):
                jobs.append((f"se{k}", f"Üslub E{k + 1}) ElevenLabs — {vname}", lambda n, vid=vid: eleven(n, vid, "eleven_v3", TEXT_STYLE_V3)))
    if only == "hd":
        D = TEXT_DRAMA
        jobs = [
            ("h1", "A) Andrew HD, dramatik mətn", lambda n: azure(n, "en-US-Andrew:DragonHDLatestNeural", lang_wrap=True, text=D)),
            ("h2", "B) Andrew HD, dramatik + daha canlı", lambda n: azure(n, "en-US-Andrew:DragonHDLatestNeural", lang_wrap=True, text=D, params="temperature=1.2")),
            ("h3", "C) Davis HD, dramatik", lambda n: azure(n, "en-US-Davis:DragonHDLatestNeural", lang_wrap=True, text=D, params="temperature=1.1")),
            ("h4", "D) Brian HD, dramatik", lambda n: azure(n, "en-US-Brian:DragonHDLatestNeural", lang_wrap=True, text=D, params="temperature=1.1")),
            ("h5", "E) Steffan HD, dramatik", lambda n: azure(n, "en-US-Steffan:DragonHDLatestNeural", lang_wrap=True, text=D, params="temperature=1.1")),
        ]
    if os.environ.get("ELEVENLABS_API_KEY") and only in ("all", "eleven"):
        for k, (vid, vname) in enumerate(eleven_az_library(4) + eleven_voices(2)):
            jobs.append((f"e{k}", f"E{k + 1}) ElevenLabs — {vname}", lambda n, vid=vid: eleven(n, vid, "eleven_v3", TEXT_V3)))
    elif not os.environ.get("ELEVENLABS_API_KEY"):
        print("ELEVENLABS_API_KEY not set: skipping ElevenLabs")
    for name, caption, fn in jobs:
        try:
            res = fn(name)
            wav = res[0] if isinstance(res, tuple) else res
            send(wav, caption)
        except Exception as e:
            print(f"FAIL {caption}: {type(e).__name__}: {e}")


if __name__ == "__main__":
    main()
