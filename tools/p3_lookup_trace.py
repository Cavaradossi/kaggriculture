#!/usr/bin/env python3
"""Action-trace equivalence: frozen tools lookup vs packaged src lookup.

Uses already-consumed confirm seeds. Does not read holdout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.reverify_survivor import _parse_seeds  # noqa: E402

RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
)


def _obs(env, seat):
    from tools.obs_codec import encode_observation
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def _hash_obj(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, default=str).encode()
    ).hexdigest()


def trace_pair(seed, steps=None):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import agent as prod, reset_sessions
    from src.agent import overlay_lookup as packaged
    from src.agent import strategy as st
    from tools.overlay_distill_agent import OverlayDistillAgent
    from tools.engine_day_teacher import pass_agent
    from tools.overlay_distill import lookup_option as tools_lookup
    from tools.engine_day_teacher import features_from_obs, overlay_market, MACROS
    from tools.overlay_distill_agent import _load_table, TABLE_PATH

    set_run_mode(RunMode.LOCAL_DEV)
    tools_agent = OverlayDistillAgent()
    tools_agent.reset_episode()
    packaged.reset_overlay_state()
    reset_sessions()
    env_t = make("kaggriculture", configuration={"seed": int(seed)})
    env_p = make("kaggriculture", configuration={"seed": int(seed)})
    hasher_t = hashlib.sha256()
    hasher_p = hashlib.sha256()
    n = 0
    mismatches = []
    payload = _load_table(TABLE_PATH)
    max_steps = 720 if steps is None else int(steps)
    with st.temporary_overrides(layers={"overlay_lookup": True}):
        for _ in range(max_steps):
            ot = _obs(env_t, 0)
            op = _obs(env_p, 0)
            at = tools_agent(ot, {})
            ap = prod(op, {})
            hasher_t.update(json.dumps(at, sort_keys=True, default=str).encode())
            hasher_p.update(json.dumps(ap, sort_keys=True, default=str).encode())
            feat = features_from_obs(ot)
            tools_opt = tools_lookup(payload.get("table") or {}, feat)
            pkg_opt = packaged.option_from_obs(op)
            if tools_opt.get("id") != pkg_opt.get("id"):
                mismatches.append({
                    "seed": int(seed), "step": n, "kind": "option",
                    "tools": tools_opt.get("id"), "packaged": pkg_opt.get("id"),
                })
            if at != ap:
                mismatches.append({
                    "seed": int(seed), "step": n, "kind": "action",
                    "tools": at, "packaged": ap,
                })
            env_t.step([at, pass_agent(_obs(env_t, 1), {})])
            env_p.step([ap, pass_agent(_obs(env_p, 1), {})])
            n += 1
            if getattr(env_t, "done", False) or getattr(env_p, "done", False):
                break
    return {
        "seed": int(seed),
        "steps": n,
        "tools_action_hash": hasher_t.hexdigest(),
        "packaged_action_hash": hasher_p.hexdigest(),
        "equal": hasher_t.hexdigest() == hasher_p.hexdigest() and not mismatches,
        "n_mismatches": len(mismatches),
        "mismatches": mismatches[:8],
        "table_hash_tools": hashlib.sha256(open(TABLE_PATH, "rb").read()).hexdigest(),
        "table_hash_packaged": packaged.table_hash(),
        "macros": [m["id"] for m in MACROS],
        "fallback": "prod",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1070-1077")
    ap.add_argument("--steps", type=int, default=None)
    ap.add_argument("--out", default=os.path.join(
        RESULTS, "phase3_confirm_port_equivalence.json",
    ))
    args = ap.parse_args()
    seeds = _parse_seeds(args.seeds)
    rows = [trace_pair(s, steps=args.steps) for s in seeds]
    ok = all(r["equal"] and r["table_hash_tools"] == r["table_hash_packaged"]
             for r in rows)
    payload = {
        "experiment_id": "CHAMP-P3-CONFIRM",
        "verdict": "PORT_EQUIVALENT" if ok else "PORT_DIVERGED",
        "n_seeds": len(seeds),
        "rows": rows,
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    print("wrote %s verdict=%s" % (args.out, payload["verdict"]))
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main() or 0)
