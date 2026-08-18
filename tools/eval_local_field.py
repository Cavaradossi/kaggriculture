#!/usr/bin/env python3
"""LOCAL-FIELD-TRANSFER-001. Offline. Does not change production."""
from __future__ import annotations

import argparse
import ctypes
import json
import multiprocessing as mp
import os
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.eval_local_field_common import (  # noqa: E402
    BOOTSTRAP_N, BOOTSTRAP_SEED, INCUMBENT_COMMIT, INCUMBENT_DIR, OPPONENTS,
    P3_COMMIT, P3_DIR, PRODUCTION_MAIN, SMOKE_SEEDS, HoldoutLocked,
    assert_split_readable, cluster_table, cluster_wilson, cvar10, decide_transfer,
    flatten_daily, game_key, load_jsonl, load_prereg, nonzero_day_rate,
    paired_margin, require_engine, seeds_for_split, sign_agreement, split_for_seed,
    utc_now, wheat_net_from_action, write_json, append_jsonl,
)

RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "eval_local_field")


def ram_frac_used():
    if sys.platform == "win32":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        stat = MEMORYSTATUSEX()
        stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
            return 0.0
        return float(stat.dwMemoryLoad) / 100.0
    try:
        page = os.sysconf("SC_PAGE_SIZE")
        phys = os.sysconf("SC_PHYS_PAGES") * page
        with open("/proc/meminfo", encoding="utf-8") as fh:
            avail = None
            for line in fh:
                if line.startswith("MemAvailable:"):
                    avail = int(line.split()[1]) * 1024
                    break
        if phys and avail is not None:
            return 1.0 - (avail / float(phys))
    except (AttributeError, OSError, ValueError):
        pass
    return 0.0


def _archive_commit(commit, dest_dir):
    dest_dir = os.fspath(dest_dir)
    main_py = os.path.join(dest_dir, "main.py")
    if os.path.isfile(main_py):
        return main_py
    os.makedirs(dest_dir, exist_ok=True)
    fd, tar_path = tempfile.mkstemp(suffix=".tar", prefix="eval-archive-")
    os.close(fd)
    try:
        subprocess.check_call(
            ["git", "archive", "--format=tar", commit, "main.py", "src", "-o", tar_path],
            cwd=ROOT,
        )
        with tarfile.open(tar_path, "r") as tf:
            tf.extractall(dest_dir)
    finally:
        try:
            os.remove(tar_path)
        except OSError:
            pass
    if not os.path.isfile(main_py):
        raise FileNotFoundError("archive missing main.py at %s" % dest_dir)
    return main_py


def ensure_p3_artifact():
    return _archive_commit(P3_COMMIT, P3_DIR)


def ensure_incumbent_artifact():
    path = _archive_commit(INCUMBENT_COMMIT, INCUMBENT_DIR)
    if os.path.normcase(os.path.abspath(path)) == os.path.normcase(
        os.path.abspath(os.fspath(PRODUCTION_MAIN))
    ):
        raise RuntimeError("incumbent path collapsed onto in-tree main.py")
    return path


def opponent_main(name):
    if name == "production":
        return os.fspath(PRODUCTION_MAIN)
    if name == "incumbent":
        return ensure_incumbent_artifact()
    raise ValueError("forbidden opponent %r" % name)


def prepare_artifacts():
    p3 = ensure_p3_artifact()
    inc = ensure_incumbent_artifact()
    prod = os.fspath(PRODUCTION_MAIN)
    if not os.path.isfile(prod):
        raise FileNotFoundError(prod)
    if os.path.normcase(os.path.abspath(inc)) == os.path.normcase(os.path.abspath(prod)):
        raise RuntimeError("incumbent IsolatedFileAgent must not be in-tree production")
    return {"p3": p3, "incumbent": inc, "production": prod}


def _status_bad(status):
    return str(status).upper() in ("ERROR", "INVALID", "TIMEOUT")


