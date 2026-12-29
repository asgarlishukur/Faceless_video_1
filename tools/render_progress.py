"""Telegram progress while a 3D episode is rendered on many machines (chat-episode, job "progress"): one message every 5 minutes.
The normal heartbeat (studio.notify.Progress) lives inside the producing process, which has not started yet at that point.
env: GH_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID, EP_PERSON"""
import os
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio import notify  # noqa: E402

EVERY_S, POLL_S = 300, 30


def count(jobs: list[dict]) -> tuple[int, int]:
    r = [j for j in jobs if j["name"].startswith("render")]
    return sum(j["status"] == "completed" for j in r), len(r)


def text(person: str, done: int, total: int, mins: int) -> str:
    return f"💓 İşləyir — {person[:50]}: Animasiya ({done}/{total} hissə hazırdır), {mins} dəq"


def main() -> None:
    url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}/jobs?per_page=100"
    start = last = time.time()
    while True:
        try:
            r = requests.get(url, headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}"}, timeout=20)
            r.raise_for_status()
            done, total = count(r.json()["jobs"])
        except (requests.RequestException, KeyError, ValueError) as e:  # one bad answer must not silence the rest
            print(f"jobs: {type(e).__name__}: {e}", flush=True)
        else:
            if total and done == total:
                return print(f"all {total} parts done", flush=True)
            if time.time() - last >= EVERY_S:
                last = time.time()
                msg = text(os.environ["EP_PERSON"], done, total, int((last - start) / 60))
                print(msg, notify.send(msg), flush=True)
        time.sleep(POLL_S)


if __name__ == "__main__":
    main()
