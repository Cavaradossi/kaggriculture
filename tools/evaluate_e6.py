"""Paired reward ablation for the E6 wheat-pressure consumer."""
import argparse
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402
from main import agent as live_agent  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
import src.agent.planner_day as planner  # noqa: E402
import src.agent.scheduler_turn as scheduler  # noqa: E402
from tests.fixtures.replay_opponents import replay_agent  # noqa: E402


def parse_config(spec):
    if spec == "off":
        return {"name": "off", "enabled": False, "threshold": 0, "shift": 0}
    threshold, shift = spec.split(":", 1)
    return {"name": spec, "enabled": True,
            "threshold": int(threshold), "shift": int(shift)}


def configured_agent(config):
    def agent(obs, env_config):
        old = (planner.E6_ENABLED, planner.E6_WHEAT_PRESSURE_THRESHOLD,
               planner.E6_WHEAT_TILE_SHIFT, planner.ANIMAL_MAX_EXTRA_LAND,
               planner._WINNER_CACHE, scheduler.ROUTING_MODE)
        try:
            planner.E6_ENABLED = config["enabled"]
            planner.E6_WHEAT_PRESSURE_THRESHOLD = config["threshold"]
            planner.E6_WHEAT_TILE_SHIFT = config["shift"]
            planner.ANIMAL_MAX_EXTRA_LAND = 1
            planner._WINNER_CACHE = 2
            scheduler.ROUTING_MODE = "legacy"
            return live_agent(obs, env_config)
        finally:
            (planner.E6_ENABLED, planner.E6_WHEAT_PRESSURE_THRESHOLD,
             planner.E6_WHEAT_TILE_SHIFT, planner.ANIMAL_MAX_EXTRA_LAND,
             planner._WINNER_CACHE, scheduler.ROUTING_MODE) = old
    return agent


def opponent(spec):
    if spec == "pass":
        return "pass"
    if spec.startswith("champion:"):
        return configured_agent(parse_config(spec.split(":", 1)[1]))
    if spec.startswith("replay:"):
        _, episode_id, seat = spec.split(":")
        return replay_agent(int(episode_id), int(seat))
    raise ValueError("unknown opponent %s" % spec)


def run(configs, seeds, opponents):
    set_run_mode(RunMode.LOCAL_DEV)
    rows = []
    for opponent_spec in opponents:
        for seed in seeds:
            for play_seat in (0, 1):
                for config in configs:
                    reset_sessions()
                    own = configured_agent(config)
                    other = opponent(opponent_spec)
                    agents = [own, other] if play_seat == 0 else [other, own]
                    env = make("kaggriculture", configuration={"seed": int(seed)})
                    env.run(agents)
                    other_seat = 1 - play_seat
                    rows.append({
                        "config": config["name"], "seed": int(seed),
                        "play_seat": play_seat, "opponent": opponent_spec,
                        "reward": env.state[play_seat].reward,
                        "opponent_reward": env.state[other_seat].reward,
                        "margin": env.state[play_seat].reward - env.state[other_seat].reward,
                        "status": env.state[play_seat].status,
                        "opponent_status": env.state[other_seat].status,
                    })
                    print(json.dumps(rows[-1], sort_keys=True), flush=True)
    return rows


def summary(rows):
    result = {}
    for name in sorted({row["config"] for row in rows}):
        items = [row for row in rows if row["config"] == name]
        result[name] = {
            "n": len(items),
            "mean_reward": statistics.fmean(row["reward"] for row in items),
            "median_reward": statistics.median(row["reward"] for row in items),
            "mean_margin": statistics.fmean(row["margin"] for row in items),
            "done_rate": sum(row["status"] == "DONE" for row in items) / len(items),
        }
    return result


def summary_by_opponent(rows):
    return {name: summary([row for row in rows if row["opponent"] == name])
            for name in sorted({row["opponent"] for row in rows})}


