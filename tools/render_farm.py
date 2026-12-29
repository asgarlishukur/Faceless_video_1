"""Free: help to render the scenes of a 3D episode (chat-episode runs several of these side by side, studio/farm.py shares the scenes out).
python tools/render_farm.py EPISODE_ID [--fetch]   (--fetch: also bring every scene here)
Reads only that episode's scenes and voice from R2, writes only the finished scenes (farm/), never pays for a voice."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["STUDIO_NO_PAID"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import config  # noqa: E402
from studio.build import build_episode  # noqa: E402
from studio.storage import S3Storage  # noqa: E402

ep = sys.argv[1]
root, st = config.data_root(), S3Storage()
want = [r for r in st._remote() if r == f"episodes/{ep}/scenes.json" or r.startswith(f"episodes/{ep}/build/voice/")]


def fetch(rel):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    st.s3.download_file(st.bucket, st.prefix + rel, str(root / rel))


with ThreadPoolExecutor(16) as ex:
    list(ex.map(fetch, want))
print(f"{len(want)} files from R2")
print(build_episode(root / "episodes" / ep / "scenes.json", farm="fetch" if "--fetch" in sys.argv else "worker"), flush=True)
os._exit(0)  # copies that nobody needs any more must not hold the machine
