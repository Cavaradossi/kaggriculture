#!/usr/bin/env python3
"""OVERLAY-WINDOW-001. Offline. Does not change production defaults."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
INCUMBENT_COMMIT = "6ad08fe6bc4435176c6ee1ee98a812045b88b636"
STICKY_MAIN = os.path.abspath(os.path.join(ROOT, "..", ".wt_p3_port", "main.py"))
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "overlay_window")
SMOKE_SEEDS = (14700, 14701, 14702, 14703)
VAL_SEEDS = tuple(range(14704, 14720))
HOLDOUT_SEEDS = tuple(range(14720, 14736))
SPLITS = {"smoke": (14300, 14303), "validation": (14304, 14319), "holdout": (14320, 14335)}
SELECT_OPPONENTS = ("production", "sticky")
VAL_OPPONENTS = ("production", "incumbent", "sticky")


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str)
        fh.write("\n")


def append_jsonl(path, rec):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")


def load_jsonl(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def require_engine():
    import kaggle_environments.envs.kaggriculture.kaggriculture as kag
    got = hashlib.sha256(open(kag.__file__, "rb").read()).hexdigest()
    if got != ENGINE_SHA:
        raise SystemExit("engine hash %s != pin %s" % (got, ENGINE_SHA))
    return got


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def cluster_wilson(margins):
    n = len(margins)
    wins = sum(1 for m in margins if m > 0)
    draws = sum(1 for m in margins if m == 0)
    losses = sum(1 for m in margins if m < 0)
    score = (wins + 0.5 * draws) / n if n else 0.0
    low, high = wilson_ci(wins + 0.5 * draws, n)
    mean_m = sum(margins) / n if n else 0.0
    return {
        "n": n, "wins": wins, "draws": draws, "losses": losses,
        "paired_score": score, "ci_low": low, "ci_high": high,
        "mean_paired_margin": mean_m,
    }


def matchup_verdict(ci_low, ci_high, mean_margin):
    if ci_low > 0.5 and mean_margin >= 0:
        return "STRICTLY_BETTER"
    if ci_high < 0.5:
        return "WORSE"
    return "INCONCLUSIVE"


def paired_margin(margins):
    if not margins:
        return 0.0
    return sum(float(x) for x in margins) / len(margins)


def _ignore_copy(directory, names):
    skip = set()
    for name in names:
        if name == "__pycache__" or name.endswith(".pyc") or name == ".pytest_cache":
            skip.add(name)
    return skip


def ensure_on_artifact():
    """P3-port body plus this tree's overlay_lookup.py (always force_sell)."""
    sticky_root = os.path.abspath(os.path.join(ROOT, "..", ".wt_p3_port"))
    dest = os.path.join(ROOT, "dist", "overlay-forcesell-on")
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest, exist_ok=True)
    shutil.copy2(os.path.join(sticky_root, "main.py"), os.path.join(dest, "main.py"))
    shutil.copytree(os.path.join(sticky_root, "src"), os.path.join(dest, "src"), ignore=_ignore_copy)
    shutil.copy2(
        os.path.join(ROOT, "src", "agent", "overlay_lookup.py"),
        os.path.join(dest, "src", "agent", "overlay_lookup.py"),
    )
    return os.path.join(dest, "main.py")


def ensure_incumbent():
    dest = os.path.join(ROOT, "dist", "incumbent-6ad08fe")
    main_py = os.path.join(dest, "main.py")
    if os.path.isfile(main_py):
        return main_py
    os.makedirs(dest, exist_ok=True)
    fd, tar_path = tempfile.mkstemp(suffix=".tar", prefix="inc-")
    os.close(fd)
    try:
        subprocess.check_call(
            ["git", "archive", "--format=tar", INCUMBENT_COMMIT, "main.py", "src", "-o", tar_path],
            cwd=ROOT,
        )
        with tarfile.open(tar_path, "r") as tf:
            tf.extractall(dest)
    finally:
        os.remove(tar_path)
    return main_py


