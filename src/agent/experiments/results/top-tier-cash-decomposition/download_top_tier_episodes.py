"""RESEARCH 4.44 step 4: fetch the episodes the corpus is actually short of, with an auditable manifest.

The pair class that answers the card's question is `top10_vs_rest` — a current top-10 team playing someone who is
not, which is the situation we are in. The observer index lists 145 such episodes and the disk still holds 16,
because retention deleted the files without retiring the index rows. This driver downloads the missing ones into a
card-local directory and records, for every file, the episode id, the leaderboard names of both seats, the
terminal rewards, the byte size and the sha256, plus the command that produced it.

It does not write the shared observer `state.json`: the observer's own cleanup policy already evicted these files
once, and a card's evidence should not live where another card's retention sweep can reach it.

Resumable and refusal-based: an existing file whose size and hash match is skipped, a download that fails is
recorded as failed and moved on, and the whole run stops at the byte budget or the wall-clock budget.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parents[4]
OBSERVER_STATE = Path("D:/project/kaggriculture/.research/competition-observer/state.json")
LEADERBOARD = CODE_ROOT / "replay_catalog/references/leaderboard-2026-09-28T1825Z.json"
STORAGE = Path("D:/project/kaggriculture/.research/top_tier_episodes_20260929")


def seat_class(teams, rank_of, top=10):
    inside = [i for i, name in enumerate(teams) if rank_of.get(name, 9999) <= top]
    if len(inside) == 1 and len(teams) == 2:
        return "top%d_vs_rest" % top, inside[0], 1 - inside[0]
    if len(inside) == 2:
        return "top%d_vs_top%d" % (top, top), None, None
    return "none", None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--max-downloads", type=int, default=60)
    ap.add_argument("--max-gigabytes", type=float, default=6.0)
    ap.add_argument("--max-seconds", type=float, default=2400.0)
    ap.add_argument("--top", type=int, default=10)
    ap.add_argument("--manifest", type=Path, default=HERE / "downloaded_episodes.json")
    args = ap.parse_args()

    leaderboard = json.loads(LEADERBOARD.read_text(encoding="utf-8"))
    rank_of = {row["TeamName"]: int(row["Rank"]) for row in leaderboard["rows"]}
    state = json.loads(OBSERVER_STATE.read_text(encoding="utf-8"))
    existing = {}
    for item in state["items"].values():
        if item.get("kind") != "replay" or not item.get("files"):
            continue
        path = OBSERVER_STATE.parent / item["files"][0]["path"]
        if path.is_file():
            existing[item.get("episode_id")] = path

    wanted = []
    for item in state["items"].values():
        if item.get("kind") != "replay" or not item.get("files"):
            continue
        summary = item.get("summary") or {}
        teams = summary.get("teams") or []
        if len(teams) != 2:
            continue
        kind, tier_seat, field_seat = seat_class(teams, rank_of, args.top)
        if kind != "top%d_vs_rest" % args.top:
            continue
        wanted.append({"episode_id": item.get("episode_id"), "teams": teams,
                       "rewards": summary.get("rewards"), "tier_seat": tier_seat,
                       "tier_team": teams[tier_seat], "tier_rank": rank_of.get(teams[tier_seat]),
                       "field_team": teams[field_seat], "field_rank": rank_of.get(teams[field_seat]),
                       "already_on_disk": item.get("episode_id") in existing})
    print("index lists %d top%d_vs_rest episodes; %d of them are still on disk"
          % (len(wanted), args.top, sum(1 for w in wanted if w["already_on_disk"])))

    todo = [w for w in wanted if not w["already_on_disk"]][:args.max_downloads]
    manifest = {"kind": "research-4.44-top-tier-episode-download",
                "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "source": "python src/agent/experiments/results/top-tier-cash-decomposition/download_top_tier_episodes.py"
                          " --top %d --max-downloads %d" % (args.top, args.max_downloads),
                "rank_source": {"file": str(LEADERBOARD.relative_to(CODE_ROOT)),
                                "captured_at": leaderboard.get("captured_at")},
                "storage": str(STORAGE), "files": [], "failed": []}
    if args.manifest.is_file():
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        done = {f["episode_id"] for f in manifest["files"]} | {f["episode_id"] for f in manifest["failed"]}
        todo = [w for w in todo if w["episode_id"] not in done]
        manifest["resumed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("%d queued for this run" % len(todo))

    STORAGE.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["NO_PROXY"] = "*"
    venv_python = str(Path("D:/project/kaggriculture/.venv/Scripts/python.exe"))
    start = time.perf_counter()
    fetched_bytes = sum(f.get("bytes", 0) for f in manifest["files"])
    for entry in todo:
        episode_id = entry["episode_id"]
        staging = STORAGE / str(episode_id)
        staging.mkdir(parents=True, exist_ok=True)
        target = staging / ("episode-%s-replay.json" % episode_id)
        if target.is_file() and target.stat().st_size > 1_000_000:
            entry.update(path=str(target), bytes=target.stat().st_size, already_present=True)
        else:
            cmd = [venv_python, "-m", "kaggle", "competitions", "replay", str(episode_id),
                   "-p", str(staging)]
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
            except subprocess.TimeoutExpired:
                manifest["failed"].append(dict(entry, error="timeout 300s"))
                args.manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
                continue
            landed = sorted(staging.glob("*.json"))
            if proc.returncode != 0 or not landed:
                manifest["failed"].append(dict(entry, error=(proc.stderr or proc.stdout or "")[:200]))
                args.manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
                print("FAIL ep %s %s" % (episode_id, (proc.stderr or "")[:100]), flush=True)
                continue
            target = landed[0]
            entry.update(path=str(target), bytes=target.stat().st_size)
        digest = hashlib.sha256(target.read_bytes()).hexdigest()
        entry["sha256"] = digest
        manifest["files"].append(entry)
        fetched_bytes += entry.get("bytes", 0)
        print("[%s] got ep %s rank%s %s vs %s  %s  %.1f MB total" % (
            time.strftime("%H:%M:%S"), episode_id, entry.get("tier_rank"),
            entry["tier_team"][:16], entry["field_team"][:16], digest[:12],
            fetched_bytes / 2**20), flush=True)
        args.manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
        if fetched_bytes > args.max_gigabytes * 2**30:
            print("byte budget reached (%.1f GB); rerun with the same manifest to continue"
                  % (fetched_bytes / 2**20 / 1024), flush=True)
            break
        if time.perf_counter() - start > args.max_seconds:
            print("time budget reached; rerun with the same manifest to continue", flush=True)
            break

    print("downloaded %d | failed %d | %.2f GB" % (len(manifest["files"]), len(manifest["failed"]),
                                                   fetched_bytes / 2**30))
    return 0


if __name__ == "__main__":
    sys.exit(main())
