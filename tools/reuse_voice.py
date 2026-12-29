"""Copy a finished voice-over to a remake of the same script, inside the bucket (free: nothing is voiced again).
episodes/<dir>/episode.json: "voice_from": "<old episode id>". Scene ids and narration must be unchanged.
Usage: python tools/reuse_voice.py episodes/<dir>   (does nothing without voice_from)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def missing_scenes(scene_ids, names) -> list[str]:
    """Scenes with no stored wav + json pair (files are <scene id>_<16 hex>.wav/.json)."""
    have = {n.rsplit("_", 1)[0] + Path(n).suffix for n in names}
    return [s for s in scene_ids if s + ".wav" not in have or s + ".json" not in have]


def main(d: Path) -> None:
    info = json.loads((d / "episode.json").read_text())
    old, new = info.get("voice_from"), info.get("id") or f"chat-{d.name}"
    if not old:
        return print("no voice_from: nothing to reuse")
    from studio.storage import S3Storage

    st = S3Storage()
    remote = st._remote()
    src, dst = f"episodes/{old}/build/voice/", f"episodes/{new}/build/voice/"
    files = [k for k in remote if k.startswith(src)]
    gone = missing_scenes([s["id"] for s in json.loads((d / "scenes.json").read_text())["scenes"]], [k[len(src):] for k in files])
    if gone:  # stop here: the next step would pay for them without anyone knowing
        raise SystemExit(f"voice of {old} is missing for {len(gone)} scenes: {', '.join(gone[:10])}")
    todo = [k for k in files if dst + k[len(src):] not in remote]
    for k in todo:
        st.s3.copy_object(Bucket=st.bucket, Key=st.prefix + dst + k[len(src):], CopySource={"Bucket": st.bucket, "Key": st.prefix + k})
    print(f"voice reused from {old}: {len(files)} files, {len(todo)} copied")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
