"""Paired official-environment ablation for the E5 land cap."""
import argparse
import json
import os
import statistics
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as live_agent  # noqa: E402
import src.agent.planner_day as planner  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tests.fixtures.replay_opponents import replay_agent  # noqa: E402


def capped_agent(cap):
    def agent(obs, config):
        planner.ANIMAL_MAX_EXTRA_LAND = int(cap)
        # The production proxy is the promoted cap=1 winner. Experiments must
        # force a two-land upstream request or cap=2 would silently equal cap=1.
        planner._WINNER_CACHE = 2
        return live_agent(obs, config)
    return agent


def _opponent(spec):
    if spec == "pass":
        return "pass"
    if spec.startswith("champion:"):
        return capped_agent(int(spec.split(":", 1)[1]))
    if spec.startswith("replay:"):
        _, episode_id, seat = spec.split(":")
        return replay_agent(int(episode_id), int(seat))
    raise ValueError(f"unknown opponent {spec}")


def run(caps, seeds, opponents):
    set_run_mode(RunMode.LOCAL_DEV)
    rows = []
    for opponent_spec in opponents:
        for seed in seeds:
            for play_seat in (0, 1):
                for cap in caps:
                    reset_sessions()
                    planner._WINNER_CACHE = None
                    own = capped_agent(cap)
                    other = _opponent(opponent_spec)
                    agents = [own, other] if play_seat == 0 else [other, own]
                    started = time.perf_counter()
                    env = make("kaggriculture", configuration={"seed": int(seed)})
                    env.run(agents)
                    elapsed = time.perf_counter() - started
                    opponent_seat = 1 - play_seat
                    row = {
                        "cap": int(cap), "seed": int(seed),
                        "play_seat": play_seat, "opponent": opponent_spec,
                        "reward": env.state[play_seat].reward,
                        "opponent_reward": env.state[opponent_seat].reward,
                        "margin": env.state[play_seat].reward - env.state[opponent_seat].reward,
                        "status": env.state[play_seat].status,
                        "opponent_status": env.state[opponent_seat].status,
                        "elapsed_s": round(elapsed, 6),
                    }
                    rows.append(row)
                    print(json.dumps(row, sort_keys=True), flush=True)
    return rows


def summarize(rows):
    groups = {}
    for row in rows:
        groups.setdefault(row["cap"], []).append(row)
    summary = {}
    for cap, items in sorted(groups.items()):
        rewards = [r["reward"] for r in items]
        margins = [r["margin"] for r in items]
        summary[str(cap)] = {
            "n": len(items), "mean_reward": statistics.fmean(rewards),
            "median_reward": statistics.median(rewards), "min_reward": min(rewards),
            "mean_margin": statistics.fmean(margins),
            "median_margin": statistics.median(margins),
            "done_rate": sum(r["status"] == "DONE" for r in items) / len(items),
            "mean_elapsed_s": statistics.fmean(r["elapsed_s"] for r in items),
        }
    return summary


def summarize_by_opponent(rows):
    result = {}
    for opponent in sorted({row["opponent"] for row in rows}):
        result[opponent] = summarize([row for row in rows if row["opponent"] == opponent])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--caps", nargs="+", type=int, default=(0, 1, 2))
    parser.add_argument("--seeds", nargs="+", type=int, default=(0, 1, 2))
    parser.add_argument("--opponents", nargs="+", default=(
        "pass", "champion:1", "replay:91537595:0",
        "replay:91542164:0", "replay:91600096:1",
    ))
    parser.add_argument("--output", default="src/agent/experiments/results/e5_land.json")
    args = parser.parse_args()
    rows = run(args.caps, args.seeds, args.opponents)
    report = {
        "schema_version": 1, "stage": "E5", "environment": "kaggriculture 1.32.6",
        "design": "paired caps x seeds x player swap x opponent pool",
        "caps": args.caps, "seeds": args.seeds, "opponents": args.opponents,
        "summary": summarize(rows), "summary_by_opponent": summarize_by_opponent(rows),
        "rows": rows,
    }
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