def run_one_game(seed, opponent, candidate_first, p3_path, opp_path):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from tools.obs_codec import encode_observation, terminal_rewards
    from tools.winrate_gate import IsolatedFileAgent

    set_run_mode(RunMode.LOCAL_DEV)
    split = split_for_seed(seed)
    rec = {
        "key": game_key(seed, opponent, candidate_first),
        "seed": int(seed),
        "split": split,
        "opponent": opponent,
        "candidate_first": bool(candidate_first),
        "seat1_role": opponent if candidate_first else "p3",
        "crash": False,
        "illegal": False,
        "error": None,
        "turns": 0,
        "candidate_reward": 0.0,
        "opponent_reward": 0.0,
        "game_margin": 0.0,
        "status_candidate": None,
        "status_opponent": None,
        "daily_wheat_seat1": [],
    }
    daily = {}

    def wrap(agent_fn):
        def fn(observation, configuration):
            enc = encode_observation(observation)
            act = agent_fn(observation, configuration)
            if int(enc.get("player", 0) or 0) == 1:
                day = int(enc.get("day", 0) or 0)
                daily[day] = int(daily.get(day, 0)) + wheat_net_from_action(act)
            return act
        return fn

    try:
        with IsolatedFileAgent(p3_path) as cand, IsolatedFileAgent(opp_path) as opp:
            cand.reset()
            opp.reset()
            env = make("kaggriculture", configuration={"seed": int(seed)})
            agents = [wrap(cand), wrap(opp)] if candidate_first else [wrap(opp), wrap(cand)]
            env.run(agents)
            rec["turns"] = int(getattr(env, "steps", None) and (len(env.steps) - 1) or 0)
            if rec["turns"] <= 0:
                rec["turns"] = 719
            rewards = terminal_rewards(env)
            st0, st1 = env.state[0].status, env.state[1].status
            if candidate_first:
                rec["candidate_reward"] = float(rewards[0])
                rec["opponent_reward"] = float(rewards[1])
                rec["status_candidate"] = str(st0)
                rec["status_opponent"] = str(st1)
            else:
                rec["candidate_reward"] = float(rewards[1])
                rec["opponent_reward"] = float(rewards[0])
                rec["status_candidate"] = str(st1)
                rec["status_opponent"] = str(st0)
            rec["game_margin"] = rec["candidate_reward"] - rec["opponent_reward"]
            rec["crash"] = _status_bad(rec["status_candidate"]) or _status_bad(rec["status_opponent"])
            rec["illegal"] = (
                str(rec["status_candidate"]).upper() == "INVALID"
                or str(rec["status_opponent"]).upper() == "INVALID"
            )
    except Exception as exc:
        rec["crash"] = True
        rec["error"] = "%s: %s" % (type(exc).__name__, exc)
    rec["daily_wheat_seat1"] = [{"day": d, "net": daily[d]} for d in sorted(daily)]
    return rec


def _iter_jobs(seeds):
    for seed in seeds:
        for opponent in OPPONENTS:
            for candidate_first in (True, False):
                yield (int(seed), opponent, bool(candidate_first))


def _worker_main(jobs, jsonl_path, conn):
    os.chdir(ROOT)
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    artifacts = prepare_artifacts()
    p3_path = artifacts["p3"]
    done = 0
    crash = 0
    illegal = 0
    try:
        for seed, opponent, candidate_first in jobs:
            rec = run_one_game(
                seed, opponent, candidate_first, p3_path, artifacts[opponent],
            )
            append_jsonl(jsonl_path, rec)
            done += 1
            crash += int(bool(rec.get("crash")))
            illegal += int(bool(rec.get("illegal")))
            conn.send(("tick", {
                "key": rec["key"], "crash": rec["crash"], "illegal": rec["illegal"],
            }))
            if rec.get("crash") or rec.get("illegal"):
                break
    except Exception as exc:
        conn.send(("error", "%s: %s" % (type(exc).__name__, exc)))
        conn.close()
        return
    conn.send(("done", {"done": done, "crash": crash, "illegal": illegal}))
    conn.close()


def choose_workers(requested):
    cpu = os.cpu_count() or 1
    n = max(1, min(int(requested or 1), 8, cpu))
    if ram_frac_used() >= 0.75:
        return 1
    return n


