#!/usr/bin/env python3
"""CAPITAL-FORWARD-EQUIV-001. Offline. Does not change production."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import pickle
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.constants import LAND_ORDER  # noqa: E402
from src.agent.ledger.core import score_candidate  # noqa: E402
from tools.econ_forward_common import (  # noqa: E402
    ANIMAL_DROP_MAX, HORIZON, INCUMBENT_COMMIT, LEDGER_REL_MAE_MAX, SAMPLE_DAYS,
    SMOKE_DAYS, SMOKE_SEEDS, HoldoutLocked, assert_split_readable, load_prereg,
    require_engine, seeds_for_split, split_for_seed, write_json,
)
from tools.obs_codec import encode_observation  # noqa: E402

RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "econ_forward")


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def _farm(obs, seat=0):
    farms = obs.get("farms") or []
    player = int(seat if seat is not None else (obs.get("player", 0) or 0))
    return farms[player] if player < len(farms) and isinstance(farms[player], dict) else {}


def farm_vector(obs, seat=0):
    from src.agent.state_parser import GameState
    state = GameState(obs)
    farm = _farm(obs, seat)
    unlocked = list(farm.get("unlocked_quadrants") or ["NW"])
    paid = sum(1 for q in LAND_ORDER if q in unlocked)
    crops = {}
    tiles = farm.get("tiles") or []
    animals = 0
    if isinstance(tiles, list):
        for row in tiles:
            if not isinstance(row, list):
                continue
            for tile in row:
                if not isinstance(tile, dict):
                    continue
                if tile.get("kind") == "PLANT":
                    crop = str(tile.get("crop") or "")
                    if crop:
                        crops[crop] = crops.get(crop, 0) + 1
                if tile.get("kind") in ("COOP", "PASTURE"):
                    animals += 1
    shed = state.shed() if seat == int(obs.get("player", 0) or 0) else {}
    shed_units = 0
    for qty in shed.values():
        try:
            shed_units += max(0, int(qty or 0))
        except (TypeError, ValueError):
            pass
    return {
        "cash": int(round(float(farm.get("money", 0) or 0))),
        "paid_land": int(paid),
        "hands": int(state.hand_count()) if seat == int(obs.get("player", 0) or 0) else len(farm.get("hands") or []),
        "animals": int(animals),
        "crops": dict(sorted(crops.items())),
        "shed_units": int(shed_units) if seat == int(obs.get("player", 0) or 0) else None,
    }


def vectors_equal(a, b):
    if a is None or b is None:
        return False
    keys = ("cash", "paid_land", "hands", "animals", "crops")
    if any(a.get(k) != b.get(k) for k in keys):
        return False
    if a.get("shed_units") is not None and b.get("shed_units") is not None:
        return a["shed_units"] == b["shed_units"]
    return True


def snapshot_sessions():
    from src.agent import policy as pol
    return copy.deepcopy(getattr(pol, "_SESSIONS", {}))


def restore_sessions(saved):
    from src.agent import policy as pol
    pol._SESSIONS.clear()
    pol._SESSIONS.update(copy.deepcopy(saved or {}))


def action_digest(act):
    return hashlib.sha256(json.dumps(act, sort_keys=True, default=str).encode()).hexdigest()


def env_bad(env):
    return any(str(s).upper() in ("ERROR", "INVALID", "TIMEOUT") for s in (
        env.state[0].status, env.state[1].status,
    ))


def load_production():
    from src.agent.policy import agent, reset_sessions
    return agent, reset_sessions


def ensure_incumbent():
    from tools.eval_local_field import ensure_incumbent_artifact
    return ensure_incumbent_artifact()


def load_incumbent():
    from tools.winrate_gate import IsolatedFileAgent
    return IsolatedFileAgent(ensure_incumbent())


class _Quota:
    def __init__(self, vec, obs, seat=0):
        farm = _farm(obs, seat)
        self.params = {
            "crops": dict(vec.get("crops") or {}),
            "hands": max(0, int(vec.get("hands") or 0)),
            "wheat_buy": 0,
            "fert_buy": 0,
            "buy_land": max(0, int(vec.get("paid_land") or 0)),
            "seed_cost": 0,
            "latest_commitment_day": 1,
        }
        animals = int(vec.get("animals") or 0)
        if animals > 0:
            self.params["animals"] = {"COW": max(1, animals // 2), "SHEEP": max(0, animals - animals // 2)}
        unlocked = list(farm.get("unlocked_quadrants") or ["NW"])
        self.params["unlocked_quadrants"] = unlocked


def ledger_day_delta(obs, seat, day):
    vec = farm_vector(obs, seat)
    scored = score_candidate(_Quota(vec, obs, seat), detailed=True)
    path = list(scored.get("cash_path") or [])
    if len(path) < 2:
        return None
    idx = max(0, min(int(day), len(path) - 2))
    return float(path[idx + 1]) - float(path[idx])


def relative_err(pred, actual):
    if pred is None or actual is None:
        return None
    denom = max(1.0, abs(float(actual)))
    return abs(float(pred) - float(actual)) / denom


def generate_episode(seed, own_fn, opp_fn, days, extra_after=HORIZON):
    from kaggle_environments import make
    from src.agent.policy import reset_sessions

    reset_sessions()
    if hasattr(own_fn, "reset"):
        own_fn.reset()
    if hasattr(opp_fn, "reset") and opp_fn is not own_fn:
        opp_fn.reset()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    wanted = set(int(d) for d in days)
    snapshots = []
    suffix = []
    extra = 0
    captured_all = False
    while True:
        day = int(getattr(env.state[0].observation, "day", 0) or 0)
        hour = int(getattr(env.state[0].observation, "hour", 0) or 0)
        obs0 = _obs(env, 0)
        obs1 = _obs(env, 1)
        if hour == 0 and day in wanted:
            snapshots.append({
                "seed": int(seed),
                "day": day,
                "hour": hour,
                "split": split_for_seed(seed),
                "vector": farm_vector(obs0, 0),
                "sessions": snapshot_sessions(),
                "blob": pickle.dumps(env, protocol=4),
                "suffix_index": len(suffix),
            })
            wanted.discard(day)
            if not wanted:
                captured_all = True
        a0 = own_fn(obs0, {})
        a1 = opp_fn(obs1, {})
        suffix.append({
            "day": day,
            "hour": hour,
            "own": action_digest(a0),
            "opp": a1,
            "vector": farm_vector(obs0, 0),
        })
        env.step([a0, a1])
        suffix[-1]["vector_after"] = farm_vector(_obs(env, 0), 0) if not env_bad(env) else None
        if env_bad(env) or getattr(env, "done", False):
            break
        if captured_all:
            extra += 1
            if extra >= int(extra_after):
                break
    return {
        "seed": int(seed),
        "crash": env_bad(env),
        "snapshots": snapshots,
        "suffix": suffix,
    }


def replay_identity(blob, sessions, own_fn, opp_actions, turns):
    env = pickle.loads(blob)
    restore_sessions(sessions)
    hashes = []
    vectors = []
    for i in range(int(turns)):
        obs0 = _obs(env, 0)
        vectors.append(farm_vector(obs0, 0))
        a0 = own_fn(obs0, {})
        hashes.append(action_digest(a0))
        a1 = opp_actions[i]
        env.step([a0, a1])
        if env_bad(env) or getattr(env, "done", False):
            break
    after = farm_vector(_obs(env, 0), 0) if not env_bad(env) else None
    return {
        "own_hashes": hashes,
        "start_vector": vectors[0] if vectors else None,
        "after_vector": after,
        "crash": env_bad(env),
    }


def replay_macro(blob, sessions, own_fn, opp_actions, turns, params_by_layer):
    from src.agent import strategy as st
    env = pickle.loads(blob)
    restore_sessions(sessions)
    before = farm_vector(_obs(env, 0), 0)
    with st.temporary_overrides(params_by_layer=params_by_layer or {}):
        for i in range(int(turns)):
            a0 = own_fn(_obs(env, 0), {})
            env.step([a0, opp_actions[i]])
            if env_bad(env) or getattr(env, "done", False):
                break
    after = farm_vector(_obs(env, 0), 0) if not env_bad(env) else None
    unsafe = bool(
        env_bad(env)
        or after is None
        or after["cash"] < 0
        or after["animals"] < before["animals"] - ANIMAL_DROP_MAX
    )
    return {"before": before, "after": after, "crash": env_bad(env), "unsafe": unsafe}


def prove_fork(seed, steps_after=6, sample_day=0, opp=None):
    require_engine()
    own_fn, reset_sessions = load_production()
    close_opp = False
    if opp is None:
        opp = load_incumbent()
        close_opp = True
    try:
        episode = generate_episode(seed, own_fn, opp, days=(sample_day,), extra_after=steps_after)
        if not episode["snapshots"]:
            return {"status": "NO_SNAPSHOT", "seed": int(seed), "day": sample_day}
        snap = episode["snapshots"][0]
        start = snap["suffix_index"]
        expected = [row["own"] for row in episode["suffix"][start:start + steps_after]]
        opp_actions = [row["opp"] for row in episode["suffix"][start:start + steps_after]]
        reset_sessions()
        got = replay_identity(snap["blob"], snap["sessions"], own_fn, opp_actions, steps_after)
        match = got["own_hashes"] == expected[:len(got["own_hashes"])] and not got["crash"]
        if match:
            match = vectors_equal(got["start_vector"], snap["vector"])
        return {
            "status": "OK" if match and not episode["crash"] else "FORK_MISMATCH",
            "seed": int(seed),
            "day": sample_day,
            "expected": expected,
            "got": got["own_hashes"],
            "crash": got["crash"] or episode["crash"],
        }
    finally:
        reset_sessions()
        if close_opp:
            opp.close()


def cmd_run(args):
    require_engine()
    split = args.split
    assert_split_readable(split, unlock_holdout=bool(args.unlock_holdout))
    seeds = list(SMOKE_SEEDS) if args.smoke else seeds_for_split(split)
    days = SMOKE_DAYS if args.smoke else SAMPLE_DAYS
    own_fn, reset_sessions = load_production()
    opp = load_incumbent()
    prereg = load_prereg()
    macros = prereg["macros"]
    rows = []
    try:
        for seed in seeds:
            episode = generate_episode(seed, own_fn, opp, days=days, extra_after=HORIZON)
            for snap in episode["snapshots"]:
                start = snap["suffix_index"]
                opp_actions = [row["opp"] for row in episode["suffix"][start:start + HORIZON]]
                expected = [row["own"] for row in episode["suffix"][start:start + HORIZON]]
                orig_after = None
                if start + HORIZON <= len(episode["suffix"]):
                    orig_after = episode["suffix"][start + HORIZON - 1].get("vector_after")
                reset_sessions()
                ident = replay_identity(snap["blob"], snap["sessions"], own_fn, opp_actions, HORIZON)
                fork_ok = (
                    ident["own_hashes"] == expected[:len(ident["own_hashes"])]
                    and not ident["crash"]
                    and not episode["crash"]
                    and vectors_equal(ident["start_vector"], snap["vector"])
                    and (orig_after is None or vectors_equal(ident["after_vector"], orig_after))
                )
                engine_delta = None
                if orig_after is not None:
                    engine_delta = orig_after["cash"] - snap["vector"]["cash"]
                env = pickle.loads(snap["blob"])
                obs_for_ledger = _obs(env, 0)
                led = ledger_day_delta(obs_for_ledger, 0, snap["day"])
                macro_rows = {}
                for name, spec in macros.items():
                    if name == "continue":
                        continue
                    reset_sessions()
                    macro_rows[name] = replay_macro(
                        snap["blob"], snap["sessions"], own_fn, opp_actions, HORIZON,
                        spec.get("params_by_layer") or {},
                    )
                rows.append({
                    "seed": seed,
                    "day": snap["day"],
                    "split": snap["split"],
                    "fork_ok": fork_ok,
                    "crash": ident["crash"] or episode["crash"],
                    "engine_delta": engine_delta,
                    "ledger_delta": led,
                    "ledger_rel_err": relative_err(led, engine_delta),
                    "macros": {
                        name: {"unsafe": rec["unsafe"], "crash": rec["crash"]}
                        for name, rec in macro_rows.items()
                    },
                })
    finally:
        reset_sessions()
        opp.close()
    n = max(1, len(rows))
    fork_fail = sum(1 for r in rows if not r["fork_ok"])
    errs = [r["ledger_rel_err"] for r in rows if r["ledger_rel_err"] is not None]
    mae = sum(errs) / max(1, len(errs)) if errs else None
    unsafe = 0
    macro_n = 0
    for r in rows:
        for rec in (r.get("macros") or {}).values():
            macro_n += 1
            if rec.get("unsafe"):
                unsafe += 1
    summary = {
        "experiment_id": "CAPITAL-FORWARD-EQUIV-001",
        "card": "CARD-ECON-01",
        "incumbent_commit": INCUMBENT_COMMIT,
        "split": split,
        "smoke": bool(args.smoke),
        "n_rows": len(rows),
        "fork_mismatch": fork_fail,
        "identity_pass": fork_fail == 0 and len(rows) > 0,
        "ledger_rel_mae": mae,
        "ledger_pass": mae is not None and mae <= LEDGER_REL_MAE_MAX,
        "macro_unsafe_rate": (unsafe / macro_n) if macro_n else None,
        "macro_pass": macro_n > 0 and unsafe == 0,
        "rows": rows,
    }
    os.makedirs(RESULTS, exist_ok=True)
    name = "summary_%s%s.json" % (split, "_smoke" if args.smoke else "")
    write_json(os.path.join(RESULTS, name), summary)
    write_json(os.path.join(RESULTS, "summary.json"), summary)
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_fork = sub.add_parser("fork")
    p_fork.add_argument("--seed", type=int, default=14000)
    p_fork.add_argument("--day", type=int, default=0)
    p_fork.add_argument("--steps", type=int, default=6)
    p_run = sub.add_parser("run")
    p_run.add_argument("--split", default="generator_development")
    p_run.add_argument("--smoke", action="store_true")
    p_run.add_argument("--unlock-holdout", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "fork":
        report = prove_fork(args.seed, steps_after=args.steps, sample_day=args.day)
        print(json.dumps(report, indent=2))
        raise SystemExit(0 if report.get("status") == "OK" else 1)
    summary = cmd_run(args)
    print(json.dumps({k: v for k, v in summary.items() if k != "rows"}, indent=2))
    ok = summary["identity_pass"]
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
