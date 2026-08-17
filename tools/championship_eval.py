#!/usr/bin/env python3
"""Championship Phase 0 evaluator: distinct traces + true game-margin pairing.

Does not change production. Fail-closed if a requested opponent has n_clusters=0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.obs_codec import encode_observation, farm_money, terminal_rewards  # noqa: E402
from tools.independent_opponents import pass_agent, wheat_glut_agent  # noqa: E402
from tools.reverify_survivor import _parse_seeds  # noqa: E402

DEFAULT_INCUMBENT = os.path.join(ROOT, ".wt_champion_6ad08fe", "main.py")
E0_CAL = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "e0_calibration",
    "calibration.json",
)
OUT_DIR = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
)
PREREG = os.path.join(
    ROOT, "src", "agent", "experiments", "prereg", "championship_phase0_eval.json",
)


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def _hash_actions(agent_fn, seed, steps, close=None):
    from kaggle_environments import make
    from src.agent.policy import reset_sessions
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    hasher = hashlib.sha256()
    n = 0
    try:
        for _ in range(int(steps)):
            a0 = agent_fn(_obs(env, 0), {})
            a1 = pass_agent(_obs(env, 1), {})
            env.step([a0, a1])
            hasher.update(json.dumps(a0, sort_keys=True, default=str).encode())
            n += 1
    finally:
        if close:
            close()
    return hasher.hexdigest(), n


def _production():
    from src.agent.policy import agent, reset_sessions
    reset_sessions()
    return agent


def _l0():
    from src.agent.l0_starter import agent as l0_agent
    return l0_agent


def run_traces(seeds, steps, incumbent_path):
    from tools.crop_mix_search import IsolatedFileAgent

    seed = int(seeds[0])
    frozen = IsolatedFileAgent(os.path.abspath(incumbent_path))
    try:
        names = {}
        names["production_control"], n_prod = _hash_actions(_production(), seed, steps)
        names["frozen_6ad08fe"], n_frz = _hash_actions(frozen, seed, steps)
        names["non_mirror_l0"], n_l0 = _hash_actions(_l0(), seed, steps)
        names["non_mirror_wheat_glut"], n_wg = _hash_actions(
            wheat_glut_agent, seed, steps,
        )
    finally:
        frozen.close()

    hashes = names
    collisions = []
    items = list(hashes.items())
    for i, (na, ha) in enumerate(items):
        for nb, hb in items[i + 1:]:
            if ha == hb:
                collisions.append([na, nb])
    distinct = not collisions
    return {
        "seed": seed,
        "steps": steps,
        "hashes": hashes,
        "action_counts": {
            "production_control": n_prod,
            "frozen_6ad08fe": n_frz,
            "non_mirror_l0": n_l0,
            "non_mirror_wheat_glut": n_wg,
        },
        "collisions": collisions,
        "distinct": distinct,
        "status": "OK" if distinct else "INVALID_IDENTICAL_TRACES",
    }


def play_pair(cand, opp, seed, cand_first=True, max_turns=None):
    from kaggle_environments import make
    from src.agent.policy import reset_sessions
    from src.agent.contracts import RunMode, set_run_mode

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    try:
        from tools.joint_day_teacher_agent import reset_sessions as reset_joint
        reset_joint()
    except Exception:
        pass
    for fn in (cand, opp):
        reset_ep = getattr(fn, "reset_episode", None)
        if callable(reset_ep):
            reset_ep()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    agents = [cand, opp] if cand_first else [opp, cand]
    for i, fn in enumerate(agents):
        bind = getattr(fn, "bind_eval", None)
        if callable(bind):
            bind(env, i, agents[1 - i])
    if max_turns is None:
        env.run(agents)
    else:
        for _ in range(int(max_turns)):
            a0 = agents[0](_obs(env, 0), {})
            a1 = agents[1](_obs(env, 1), {})
            env.step([a0, a1])
            if getattr(env, "done", False):
                break
    cash = [farm_money(env, 0), farm_money(env, 1)]
    rewards = terminal_rewards(env)
    if cand_first:
        own, other = cash[0], cash[1]
        seat = 0
    else:
        own, other = cash[1], cash[0]
        seat = 1
    return {
        "seed": int(seed),
        "seat": seat,
        "status": [env.state[0].status, env.state[1].status],
        "reward": rewards,
        "cash": cash,
        "own": own,
        "opp": other,
        "game_margin": own - other,
        "crash": any(
            str(s).upper() in ("ERROR", "INVALID", "TIMEOUT")
            for s in (env.state[0].status, env.state[1].status)
        ),
    }


def cluster_wdl(rows):
    """Pair seats of the same seed: sign of summed game_margin."""
    by_seed = {}
    for row in rows:
        by_seed.setdefault(int(row["seed"]), []).append(row)
    w = d = l = 0
    deltas = []
    for seed, pair in sorted(by_seed.items()):
        margin = sum(r["game_margin"] for r in pair)
        deltas.append(margin)
        if margin > 0:
            w += 1
        elif margin < 0:
            l += 1
        else:
            d += 1
    n = w + d + l
    return {
        "n_clusters": n,
        "wins": w,
        "draws": d,
        "losses": l,
        "mean_cluster_margin": (sum(deltas) / len(deltas)) if deltas else 0.0,
    }


def coverage_status(per_opponent, requested):
    empty = []
    missing = []
    for name in requested:
        block = per_opponent.get(name)
        if not isinstance(block, dict):
            missing.append(name)
            continue
        if int(block.get("n_clusters") or 0) <= 0:
            empty.append(name)
    if missing or empty:
        return {"status": "EMPTY_NOT_AUTHORITY", "missing": missing, "empty": empty}
    return {"status": "PRESENT", "missing": [], "empty": []}


def run_pair_smoke(seeds, incumbent_path, full_episode, max_turns=None):
    from src.agent.l0_starter import agent as l0_agent
    from src.agent.policy import agent as prod_agent

    rows = []
    for seed in seeds:
        for cand_first in (True, False):
            rec = play_pair(
                prod_agent, l0_agent, seed, cand_first=cand_first,
                max_turns=None if full_episode else max_turns,
            )
            rec["opponent"] = "non_mirror_l0"
            rec["full_episode"] = bool(full_episode)
            rows.append(rec)
            print("pair s%d seat%s margin=%s" % (
                seed, rec["seat"], rec["game_margin"]), flush=True)
            if not full_episode:
                # play_pair always runs 720; flag is documentation only.
                pass
    block = cluster_wdl(rows)
    block["rows"] = rows
    per = {"non_mirror_l0": block}
    requested = ["non_mirror_l0"]
    cov = coverage_status(per, requested)
    return per, cov, incumbent_path


def load_e0():
    if not os.path.isfile(E0_CAL):
        return {"verdict": "MISSING", "path": E0_CAL}
    with open(E0_CAL, encoding="utf-8") as fh:
        data = json.load(fh)
    return {
        "verdict": data.get("verdict"),
        "path": E0_CAL,
        "empty_both_alive": data.get("empty_both_alive"),
        "positive_ok": data.get("positive_ok"),
        "negative_ok": data.get("negative_ok"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="traces", choices=["traces", "pair-smoke", "all"])
    ap.add_argument("--seeds", default="800")
    ap.add_argument("--steps", type=int, default=32)
    ap.add_argument("--incumbent-path", default=DEFAULT_INCUMBENT)
    ap.add_argument("--full-episode", action="store_true")
    ap.add_argument("--max-turns", type=int, default=24,
                    help="Pair-smoke horizon; --full-episode ignores this")
    args = ap.parse_args()
    seeds = _parse_seeds(args.seeds)
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.perf_counter()
    traces = None
    per = {}
    cov = {"status": "NOT_REQUESTED", "missing": [], "empty": []}
    e0 = load_e0()
    if args.mode in ("traces", "all"):
        traces = run_traces(seeds, args.steps, args.incumbent_path)
        print("traces distinct=%s collisions=%s" % (
            traces["distinct"], traces["collisions"]), flush=True)
    if args.mode in ("pair-smoke", "all"):
        per, cov, _ = run_pair_smoke(
            seeds, args.incumbent_path, args.full_episode, args.max_turns,
        )
    e0_ok = e0.get("verdict") == "E0_PASS"
    traces_ok = traces is None or traces.get("distinct")
    cov_ok = cov.get("status") in ("PRESENT", "NOT_REQUESTED")
    if args.mode == "traces":
        verdict = "P0_TRACE_PASS" if (e0_ok and traces_ok) else "P0_FAIL"
    elif args.mode == "pair-smoke":
        verdict = "P0_PAIR_PASS" if (e0_ok and cov_ok) else "P0_FAIL"
    else:
        verdict = "P0_PASS" if (e0_ok and traces_ok and cov_ok) else "P0_FAIL"
    out = {
        "experiment_id": "CHAMP-P0",
        "verdict": verdict,
        "e0_citation": e0,
        "traces": traces,
        "opponents": per,
        "coverage": cov,
        "incumbent_path": os.path.abspath(args.incumbent_path),
        "prereg": PREREG,
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "not_authority": ["af14b0f", "scripted production wrappers"],
    }
    dest = os.path.join(OUT_DIR, "phase0_eval.json")
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    print("wrote %s verdict=%s" % (dest, verdict), flush=True)
    if verdict.endswith("FAIL") or (traces and not traces.get("distinct")):
        sys.exit(2)
    if cov.get("status") == "EMPTY_NOT_AUTHORITY":
        sys.exit(2)


if __name__ == "__main__":
    main()
