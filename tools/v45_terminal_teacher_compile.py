#!/usr/bin/env python3
"""Run fixed-opponent terminal counterfactuals for V45 loss windows."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import traceback
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402


V45_SOURCE = (
    ".research/open_source/extracted_agents/"
    "ahmedberatozer__kaggriculture-v45-first-turn-wheat-round-trip/"
    "capture-005md3jm/main.py"
)
VARIANTS = (
    "source",
    "production_extra_sell2",
    "no_late_buys",
    "sell_only_late_market",
)
LATE_START_STEP = 27 * 24
PRODUCTION_START_STEP = 18 * 24
PRODUCTION_END_STEP = 27 * 24
SELL_PRIORITY = ("TOMATO", "CARROT", "STRAWBERRY", "MELON", "MILK", "WOOL", "EGG", "FERTILIZER", "WHEAT")
RESERVES = {"WHEAT": 24, "FERTILIZER": 4}


class FixedReplayOpponent:
    def __init__(self, replay, seat):
        self.replay = replay
        self.seat = seat
        self.failure = None

    def __call__(self, observation, configuration):
        step = int((observation or {}).get("step", 0) or 0)
        try:
            row = self.replay["steps"][step][self.seat]
            action = row.get("action") or {}
        except BaseException as exc:
            self.failure = repr(exc)
            return {"farmer": ["PASS"], "hands": [], "market": []}
        return deepcopy(action)


def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def existing_sells(market):
    result = {}
    for order in market:
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            result[order[1]] = result.get(order[1], 0) + safe_int(order[2])
    return result


def extra_production_sells(action, observation, max_orders=2):
    market = list(action.get("market") or [])
    free_slots = max(0, 10 - len(market))
    if free_slots <= 0:
        return []
    private = observation.get("private") if isinstance(observation, dict) else {}
    shed = private.get("shed") if isinstance(private, dict) else {}
    prices = ((observation.get("market") or {}).get("prices") or {}) if isinstance(observation, dict) else {}
    already = existing_sells(market)
    ranked = sorted(
        SELL_PRIORITY,
        key=lambda item: (safe_int(prices.get(item)), -SELL_PRIORITY.index(item)),
        reverse=True,
    )
    orders = []
    for item in ranked:
        available = safe_int(shed.get(item)) - safe_int(already.get(item)) - safe_int(RESERVES.get(item))
        if available <= 0:
            continue
        orders.append(["SELL", item, min(available, 8)])
        if len(orders) >= min(max_orders, free_slots):
            break
    return orders


def transform_action(action, step, variant, observation=None):
    result = deepcopy(action if isinstance(action, dict) else {})
    if variant == "source":
        return result, False
    market = list(result.get("market") or [])
    if variant == "production_extra_sell2":
        if not (PRODUCTION_START_STEP <= step < PRODUCTION_END_STEP):
            return result, False
        extra = extra_production_sells(result, observation or {}, max_orders=2)
        if not extra:
            return result, False
        result["market"] = market + extra
        return result, True
    if step < LATE_START_STEP:
        return result, False
    if variant == "no_late_buys":
        kept = [
            order for order in market
            if not (order and order[0] in {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "HIRE"})
        ]
    elif variant == "sell_only_late_market":
        kept = [order for order in market if order and order[0] == "SELL"]
    else:
        raise ValueError(f"unknown variant {variant}")
    if kept == market:
        return result, False
    result["market"] = kept
    return result, True


class VariantAgent:
    def __init__(self, inner, variant):
        self.inner = inner
        self.variant = variant
        self.changed_steps = []
        self.failure = None

    def __call__(self, observation, configuration):
        try:
            step = int((observation or {}).get("step", 0) or 0)
            action = self.inner(observation, configuration)
            action, changed = transform_action(action, step, self.variant, observation)
            if changed:
                self.changed_steps.append(step)
            return action
        except BaseException as exc:
            self.failure = repr(exc)
            return {"farmer": ["PASS"], "hands": [], "market": []}


def rewards(env):
    return [float(row.reward or 0.0) for row in env.state]


def statuses(env):
    return [str(row.status) for row in env.state]


def replay_seed(replay):
    value = (replay.get("info") or {}).get("seed")
    if value is None:
        raise ValueError("replay has no info.seed")
    return int(value)


def raw_path(raw_root, raw_path_value):
    path = Path(raw_root) / raw_path_value
    if path.exists():
        return path
    gz_path = Path(f"{path}.gz")
    if gz_path.exists():
        return gz_path
    raise FileNotFoundError(path)


def run_one(agent_path, replay, our_seat, variant):
    from kaggle_environments import make

    opponent_seat = 1 - int(our_seat)
    with IsolatedFileAgent(agent_path, startup_timeout=120, action_timeout=120) as parent:
        candidate = VariantAgent(parent, variant)
        observed = ObservedAgent(candidate)
        opponent = FixedReplayOpponent(replay, opponent_seat)
        pair = [observed, opponent] if our_seat == 0 else [opponent, observed]
        env = make("kaggriculture", configuration={"seed": replay_seed(replay)})
        env.run(pair)
    game_rewards = rewards(env)
    return {
        "variant": variant,
        "reward": game_rewards[our_seat],
        "opponent_reward": game_rewards[opponent_seat],
        "status": statuses(env),
        "changed_steps": candidate.changed_steps,
        "candidate_failure": candidate.failure or observed.failure,
        "opponent_failure": opponent.failure,
    }


def choose_losses(loss_doc, min_match, limit):
    chosen = [
        row for row in loss_doc.get("losses", [])
        if (row.get("action_match_rate") or 0.0) >= min_match
    ]
    chosen.sort(key=lambda row: (row.get("margin", 0.0), -row.get("action_match_rate", 0.0)))
    return chosen[:limit]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--loss-windows", default="src/agent/experiments/results/v45_offline_teacher/loss_windows_all_losses.json")
    parser.add_argument("--raw-root", default="replay/submissions/56266203/episodes")
    parser.add_argument("--agent", default=V45_SOURCE)
    parser.add_argument("--min-match", type=float, default=0.80)
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--variants", default=",".join(VARIANTS))
    parser.add_argument("--output", default="src/agent/experiments/results/v45_offline_teacher/terminal_teacher_counterfactuals.json")
    args = parser.parse_args()

    loss_doc = json.loads((ROOT / args.loss_windows).read_text(encoding="utf-8"))
    variants = [value for value in args.variants.split(",") if value]
    unknown = [value for value in variants if value not in VARIANTS]
    if unknown:
        raise SystemExit(f"unknown variants: {unknown}")
    rows = []
    errors = []
    for loss in choose_losses(loss_doc, args.min_match, args.limit):
        try:
            replay = load_episode(str(raw_path(ROOT / args.raw_root, loss["raw_path"])))
            control = None
            for variant in variants:
                result = run_one(str(ROOT / args.agent), replay, int(loss["seat"]), variant)
                if variant == "source":
                    control = result
                delta = None if control is None else result["reward"] - control["reward"]
                rows.append({
                    "episode_id": loss["episode_id"],
                    "seat": loss["seat"],
                    "opponent": loss["opponent"],
                    "replay_margin": loss["margin"],
                    "action_match_rate": loss.get("action_match_rate"),
                    "variant": variant,
                    "reward": result["reward"],
                    "opponent_reward": result["opponent_reward"],
                    "delta_vs_source": delta,
                    "changed_steps": result["changed_steps"][:12],
                    "changed_step_count": len(result["changed_steps"]),
                    "status": result["status"],
                    "failure": result["candidate_failure"] or result["opponent_failure"],
                })
        except BaseException:
            errors.append({"episode_id": loss.get("episode_id"), "error": traceback.format_exc()})
    by_variant = {}
    for variant in variants:
        items = [row for row in rows if row["variant"] == variant and row.get("delta_vs_source") is not None]
        deltas = [float(row["delta_vs_source"]) for row in items]
        by_variant[variant] = {
            "rows": len(items),
            "wins": sum(delta > 0 for delta in deltas),
            "draws": sum(delta == 0 for delta in deltas),
            "losses": sum(delta < 0 for delta in deltas),
            "mean_delta": sum(deltas) / len(deltas) if deltas else None,
            "min_delta": min(deltas) if deltas else None,
            "max_delta": max(deltas) if deltas else None,
            "changed_rows": sum(row.get("changed_step_count", 0) > 0 for row in items),
            "failures": sum(bool(row.get("failure") or row.get("status") != ["DONE", "DONE"]) for row in items),
        }
    doc = {
        "kind": "v45_terminal_teacher_counterfactuals",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": (
            "python tools/v45_terminal_teacher_compile.py "
            f"--loss-windows {args.loss_windows} --raw-root {args.raw_root} "
            f"--agent {args.agent} --min-match {args.min_match} --limit {args.limit} "
            f"--variants {args.variants} --output {args.output}"
        ),
        "agent": args.agent,
        "loss_windows": args.loss_windows,
        "fixed_opponent_warning": "Opponent actions are replayed open-loop from public episodes. This produces counterfactual labels for teacher search, not a closed-loop online strength claim.",
        "summary": by_variant,
        "rows": rows,
        "errors": errors,
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(by_variant, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
