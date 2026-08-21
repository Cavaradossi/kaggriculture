#!/usr/bin/env python3
"""Unbounded-offline day-boundary teacher.

Production continuation is always candidate 0. Extra options are engine
patches on top of production, never TOP10 behavior clones. Scores are
official-engine terminal rewards, never a heuristic terminal.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

PRODUCTION_CONTINUATION = "production_continuation"
EXPAND_LAND_ENGINE = "expand_land_engine_min_cash"
FERT_DUMP_PREF = "fert_dump_pref"
FERT_WITHHOLD = "fert_withhold"
PRODUCT_DUMP_PREF = "product_dump_pref"
_PRODUCT_DUMP_ITEMS = ("WHEAT", "MELON", "STRAWBERRY", "WOOL", "MILK")

# Executable Synthesize set. Crop/herd packing is explained as feasibility
# but is not a one-turn patch, so it is not in this list yet.
OPTION_NAMES = (
    PRODUCTION_CONTINUATION,
    EXPAND_LAND_ENGINE,
    FERT_DUMP_PREF,
    FERT_WITHHOLD,
)


def compile_plan_options():
    """Return the frozen option catalog. Index 0 is always production."""
    return [
        {
            "name": PRODUCTION_CONTINUATION,
            "always": True,
            "edge_ids": ["production_land_reserve_delay"],
            "description": "Unmodified production agent; required baseline.",
        },
        {
            "name": EXPAND_LAND_ENGINE,
            "always": False,
            "edge_ids": [
                "engine_first_land_price",
                "production_land_reserve_delay",
                "land2_day_6_7_feasible",
                "land2_cash_regimes",
            ],
            "description": (
                "If day>=6, paid_land<1, cash>=1000, inject BUY_LAND even when "
                "production still holds the extra 1000 reserve."
            ),
        },
        {
            "name": FERT_DUMP_PREF,
            "always": False,
            "edge_ids": ["fertilizer_price_path"],
            "description": "Prefer a FERTILIZER SELL when shed holds fertilizer.",
        },
        {
            "name": FERT_WITHHOLD,
            "always": False,
            "edge_ids": ["fertilizer_price_path"],
            "description": "Strip FERTILIZER SELL orders from the production list.",
        },
    ]


def _paid_land(state):
    unlocked = state.farm.get("unlocked_quadrants") or ["NW"]
    return max(0, len(list(unlocked)) - 1)


def _orders(action):
    market = action.get("market") if isinstance(action, dict) else None
    if not isinstance(market, list):
        return []
    return [row for row in market if isinstance(row, list) and row]


def _set_orders(action, orders):
    out = dict(action) if isinstance(action, dict) else {
        "farmer": ["PASS"], "hands": [], "market": [],
    }
    out["market"] = orders[:10]
    if "farmer" not in out:
        out["farmer"] = ["PASS"]
    if "hands" not in out:
        out["hands"] = []
    return out


def _shed_qty(state, item):
    try:
        return int(state.shed().get(item, 0) or 0)
    except (TypeError, ValueError, AttributeError):
        return 0


def apply_option(option_name, action, observation):
    from src.agent.state_parser import GameState

    if option_name == PRODUCTION_CONTINUATION:
        return action
    state = GameState(observation)
    orders = list(_orders(action))
    day = int(state.day)
    cash = float(state.money())
    if option_name == EXPAND_LAND_ENGINE:
        has_land = any(row and row[0] == "BUY_LAND" for row in orders)
        if (
            not has_land
            and day >= 6
            and _paid_land(state) < 1
            and cash >= 1000
        ):
            orders = [["BUY_LAND"]] + orders
        return _set_orders(action, orders)
    if option_name == FERT_DUMP_PREF:
        has_sell = any(
            row and row[0] == "SELL" and len(row) > 1 and row[1] == "FERTILIZER"
            for row in orders
        )
        qty = _shed_qty(state, "FERTILIZER")
        if qty > 0 and not has_sell:
            orders = [["SELL", "FERTILIZER", min(100, qty)]] + orders
        return _set_orders(action, orders)
    if option_name == FERT_WITHHOLD:
        orders = [
            row for row in orders
            if not (row and row[0] == "SELL" and len(row) > 1
                    and row[1] == "FERTILIZER")
        ]
        return _set_orders(action, orders)
    if option_name == PRODUCT_DUMP_PREF:
        sold = set()
        for row in orders:
            if row and row[0] == "SELL" and len(row) > 1:
                sold.add(row[1])
        extras = []
        for item in _PRODUCT_DUMP_ITEMS:
            qty = _shed_qty(state, item)
            if qty > 0 and item not in sold:
                extras.append(["SELL", item, min(100, qty)])
        if extras:
            orders = extras + orders
        return _set_orders(action, orders)
    return action


def make_teacher(option_name):
    from src.agent.policy import agent as production_agent
    from src.agent.policy import reset_sessions

    if option_name not in OPTION_NAMES:
        raise ValueError("unknown option %s" % option_name)

    def agent(observation, configuration):
        try:
            raw = production_agent(observation, configuration)
        except Exception:
            raw = {"farmer": ["PASS"], "hands": [], "market": []}
        try:
            return apply_option(option_name, raw, observation)
        except Exception:
            return raw if isinstance(raw, dict) else {
                "farmer": ["PASS"], "hands": [], "market": [],
            }

    agent.reset_sessions = reset_sessions
    agent.option_name = option_name
    return agent


def score_vs_pass(option_name, seed, max_steps=None):
    """Engine counterfactual vs built-in pass. Seed 0 is compiler smoke only."""
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from tools.obs_codec import terminal_rewards

    set_run_mode(RunMode.LOCAL_DEV)
    teacher = make_teacher(option_name)
    reset = getattr(teacher, "reset_sessions", None)
    if callable(reset):
        reset()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    if max_steps is None:
        env.run([teacher, "pass"])
    else:
        env.reset()
        for _ in range(int(max_steps)):
            if env.done:
                break
            obs0 = env.state[0].observation
            obs1 = env.state[1].observation
            cfg = env.configuration
            env.step([teacher(obs0, cfg), {"farmer": ["PASS"], "hands": [], "market": []}])
    rewards = terminal_rewards(env)
    return {
        "option": option_name,
        "seed": int(seed),
        "opponent": "pass",
        "candidate_reward": float(rewards[0]),
        "opponent_reward": float(rewards[1]),
        "game_margin": float(rewards[0]) - float(rewards[1]),
        "status_candidate": str(env.state[0].status),
        "crash": str(env.state[0].status) not in ("ACTIVE", "DONE", "INACTIVE"),
        "scorer": "official_engine_terminal",
        "not_live_tetsuya": True,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog-out")
    ap.add_argument("--score", action="store_true")
    ap.add_argument("--option", default=PRODUCTION_CONTINUATION)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-steps", type=int, default=0,
                    help="0 means full 720; >0 is a short engine smoke")
    ap.add_argument("--out-json")
    args = ap.parse_args()
    catalog = {
        "kind": "engine_plan_teacher_catalog",
        "production_continuation_index": 0,
        "options": compile_plan_options(),
        "not_behavior_clone": True,
        "p5_terminal_forbidden": True,
    }
    if args.catalog_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.catalog_out)), exist_ok=True)
        with open(args.catalog_out, "w", encoding="utf-8") as fh:
            json.dump(catalog, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        print("catalog", args.catalog_out)
    if args.score:
        max_steps = None if int(args.max_steps) <= 0 else int(args.max_steps)
        rec = score_vs_pass(args.option, args.seed, max_steps=max_steps)
        print(json.dumps(rec, ensure_ascii=False))
        if args.out_json:
            os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
            with open(args.out_json, "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
        return 1 if rec.get("crash") else 0
    if not args.catalog_out:
        print(json.dumps(catalog, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
