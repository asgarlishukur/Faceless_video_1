"""Persistent storage between ephemeral GitHub Actions runs.

local: everything stays in ./data (dev, or a self-hosted runner)
s3:    ./data is mirrored to an S3-compatible bucket (Cloudflare R2 recommended: 10 GB free, no egress fees).
       env: S3_ENDPOINT_URL, S3_BUCKET, S3_ACCESS_KEY_ID, S3_SECRET_ACCESS_KEY
Large render caches (build/segments) are not synced; voice files, images, state, costs and outputs are.
"""
from __future__ import annotations

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SKIP_PARTS = {"segments", "run.lock"}  # segments: re-creatable; run.lock: per-machine only (a synced lock blocked later runs)


class Storage:
    def pull(self, root: Path): ...

    def push(self, root: Path, paths: list[Path] | None = None): ...


class LocalStorage(Storage):
    pass


MEDIA = {".mp4", ".wav", ".mp3", ".m4a", ".jpg", ".png", ".srt"}


class S3Storage(Storage):
    def __init__(self):
        import boto3
        from botocore.config import Config

        self.bucket = os.environ["S3_BUCKET"]
        self.s3 = boto3.client("s3", endpoint_url=os.environ.get("S3_ENDPOINT_URL"),
                               aws_access_key_id=os.environ["S3_ACCESS_KEY_ID"],
                               aws_secret_access_key=os.environ["S3_SECRET_ACCESS_KEY"], region_name=os.environ.get("S3_REGION", "auto"),
                               # 2026-12-15: two runs hung silently for 17-50 min inside R2 transfers: never wait forever
                               config=Config(connect_timeout=20, read_timeout=120, retries={"max_attempts": 8, "mode": "adaptive"}))
        self.prefix = os.environ.get("S3_PREFIX", "studio/")

    def _remote(self) -> dict[str, str]:
        out, token = {}, None
        while True:
            kw = {"Bucket": self.bucket, "Prefix": self.prefix}
            if token:
                kw["ContinuationToken"] = token
            r = self.s3.list_objects_v2(**kw)
            for o in r.get("Contents", []):
                out[o["Key"][len(self.prefix):]] = o["ETag"].strip('"')
            if not r.get("IsTruncated"):
                return out
            token = r["NextContinuationToken"]

    def pull(self, root: Path):
        focus = os.environ.get("STUDIO_FOCUS_EP")  # one-episode run: skip other episodes' big media (was ~9 min per run)
        todo = []
        for rel, etag in self._remote().items():
            if SKIP_PARTS & set(Path(rel).parts):
                continue
            parts = Path(rel).parts
            if focus and len(parts) > 2 and parts[0] == "episodes" and parts[1] != focus and Path(rel).suffix.lower() in MEDIA:
                continue
            p = root / rel
            if p.exists() and _md5(p) == etag:
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            todo.append((rel, p))

        def fetch(item):
            rel, p = item
            print(f"   R2 pull: {rel}", flush=True)
            self.s3.download_file(self.bucket, self.prefix + rel, str(p))

        # 2026-12-26: 2212 small files one by one took 19 min, and Telegram is silent until the pull ends
        with ThreadPoolExecutor(max_workers=16) as ex:
            list(ex.map(fetch, todo))  # list() re-raises the first failed download

    def push(self, root: Path, paths: list[Path] | None = None):
        remote = self._remote()
        files = paths or [p for p in root.rglob("*") if p.is_file()]
        for p in files:
            rel = p.relative_to(root).as_posix()
            if SKIP_PARTS & set(Path(rel).parts):
                continue
            if remote.get(rel) == _md5(p):
                continue
            print(f"   R2 push: {rel}", flush=True)
            self.s3.upload_file(str(p), self.bucket, self.prefix + rel)


def _md5(p: Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get_storage(cfg: dict) -> Storage:
    return S3Storage() if cfg["storage"].get("backend") == "s3" else LocalStorage()
