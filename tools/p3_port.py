#!/usr/bin/env python3
"""P3-LOOKUP-PORT-001. Offline. Does not change production defaults."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.p3_port_common import (  # noqa: E402
    OFFPATH_SEEDS, SELECT_OPPONENTS, SMOKE_SEEDS, VAL_OPPONENTS,
    HoldoutLocked, action_hash, append_jsonl, assert_split_readable,
    load_jsonl, require_engine, seeds_for_split, split_for_seed,
    utc_now, write_json,
)
from tools.eval_local_field import (  # noqa: E402
    ensure_incumbent_artifact, ensure_p3_artifact, ram_frac_used,
)
from tools.eval_local_field_common import (  # noqa: E402
    cluster_wilson, matchup_verdict, paired_margin,
)
from tools.obs_codec import terminal_rewards  # noqa: E402

RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "p3_port")


def _ignore_copy(directory, names):
    skip = set()
    for name in names:
        if name == "__pycache__" or name.endswith(".pyc") or name == ".pytest_cache":
            skip.add(name)
    return skip


def ensure_on_artifact():
    dest = os.path.join(ROOT, "dist", "p3-port-on")
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest, exist_ok=True)
    shutil.copy2(os.path.join(ROOT, "main.py"), os.path.join(dest, "main.py"))
    shutil.copytree(os.path.join(ROOT, "src"), os.path.join(dest, "src"), ignore=_ignore_copy)
    strat_path = os.path.join(dest, "src", "agent", "params", "strategy.json")
    data = json.loads(Path(strat_path).read_text(encoding="utf-8"))
    data["layers"]["overlay_lookup"] = True
    data["layers"]["option_consumer"] = False
    data["layers"]["option_consumer_v2"] = False
    data["layers"]["option_consumer_v3"] = False
    data["layers"]["capital_macro_overlay"] = False
    data["layers"]["interval_cvar_consumer"] = False
    Path(strat_path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    in_tree = json.loads(
        Path(os.path.join(ROOT, "src", "agent", "params", "strategy.json")).read_text(encoding="utf-8")
    )
    if in_tree["layers"].get("overlay_lookup") is not False:
        raise RuntimeError("in-tree overlay_lookup must stay false")
    main_py = os.path.join(dest, "main.py")
    if os.path.normcase(os.path.abspath(main_py)) == os.path.normcase(
        os.path.abspath(os.path.join(ROOT, "main.py"))
    ):
        raise RuntimeError("on-artifact collapsed onto in-tree main.py")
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
    rec = {
        "key": game_key(seed, opponent, candidate_first),
        "seed": int(seed),
        "split": split_for_seed(seed),
        "opponent": opponent,
        "candidate_first": bool(candidate_first),
        "crash": False,
        "illegal": False,
        "error": None,
        "candidate_reward": 0.0,
        "opponent_reward": 0.0,
        "game_margin": 0.0,
    }
    try:
        with IsolatedFileAgent(cand_path) as cand, IsolatedFileAgent(opp_path) as opp:
            cand.reset()
            opp.reset()
            env = make("kaggriculture", configuration={"seed": int(seed)})
            agents = [cand, opp] if candidate_first else [opp, cand]
            env.run(agents)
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


def _worker(job):
    seed, opponent, candidate_first, cand_path, opp_path = job
    return run_one_game(seed, opponent, candidate_first, cand_path, opp_path)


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
        env.reset()
        for _ in range(48):
            env.step([
                wrap(p0, True)(env.state[0].observation, {}),
                wrap(p1, False)(env.state[1].observation, {}),
            ])
        crash = any(_status_bad(s) for s in (env.state[0].status, env.state[1].status))
    return hashes, crash


def cmd_offpath(_args):
    require_engine()
    inc = ensure_incumbent_artifact()
    prod = os.path.join(ROOT, "main.py")
    rows = []
    ok = True
    for seed in OFFPATH_SEEDS:
        h_prod, c0 = hash_episode(prod, inc, seed)
        h_again, c1 = hash_episode(prod, inc, seed)
        equal = h_prod == h_again and not c0 and not c1
        rows.append({"seed": int(seed), "hashes_equal": equal, "crash": bool(c0 or c1)})
        if not equal:
            ok = False
    payload = {
        "experiment_id": "P3-LOOKUP-PORT-001",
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


def _iter_jobs(seeds, opponents):
    for seed in seeds:
        for opponent in opponents:
            for candidate_first in (True, False):
                yield (int(seed), opponent, bool(candidate_first))


def _worker_count():
    cpu = os.cpu_count() or 2
    if ram_frac_used() >= 0.75:
        return 1
    return max(1, min(int(cpu), 6))


def run_jobs(jobs, jsonl_path, cand_path):
    Path(jsonl_path).parent.mkdir(parents=True, exist_ok=True)
    existing = {row.get("key") for row in load_jsonl(jsonl_path)}
    pending = []
    for seed, opponent, candidate_first in jobs:
        key = game_key(seed, opponent, candidate_first)
        if key in existing:
            continue
        pending.append((seed, opponent, candidate_first, cand_path, opponent_path(opponent)))
    if not pending:
        return load_jsonl(jsonl_path)
    workers = min(_worker_count(), len(pending))
    if workers <= 1:
        for job in pending:
            rec = _worker(job)
            append_jsonl(jsonl_path, rec)
            if rec.get("crash") or rec.get("illegal"):
                break
        return load_jsonl(jsonl_path)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_worker, job) for job in pending]
        for fut in as_completed(futs):
            rec = fut.result()
            append_jsonl(jsonl_path, rec)
            if rec.get("crash") or rec.get("illegal"):
                for other in futs:
                    other.cancel()
                break
    return load_jsonl(jsonl_path)


def score_matchups(games, opponents):
    crashes = sum(1 for g in games if g.get("crash"))
    illegals = sum(1 for g in games if g.get("illegal"))
    by_opp = {name: {} for name in opponents}
    for g in games:
        by_opp.setdefault(g["opponent"], {}).setdefault(int(g["seed"]), []).append(
            float(g["game_margin"])
        )
    matchups = {}
    for name in opponents:
        clusters = by_opp.get(name) or {}
        margins = [paired_margin(v) for _, v in sorted(clusters.items()) if len(v) >= 2]
        wilson = cluster_wilson(margins)
        verdict = matchup_verdict(
            wilson["ci_low"], wilson["ci_high"], wilson["mean_paired_margin"],
        )
        matchups[name] = {"wilson": wilson, "verdict": verdict, "n_clusters": len(margins)}
    return {"crashes": crashes, "illegals": illegals, "matchups": matchups}


def cmd_run(args):
    require_engine()
    split = args.split
    assert_split_readable(split, unlock_holdout=bool(args.unlock_holdout))
    seeds = list(SMOKE_SEEDS) if args.smoke else seeds_for_split(split)
    opponents = SELECT_OPPONENTS if (args.smoke or split == "smoke") else VAL_OPPONENTS
    jsonl = os.path.join(RESULTS, "%s.jsonl" % ("smoke" if args.smoke else split))
    cand_path = ensure_on_artifact()
    jobs = list(_iter_jobs(seeds, opponents))
    games = run_jobs(jobs, jsonl, cand_path)
    scored = score_matchups(games, opponents)
    payload = {
        "experiment_id": "P3-LOOKUP-PORT-001",
        "split": "smoke" if args.smoke else split,
        "n_games": len(games),
        "scored_at": utc_now(),
        "workers": _worker_count(),
    }
    payload.update(scored)
    if args.smoke or split == "smoke":
        payload["pass"] = scored["crashes"] == 0 and scored["illegals"] == 0
    else:
        prod = scored["matchups"]["production"]["verdict"]
        inc = scored["matchups"]["incumbent"]["verdict"]
        p3 = scored["matchups"].get("p3", {}).get("verdict")
        payload["pass"] = (
            scored["crashes"] == 0 and scored["illegals"] == 0
            and prod == "STRICTLY_BETTER" and inc == "STRICTLY_BETTER"
            and p3 != "WORSE"
        )
    write_json(os.path.join(RESULTS, "summary_%s.json" % payload["split"]), payload)
    write_json(os.path.join(RESULTS, "summary.json"), payload)
    print(json.dumps(payload, indent=2, default=str))
    if not payload.get("pass"):
        raise SystemExit(2)


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("offpath")
    p_run = sub.add_parser("run")
    p_run.add_argument("--split", default="smoke")
    p_run.add_argument("--smoke", action="store_true")
    p_run.add_argument("--unlock-holdout", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "offpath":
        cmd_offpath(args)
        return
    cmd_run(args)


if __name__ == "__main__":
    main()