def run_jobs(jobs, jsonl_path, workers=1, status_path=None):
    Path(jsonl_path).parent.mkdir(parents=True, exist_ok=True)
    existing = {row.get("key") for row in load_jsonl(jsonl_path)}
    pending = [j for j in jobs if game_key(*j) not in existing]
    if status_path:
        write_json(status_path, {
            "state": "running", "pending": len(pending), "skipped": len(jobs) - len(pending),
            "heartbeat_at": utc_now(), "ram_frac": ram_frac_used(),
        })
    if not pending:
        return load_jsonl(jsonl_path)
    workers = choose_workers(workers)
    if workers <= 1 or len(pending) == 1:
        artifacts = prepare_artifacts()
        n = 0
        for seed, opponent, candidate_first in pending:
            rec = run_one_game(
                seed, opponent, candidate_first, artifacts["p3"], artifacts[opponent],
            )
            append_jsonl(jsonl_path, rec)
            n += 1
            if status_path:
                write_json(status_path, {
                    "state": "running", "done": n, "expected": len(pending),
                    "last": rec["key"], "heartbeat_at": utc_now(),
                    "crash": rec.get("crash"), "illegal": rec.get("illegal"),
                })
            if rec.get("crash") or rec.get("illegal"):
                break
        return load_jsonl(jsonl_path)

    chunks = [[] for _ in range(workers)]
    for i, job in enumerate(pending):
        chunks[i % workers].append(job)
    chunks = [c for c in chunks if c]
    ctx = mp.get_context("spawn")
    procs = []
    shards = []
    for i, chunk in enumerate(chunks):
        shard = jsonl_path + ".part%s" % i
        shards.append(shard)
        parent, child = ctx.Pipe(duplex=False)
        proc = ctx.Process(
            target=_worker_main, args=(chunk, shard, child), daemon=False,
        )
        proc.start()
        child.close()
        procs.append((proc, parent))
    n = 0
    try:
        live = list(procs)
        while live:
            remaining = []
            for proc, parent in live:
                progressed = False
                while parent.poll():
                    kind, payload = parent.recv()
                    progressed = True
                    if kind == "tick":
                        n += 1
                        if status_path:
                            write_json(status_path, {
                                "state": "running", "done": n, "expected": len(pending),
                                "last": payload.get("key"), "heartbeat_at": utc_now(),
                                "crash": payload.get("crash"),
                                "illegal": payload.get("illegal"),
                                "ram_frac": ram_frac_used(),
                            })
                    elif kind == "error":
                        raise RuntimeError(payload)
                    elif kind == "done":
                        proc.join(timeout=5)
                        parent.close()
                        progressed = False
                        proc = None
                        break
                if proc is None:
                    continue
                if not proc.is_alive() and not parent.poll():
                    proc.join(timeout=1)
                    parent.close()
                    continue
                remaining.append((proc, parent))
                if not progressed:
                    time.sleep(0.2)
            live = remaining
    finally:
        for proc, parent in procs:
            if proc.is_alive():
                proc.join(timeout=2)
            if proc.is_alive():
                proc.terminate()
            try:
                parent.close()
            except Exception:
                pass
    seen = {row.get("key") for row in load_jsonl(jsonl_path)}
    for shard in shards:
        for rec in load_jsonl(shard):
            if rec.get("key") in seen:
                continue
            append_jsonl(jsonl_path, rec)
            seen.add(rec.get("key"))
        try:
            os.remove(shard)
        except OSError:
            pass
    return load_jsonl(jsonl_path)


