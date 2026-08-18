#!/usr/bin/env python3
"""INTERVAL-BELIEF-CONSUMER-001 closed-loop and OFF-path. Offline."""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.eval_local_field import (  # noqa: E402
    ensure_incumbent_artifact, ensure_p3_artifact, ram_frac_used,
)
from tools.eval_local_field_common import (  # noqa: E402
    cluster_wilson, matchup_verdict, paired_margin,
)
from tools.interval_belief_common import (  # noqa: E402
    CLOSED_LOOP_SMOKE_SEEDS, OFFPATH_SEEDS, action_hash,
    append_jsonl, assert_split_readable, load_jsonl, require_engine,
    seeds_for_split, split_for_seed, utc_now, write_json,
)
from tools.obs_codec import terminal_rewards  # noqa: E402

RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "interval_belief")
ON_DIR = os.path.join(ROOT, "dist", "market03-on")
OPPONENTS = ("production", "incumbent", "p3")


def _ignore_copy(directory, names):
    skip = set()
    for name in names:
        if name == "__pycache__" or name.endswith(".pyc") or name == ".pytest_cache":
            skip.add(name)
    return skip


def ensure_market03_on_artifact(melon_enabled=False):
    """Gitignored IsolatedFileAgent tree with interval_cvar_consumer true."""
    wheat_path = os.path.join(RESULTS, "quantiles_wheat.json")
    if not os.path.isfile(wheat_path):
        raise FileNotFoundError("fit incumbent train before building market03-on")
    wheat = json.loads(Path(wheat_path).read_text(encoding="utf-8"))
    melon = {"q10": 0.0, "q90": 0.0, "fitted": False}
    melon_path = os.path.join(RESULTS, "quantiles_melon.json")
    if melon_enabled and os.path.isfile(melon_path):
        raw = json.loads(Path(melon_path).read_text(encoding="utf-8"))
        melon = {
            "q10": float(raw["candidate"]["q10"]),
            "q90": float(raw["candidate"]["q90"]),
            "fitted": True,
        }
    if os.path.isdir(ON_DIR):
        shutil.rmtree(ON_DIR)
    os.makedirs(ON_DIR, exist_ok=True)
    shutil.copy2(os.path.join(ROOT, "main.py"), os.path.join(ON_DIR, "main.py"))
    shutil.copytree(
        os.path.join(ROOT, "src"),
        os.path.join(ON_DIR, "src"),
        ignore=_ignore_copy,
    )
    strat_path = os.path.join(ON_DIR, "src", "agent", "params", "strategy.json")
    data = json.loads(Path(strat_path).read_text(encoding="utf-8"))
    data["layers"]["interval_cvar_consumer"] = True
    data["layers"]["e6_consumer"] = False
    if "overlay_lookup" in data["layers"]:
        raise RuntimeError("overlay_lookup must stay absent")
    data.setdefault("params", {})["interval_cvar_consumer"] = {
        "cvar_alpha": 0.4,
        "melon_enabled": bool(melon_enabled),
        "wheat": {
            "q10": float(wheat["candidate"]["q10"]),
            "q90": float(wheat["candidate"]["q90"]),
            "fitted": True,
        },
        "melon": melon,
    }
    Path(strat_path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    main_py = os.path.join(ON_DIR, "main.py")
    in_tree = os.path.join(ROOT, "main.py")
    if os.path.normcase(os.path.abspath(main_py)) == os.path.normcase(os.path.abspath(in_tree)):
        raise RuntimeError("market03-on collapsed onto in-tree main.py")
    in_tree_strat = json.loads(
        Path(os.path.join(ROOT, "src", "agent", "params", "strategy.json")).read_text(encoding="utf-8")
    )
    if in_tree_strat["layers"].get("interval_cvar_consumer") is not False:
        raise RuntimeError("in-tree interval_cvar_consumer must stay false until holdout pass")
    return main_py


def opponent_path(name):
    if name == "production":
        return os.path.join(ROOT, "main.py")
    if name == "incumbent":
        return ensure_incumbent_artifact()
    if name == "p3":
        return ensure_p3_artifact()
    raise ValueError(name)


def game_key(seed, opponent, candidate_first):
    return "%s|%s|%s" % (int(seed), opponent, 1 if candidate_first else 0)


def _status_bad(status):
    return str(status).upper() in ("ERROR", "INVALID", "TIMEOUT")


def run_one_game(seed, opponent, candidate_first, cand_path, opp_path):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from tools.winrate_gate import IsolatedFileAgent

    set_run_mode(RunMode.LOCAL_DEV)
    split = split_for_seed(seed)
    rec = {
        "key": game_key(seed, opponent, candidate_first),
        "seed": int(seed),
        "split": split,
        "opponent": opponent,
        "candidate_first": bool(candidate_first),
        "crash": False,
        "illegal": False,
        "error": None,
        "turns": 0,
        "candidate_reward": 0.0,
        "opponent_reward": 0.0,
        "game_margin": 0.0,
        "status_candidate": None,
        "status_opponent": None,
    }
    try:
        with IsolatedFileAgent(cand_path) as cand, IsolatedFileAgent(opp_path) as opp:
            cand.reset()
            opp.reset()
            env = make("kaggriculture", configuration={"seed": int(seed)})
            agents = [cand, opp] if candidate_first else [opp, cand]
            env.run(agents)
            rec["turns"] = int(getattr(env, "steps", None) and (len(env.steps) - 1) or 0)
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
    return rec


def hash_episode(agent_path, opp_path, seed):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from tools.winrate_gate import IsolatedFileAgent

    set_run_mode(RunMode.LOCAL_DEV)
    hashes = []

    def wrap(agent_fn, collect):
        def fn(observation, configuration):
            act = agent_fn(observation, configuration)
            if collect:
                hashes.append(action_hash(act))
            return act
        return fn

    with IsolatedFileAgent(agent_path) as p0, IsolatedFileAgent(opp_path) as p1:
        p0.reset()
        p1.reset()
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run([wrap(p0, True), wrap(p1, False)])
        crash = any(_status_bad(s) for s in (env.state[0].status, env.state[1].status))
    return hashes, crash


def cmd_offpath(args):
    require_engine()
    inc = ensure_incumbent_artifact()
    prod = os.path.join(ROOT, "main.py")
    rows = []
    ok = True
    for seed in OFFPATH_SEEDS:
        split = split_for_seed(seed)
        assert_split_readable(split)
        h_prod, c0 = hash_episode(prod, inc, seed)
        h_again, c1 = hash_episode(prod, inc, seed)
        equal = h_prod == h_again and not c0 and not c1
        rows.append({
            "seed": int(seed),
            "n_turns": len(h_prod),
            "hashes_equal": equal,
            "crash": bool(c0 or c1),
        })
        if not equal:
            ok = False
    payload = {
        "experiment_id": "INTERVAL-BELIEF-CONSUMER-001",
        "gate": "offpath_noop",
        "layer_false": True,
        "pass": ok,
        "rows": rows,
        "scored_at": utc_now(),
    }
    write_json(os.path.join(RESULTS, "offpath_noop.json"), payload)
    print(json.dumps({"offpath_noop": ok, "n": len(rows)}))
    if not ok:
        raise SystemExit(2)


def _iter_jobs(seeds):
    for seed in seeds:
        for opponent in OPPONENTS:
            for candidate_first in (True, False):
                yield (int(seed), opponent, bool(candidate_first))


def _worker_main(jobs, jsonl_path, cand_path, conn):
    os.chdir(ROOT)
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    try:
        for seed, opponent, candidate_first in jobs:
            rec = run_one_game(
                seed, opponent, candidate_first, cand_path, opponent_path(opponent),
            )
            append_jsonl(jsonl_path, rec)
            conn.send(("tick", {
                "key": rec["key"], "crash": rec["crash"], "illegal": rec["illegal"],
            }))
            if rec.get("crash") or rec.get("illegal"):
                break
    except Exception as exc:
        conn.send(("error", "%s: %s" % (type(exc).__name__, exc)))
        conn.close()
        return
    conn.send(("done", None))
    conn.close()


def choose_workers(requested):
    cpu = os.cpu_count() or 1
    n = max(1, min(int(requested or 1), 8, cpu))
    if ram_frac_used() >= 0.75:
        return 1
    return n


def run_jobs(jobs, jsonl_path, cand_path, workers=1, status_path=None):
    Path(jsonl_path).parent.mkdir(parents=True, exist_ok=True)
    existing = {row.get("key") for row in load_jsonl(jsonl_path)}
    pending = [j for j in jobs if game_key(*j) not in existing]
    if status_path:
        write_json(status_path, {
            "state": "running", "pending": len(pending),
            "heartbeat_at": utc_now(), "ram_frac": ram_frac_used(),
        })
    if not pending:
        return load_jsonl(jsonl_path)
    workers = choose_workers(workers)
    if workers <= 1 or len(pending) == 1:
        n = 0
        for seed, opponent, candidate_first in pending:
            rec = run_one_game(
                seed, opponent, candidate_first, cand_path, opponent_path(opponent),
            )
            append_jsonl(jsonl_path, rec)
            n += 1
            if status_path:
                write_json(status_path, {
                    "state": "running", "done": n, "last": rec["key"],
                    "heartbeat_at": utc_now(),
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
            target=_worker_main, args=(chunk, shard, cand_path, child), daemon=False,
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
                while parent.poll():
                    kind, payload = parent.recv()
                    if kind == "tick":
                        n += 1
                        if status_path:
                            write_json(status_path, {
                                "state": "running", "done": n,
                                "last": payload.get("key"),
                                "heartbeat_at": utc_now(),
                            })
                    elif kind == "error":
                        raise RuntimeError(payload)
                    elif kind == "done":
                        proc.join(timeout=5)
                        parent.close()
                        proc = None
                        break
                if proc is None:
                    continue
                if not proc.is_alive() and not parent.poll():
                    proc.join(timeout=1)
                    parent.close()
                    continue
                remaining.append((proc, parent))
            live = remaining
            if live:
                time.sleep(0.2)
    finally:
        for proc, parent in procs:
            if proc.is_alive():
                proc.join(timeout=2)
            if proc.is_alive():
                proc.terminate()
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


def score_games(games, split_name):
    subset = [g for g in games if g.get("split") == split_name]
    by_opp = {name: {} for name in OPPONENTS}
    crashes = sum(1 for g in subset if g.get("crash"))
    illegals = sum(1 for g in subset if g.get("illegal"))
    for g in subset:
        by_opp.setdefault(g["opponent"], {}).setdefault(int(g["seed"]), []).append(
            float(g["game_margin"])
        )
    matchups = {}
    worse = False
    better_all = True
    for name in OPPONENTS:
        clusters = by_opp.get(name) or {}
        margins = [paired_margin(v) for _, v in sorted(clusters.items()) if len(v) >= 2]
        wilson = cluster_wilson(margins)
        verdict = matchup_verdict(wilson["ci_low"], wilson["ci_high"], wilson["mean_paired_margin"])
        matchups[name] = {"wilson": wilson, "verdict": verdict, "n_clusters": len(margins)}
        if verdict == "WORSE":
            worse = True
            better_all = False
        if verdict != "STRICTLY_BETTER":
            better_all = False
    if crashes or illegals:
        overall = "DECIDED_REJECT"
        reason = "crash_or_illegal"
    elif worse:
        overall = "DECIDED_REJECT"
        reason = "WORSE"
    elif better_all:
        overall = "STRICTLY_BETTER_ALL_THREE"
        reason = "pass"
    else:
        overall = "INCONCLUSIVE"
        reason = "not_strictly_better_all"
    return {
        "split": split_name,
        "n_games": len(subset),
        "crashes": crashes,
        "illegals": illegals,
        "matchups": matchups,
        "overall": overall,
        "reason": reason,
        "metric": "game_margin",
        "scored_at": utc_now(),
    }


def _melon_enabled():
    path = os.path.join(RESULTS, "summary.json")
    if not os.path.isfile(path):
        return False
    blob = json.loads(Path(path).read_text(encoding="utf-8"))
    melon = blob.get("melon") or {}
    return melon.get("verdict") == "PASS"


def cmd_smoke(args):
    require_engine()
    cand = ensure_market03_on_artifact(melon_enabled=_melon_enabled())
    jobs = list(_iter_jobs(CLOSED_LOOP_SMOKE_SEEDS))
    jsonl = os.path.join(RESULTS, "closed_loop_games.jsonl")
    games = run_jobs(jobs, jsonl, cand, workers=args.workers, status_path=os.path.join(RESULTS, "loop_status.json"))
    smoke = [g for g in games if int(g.get("seed", -1)) in CLOSED_LOOP_SMOKE_SEEDS]
    expected = len(CLOSED_LOOP_SMOKE_SEEDS) * len(OPPONENTS) * 2
    ok = len(smoke) >= expected and not any(g.get("crash") or g.get("illegal") for g in smoke)
    payload = {
        "gate": "closed_loop_smoke",
        "expected_games": expected,
        "n_games": len(smoke),
        "pass": ok,
        "scored_at": utc_now(),
    }
    write_json(os.path.join(RESULTS, "closed_loop_smoke.json"), payload)
    print(json.dumps(payload))
    if not ok:
        raise SystemExit(2)


def cmd_validate(args):
    require_engine()
    split = args.split
    assert_split_readable(split, unlock_holdout=args.unlock_holdout)
    cand = ensure_market03_on_artifact(melon_enabled=_melon_enabled())
    seeds = seeds_for_split(split)
    jobs = list(_iter_jobs(seeds))
    jsonl = os.path.join(RESULTS, "closed_loop_games.jsonl")
    games = run_jobs(jobs, jsonl, cand, workers=args.workers, status_path=os.path.join(RESULTS, "loop_status.json"))
    scored = score_games(games, split)
    out = "closed_loop_%s.json" % split
    write_json(os.path.join(RESULTS, out), scored)
    print(json.dumps({
        "split": split, "overall": scored["overall"], "reason": scored["reason"],
        "matchups": {k: v["verdict"] for k, v in scored["matchups"].items()},
    }))
    if scored["overall"] != "STRICTLY_BETTER_ALL_THREE":
        write_json(os.path.join(RESULTS, "summary.json"), {
            **(json.loads(Path(os.path.join(RESULTS, "summary.json")).read_text(encoding="utf-8"))
               if os.path.isfile(os.path.join(RESULTS, "summary.json")) else {}),
            "verdict": "DECIDED_REJECT",
            "closed_loop": scored,
            "interval_cvar_consumer": False,
            "holdout_unread": split != "closed_loop_holdout",
        })
        raise SystemExit(2)


def main(argv=None):
    parser = argparse.ArgumentParser(description="CARD-MARKET-03 closed-loop")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_o = sub.add_parser("offpath")
    p_o.add_argument("--workers", type=int, default=1)
    p_s = sub.add_parser("smoke")
    p_s.add_argument("--workers", type=int, default=4)
    p_v = sub.add_parser("validate")
    p_v.add_argument("--split", default="closed_loop_validation")
    p_v.add_argument("--workers", type=int, default=4)
    p_v.add_argument("--unlock-holdout", action="store_true")
    p_b = sub.add_parser("build-on")
    args = parser.parse_args(argv)
    if args.cmd == "offpath":
        cmd_offpath(args)
    elif args.cmd == "smoke":
        cmd_smoke(args)
    elif args.cmd == "build-on":
        path = ensure_market03_on_artifact(melon_enabled=_melon_enabled())
        print(path)
    else:
        cmd_validate(args)


if __name__ == "__main__":
    main()
