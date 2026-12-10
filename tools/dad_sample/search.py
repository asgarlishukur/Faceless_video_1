"""Find free (CC0/CC-BY/CC-BY-SA) photos per scene from Openverse + Wikimedia Commons. No API key needed.
Saves small previews + candidates.json to out/cands/ so a human (or Claude) can pick one per scene."""
import json, sys, io
from pathlib import Path
import requests
from PIL import Image

HERE = Path(__file__).resolve().parent
C = HERE / "out" / "cands"
C.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "dad-sample/0.1 (one-off sample render)"}
QUERIES = json.loads((HERE / "queries.json").read_text())


def openverse(q):
    r = requests.get("https://api.openverse.org/v1/images/", params={"q": q, "license": "cc0,by,by-sa,pdm", "page_size": 20, "size": "large"}, headers=UA, timeout=40)
    if not r.ok:
        print("openverse", r.status_code, r.text[:200]); return []
    return [{"src": "openverse", "url": x["url"], "w": x.get("width") or 0, "h": x.get("height") or 0,
             "license": f"{x['license']} {x.get('license_version') or ''}", "by": x.get("creator") or "", "page": x.get("foreign_landing_url")} for x in r.json()["results"]]


def commons(q):
    r = requests.get("https://commons.wikimedia.org/w/api.php", params={"action": "query", "format": "json", "generator": "search", "gsrsearch": f"filetype:bitmap {q}", "gsrnamespace": 6, "gsrlimit": 20, "prop": "imageinfo", "iiprop": "url|size|extmetadata"}, headers=UA, timeout=40)
    if not r.ok:
        print("commons", r.status_code); return []
    out = []
    for p in (r.json().get("query") or {}).get("pages", {}).values():
        ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
        out.append({"src": "commons", "url": ii["url"], "w": ii["width"], "h": ii["height"], "license": m.get("LicenseShortName", {}).get("value", ""), "by": m.get("Artist", {}).get("value", "")[:80], "page": ii.get("descriptionurl")})
    return out


res = {}
for sid, qs in QUERIES.items():
    got = []
    for q in qs:
        for c in openverse(q) + commons(q):
            if c["w"] >= 1600 and c["w"] >= c["h"] and c["url"] not in {g["url"] for g in got} and c["url"].lower().split("?")[0].endswith((".jpg", ".jpeg", ".png")):
                got.append(c)
    keep = []
    for c in got:
        if len(keep) >= 8: break
        try:
            b = requests.get(c["url"], headers=UA, timeout=60).content
            im = Image.open(io.BytesIO(b)).convert("RGB")
        except Exception as e:
            print("skip", c["url"], e); continue
        n = f"{sid}_{len(keep)}"
        im.save(C / f"{n}_full.jpg", quality=92)
        im.thumbnail((480, 270)); im.save(C / f"{n}.jpg", quality=80)
        c["name"] = n; keep.append(c)
    res[sid] = keep
    print(sid, len(got), "found,", len(keep), "kept")
(C / "candidates.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
