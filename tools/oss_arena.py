#!/usr/bin/env python3
"""13-tape wrap round-robin and 0911 Simple cross board.

Offline only. Multiprocess different games; each game is two IsolatedFileAgent
child processes. Default 16 workers. Resume from JSONL keys
(player_a, player_b, seed, seat). Does not change root main.py.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import queue
import sys
import time
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402
from tools.oss_lineage import (  # noqa: E402
    IDENTITY_PATH,
    RESULTS,
    SIMPLE_0911,
    TSCHINKEL,
    cmd_identity,
    load_json,
    utc_now,
    write_json,
)
from tools.winrate_gate import seed_cluster_summary  # noqa: E402

WRAP_SEEDS = list(range(4868, 4884))
CROSS_SEEDS = list(range(4884, 4892))
DEFAULT_WORKERS = 16
MAX_COPIES_PER_AGENT = 2
MAX_HEAVY_COPIES = 1
MAX_HEAVY_PROCESSES = 2
HEAVY_MAIN_BYTES = 80_000
ERROR_CLIP = 800
MAX_INFRA_RETRIES = 3
STARTUP_TIMEOUT = 180.0
ACTION_TIMEOUT = 180.0
RESET_TIMEOUT = 30.0
JSONL_WRAP = RESULTS / "wrap_round_robin.jsonl"
HEARTBEAT = RESULTS / "heartbeat.json"
RANKING_WRAP = RESULTS / "wrap_ranking.json"
JSONL_CROSS = RESULTS / "cross_board.jsonl"
CROSS_SUMMARY = RESULTS / "cross_board.json"
PRODUCTION_0909 = (
    ROOT / "tests" / "fixtures" / "opponents" / "oss-shop-router-0909" / "main.py"
)


def rel_path(path):
    path = Path(path)
    try:
        return str(path.resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path)


def load_jsonl(path):
    path = Path(path)
    if not path.is_file():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def append_jsonl(path, row):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def game_key(player_a, player_b, seed, seat):
    return (player_a, player_b, int(seed), int(seat))


def index_games(rows):
    return {
        game_key(row["player_a"], row["player_b"], row["seed"], row["seat"]): row
        for row in rows
    }


def write_heartbeat(payload):
    write_json(HEARTBEAT, payload)


def load_wrap_pool(identity_path=IDENTITY_PATH):
    if not Path(identity_path).is_file():
        return []
    document = load_json(identity_path)
    pool = []
    for row in document.get("wrap_pool") or []:
        path = Path(row["path"])
        if not path.is_file():
            continue
        pool.append({
            "arena_id": row["arena_id"],
            "node_id": row["node_id"],
            "path": str(path),
            "overlay": row.get("overlay"),
            "digest": row.get("digest"),
        })
    pool.sort(key=lambda item: item["arena_id"])
    return pool


def planned_wrap_jobs(pool, seeds=None):
    seeds = list(seeds if seeds is not None else WRAP_SEEDS)
    jobs = []
    names = sorted(row["arena_id"] for row in pool)
    by_id = {row["arena_id"]: row for row in pool}
    for left, right in combinations(names, 2):
        for seed in seeds:
            for seat in (0, 1):
                jobs.append({
                    "player_a": left,
                    "player_b": right,
                    "path_a": by_id[left]["path"],
                    "path_b": by_id[right]["path"],
                    "seed": int(seed),
                    "seat": int(seat),
                    "board": "wrap_round_robin",
                })
    return jobs


INFRA_CRASH_MARKERS = (
    "daemonic processes are not allowed to have children",
    "MemoryError",
    "Cannot allocate memory",
)


def clip_error(err):
    if err is None:
        return None
    text = str(err).replace("\x00", "")
    if len(text) <= ERROR_CLIP:
        return text
    return text[:ERROR_CLIP] + "...[truncated %d chars]" % (len(text) - ERROR_CLIP)


def is_infra_crash(row):
    if row.get("infra_crash"):
        return True
    text = "%s %s" % (row.get("error_a") or "", row.get("error_b") or "")
    return any(marker in text for marker in INFRA_CRASH_MARKERS)


def is_heavy_path(path):
    path = Path(path)
    try:
        size = path.stat().st_size
    except OSError:
        return False
    if size >= HEAVY_MAIN_BYTES:
        return True
    if size < 4096:
        return False
    try:
        with path.open(encoding="utf-8", errors="replace") as handle:
            sample = handle.read(256_000)
    except OSError:
        return False
    return "_INLINE_TAPES" in sample or "lzma.decompress" in sample


def copy_limit_for_path(path):
    if is_heavy_path(path):
        return MAX_HEAVY_COPIES
    return MAX_COPIES_PER_AGENT


def heavy_process_count(jobs):
    n = 0
    for job in jobs:
        for path in (job.get("path_a"), job.get("path_b")):
            if path and is_heavy_path(path):
                n += 1
    return n


def inflight_counts(in_flight):
    counts = {}
    for job in in_flight:
        for token in (job["player_a"], job["player_b"], job.get("path_a"), job.get("path_b")):
            if token:
                counts[token] = counts.get(token, 0) + 1
    return counts


def can_dispatch(job, counts, crashed):
    if job["player_a"] in crashed or job["player_b"] in crashed:
        return False
    for name, path in ((job["player_a"], job["path_a"]), (job["player_b"], job["path_b"])):
        limit = copy_limit_for_path(path)
        if counts.get(name, 0) >= limit:
            return False
        if counts.get(path, 0) >= limit:
            return False
    return True


def pick_dispatchable(pending, in_flight, crashed):
    counts = inflight_counts(in_flight)
    heavy_now = heavy_process_count(in_flight)
    for index, job in enumerate(pending):
        if not can_dispatch(job, counts, crashed):
            continue
        extra = heavy_process_count([job])
        if heavy_now + extra > MAX_HEAVY_PROCESSES:
            continue
        return index
    return None


def arena_worker(job_queue, result_queue):
    """Non-daemon worker so IsolatedFileAgent may spawn children on Windows."""
    while True:
        job = job_queue.get()
        if job is None:
            break
        try:
            result_queue.put(play_one_game(job))
        except BaseException as exc:
            result_queue.put({
                "player_a": job.get("player_a"),
                "player_b": job.get("player_b"),
                "seed": job.get("seed"),
                "seat": job.get("seat"),
                "board": job.get("board"),
                "reward_a": 0.0,
                "reward_b": 0.0,
                "status": "CRASH",
                "error_a": clip_error(repr(exc)),
                "error_b": None,
                "crashed": [],
                "infra_crash": is_infra_crash({"error_a": repr(exc), "error_b": None}),
                "elapsed_s": 0.0,
                "finished_at": utc_now(),
            })


def play_one_game(job):
    """Top-level spawn target. Must remain importable on Windows."""
    player_a = job["player_a"]
    player_b = job["player_b"]
    seed = int(job["seed"])
    a_first = int(job["seat"]) == 0
    error_a = None
    error_b = None
    reward_a = 0.0
    reward_b = 0.0
    status = "CRASH"
    started = time.time()
    agent_a = None
    agent_b = None
    try:
        try:
            agent_a = IsolatedFileAgent(
                job["path_a"],
                startup_timeout=STARTUP_TIMEOUT,
                action_timeout=ACTION_TIMEOUT,
                reset_timeout=RESET_TIMEOUT,
            )
        except BaseException as exc:
            error_a = repr(exc)
            raise
        try:
            agent_b = IsolatedFileAgent(
                job["path_b"],
                startup_timeout=STARTUP_TIMEOUT,
                action_timeout=ACTION_TIMEOUT,
                reset_timeout=RESET_TIMEOUT,
            )
        except BaseException as exc:
            error_b = repr(exc)
            raise
        try:
            agent_a.reset()
        except BaseException as exc:
            error_a = repr(exc)
            raise
        try:
            agent_b.reset()
        except BaseException as exc:
            error_b = repr(exc)
            raise
        observed_a = ObservedAgent(agent_a)
        observed_b = ObservedAgent(agent_b)
        from kaggle_environments import make
        env = make("kaggriculture", configuration={"seed": seed})
        agents = [observed_a, observed_b] if a_first else [observed_b, observed_a]
        env.run(agents)
        seat_a = 0 if a_first else 1
        seat_b = 1 - seat_a
        reward_a = float(env.state[seat_a].reward or 0.0)
        reward_b = float(env.state[seat_b].reward or 0.0)
        error_a = observed_a.failure
        error_b = observed_b.failure
        if error_a or error_b:
            status = "CRASH"
        else:
            status = env.state[seat_a].status
    except BaseException as exc:
        status = "CRASH"
        if error_a is None and error_b is None:
            error_a = repr(exc)
    finally:
        for agent in (agent_a, agent_b):
            if agent is not None:
                try:
                    agent.close()
                except BaseException:
                    pass
    probe = {"error_a": error_a, "error_b": error_b}
    infra = is_infra_crash(probe)
    error_a = clip_error(error_a)
    error_b = clip_error(error_b)
    crashed = []
    if not infra:
        if error_a:
            crashed.append(player_a)
        if error_b:
            crashed.append(player_b)
    return {
        "player_a": player_a,
        "player_b": player_b,
        "seed": seed,
        "seat": int(job["seat"]),
        "board": job.get("board"),
        "reward_a": reward_a,
        "reward_b": reward_b,
        "status": status,
        "error_a": error_a,
        "error_b": error_b,
        "crashed": crashed,
        "infra_crash": infra,
        "elapsed_s": round(time.time() - started, 3),
        "finished_at": utc_now(),
    }


def remaining_jobs(jobs, jsonl_path, crashed=None):
    rows = load_jsonl(jsonl_path)
    indexed = index_games(rows)
    infra_tries = {}
    for row in rows:
        if not is_infra_crash(row):
            continue
        key = game_key(row["player_a"], row["player_b"], row["seed"], row["seat"])
        infra_tries[key] = infra_tries.get(key, 0) + 1
    done = {}
    for key, row in indexed.items():
        if row.get("status") == "DONE":
            done[key] = row
        elif row.get("status") == "CRASH" and not is_infra_crash(row):
            done[key] = row
        elif is_infra_crash(row) and infra_tries.get(key, 0) >= MAX_INFRA_RETRIES:
            done[key] = row
    crashed = set(crashed or ())
    remaining = []
    for job in jobs:
        if job["player_a"] in crashed or job["player_b"] in crashed:
            continue
        if game_key(job["player_a"], job["player_b"], job["seed"], job["seat"]) in done:
            continue
        remaining.append(job)
    return remaining, done


def crashed_from_rows(rows):
    names = set()
    for row in rows:
        if row.get("status") != "CRASH" or is_infra_crash(row):
            continue
        names.update(row.get("crashed") or ())
    return names


def run_job_queue(jobs, jsonl_path, workers, board_name, started_at=None):
    RESULTS.mkdir(parents=True, exist_ok=True)
    started_at = started_at or utc_now()
    crashed = crashed_from_rows(load_jsonl(jsonl_path))
    remaining, done = remaining_jobs(jobs, jsonl_path, crashed)
    write_heartbeat({
        "pid": os.getpid(),
        "board": board_name,
        "started_at": started_at,
        "updated_at": utc_now(),
        "workers": workers,
        "done": len(done),
        "remaining": len(remaining),
        "current_game": None,
        "crashed": sorted(crashed),
    })
    print("checkpoint %s done=%d remaining=%d crashed=%s" % (
        jsonl_path, len(done), len(remaining), sorted(crashed)), flush=True)
    if not remaining:
        return load_jsonl(jsonl_path)
    ctx = mp.get_context("spawn")
    job_queue = ctx.Queue(maxsize=max(workers * 2, 2))
    result_queue = ctx.Queue()
    processes = []
    for _ in range(workers):
        proc = ctx.Process(
            target=arena_worker,
            args=(job_queue, result_queue),
            daemon=False,
        )
        proc.start()
        processes.append(proc)
    pending = list(remaining)
    in_flight_jobs = []
    try:
        while pending or in_flight_jobs:
            pending = [
                job for job in pending
                if job["player_a"] not in crashed and job["player_b"] not in crashed
            ]
            while pending and len(in_flight_jobs) < workers:
                chosen = pick_dispatchable(pending, in_flight_jobs, crashed)
                if chosen is None:
                    break
                job = pending.pop(chosen)
                job_queue.put(job)
                in_flight_jobs.append(job)
                write_heartbeat({
                    "pid": os.getpid(),
                    "board": board_name,
                    "started_at": started_at,
                    "updated_at": utc_now(),
                    "workers": workers,
                    "done": len(index_games(load_jsonl(jsonl_path))),
                    "remaining": len(pending) + len(in_flight_jobs),
                    "current_game": {
                        "player_a": job["player_a"],
                        "player_b": job["player_b"],
                        "seed": job["seed"],
                        "seat": job["seat"],
                    },
                    "crashed": sorted(crashed),
                })
            if not in_flight_jobs:
                break
            while True:
                try:
                    row = result_queue.get(timeout=15)
                    break
                except queue.Empty:
                    if in_flight_jobs and not any(proc.is_alive() for proc in processes):
                        raise RuntimeError(
                            "all arena workers died with %d in-flight games"
                            % len(in_flight_jobs)
                        )
            for index, job in enumerate(in_flight_jobs):
                if (job["player_a"], job["player_b"], job["seed"], job["seat"]) == (
                    row["player_a"], row["player_b"], row["seed"], row["seat"]
                ):
                    in_flight_jobs.pop(index)
                    break
            if is_infra_crash(row):
                row["infra_crash"] = True
                row["crashed"] = []
            append_jsonl(jsonl_path, row)
            print("%s vs %s seed=%s seat=%s a=%.1f b=%.1f %s" % (
                row["player_a"], row["player_b"], row["seed"], row["seat"],
                row["reward_a"], row["reward_b"], row["status"]), flush=True)
            if row.get("status") == "CRASH" and not is_infra_crash(row):
                crashed.update(row.get("crashed") or ())
                pending = [
                    job for job in pending
                    if job["player_a"] not in crashed and job["player_b"] not in crashed
                ]
    finally:
        for proc in processes:
            if proc.is_alive():
                try:
                    job_queue.put_nowait(None)
                except queue.Full:
                    proc.terminate()
        for proc in processes:
            proc.join(timeout=5)
            if proc.is_alive():
                proc.terminate()
                proc.join(timeout=5)
    write_heartbeat({
        "pid": os.getpid(),
        "board": board_name,
        "started_at": started_at,
        "updated_at": utc_now(),
        "workers": workers,
        "done": len(load_jsonl(jsonl_path)),
        "remaining": 0,
        "current_game": None,
        "crashed": sorted(crashed_from_rows(load_jsonl(jsonl_path))),
        "finished_at": utc_now(),
    })
    return load_jsonl(jsonl_path)


def pair_rows(rows, player_a, player_b):
    return [
        row for row in rows
        if {row["player_a"], row["player_b"]} == {player_a, player_b}
        and row.get("status") == "DONE"
    ]


def perspective_games(rows, hero, other):
    games = []
    for row in rows:
        if row.get("status") != "DONE":
            continue
        if row["player_a"] == hero and row["player_b"] == other:
            games.append((row["seed"], row["reward_a"], row["reward_b"], row["status"]))
        elif row["player_b"] == hero and row["player_a"] == other:
            games.append((row["seed"], row["reward_b"], row["reward_a"], row["status"]))
    return games


def summarize_round_robin(pool, rows):
    rows = list(index_games(rows).values())
    names = [row["arena_id"] for row in pool]
    crashed = crashed_from_rows(rows)
    pairwise = []
    scores = {name: [] for name in names if name not in crashed}
    for left, right in combinations(names, 2):
        if left in crashed or right in crashed:
            continue
        games_left = perspective_games(rows, left, right)
        summary = seed_cluster_summary(games_left) if games_left else None
        pairwise.append({
            "player_a": left,
            "player_b": right,
            "n_games": len(games_left),
            "summary": summary,
        })
        if summary:
            scores[left].append(summary["paired_score"])
            scores[right].append(1.0 - summary["paired_score"])
    ranking = []
    for name in names:
        if name in crashed:
            ranking.append({
                "arena_id": name,
                "status": "CRASH_STOPPED",
                "mean_seed_score": None,
            })
            continue
        values = scores.get(name) or []
        ranking.append({
            "arena_id": name,
            "status": "DONE",
            "opponents": len(values),
            "mean_seed_score": (sum(values) / len(values)) if values else None,
            "wins_draws_losses_note": "point estimate is mean seed W/D/L versus other wraps; cash margin is explanation only",
        })
    ranking.sort(key=lambda item: (
        item["mean_seed_score"] is None,
        -(item["mean_seed_score"] or 0.0),
        item["arena_id"],
    ))
    winner = next((item["arena_id"] for item in ranking if item["mean_seed_score"] is not None), None)
    return {
        "kind": "wrap_round_robin_ranking",
        "captured_at": utc_now(),
        "source": "tools/oss_arena.py wrap-round-robin",
        "engine_pin": "kaggle-environments==1.32.7",
        "seeds": "%d-%d" % (WRAP_SEEDS[0], WRAP_SEEDS[-1]),
        "players": names,
        "crashed": sorted(crashed),
        "pairwise": pairwise,
        "ranking": ranking,
        "wrap_winner": winner,
        "note": "Same 13-tape payload, different wraps. Cash difference explains; it does not rank. 0911 Simple is not in this board.",
    }


def ensure_identity():
    if IDENTITY_PATH.is_file():
        return load_json(IDENTITY_PATH)
    print("identity.json missing; running seed 0 vs PASS fingerprints", flush=True)
    cmd_identity(argparse.Namespace(out=str(IDENTITY_PATH)))
    return load_json(IDENTITY_PATH)


def cmd_wrap_round_robin(args):
    ensure_identity()
    pool = load_wrap_pool()
    if len(pool) < 2:
        print(json.dumps({"error": "need at least two wrap_pool representatives", "pool": pool}, indent=2))
        return 1
    jobs = planned_wrap_jobs(pool, WRAP_SEEDS)
    rows = run_job_queue(jobs, JSONL_WRAP, args.workers, "wrap_round_robin")
    ranking = summarize_round_robin(pool, rows)
    write_json(RANKING_WRAP, ranking)
    print(json.dumps({
        "wrap_winner": ranking.get("wrap_winner"),
        "ranking": ranking["ranking"],
        "games": len(rows),
        "out": str(RANKING_WRAP),
    }, indent=2, ensure_ascii=False))
    return 0


def wrap_winner_id():
    if not RANKING_WRAP.is_file():
        return None
    return load_json(RANKING_WRAP).get("wrap_winner")


def wrap_winner_path(winner_id):
    if winner_id == "production_0909":
        return str(PRODUCTION_0909)
    for row in load_wrap_pool():
        if row["arena_id"] == winner_id:
            return row["path"]
    return None


def already_played_in_wrap(player_a, player_b):
    rows = load_jsonl(JSONL_WRAP)
    return any(
        {row["player_a"], row["player_b"]} == {player_a, player_b}
        and row.get("status") == "DONE"
        for row in rows
    )


def planned_cross_jobs(winner_id, winner_path, seeds=None):
    seeds = list(seeds if seeds is not None else CROSS_SEEDS)
    players = {
        "shop_router_0911_simple": str(SIMPLE_0911),
        "production_0909": str(PRODUCTION_0909),
        "wrap_winner": winner_path,
        "tschinkel": str(TSCHINKEL),
    }
    pairs = [
        ("shop_router_0911_simple", "production_0909"),
        ("shop_router_0911_simple", "wrap_winner"),
        ("production_0909", "wrap_winner"),
        ("shop_router_0911_simple", "tschinkel"),
        ("production_0909", "tschinkel"),
        ("wrap_winner", "tschinkel"),
    ]
    jobs = []
    skipped = []
    for left, right in pairs:
        if left == right or players[left] == players[right]:
            skipped.append({"pair": [left, right], "reason": "same_agent"})
            continue
        if {left, right} == {"production_0909", "wrap_winner"} and winner_id == "production_0909":
            skipped.append({"pair": [left, right], "reason": "wrap_winner_is_production_0909"})
            continue
        if (
            {left, right} == {"production_0909", "wrap_winner"}
            and already_played_in_wrap("production_0909", winner_id)
        ):
            skipped.append({"pair": [left, right], "reason": "already_in_wrap_round_robin"})
            continue
        for seed in seeds:
            for seat in (0, 1):
                jobs.append({
                    "player_a": left,
                    "player_b": right,
                    "path_a": players[left],
                    "path_b": players[right],
                    "seed": int(seed),
                    "seat": int(seat),
                    "board": "cross_board",
                })
    return jobs, skipped, players


def summarize_cross(rows, skipped, winner_id):
    rows = list(index_games(rows).values())
    names = sorted({row["player_a"] for row in rows} | {row["player_b"] for row in rows})
    pairwise = []
    for left, right in combinations(names, 2):
        games = perspective_games(rows, left, right)
        if not games:
            continue
        pairwise.append({
            "player_a": left,
            "player_b": right,
            "n_games": len(games),
            "summary": seed_cluster_summary(games),
        })
    return {
        "kind": "cross_board",
        "captured_at": utc_now(),
        "source": "tools/oss_arena.py cross-board",
        "engine_pin": "kaggle-environments==1.32.7",
        "seeds": "%d-%d" % (CROSS_SEEDS[0], CROSS_SEEDS[-1]),
        "wrap_winner": winner_id,
        "skipped": skipped,
        "pairwise": pairwise,
        "crashed": sorted(crashed_from_rows(rows)),
        "root_main_py_changed": False,
        "note": "Public 0911 Simple is not the private 0911 and is not a production candidate. Winning here does not authorize replacing root main.py.",
    }


def cmd_cross_board(args):
    winner_id = wrap_winner_id()
    if not winner_id:
        print("wrap ranking missing; run wrap-round-robin first", flush=True)
        return 1
    winner_path = wrap_winner_path(winner_id)
    if not winner_path or not Path(winner_path).is_file():
        print("wrap winner path missing: %s" % winner_id, flush=True)
        return 1
    if not SIMPLE_0911.is_file():
        print("0911 Simple extract missing", flush=True)
        return 1
    jobs, skipped, _players = planned_cross_jobs(winner_id, winner_path, CROSS_SEEDS)
    rows = run_job_queue(jobs, JSONL_CROSS, args.workers, "cross_board")
    summary = summarize_cross(rows, skipped, winner_id)
    write_json(CROSS_SUMMARY, summary)
    print(json.dumps({
        "wrap_winner": winner_id,
        "skipped": skipped,
        "pairwise": [
            {
                "player_a": item["player_a"],
                "player_b": item["player_b"],
                "paired_score": item["summary"]["paired_score"],
                "wins": item["summary"]["wins"],
                "draws": item["summary"]["draws"],
                "losses": item["summary"]["losses"],
            }
            for item in summary["pairwise"]
        ],
        "out": str(CROSS_SUMMARY),
    }, indent=2, ensure_ascii=False))
    return 0


def cmd_overnight(args):
    code = cmd_wrap_round_robin(args)
    if code != 0:
        return code
    return cmd_cross_board(args)


def build_parser():
    parser = argparse.ArgumentParser(description="OSS wrap round-robin and cross board")
    sub = parser.add_subparsers(dest="command", required=True)

    def add_workers(item):
        item.add_argument("--workers", type=int, default=DEFAULT_WORKERS)
        return item

    add_workers(sub.add_parser("wrap-round-robin")).set_defaults(func=cmd_wrap_round_robin)
    add_workers(sub.add_parser("cross-board")).set_defaults(func=cmd_cross_board)
    add_workers(sub.add_parser("overnight")).set_defaults(func=cmd_overnight)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "workers", DEFAULT_WORKERS) > DEFAULT_WORKERS:
        print("refusing workers=%d; night-1 cap is %d" % (args.workers, DEFAULT_WORKERS), flush=True)
        return 2
    return args.func(args)


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
