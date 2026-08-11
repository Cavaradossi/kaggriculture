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
import src.agent.scheduler_turn as scheduler  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from tests.fixtures.replay_opponents import replay_agent  # noqa: E402


def capped_agent(cap):
    def agent(obs, config):
        old_cap = planner.ANIMAL_MAX_EXTRA_LAND
        old_winner = planner._WINNER_CACHE
        old_routing = scheduler.ROUTING_MODE
        try:
            planner.ANIMAL_MAX_EXTRA_LAND = int(cap)
            # Force an upstream request above both treatments; otherwise cap=1
            # can silently equal cap=0 because of the cached online proxy.
            planner._WINNER_CACHE = 2
            scheduler.ROUTING_MODE = "legacy"
            return live_agent(obs, config)
        finally:
            planner.ANIMAL_MAX_EXTRA_LAND = old_cap
            planner._WINNER_CACHE = old_winner
            scheduler.ROUTING_MODE = old_routing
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


def _seat_metrics(env, seat):
    buy_land_orders = 0
    land_unlocks = []
    peak_plants = peak_structures = peak_animals = max_quadrants = 0
    previous_quadrants = 0
    for index, row in enumerate(env.steps):
        if not isinstance(row, list) or len(row) <= seat or not isinstance(row[seat], dict):
            continue
        item = row[seat]
        observation = item.get("observation") or {}
        farms = observation.get("farms") or []
        if len(farms) <= seat or not isinstance(farms[seat], dict):
            continue
        farm = farms[seat]
        quadrants = len(farm.get("unlocked_quadrants") or [])
        max_quadrants = max(max_quadrants, quadrants)
        if quadrants > previous_quadrants:
            land_unlocks.append({
                "step": index,
                "day": observation.get("day"),
                "hour": observation.get("hour"),
                "total_quadrants": quadrants,
            })
            previous_quadrants = quadrants
        plants = structures = animals = 0
        for tile_row in farm.get("tiles") or []:
            for tile in tile_row:
                if not isinstance(tile, dict):
                    continue
                if tile.get("kind") == "PLANT":
                    plants += 1
                elif tile.get("kind") in ("COOP", "PASTURE"):
                    structures += 1
                    animals += int(bool(tile.get("animal")))
        peak_plants = max(peak_plants, plants)
        peak_structures = max(peak_structures, structures)
        peak_animals = max(peak_animals, animals)
        action = item.get("action") or {}
        buy_land_orders += sum(
            isinstance(order, list) and bool(order) and order[0] == "BUY_LAND"
            for order in action.get("market", [])
        )
    return {
        "buy_land_orders": buy_land_orders,
        "land_unlocks": land_unlocks,
        "max_quadrants": max_quadrants,
        "peak_plants": peak_plants,
        "peak_structures": peak_structures,
        "peak_animals": peak_animals,
    }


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
                        **_seat_metrics(env, play_seat),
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
            "mean_max_quadrants": statistics.fmean(
                r["max_quadrants"] for r in items
            ),
            "mean_peak_plants": statistics.fmean(r["peak_plants"] for r in items),
            "mean_peak_animals": statistics.fmean(r["peak_animals"] for r in items),
            "mean_peak_structures": statistics.fmean(
                r["peak_structures"] for r in items
            ),
        }
    return summary


def summarize_by_opponent(rows):
    result = {}
    for opponent in sorted({row["opponent"] for row in rows}):
        result[opponent] = summarize([row for row in rows if row["opponent"] == opponent])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--caps", nargs="+", type=int, default=(0, 1))
    parser.add_argument("--seeds", nargs="+", type=int, default=tuple(range(10)))
    parser.add_argument("--opponents", nargs="+", default=("champion:1",))
    parser.add_argument("--output", default="src/agent/experiments/results/e5_land.json")
    args = parser.parse_args()
    rows = run(args.caps, args.seeds, args.opponents)
    report = {
        "schema_version": 1, "stage": "E5", "environment": "kaggriculture 1.32.6",
        "design": (
            f"paired caps {list(args.caps)} x seeds x player swap x "
            f"opponents {list(args.opponents)}"
        ),
        "caps": args.caps, "seeds": args.seeds, "opponents": args.opponents,
        "summary": summarize(rows), "summary_by_opponent": summarize_by_opponent(rows),
        "rows": rows,
    }
    selected = max(
        args.caps,
        key=lambda cap: report["summary"].get(str(cap), {}).get("mean_reward", float("-inf")),
    )
    baseline = min(args.caps)
    challenger = max(args.caps)
    baseline_summary = report["summary"][str(baseline)]
    challenger_summary = report["summary"][str(challenger)]
    report["decision"] = {
        "selected_cap": selected,
        "baseline_cap": baseline,
        "challenger_cap": challenger,
        "mean_reward_delta_challenger_minus_baseline": (
            challenger_summary["mean_reward"] - baseline_summary["mean_reward"]
        ),
        "mean_margin_delta_challenger_minus_baseline": (
            challenger_summary["mean_margin"] - baseline_summary["mean_margin"]
        ),
        "min_reward_delta_challenger_minus_baseline": (
            challenger_summary["min_reward"] - baseline_summary["min_reward"]
        ),
        "promotion_rule": "challenger mean reward and minimum reward must not regress",
        "promoted": (
            challenger_summary["mean_reward"] >= baseline_summary["mean_reward"]
            and challenger_summary["min_reward"] >= baseline_summary["min_reward"]
        ),
        "status": "paired-reactive-ab",
    }
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    main()
