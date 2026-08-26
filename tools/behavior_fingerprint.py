#!/usr/bin/env python3
"""Fixed-probe behavior fingerprint covering both player seats."""

import argparse
import hashlib
import json
import os
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from tools.winrate_gate import IsolatedFileAgent  # noqa: E402


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _atomic_json(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    temporary = path + ".tmp-%s" % os.getpid()
    with open(temporary, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
    os.replace(temporary, path)


def _trace(agent_path, seed, seat, late_from, opponent_path=None):
    with IsolatedFileAgent(agent_path) as agent:
        env = make("kaggriculture", configuration={"seed": int(seed)})
        if opponent_path:
            with IsolatedFileAgent(opponent_path) as opponent:
                agents = [agent, opponent] if seat == 0 else [opponent, agent]
                env.run(agents)
        else:
            agents = [agent, "pass"] if seat == 0 else ["pass", agent]
            env.run(agents)
        actions = [
            step[seat].action
            for step in env.steps
            if step and getattr(step[seat], "action", None)
        ]
    return actions[late_from:] if len(actions) > late_from else actions


def fingerprint(agent_path, seed=18020, late_from=288, opponent_path=None):
    agent_path = os.path.abspath(agent_path)
    traces = {
        str(seat): _trace(agent_path, seed, seat, late_from, opponent_path)
        for seat in (0, 1)
    }
    payload = {
        "algorithm": "paired-seat-action-trace-sha256-v2",
        "seed": int(seed),
        "late_from": int(late_from),
        "opponent_main_sha256": _sha256(opponent_path) if opponent_path else None,
        "traces": traces,
    }
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    components = {
        seat: hashlib.sha256(
            json.dumps(trace, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        for seat, trace in traces.items()
    }
    return {
        "algorithm": payload["algorithm"],
        "agent_main_sha256": _sha256(agent_path),
        "fingerprint": hashlib.sha256(blob.encode("utf-8")).hexdigest(),
        "seed": int(seed),
        "late_from": int(late_from),
        "steps_by_seat": {seat: len(trace) for seat, trace in traces.items()},
        "component_sha256": components,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("agent")
    parser.add_argument("--compare-agent")
    parser.add_argument("--seed", type=int, default=18020)
    parser.add_argument("--late-from", type=int, default=288)
    parser.add_argument("--opponent")
    parser.add_argument("--out")
    args = parser.parse_args()
    primary = fingerprint(args.agent, args.seed, args.late_from, args.opponent)
    if args.compare_agent:
        control = fingerprint(
            args.compare_agent, args.seed, args.late_from, args.opponent
        )
        result = {
            "kind": "fixed_probe_behavior_equivalence",
            "equivalent": primary["fingerprint"] == control["fingerprint"],
            "primary": primary,
            "control": control,
        }
    else:
        result = primary
    if args.out:
        _atomic_json(args.out, result)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result.get("equivalent", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