def paired_deltas(rows):
    keyed = {(row["seed"], row["play_seat"], row["opponent"], row["config"]): row
             for row in rows}
    result = {}
    for name in sorted({row["config"] for row in rows}):
        deltas = []
        if name == "off":
            continue
        for seed, seat, opponent_name, config_name in sorted(keyed):
            if config_name != name:
                continue
            treatment = keyed[(seed, seat, opponent_name, name)]
            control = keyed[(seed, seat, opponent_name, "off")]
            deltas.append({
                "seed": seed, "play_seat": seat, "opponent": opponent_name,
                "reward_delta": treatment["reward"] - control["reward"],
                "margin_delta": treatment["margin"] - control["margin"],
            })
        result[name] = {
            "n": len(deltas),
            "mean_reward_delta": statistics.fmean(d["reward_delta"] for d in deltas),
            "median_reward_delta": statistics.median(d["reward_delta"] for d in deltas),
            "mean_margin_delta": statistics.fmean(d["margin_delta"] for d in deltas),
            "min_reward_delta": min(d["reward_delta"] for d in deltas),
            "negative_reward_pairs": sum(d["reward_delta"] < 0 for d in deltas),
            "rows": deltas,
        }
    return result


def promotion_decision(report):
    paired = report["paired_deltas"]
    by_opponent = report["summary_by_opponent"]
    eligible = []
    rejected = {}
    for name, metrics in paired.items():
        reasons = []
        if report["summary"][name]["done_rate"] != 1.0:
            reasons.append("incomplete_episode")
        if metrics["min_reward_delta"] < 0:
            reasons.append("negative_paired_reward")
        for opponent_name, opponent_rows in by_opponent.items():
            baseline = opponent_rows["off"]
            treatment = opponent_rows[name]
            if treatment["mean_reward"] <= baseline["mean_reward"]:
                reasons.append("no_reward_uplift:" + opponent_name)
            if treatment["mean_margin"] < baseline["mean_margin"]:
                reasons.append("margin_regression:" + opponent_name)
        if reasons:
            rejected[name] = reasons
        else:
            eligible.append(name)
    selected = (max(eligible, key=lambda name: report["summary"][name]["mean_reward"])
                if eligible else "off")
    return {
        "selected": selected,
        "production_enabled": selected != "off",
        "status": "closed-ablation-production-off" if selected == "off"
                  else "closed-ablation-promoted",
        "gate": (
            "DONE=100%; positive mean reward against every opponent; no mean "
            "margin regression against any opponent; no negative paired reward."
        ),
        "rejected": rejected,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--configs", nargs="+", default=(
        "off", "6:3", "6:5", "12:3", "12:5", "12:8", "24:5",
    ))
    parser.add_argument("--seeds", nargs="+", type=int, default=tuple(range(5)))
    parser.add_argument("--opponents", nargs="+", default=(
        "champion:off", "replay:91600096:1",
    ))
    parser.add_argument("--output", default="src/agent/experiments/results/e6_consumer_ab.json")
    parser.add_argument("--rows-from", default=None,
                        help="reanalyze rows from an existing report without rerunning games")
    args = parser.parse_args()
    if args.rows_from:
        with open(args.rows_from, encoding="utf-8") as handle:
            rows = json.load(handle)["rows"]
        names = sorted({row["config"] for row in rows},
                       key=lambda name: (name != "off", name))
        configs = [parse_config(name) for name in names]
        seeds = sorted({row["seed"] for row in rows})
        opponents = sorted({row["opponent"] for row in rows})
    else:
        configs = [parse_config(spec) for spec in args.configs]
        seeds = list(args.seeds)
        opponents = list(args.opponents)
        rows = run(configs, seeds, opponents)
    report = {
        "schema_version": 1, "environment": "kaggriculture 1.32.6",
        "design": "paired config x seed x player swap x fixed opponent",
        "configs": configs, "seeds": seeds, "opponents": opponents,
        "summary": summary(rows), "summary_by_opponent": summary_by_opponent(rows),
        "rows": rows,
    }
    baseline = report["summary"]["off"]
    deltas = {}
    for name, row in report["summary"].items():
        deltas[name] = {
            "mean_reward_delta_vs_off": row["mean_reward"] - baseline["mean_reward"],
            "mean_margin_delta_vs_off": row["mean_margin"] - baseline["mean_margin"],
        }
    report["deltas_vs_off"] = deltas
    report["paired_deltas"] = paired_deltas(rows)
    report["decision"] = promotion_decision(report)
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