def opponent_path(name):
    if name == "production":
        return os.path.join(ROOT, "main.py")
    if name == "incumbent":
        return ensure_incumbent()
    if name == "sticky":
        if not os.path.isfile(STICKY_MAIN):
            raise FileNotFoundError("sticky P3-port main.py missing: %s" % STICKY_MAIN)
        return STICKY_MAIN
    raise ValueError(name)


def game_key(seed, opponent, candidate_first):
    return "%s|%s|%s" % (int(seed), opponent, 1 if candidate_first else 0)


def _status_bad(status):
    return str(status).upper() in ("ERROR", "INVALID", "TIMEOUT")


def run_one_game(seed, opponent, candidate_first, cand_path, opp_path):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from tools.obs_codec import terminal_rewards
    from tools.winrate_gate import IsolatedFileAgent

    set_run_mode(RunMode.LOCAL_DEV)
    rec = {
        "key": game_key(seed, opponent, candidate_first),
        "seed": int(seed),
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
    return run_one_game(*job)


def _iter_jobs(seeds, opponents):
    for seed in seeds:
        for opponent in opponents:
            for candidate_first in (True, False):
                yield (int(seed), opponent, bool(candidate_first))


def run_jobs(jobs, jsonl_path, cand_path):
    existing = {row.get("key") for row in load_jsonl(jsonl_path)}
    pending = []
    for seed, opponent, candidate_first in jobs:
        key = game_key(seed, opponent, candidate_first)
        if key in existing:
            continue
        pending.append((seed, opponent, candidate_first, cand_path, opponent_path(opponent)))
    if not pending:
        return load_jsonl(jsonl_path)
    workers = max(1, min(os.cpu_count() or 2, 4, len(pending)))
    if workers <= 1:
        for job in pending:
            rec = _worker(job)
            append_jsonl(jsonl_path, rec)
            print("game", rec["key"], "margin", rec.get("game_margin"), "crash", rec.get("crash"), flush=True)
            if rec.get("crash") or rec.get("illegal"):
                break
        return load_jsonl(jsonl_path)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_worker, job) for job in pending]
        for fut in as_completed(futs):
            rec = fut.result()
            append_jsonl(jsonl_path, rec)
            print("game", rec["key"], "margin", rec.get("game_margin"), "crash", rec.get("crash"), flush=True)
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
    if args.holdout:
        split = "holdout"
        seeds = HOLDOUT_SEEDS
        opponents = VAL_OPPONENTS
    elif args.validation:
        split = "validation"
        seeds = VAL_SEEDS
        opponents = VAL_OPPONENTS
    else:
        split = "smoke"
        seeds = SMOKE_SEEDS
        opponents = SELECT_OPPONENTS
    jsonl = os.path.join(RESULTS, "%s_forcesell.jsonl" % split)
    cand_path = ensure_on_artifact()
    jobs = list(_iter_jobs(seeds, opponents))
    games = run_jobs(jobs, jsonl, cand_path)
    scored = score_matchups(games, opponents)
    payload = {
        "experiment_id": "OVERLAY-FORCESELL-001",
        "split": split,
        "n_games": len(games),
        "scored_at": utc_now(),
        "sticky_control": STICKY_MAIN,
    }
    payload.update(scored)
    if split == "smoke":
        payload["pass"] = scored["crashes"] == 0 and scored["illegals"] == 0
    else:
        needed = ("production", "incumbent", "sticky")
        payload["pass"] = (
            scored["crashes"] == 0
            and scored["illegals"] == 0
            and all(scored["matchups"].get(name, {}).get("verdict") == "STRICTLY_BETTER" for name in needed)
        )
    write_json(os.path.join(RESULTS, "summary_%s_forcesell.json" % split), payload)
    print(json.dumps(payload, indent=2, default=str))
    if not payload.get("pass"):
        raise SystemExit(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--validation", action="store_true")
    ap.add_argument("--holdout", action="store_true")
    args = ap.parse_args()
    if args.holdout:
        args.validation = False
        args.smoke = False
        return cmd_run(args)
    if args.validation:
        args.smoke = False
        return cmd_run(args)
    args.smoke = True
    return cmd_run(args)


if __name__ == "__main__":
    sys.exit(main() or 0)
