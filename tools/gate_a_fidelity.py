#!/usr/bin/env python3
"""Gate A: Windows 1.32.6 must reproduce the macOS seed0 vs-PASS episode.

Oracle in-repo: HEALTHY_SEED0_REWARD = 128672.0 (tests/t6_stress/test_degrade.py,
written and pinned on macOS) plus kaggriculture.py SHA-256 in capability.py /
tools/pin_env.json. This is not a revival of param_search.py / herd_sweep.py.

Usage:
  .venv\\Scripts\\python.exe tools/gate_a_fidelity.py
"""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault("PYTHONHASHSEED", "0")

HEALTHY_SEED0_REWARD = 128672.0
PINNED_ENGINE_SHA = (
    "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
)


def _engine_info():
    import kaggle_environments as ke
    from src.agent.capability import ENV_VERSION, SOURCE_HASH

    path = os.path.join(os.path.dirname(ke.__file__), "envs", "kaggriculture",
                        "kaggriculture.py")
    digest = None
    if os.path.exists(path):
        with open(path, "rb") as fh:
            digest = hashlib.sha256(fh.read()).hexdigest()
    return {
        "kaggle_environments_version": getattr(
            ke, "__version__", None) or importlib.metadata.version(
                "kaggle-environments"),
        "capability_env_version": ENV_VERSION,
        "engine_path": path,
        "engine_sha256": digest,
        "pinned_sha256": PINNED_ENGINE_SHA,
        "capability_source_hash": SOURCE_HASH,
        "engine_sha_match": digest == PINNED_ENGINE_SHA,
        "version_match": (
            (getattr(ke, "__version__", None)
             or importlib.metadata.version("kaggle-environments")) == "1.32.6"
        ),
    }


def _step_action(step, seat=0):
    row = step[seat] if isinstance(step, (list, tuple)) else step
    if isinstance(row, dict):
        return row.get("action")
    return getattr(row, "action", None)


def _action_seq(env, seat=0):
    return [_step_action(s, seat) for s in env.steps]


def _farmer_verbs(seq):
    out = []
    for action in seq:
        farmer = None
        if isinstance(action, dict):
            farmer = action.get("farmer")
        if isinstance(farmer, list) and farmer:
            out.append(str(farmer[0]))
        else:
            out.append("NONE")
    return out


def _sha(obj):
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      default=str).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _match_frac(a, b):
    n = max(len(a), len(b), 1)
    same = sum(1 for i in range(min(len(a), len(b))) if a[i] == b[i])
    same -= abs(len(a) - len(b))
    return max(0.0, same) / n, same, n


def _run_seed0(overrides=None):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent import strategy as STRAT
    from src.agent import policy as main

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": 0})
    if overrides:
        with STRAT.temporary_overrides(**overrides):
            env.run([main.agent, "pass"])
    else:
        env.run([main.agent, "pass"])
    seq = _action_seq(env, 0)
    return {
        "reward": float(env.state[0].reward or 0.0),
        "opp_reward": float(env.state[1].reward or 0.0),
        "status": [s.status for s in env.state],
        "n_steps": len(env.steps),
        "action_sha256": _sha(seq),
        "farmer_verbs": _farmer_verbs(seq),
        "seq": seq,
    }


def main():
    os.chdir(ROOT)
    engine = _engine_info()
    a = _run_seed0()
    b = _run_seed0()
    knobs_off = _run_seed0({
        "layers": {"behavioral_search": True},
        "params_by_layer": {"behavioral_search": {
            "open_care": False,
            "early_wheat_procure": False,
            "large_herd_rebalance": False,
        }},
    })
    match_frac, n_same, n_steps = _match_frac(a["seq"], b["seq"])
    verb_frac, verb_same, verb_n = _match_frac(a["farmer_verbs"],
                                               b["farmer_verbs"])
    reward_ok = (a["reward"] == HEALTHY_SEED0_REWARD
                 and b["reward"] == HEALTHY_SEED0_REWARD)
    knobs_off_ok = knobs_off["reward"] == HEALTHY_SEED0_REWARD
    default_unchanged = (
        a["action_sha256"] == knobs_off["action_sha256"]
        and knobs_off_ok
    )
    # Mac action dump is not in the repo. Cross-platform oracle is the pinned
    # reward + engine hash. Two Windows runs must be 100% identical.
    action_ok = match_frac >= 0.999
    gate_a = bool(
        engine["version_match"] and engine["engine_sha_match"]
        and reward_ok and action_ok and knobs_off_ok and default_unchanged
        and a["status"] == ["DONE", "DONE"]
    )
    payload = {
        "gate": "A",
        "platform": sys.platform,
        "python": sys.version.split()[0],
        "engine": engine,
        "healthy_seed0_reward": HEALTHY_SEED0_REWARD,
        "run_a": {
            "reward": a["reward"],
            "opp_reward": a["opp_reward"],
            "status": a["status"],
            "n_steps": a["n_steps"],
            "action_sha256": a["action_sha256"],
        },
        "run_b": {
            "reward": b["reward"],
            "n_steps": b["n_steps"],
            "action_sha256": b["action_sha256"],
        },
        "two_run_action_match_frac": round(match_frac, 6),
        "two_run_action_same_steps": n_same,
        "two_run_action_n_steps": n_steps,
        "two_run_farmer_verb_match_frac": round(verb_frac, 6),
        "farmer_verbs": a["farmer_verbs"],
        "layer_on_knobs_off_reward": knobs_off["reward"],
        "layer_on_knobs_off_action_sha256": knobs_off["action_sha256"],
        "default_path_unchanged": default_unchanged,
        "reward_matches_macos_oracle": reward_ok,
        "macos_action_dump_in_repo": False,
        "action_vs_macos_note": (
            "No macOS seed0 action dump is tracked. Gate A uses the macOS "
            "reward oracle 128672.0 plus engine SHA-256 fb9215c5…ba2bcf, and "
            "requires two Windows runs to match >=99.9% actions."
        ),
        "verdict": "PASS" if gate_a else "FAIL",
    }
    out = os.path.join(ROOT, "replay_catalog", "references",
                       "gate_a_fidelity.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    print("engine", engine["kaggle_environments_version"],
          "sha_match", engine["engine_sha_match"])
    print("reward", a["reward"], "oracle", HEALTHY_SEED0_REWARD,
          "match", reward_ok)
    print("two-run action match", f"{match_frac:.6f}",
          f"{n_same}/{n_steps}")
    print("knobs-off reward", knobs_off["reward"],
          "default_unchanged", default_unchanged)
    print("GATE A", payload["verdict"])
    print("wrote", out)
    return 0 if gate_a else 1


if __name__ == "__main__":
    raise SystemExit(main())
