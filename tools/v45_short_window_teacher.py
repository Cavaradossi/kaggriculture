#!/usr/bin/env python3
"""Bounded fixed-opponent V45 market-window teacher search."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
import time
import traceback
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402


WINDOW_START = 23 * 24
WINDOW_END = 28 * 24
DAY = 24
OPTIONS = (
    "source", "sell_advance_24h", "sell_delay_24h", "high_value_first",
    "feed_reserve_first", "defer_discretionary_buy_24h",
    "coupled_advance_and_defer",
)
BUY_VERBS = {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "HIRE"}


def file_sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def is_sell(order):
    return isinstance(order, list) and len(order) >= 3 and order[0] == "SELL"


def is_discretionary_buy(order):
    if not isinstance(order, list) or not order:
        return False
    if order[0] not in BUY_VERBS:
        return False
    return not (len(order) >= 2 and order[0] == "BUY_PRODUCT" and order[1] == "WHEAT")


def quantities(orders, verb="SELL"):
    result = {}
    for order in orders:
        if isinstance(order, list) and len(order) >= 3 and order[0] == verb:
            result[order[1]] = result.get(order[1], 0) + safe_int(order[2])
    return result


def subtract_orders(orders, debt):
    result = []
    remaining = dict(debt)
    for order in orders:
        if not is_sell(order):
            result.append(order)
            continue
        item, qty = order[1], safe_int(order[2])
        cut = min(qty, remaining.get(item, 0))
        remaining[item] = remaining.get(item, 0) - cut
        if qty > cut:
            result.append(["SELL", item, qty - cut])
    return result


def fit_sell_orders(orders, observation, reserve_wheat=0, limit=10):
    shed = (((observation or {}).get("private") or {}).get("shed") or {})
    used = {}
    result = []
    for order in orders:
        if not is_sell(order):
            continue
        item, qty = order[1], safe_int(order[2])
        available = safe_int(shed.get(item)) - used.get(item, 0)
        if item == "WHEAT":
            available -= reserve_wheat
        qty = max(0, min(qty, available))
        if qty:
            result.append(["SELL", item, qty])
            used[item] = used.get(item, 0) + qty
        if len(result) >= limit:
            break
    return result


def transform_market(market, step, option, observation, source_schedule, delayed):
    market = deepcopy(list(market or []))
    if option == "source" or not (WINDOW_START <= step < WINDOW_END):
        return market
    prices = (((observation or {}).get("market") or {}).get("prices") or {})
    if option == "high_value_first":
        sells = [order for order in market if is_sell(order)]
        other = [order for order in market if not is_sell(order)]
        sells.sort(key=lambda order: safe_int(prices.get(order[1])), reverse=True)
        return sells + other
    if option == "feed_reserve_first":
        other = [order for order in market if not is_sell(order)]
        sells = fit_sell_orders([order for order in market if is_sell(order)], observation, 24)
        return sells + other
    if option in {"sell_advance_24h", "coupled_advance_and_defer"}:
        future = [order for order in source_schedule.get(step + DAY, []) if is_sell(order)]
        debt = quantities(future)
        base = subtract_orders(market, delayed.get("advanced", {}))
        delayed["advanced"] = debt
        free = max(0, 10 - len(base))
        return fit_sell_orders(future, observation, reserve_wheat=24, limit=free) + base
    if option == "sell_delay_24h":
        due = delayed.pop(step, [])
        current_sells = [order for order in market if is_sell(order)]
        delayed[step + DAY] = current_sells
        base = [order for order in market if not is_sell(order)]
        free = max(0, 10 - len(base))
        return fit_sell_orders(due, observation, reserve_wheat=24, limit=free) + base
    if option == "defer_discretionary_buy_24h":
        due = delayed.pop(step, [])
        current = [order for order in market if is_discretionary_buy(order)]
        delayed[step + DAY] = current
        base = [order for order in market if not is_discretionary_buy(order)]
        return (base + due)[:10]
    raise ValueError(option)


class FixedReplayOpponent:
    def __init__(self, replay, seat):
        self.replay, self.seat, self.failure = replay, seat, None

    def __call__(self, observation, configuration):
        try:
            step = safe_int((observation or {}).get("step"))
            return deepcopy(self.replay["steps"][step][self.seat].get("action") or {})
        except BaseException as exc:
            self.failure = repr(exc)
            return {"farmer": ["PASS"], "hands": [], "market": []}


class TeacherAgent:
    def __init__(self, inner, option, source_schedule):
        self.inner, self.option = inner, option
        self.source_schedule = source_schedule
        self.delayed, self.changed_steps, self.failure = {}, [], None
        self.schedule = {}

    def __call__(self, observation, configuration):
        try:
            step = safe_int((observation or {}).get("step"))
            action = deepcopy(self.inner(observation, configuration) or {})
            original = deepcopy(action.get("market") or [])
            self.schedule[step] = original
            transformed = transform_market(
                original, step, self.option, observation, self.source_schedule, self.delayed)
            if transformed != original:
                self.changed_steps.append(step)
                action["market"] = transformed
            return action
        except BaseException as exc:
            self.failure = repr(exc)
            return {"farmer": ["PASS"], "hands": [], "market": []}


def replay_seed(replay):
    return int((replay.get("info") or {})["seed"])


def run_one(agent_path, replay, our_seat, option, source_schedule):
    from kaggle_environments import make
    opponent_seat = 1 - our_seat
    started = time.perf_counter()
    with IsolatedFileAgent(agent_path, startup_timeout=120, action_timeout=120) as parent:
        candidate = TeacherAgent(parent, option, source_schedule)
        observed = ObservedAgent(candidate)
        opponent = FixedReplayOpponent(replay, opponent_seat)
        pair = [observed, opponent] if our_seat == 0 else [opponent, observed]
        env = make("kaggriculture", configuration={"seed": replay_seed(replay)})
        env.run(pair)
    rewards = [float(row.reward or 0.0) for row in env.state]
    statuses = [str(row.status) for row in env.state]
    return {
        "option": option, "reward": rewards[our_seat],
        "opponent_reward": rewards[opponent_seat], "status": statuses,
        "changed_steps": candidate.changed_steps,
        "failure": candidate.failure or observed.failure or opponent.failure,
        "wall_seconds": time.perf_counter() - started,
        "source_schedule": candidate.schedule,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prereg", default="src/agent/experiments/prereg/v45_short_window_teacher_search.json")
    parser.add_argument("--agent", required=True)
    parser.add_argument("--raw-root", required=True)
    parser.add_argument("--output", default="src/agent/experiments/results/v45_short_window_teacher_search/teacher.json")
    args = parser.parse_args()
    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    if file_sha256(args.agent) != prereg["scope"]["parent_source_sha256"]:
        raise SystemExit("parent source SHA-256 mismatch")
    rows, errors = [], []
    for episode_id in prereg["inputs"]["teacher_episode_ids"]:
        raw = Path(args.raw_root) / f"episode-{episode_id}-replay.json"
        if file_sha256(raw) != prereg["inputs"]["teacher_raw_sha256"][str(episode_id)]:
            raise SystemExit(f"raw SHA-256 mismatch: {episode_id}")
        replay = load_episode(str(raw))
        own_team = prereg.get("team_name", "OnlyFarms")
        seats = [i for i, agent in enumerate(replay["steps"][0])
                 if ((agent.get("observation") or {}).get("player") == i)]
        # Catalog records expose our seat reliably in the terminal row's team name.
        our_seat = next((i for i in (0, 1)
                         if ((replay["steps"][-1][i].get("observation") or {}).get("player") == i
                             and (replay.get("info") or {}).get("TeamNames", [None, None])[i] == own_team)), None)
        if our_seat is None:
            names = (replay.get("info") or {}).get("TeamNames") or []
            our_seat = names.index(own_team) if own_team in names else seats[0]
        try:
            control = run_one(args.agent, replay, our_seat, "source", {})
            schedule = control.pop("source_schedule")
            control_reward = control["reward"]
            control.update({"episode_id": episode_id, "delta_vs_source": 0.0})
            rows.append(control)
            for option in OPTIONS[1:]:
                result = run_one(args.agent, replay, our_seat, option, schedule)
                result.pop("source_schedule")
                result.update({"episode_id": episode_id,
                               "delta_vs_source": result["reward"] - control_reward})
                rows.append(result)
        except BaseException:
            errors.append({"episode_id": episode_id, "error": traceback.format_exc()})
    summary = {}
    for option in OPTIONS:
        selected = [row for row in rows if row["option"] == option]
        delta = [row["delta_vs_source"] for row in selected]
        summary[option] = {
            "rows": len(selected), "positive": sum(x > 0 for x in delta),
            "zero": sum(x == 0 for x in delta), "negative": sum(x < 0 for x in delta),
            "mean_delta": sum(delta) / len(delta) if delta else None,
            "min_delta": min(delta) if delta else None,
            "max_delta": max(delta) if delta else None,
            "changed_windows": sum(bool(row["changed_steps"]) for row in selected),
            "failures": sum(bool(row["failure"] or row["status"] != ["DONE", "DONE"])
                            for row in selected),
        }
    doc = {
        "kind": "v45_short_window_teacher_search", "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": f"python tools/v45_short_window_teacher.py --prereg {args.prereg} --agent <sha256:{file_sha256(args.agent)}> --raw-root <local-audited> --output {args.output}",
        "boundary": "Fixed replay opponents provide open-loop teacher labels only, never paired win-rate or promotion evidence.",
        "summary": summary, "rows": rows, "errors": errors,
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