def score_games(games, split):
    subset = [g for g in games if g.get("split") == split]
    crashes = sum(1 for g in subset if g.get("crash"))
    illegals = sum(1 for g in subset if g.get("illegal"))
    prod = [g for g in subset if g.get("opponent") == "production"]
    inc = [g for g in subset if g.get("opponent") == "incumbent"]
    prod_clusters = {}
    inc_clusters = {}
    for g in prod:
        prod_clusters.setdefault(int(g["seed"]), []).append(float(g["game_margin"]))
    for g in inc:
        inc_clusters.setdefault(int(g["seed"]), []).append(float(g["game_margin"]))
    prod_margins = [paired_margin(v) for _, v in sorted(prod_clusters.items()) if len(v) >= 2]
    inc_margins = [paired_margin(v) for _, v in sorted(inc_clusters.items()) if len(v) >= 2]
    prod_w = cluster_wilson(prod_margins)
    inc_w = cluster_wilson(inc_margins)
    clusters = cluster_table(subset)
    xs = [r["x"] for r in clusters]
    ys = [r["y"] for r in clusters]
    signs = sign_agreement(xs, ys)
    transfer = decide_transfer(clusters, prod_w, inc_w, signs)
    daily = flatten_daily(subset)
    collapse = {
        "production_as_seat1": nonzero_day_rate(daily, "production"),
        "incumbent_as_seat1": nonzero_day_rate(daily, "incumbent"),
        "p3_as_seat1": nonzero_day_rate(daily, "p3"),
    }
    return {
        "experiment_id": "LOCAL-FIELD-TRANSFER-001",
        "card": "CARD-EVAL-01",
        "split": split,
        "n_games": len(subset),
        "n_clusters": len(clusters),
        "crashes": crashes,
        "illegals": illegals,
        "clusters": clusters,
        "production_wilson": prod_w,
        "incumbent_wilson": inc_w,
        "cvar_paired_margin_production": cvar10(prod_margins),
        "cvar_paired_margin_incumbent": cvar10(inc_margins),
        "transfer": transfer,
        "collapse": collapse,
        "bootstrap": {"n_resamples": BOOTSTRAP_N, "seed": BOOTSTRAP_SEED},
        "holdout_unread": True,
        "e6_consumer": False,
        "overlay_lookup": False,
        "scored_at": utc_now(),
    }


def smoke_infra_ok(games):
    smoke = [
        g for g in games
        if int(g.get("seed", -1)) in SMOKE_SEEDS
    ]
    expected = len(SMOKE_SEEDS) * len(OPPONENTS) * 2
    if len(smoke) < expected:
        return False, "smoke_incomplete n=%s expected=%s" % (len(smoke), expected)
    if any(g.get("crash") or g.get("illegal") for g in smoke):
        return False, "smoke_crash_or_illegal"
    return True, "ok"


def final_verdict(smoke_ok, smoke_reason, val_score):
    if not smoke_ok:
        return "DECIDED_REJECT", smoke_reason
    if val_score["crashes"] or val_score["illegals"]:
        return "DECIDED_REJECT", "validation_crash_or_illegal"
    hyp = val_score["transfer"]["hypothesis_verdict"]
    if hyp == "CONFIRMED":
        return "DECIDED_ACCEPT", "transfer_hypothesis_confirmed"
    if hyp == "REJECTED":
        return "DECIDED_ACCEPT", "transfer_hypothesis_rejected"
    return "DECIDED_INCONCLUSIVE", "transfer_inconclusive"


def cmd_prepare(_args):
    paths = prepare_artifacts()
    print(json.dumps(paths))
    return paths


def cmd_run(args):
    require_engine()
    assert_split_readable(args.split, unlock_holdout=args.unlock_holdout)
    prepare_artifacts()
    seeds = list(SMOKE_SEEDS) if args.smoke else seeds_for_split(args.split)
    if args.seeds:
        seeds = [int(s) for s in args.seeds]
    jobs = list(_iter_jobs(seeds))
    jsonl = os.path.join(RESULTS, args.out or "games.jsonl")
    status = os.path.join(RESULTS, args.status or "run_status.json")
    games = run_jobs(jobs, jsonl, workers=args.workers, status_path=status)
    n = sum(1 for g in games if g.get("split") == split_for_seed(seeds[0]))
    print(json.dumps({"games": n, "path": jsonl}))
    return games


def cmd_score(args):
    assert_split_readable(args.split, unlock_holdout=args.unlock_holdout)
    games = load_jsonl(os.path.join(RESULTS, args.games))
    payload = score_games(games, args.split)
    out = os.path.join(RESULTS, args.out or ("score_%s.json" % args.split))
    write_json(out, payload)
    print(json.dumps({
        "split": args.split,
        "hypothesis_verdict": payload["transfer"]["hypothesis_verdict"],
        "collapse_incumbent": payload["collapse"]["incumbent_as_seat1"],
    }))
    return payload


