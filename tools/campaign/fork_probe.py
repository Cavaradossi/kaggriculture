"""Prove kaggriculture env deepcopy/pickle, else deterministic prefix-replay fork.

Identity contract: after a day-boundary fork, an unmodified policy must emit
the same actions as the original trajectory, turn by turn.
"""
import copy
import json
import os
import pickle
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make

from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import agent as live_agent, reset_sessions

TURNS_PER_DAY = 24
FORK_DAY = 2
FORK_STEP = FORK_DAY * TURNS_PER_DAY
CONTINUE_DAYS = 2
CONTINUE_STEPS = CONTINUE_DAYS * TURNS_PER_DAY
SEED = 1
PASS = {"farmer": ["PASS"], "hands": [], "market": []}


def _make(seed):
    env = make("kaggriculture", configuration={"seed": seed})
    if getattr(env, "state", None) is None:
        env.reset()
    return env


def _safe_deepcopy(obj):
    try:
        return copy.deepcopy(obj), None
    except Exception as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)


def _safe_pickle(obj):
    try:
        blob = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)
        return pickle.loads(blob), None, len(blob)
    except Exception as exc:
        return None, "%s: %s" % (type(exc).__name__, exc), 0


def _record_episode(seed, steps, agent0, agent1="pass"):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = _make(seed)
    log = []
    for step in range(steps):
        obs0 = env.state[0].observation
        conf = env.configuration
        a0 = agent0(obs0, conf)
        a1 = PASS if agent1 == "pass" else agent1(env.state[1].observation, conf)
        log.append({"step": step, "a0": a0, "a1": a1,
                    "hour": int(obs0.get("hour", step % TURNS_PER_DAY)),
                    "day": int(obs0.get("day", step // TURNS_PER_DAY))})
        env.step([a0, a1])
        if env.done:
            break
    return env, log


def _actions_equal(a, b):
    return json.dumps(a, sort_keys=True, default=str) == json.dumps(
        b, sort_keys=True, default=str)


def _prefix_replay_identity(seed, fork_step, continue_steps, original_log):
    """Replay recorded actions into a fresh env, then continue with live policy.

    During the prefix the live policy is also fed every observation so its
    session (plan cache, opponent tracker) matches the original trajectory.
    The env is stepped with the *recorded* actions to keep the world identical
    even if a transient mismatch occurs (which would fail the identity check).
    """
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = _make(seed)
    mismatches = []
    for step in range(fork_step):
        obs0 = env.state[0].observation
        conf = env.configuration
        predicted = live_agent(obs0, conf)
        recorded = original_log[step]["a0"]
        if not _actions_equal(predicted, recorded):
            mismatches.append({"phase": "prefix", "step": step})
        env.step([original_log[step]["a0"], original_log[step]["a1"]])
        if env.done:
            break
    continued = []
    for step in range(fork_step, fork_step + continue_steps):
        if env.done or step >= len(original_log):
            break
        obs0 = env.state[0].observation
        conf = env.configuration
        predicted = live_agent(obs0, conf)
        recorded = original_log[step]["a0"]
        match = _actions_equal(predicted, recorded)
        continued.append({"step": step, "match": match})
        if not match:
            mismatches.append({"phase": "continue", "step": step})
        env.step([original_log[step]["a0"], original_log[step]["a1"]])
    return {
        "prefix_mismatches": sum(1 for m in mismatches if m["phase"] == "prefix"),
        "continue_mismatches": sum(1 for m in mismatches if m["phase"] == "continue"),
        "continue_compared": len(continued),
        "identity_ok": not mismatches,
        "mismatches": mismatches[:12],
    }


def _deepcopy_identity(seed, fork_step, continue_steps, original_log):
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = _make(seed)
    for step in range(fork_step):
        obs0 = env.state[0].observation
        conf = env.configuration
        a0 = live_agent(obs0, conf)
        env.step([a0, original_log[step]["a1"]])
        if env.done:
            return {"ok": False, "error": "env done before fork"}
    cloned, err = _safe_deepcopy(env)
    if err:
        return {"ok": False, "error": err, "continue_compared": 0}
    mismatches = []
    compared = 0
    for step in range(fork_step, fork_step + continue_steps):
        if cloned.done or step >= len(original_log):
            break
        obs0 = cloned.state[0].observation
        conf = cloned.configuration
        predicted = live_agent(obs0, conf)
        recorded = original_log[step]["a0"]
        compared += 1
        if not _actions_equal(predicted, recorded):
            mismatches.append(step)
        cloned.step([original_log[step]["a0"], original_log[step]["a1"]])
    return {
        "ok": not mismatches and compared > 0,
        "error": None,
        "continue_compared": compared,
        "continue_mismatches": len(mismatches),
        "mismatch_steps": mismatches[:12],
    }


def run_probe():
    set_run_mode(RunMode.LOCAL_DEV)
    total_steps = FORK_STEP + CONTINUE_STEPS
    env, log = _record_episode(SEED, total_steps, live_agent, "pass")
    fork_obs = log[FORK_STEP] if len(log) > FORK_STEP else None

    deepcopy_obj, deepcopy_err = _safe_deepcopy(env)
    pickled, pickle_err, pickle_bytes = _safe_pickle(env)

    prefix = _prefix_replay_identity(SEED, FORK_STEP, CONTINUE_STEPS, log)
    deepcopy_id = None
    pickle_roundtrip_ok = pickled is not None
    try:
        deepcopy_id = _deepcopy_identity(SEED, FORK_STEP, CONTINUE_STEPS, log)
    except Exception:
        deepcopy_id = {"ok": False, "error": traceback.format_exc(),
                       "continue_compared": 0}

    method = "deepcopy" if deepcopy_err is None and deepcopy_id and deepcopy_id.get("ok") else None
    if method is None and prefix["identity_ok"]:
        method = "prefix_replay"
    elif method is None:
        method = "prefix_replay_unverified"

    return {
        "seed": SEED,
        "fork_day": FORK_DAY,
        "fork_step": FORK_STEP,
        "continue_steps": CONTINUE_STEPS,
        "recorded_steps": len(log),
        "fork_hour": None if fork_obs is None else fork_obs["hour"],
        "deepcopy": {"ok": deepcopy_err is None, "error": deepcopy_err},
        "pickle": {"ok": pickle_roundtrip_ok, "error": pickle_err,
                   "bytes": pickle_bytes},
        "deepcopy_identity": deepcopy_id,
        "prefix_replay_identity": prefix,
        "fork_method": method,
        "identity_ok": bool(
            (deepcopy_id and deepcopy_id.get("ok")) or prefix["identity_ok"]
        ),
    }


def main():
    out_dir = os.path.join(
        ROOT, "src", "agent", "experiments", "results", "windows_scaling_campaign"
    )
    os.makedirs(out_dir, exist_ok=True)
    result = run_probe()
    path = os.path.join(out_dir, "fork_probe.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=2)
        fh.write("\n")
    print(json.dumps({k: result[k] for k in (
        "fork_method", "identity_ok", "deepcopy", "pickle"
    )}, indent=2))
    print("wrote", path)
    return 0 if result["identity_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
