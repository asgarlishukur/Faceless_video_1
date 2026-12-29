"""Life signs of a running episode, shared between its machines through the bucket (prefix watch/<run id>/, outside the synced studio/).

Written by tools/guard.py (one small file per machine, every 30 s) and by the pinned Telegram status (status.json);
read by tools/watchdog.py. Never raises: monitoring must not break production."""
from __future__ import annotations

import json
import os
import signal
from pathlib import Path

_client: list = []


def _s3():
    if not _client:
        import boto3
        from botocore.config import Config

        _client.append(boto3.client("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL"), aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                                    aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name=os.environ.get("S3_REGION", "auto"),
                                    config=Config(connect_timeout=10, read_timeout=20, retries={"max_attempts": 2})))
    return _client[0]


def enabled() -> bool:
    return all(os.environ.get(k) for k in ("GITHUB_RUN_ID", "S3_BUCKET", "S3_ACCESS_KEY_ID", "S3_SECRET_ACCESS_KEY"))


def _key(name: str) -> str:
    return f"watch/{os.environ['GITHUB_RUN_ID']}/{name}.json"


def put(name: str, data: dict, log=print) -> bool:
    if not enabled():
        return False
    try:
        _s3().put_object(Bucket=os.environ["S3_BUCKET"], Key=_key(name), Body=json.dumps(data, ensure_ascii=False).encode())
        return True
    except Exception as e:  # noqa: BLE001
        log(f"   watch: {type(e).__name__}: {str(e)[:120]}")
        return False


def get(name: str) -> dict | None:
    if not enabled():
        return None
    try:
        return json.loads(_s3().get_object(Bucket=os.environ["S3_BUCKET"], Key=_key(name))["Body"].read())
    except Exception:  # noqa: BLE001  (missing file is normal)
        return None


def beats() -> dict[str, dict] | None:
    """{machine name: its last life sign}; None = the bucket did not answer (then nobody may be declared dead)."""
    if not enabled():
        return None
    try:
        s3, b = _s3(), os.environ["S3_BUCKET"]
        keys = [o["Key"] for o in s3.list_objects_v2(Bucket=b, Prefix=_key("beat-")[:-5]).get("Contents", [])]
        out = {}
        for k in keys:
            d = json.loads(s3.get_object(Bucket=b, Key=k)["Body"].read())
            out[d["name"]] = d
        return out
    except Exception as e:  # noqa: BLE001
        print(f"   watch: {type(e).__name__}: {str(e)[:120]}", flush=True)
        return None


def kill_tree(pid: int, itself: bool = True):
    """The command with all descendants (the 3D renderer's browsers live in process groups of their own)."""
    kids: dict[int, list[int]] = {}
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                kids.setdefault(int((p / "stat").read_text().rsplit(")", 1)[1].split()[1]), []).append(int(p.name))
            except (OSError, IndexError, ValueError):
                pass
    todo = [pid]
    for x in todo:
        todo += kids.get(x, [])
    for x in todo if itself else todo[1:]:
        try:
            os.kill(x, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
