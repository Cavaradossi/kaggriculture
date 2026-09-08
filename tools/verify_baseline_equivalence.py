"""Fixed-probe regression for the King naming migration, not a win-rate gate."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FIXTURES = ROOT / "tests/fixtures/submissions"


def load_namespace(path):
    namespace = {"__file__": str(path), "__name__": "isolated_baseline"}
    exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
    selected = [value for value in namespace.values() if callable(value)][-1]
    if selected.__name__ != "agent" or selected.__code__.co_argcount != 2:
        raise ValueError(f"invalid submitted entrypoint: {path}")
    return namespace


def semantic_state(value):
    if isinstance(value, dict):
        # Wall-clock accounting is not deterministic game state.
        return {k: semantic_state(v) for k, v in value.items()
                if k not in ("remainingOverageTime", "duration")}
    if isinstance(value, (list, tuple)):
        return [semantic_state(v) for v in value]
    return value


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    allow_nan=False).encode()).hexdigest()


def play(path, opponent_path, seed, seat):
    from kaggle_environments import make
    namespace = load_namespace(path)
    opponent = "pass" if opponent_path is None else load_namespace(opponent_path)["agent"]
    actions = []
    durations = []

    def candidate(observation, configuration):
        start = time.perf_counter()
        action = namespace["agent"](observation, configuration)
        durations.append(time.perf_counter() - start)
        actions.append(deepcopy(action))
        return action

    pair = [candidate, opponent] if seat == 0 else [opponent, candidate]
    env = make("kaggriculture", configuration={"seed": seed})
    env.run(pair)
    statuses = [row.status for row in env.state]
    if statuses != ["DONE", "DONE"] or len(env.steps) != 720:
        raise AssertionError((path, seed, seat, statuses, len(env.steps)))
    return {"actions": digest(actions), "states": digest(semantic_state(env.steps)),
            "rewards": [row.reward for row in env.state], "status": statuses,
            "calls": len(actions), "max_turn_seconds": max(durations),
            "total_action_seconds": sum(durations)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    from tools.engine_contract import verify_installed_engine
    report = {"kind": "action_preserving_regression", "engine": verify_installed_engine(),
              "candidate_sha256": hashlib.sha256((ROOT / "main.py").read_bytes()).hexdigest(),
              "seeds": list(range(8)), "rows": [],
              "excluded_runtime_fields": ["remainingOverageTime", "duration"]}
    original = FIXTURES / "king/main.py"
    for opponent_name in ("pass", "king", "tschinkel"):
        opponent_path = None if opponent_name == "pass" else FIXTURES / opponent_name / "main.py"
        for seed in range(8):
            for seat in (0, 1):
                before = play(original, opponent_path, seed, seat)
                after = play(ROOT / "main.py", opponent_path, seed, seat)
                keys = ("actions", "states", "rewards", "status", "calls")
                differences = [key for key in keys if before[key] != after[key]]
                row = {"opponent": opponent_name, "seed": seed, "seat": seat,
                       "before": before, "after": after, "differences": differences}
                report["rows"].append(row)
                args.out.parent.mkdir(parents=True, exist_ok=True)
                args.out.write_text(json.dumps(report, indent=2) + "\n")
                print(f"{opponent_name} seed={seed} seat={seat}: {differences or 'identical'}", flush=True)
                if differences:
                    raise AssertionError(row)
    report["decision"] = "PASS"
    args.out.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