def cmd_all(args):
    require_engine()
    prepare_artifacts()
    jsonl = os.path.join(RESULTS, "games.jsonl")
    status = os.path.join(RESULTS, "run_status.json")
    smoke_jobs = list(_iter_jobs(SMOKE_SEEDS))
    games = run_jobs(smoke_jobs, jsonl, workers=args.workers, status_path=status)
    ok, reason = smoke_infra_ok(games)
    write_json(os.path.join(RESULTS, "smoke.json"), {
        "ok": ok, "reason": reason, "n": sum(1 for g in games if int(g.get("seed", -1)) in SMOKE_SEEDS),
    })
    if not ok:
        summary = {
            "experiment_id": "LOCAL-FIELD-TRANSFER-001",
            "verdict": "DECIDED_REJECT",
            "reason": reason,
            "holdout_unread": True,
            "e6_consumer": False,
        }
        write_json(os.path.join(RESULTS, "summary.json"), summary)
        print(json.dumps(summary))
        raise SystemExit(2)
    if args.smoke:
        write_json(os.path.join(RESULTS, "summary.json"), {
            "experiment_id": "LOCAL-FIELD-TRANSFER-001",
            "verdict": "SMOKE_PASS",
            "reason": reason,
            "holdout_unread": True,
        })
        print(json.dumps({"smoke": True, "ok": True}))
        return
    assert_split_readable("validation")
    val_jobs = list(_iter_jobs(seeds_for_split("validation")))
    games = run_jobs(val_jobs, jsonl, workers=args.workers, status_path=status)
    val = score_games(games, "validation")
    write_json(os.path.join(RESULTS, "score_validation.json"), val)
    verdict, why = final_verdict(True, "ok", val)
    inc_rate = val["collapse"]["incumbent_as_seat1"]["rate"]
    opp2_ready = verdict != "DECIDED_REJECT" and inc_rate >= 0.10
    summary = {
        "experiment_id": "LOCAL-FIELD-TRANSFER-001",
        "verdict": verdict,
        "reason": why,
        "hypothesis_verdict": val["transfer"]["hypothesis_verdict"],
        "transfer": val["transfer"],
        "collapse": val["collapse"],
        "production_wilson": val["production_wilson"],
        "incumbent_wilson": val["incumbent_wilson"],
        "opp2_activation_allowed": opp2_ready,
        "holdout_unread": True,
        "e6_consumer": False,
        "overlay_lookup": False,
        "prereg": load_prereg()["experiment_id"],
    }
    write_json(os.path.join(RESULTS, "summary.json"), summary)
    print(json.dumps({
        "verdict": verdict,
        "hypothesis_verdict": val["transfer"]["hypothesis_verdict"],
        "opp2_activation_allowed": opp2_ready,
        "incumbent_wheat_nonzero_rate": inc_rate,
    }))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description="CARD-EVAL-01 local-vs-field transfer")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("prepare-artifacts")
    p_r = sub.add_parser("run")
    p_r.add_argument("--split", default="generator_development")
    p_r.add_argument("--seeds", nargs="*", default=[])
    p_r.add_argument("--smoke", action="store_true")
    p_r.add_argument("--workers", type=int, default=1)
    p_r.add_argument("--out", default="games.jsonl")
    p_r.add_argument("--status", default="run_status.json")
    p_r.add_argument("--unlock-holdout", action="store_true")
    p_s = sub.add_parser("score")
    p_s.add_argument("--games", default="games.jsonl")
    p_s.add_argument("--split", default="validation")
    p_s.add_argument("--out", default="")
    p_s.add_argument("--unlock-holdout", action="store_true")
    p_a = sub.add_parser("all")
    p_a.add_argument("--workers", type=int, default=4)
    p_a.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "prepare-artifacts":
        cmd_prepare(args)
    elif args.cmd == "run":
        cmd_run(args)
    elif args.cmd == "score":
        cmd_score(args)
    else:
        cmd_all(args)


if __name__ == "__main__":
    main()
