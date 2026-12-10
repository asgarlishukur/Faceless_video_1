"""Search Pexels videos per scene (free API key, PEXELS_API_KEY). Saves preview frames + candidates.json to out/pexels/."""
import json, os
from pathlib import Path
import requests

HERE = Path(__file__).resolve().parent
P = HERE / "out" / "pexels"
P.mkdir(parents=True, exist_ok=True)
H = {"Authorization": os.environ["PEXELS_API_KEY"].strip()}
QUERIES = json.loads((HERE / "pexels_queries.json").read_text())
res = {}
for sid, qs in QUERIES.items():
    seen, keep = set(), []
    for q in qs:
        r = requests.get("https://api.pexels.com/videos/search", headers=H, timeout=40,
                         params={"query": q, "orientation": "landscape", "size": "medium", "per_page": 8})
        if not r.ok:
            print("pexels", r.status_code, r.text[:200]); continue
        for v in r.json()["videos"]:
            if v["id"] in seen or len(keep) >= 12: continue
            files = [f for f in v["video_files"] if (f.get("width") or 0) >= 1920 and f.get("file_type") == "video/mp4"]
            if not files: continue
            f = min(files, key=lambda f: f["width"])
            seen.add(v["id"])
            n = f"{sid}_{len(keep)}"
            try:
                (P / f"{n}.jpg").write_bytes(requests.get(v["image"], timeout=40).content)
            except Exception as e:
                print("thumb", e); continue
            keep.append({"name": n, "id": v["id"], "q": q, "dur": v["duration"], "w": f["width"], "h": f["height"], "link": f["link"],
                         "by": v["user"]["name"], "page": v["url"]})
    res[sid] = keep
    print(sid, len(keep))
(P / "candidates.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
