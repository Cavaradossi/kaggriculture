"""Paired live reward A/B for constrained greedy vs Hungarian routing."""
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
from src.agent.policy import agent as live_agent  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from src.agent.strategy import temporary_overrides  # noqa: E402
from tests.fixtures.replay_opponents import replay_agent  # noqa: E402


def routed_agent(mode, latencies=None):
    def agent(obs, config):
        started = time.perf_counter_ns()
        with temporary_overrides(routing=mode):
            action = live_agent(obs, config)
        if latencies is not None:
            latencies.append((time.perf_counter_ns() - started) / 1_000_000)
        return action
    return agent


def opponent(spec):
    if spec == "pass":
        return "pass"
    if spec.startswith("champion:"):
        return routed_agent(spec.split(":", 1)[1])
    if spec.startswith("replay:"):
        _, episode_id, seat = spec.split(":")
        return replay_agent(int(episode_id), int(seat))
    raise ValueError("unknown opponent %s" % spec)


def percentile(values, q):
    values = sorted(values)
    if not values:
        return 0.0
    return values[min(len(values) - 1, int(q * len(values)))]


def run(modes, seeds, opponents):
    set_run_mode(RunMode.LOCAL_DEV)
    rows = []
    for opponent_spec in opponents:
        for seed in seeds:
            for play_seat in (0, 1):
                for mode in modes:
                    reset_sessions()
                    latencies = []
                    own = routed_agent(mode, latencies)
                    other = opponent(opponent_spec)
                    agents = [own, other] if play_seat == 0 else [other, own]
                    env = make("kaggriculture", configuration={"seed": int(seed)})
                    env.run(agents)
                    other_seat = 1 - play_seat
                    rows.append({
                        "mode": mode, "seed": int(seed), "play_seat": play_seat,
                        "opponent": opponent_spec,
                        "reward": env.state[play_seat].reward,
                        "opponent_reward": env.state[other_seat].reward,
                        "margin": env.state[play_seat].reward - env.state[other_seat].reward,
                        "status": env.state[play_seat].status,
                        "opponent_status": env.state[other_seat].status,
                        "p99_agent_ms": percentile(latencies, 0.99),
                        "max_agent_ms": max(latencies, default=0.0),
                    })
                    print(json.dumps(rows[-1], sort_keys=True), flush=True)
    return rows


def summarize(rows):
    summary = {}
    for mode in sorted({row["mode"] for row in rows}):
        items = [row for row in rows if row["mode"] == mode]
        summary[mode] = {
            "n": len(items),
            "mean_reward": statistics.fmean(row["reward"] for row in items),
            "median_reward": statistics.median(row["reward"] for row in items),
            "mean_margin": statistics.fmean(row["margin"] for row in items),
            "done_rate": sum(row["status"] == "DONE" for row in items) / len(items),
            "p99_episode_agent_ms": percentile([row["p99_agent_ms"] for row in items], 0.99),
            "max_agent_ms": max(row["max_agent_ms"] for row in items),
        }
    return summary


def paired(rows, control="greedy", treatment="hungarian"):
    keyed = {(row["seed"], row["play_seat"], row["opponent"], row["mode"]): row
             for row in rows}
    deltas = []
    for seed, seat, opponent_spec, mode in sorted(keyed):
        if mode != treatment:
            continue
        treatment_row = keyed[(seed, seat, opponent_spec, treatment)]
        control_row = keyed[(seed, seat, opponent_spec, control)]
        deltas.append({
            "seed": seed, "play_seat": seat, "opponent": opponent_spec,
            "reward_delta": treatment_row["reward"] - control_row["reward"],
            "margin_delta": treatment_row["margin"] - control_row["margin"],
        })
    return {
        "n": len(deltas),
        "mean_reward_delta": statistics.fmean(row["reward_delta"] for row in deltas),
        "median_reward_delta": statistics.median(row["reward_delta"] for row in deltas),
        "mean_margin_delta": statistics.fmean(row["margin_delta"] for row in deltas),
        "reward_win_rate": sum(row["reward_delta"] > 0 for row in deltas) / len(deltas),
        "reward_tie_rate": sum(row["reward_delta"] == 0 for row in deltas) / len(deltas),
        "deltas": deltas,
    }


def promotion_decision(report, control, treatment):
    metrics = report["paired"]
    treatment_latency = report["summary"][treatment]["max_agent_ms"]
    gate = {
        "positive_mean_reward": metrics["mean_reward_delta"] > 0,
        "nonnegative_median_reward": metrics["median_reward_delta"] >= 0,
        "nonnegative_mean_margin": metrics["mean_margin_delta"] >= 0,
        "reward_win_rate_at_least_half": metrics["reward_win_rate"] >= 0.5,
        "max_agent_ms_below_300": treatment_latency < 300.0,
    }
    promoted = all(gate.values())
    return {
        "control": control, "treatment": treatment,
        "selected_within_ab": treatment if promoted else control,
        "treatment_promoted": promoted,
        "production_default": "legacy",
        "gate": gate,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modes", nargs="+", default=("greedy", "hungarian"))
    parser.add_argument("--seeds", nargs="+", type=int, default=tuple(range(5)))
    parser.add_argument("--opponents", nargs="+", default=(
        "pass", "champion:greedy", "replay:91600096:1",
    ))
    parser.add_argument("--output", default="src/agent/experiments/results/routing_live_ab.json")
    parser.add_argument("--control", default="greedy")
    parser.add_argument("--treatment", default="hungarian")
    parser.add_argument("--rows-from", default=None,
                        help="reanalyze rows from an existing report without rerunning games")
    args = parser.parse_args()
    if args.rows_from:
        with open(args.rows_from, encoding="utf-8") as handle:
            existing = json.load(handle)
        rows = existing["rows"]
        modes = existing["modes"]
        seeds = existing["seeds"]
        opponents = existing["opponents"]
    else:
        modes = list(args.modes)
        seeds = list(args.seeds)
        opponents = list(args.opponents)
        rows = run(modes, seeds, opponents)
    report = {
        "schema_version": 1,
        "environment": "kaggriculture 1.32.6",
        "design": "paired mode x seed x player swap x fixed opponent",
        "constraint_model": "live tasks plus per-unit private backpack compatibility",
        "modes": modes, "seeds": seeds, "opponents": opponents,
        "summary": summarize(rows),
        "paired": paired(rows, args.control, args.treatment), "rows": rows,
    }
    report["decision"] = promotion_decision(report, args.control, args.treatment)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
