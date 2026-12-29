"""One production run at a time, without an episode ever waiting for the daily check.

Owner 2026-12-29: Mata Hari waited 38 minutes behind daily-maintenance (statistics; it can take 1 h 45 min). Episodes now have their own
concurrency group, and this file keeps the others away from the shared state in the bucket:
  turn.py                  stop daily-maintenance, then wait until no other production run is active
  turn.py --tested         exit 0 if ci passed on exactly this commit
  turn.py --restart-daily  start daily-maintenance again if one was stopped during this run
env: GH_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID, GITHUB_REF_NAME, GITHUB_SHA"""
import os
import sys
import time

import requests

DAILY = "daily-maintenance"
OTHERS = ("chat-episode", "one-episode", "extra-shorts", "rerender-free", "weekly-production")
WAIT_S = 80 * 60


def api(method: str, path: str, body: dict | None = None):
    r = requests.request(method, f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/actions/{path}", json=body, timeout=30,
                         headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
    r.raise_for_status()
    return r


def runs(call, status: str) -> list[dict]:
    return call("GET", f"runs?status={status}&per_page=50").json()["workflow_runs"]


def clear(call=api) -> int:
    """Stops daily-maintenance (it only refreshes statistics; every step of it can be repeated). Returns how many were stopped."""
    n = 0
    for st in ("in_progress", "queued", "pending"):
        for r in runs(call, st):
            if r["name"] == DAILY:
                call("POST", f"runs/{r['id']}/cancel")
                n += 1
                print(f"stopped {DAILY} {r['id']}", flush=True)
    return n


def busy(call=api) -> list[str]:
    me = os.environ["GITHUB_RUN_ID"]
    return [f"{r['name']} {r['id']}" for r in runs(call, "in_progress") if r["name"] in (*OTHERS, DAILY) and str(r["id"]) != me]


def wait():
    end = time.time() + WAIT_S
    while True:
        try:
            clear()
            b = busy()
        except requests.RequestException as e:
            b = [f"GitHub: {type(e).__name__}"]
        if not b:
            return
        if time.time() > end:
            raise SystemExit(f"still busy: {b}")
        print("waiting for:", ", ".join(b), flush=True)
        time.sleep(15)


def tested(call=api) -> bool:
    rs = call("GET", f"runs?head_sha={os.environ['GITHUB_SHA']}&per_page=50").json()["workflow_runs"]
    return any(r["name"] == "ci" and r["conclusion"] == "success" for r in rs)


def restart_daily(call=api):
    t0 = call("GET", f"runs/{os.environ['GITHUB_RUN_ID']}").json()["created_at"]
    last = call("GET", "workflows/daily.yml/runs?per_page=1").json()["workflow_runs"]
    if last and last[0]["conclusion"] == "cancelled" and last[0]["updated_at"] >= t0:
        call("POST", "workflows/daily.yml/dispatches", {"ref": os.environ["GITHUB_REF_NAME"]})
        print(f"{DAILY} started again", flush=True)


if __name__ == "__main__":
    if "--tested" in sys.argv:
        sys.exit(0 if tested() else 1)
    restart_daily() if "--restart-daily" in sys.argv else wait()
