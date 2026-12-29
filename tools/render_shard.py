"""Free: render one share of a 3D episode's scenes on this machine (chat-episode runs several of these side by side).
python tools/render_shard.py EPISODE_ID I N   -> data/episodes/ID/build/segments/
Reads only that episode's scenes and voice from R2, writes nothing there, never pays for a voice."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["STUDIO_NO_PAID"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import config  # noqa: E402
from studio.build import build_episode  # noqa: E402
from studio.storage import S3Storage  # noqa: E402

ep, i, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
root, st = config.data_root(), S3Storage()
want = [r for r in st._remote() if r == f"episodes/{ep}/scenes.json" or r.startswith(f"episodes/{ep}/build/voice/")]


def fetch(rel):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    st.s3.download_file(st.bucket, st.prefix + rel, str(root / rel))


with ThreadPoolExecutor(16) as ex:
    list(ex.map(fetch, want))
print(f"{len(want)} files from R2")
rep = build_episode(root / "episodes" / ep / "scenes.json", shard=(i, n))
print(rep)
raise SystemExit(1 if rep.get("failed") else 0)
