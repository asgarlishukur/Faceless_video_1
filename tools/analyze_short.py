"""Style analysis of a reference video (YouTube URL): cut rate, motion, text, captions, sound design.
1) tries yt-dlp download -> ffmpeg scene-cut detection + audio loudness + sample frames (artifact)
2) asks Gemini directly with the YouTube URL (works even if the download is blocked)."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

url = sys.argv[1]
out = Path("ref_short")
out.mkdir(exist_ok=True)


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


r = sh(["yt-dlp", "-f", "bv*[height<=720]+ba/b", "--merge-output-format", "mp4", "-o", str(out / "ref.mp4"), url])
vid = out / "ref.mp4"
if vid.exists():
    dur = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(vid)]).stdout.strip())
    info = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate", "-of", "json", str(vid)]).stdout
    print(f"== downloaded: {dur:.1f}s {info}")
    for thr in (0.25, 0.4):
        log = sh(["ffmpeg", "-i", str(vid), "-vf", f"select='gt(scene,{thr})',showinfo", "-f", "null", "-"]).stderr
        cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", log)]
        gaps = [round(b - a, 2) for a, b in zip([0] + cuts, cuts + [dur])]
        print(f"== scene cuts thr={thr}: {len(cuts)} cuts, avg shot {dur / (len(cuts) + 1):.2f}s")
        print("   cut times:", [round(c, 2) for c in cuts])
        print("   shot lengths:", gaps)
    vol = sh(["ffmpeg", "-i", str(vid), "-af", "astats=metadata=1:reset=1,ametadata=print:key=lavfi.astats.Overall.RMS_level", "-f", "null", "-"]).stderr
    print("== loudness (ebur128 summary):")
    print(sh(["ffmpeg", "-i", str(vid), "-af", "ebur128", "-f", "null", "-"]).stderr[-600:])
    (out / "frames").mkdir(exist_ok=True)
    sh(["ffmpeg", "-v", "error", "-i", str(vid), "-vf", "fps=2,scale=360:-1", str(out / "frames" / "f%03d.jpg")])
    sh(["ffmpeg", "-v", "error", "-i", str(vid), "-vf", "fps=1,scale=240:-1,tile=6x10", "-frames:v", "1", str(out / "contact.jpg")])
else:
    print("== yt-dlp download failed:\n", r.stderr[-1500:])

key = os.environ.get("GEMINI_API_KEY")
if key:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=key)
    prompt = (
        "You are a video editor. Analyze this YouTube Short purely as an editing/style reference (we will NOT copy its art, "
        "characters or text). Answer in detail with timestamps:\n"
        "1. Visual style of images (drawn/AI/photo, how detailed, palette).\n"
        "2. Shot/image change rate: list every shot change with timestamp, average shot length.\n"
        "3. Camera motion within shots (zoom in/out, pan, shake, static) and speed.\n"
        "4. Transitions between shots (hard cut, fade, slide, flash...).\n"
        "5. On-screen text: headlines/titles (position, font look, colour, outline, animation, how long they stay), "
        "how often new text appears.\n"
        "6. Captions/subtitles of the narration: position, size, words per caption, word highlight, animation.\n"
        "7. Sound design: narrator voice style and pace, background music (yes/no, type, volume), any sound effects "
        "(list each with timestamp) - especially whether there are whoosh/transition sounds.\n"
        "8. Hook in the first 3 seconds and ending.\n"
        "9. Characters: do they move/talk, facial animation, or are they still images?\n"
        "10. Summary: the 8 most important editing rules to reproduce this feel."
    )
    for model in ("gemini-3.5-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite"):
        try:
            resp = client.models.generate_content(
                model=model,
                contents=types.Content(parts=[types.Part(file_data=types.FileData(file_uri=url)), types.Part(text=prompt)]))
            print(f"\n== Gemini ({model}) analysis:\n{resp.text}")
            (out / "gemini.md").write_text(resp.text)
            break
        except Exception as e:  # noqa: BLE001
            print(f"== Gemini {model} failed: {e}")
