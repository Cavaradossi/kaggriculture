#!/usr/bin/env python3
"""Pinned-engine micro oracle for the D.1 plan compiler.

This tool is offline-only.  It checks compact market/town transitions against
the Kaggriculture interpreter and returns field-level provenance for compiler
diagnostics: cash, private shed, shared market inventory, prices, reward, and
status.  It is a mechanism gate, not a teacher-gap evaluator.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.constants import PRODUCTS, STARTING_MONEY  # noqa: E402
from src.agent.ledger.timeline import simulate_market_turn  # noqa: E402
from src.agent.lib.prices import price_for  # noqa: E402
from tools.obs_codec import terminal_rewards  # noqa: E402

PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _as_dict(value: Any) -> Dict[str, Any]:
    if isinstance(value, dict):
        return dict(value)
    to_dict = getattr(value, "toDict", None)
    if callable(to_dict):
        data = to_dict()
        return dict(data) if isinstance(data, dict) else {}
    out: Dict[str, Any] = {}
    for key in ("farms", "market", "private", "town", "day", "hour", "step"):
        if hasattr(value, key):
            out[key] = getattr(value, key)
    return out


def _get(container: Any, key: str, default: Any = None) -> Any:
    if isinstance(container, Mapping):
        return container.get(key, default)
    return getattr(container, key, default)


def _plain_mapping(value: Any) -> Dict[str, Any]:
    if isinstance(value, Mapping):
        return {str(k): v for k, v in value.items()}
    to_dict = getattr(value, "toDict", None)
    if callable(to_dict):
        data = to_dict()
        if isinstance(data, Mapping):
            return {str(k): v for k, v in data.items()}
    return {}


def _market_prices(inventory: Mapping[str, Any]) -> Dict[str, int]:
    return {
        item: int(price_for(item, int(inventory.get(item, 10000) or 10000)))
        for item in PRODUCTS
    }


def _normalize_action(action: Any) -> Dict[str, Any]:
    if not isinstance(action, Mapping):
        return dict(PASS_ACTION)
    return {
        "farmer": list(action.get("farmer") or ["PASS"]),
        "hands": list(action.get("hands") or []),
        "market": [list(row) for row in (action.get("market") or [])],
    }


def _official_snapshot(env) -> Dict[str, Any]:
    obs = _as_dict(env.state[0].observation)
    farms = _get(obs, "farms", []) or []
    market = _plain_mapping(_get(obs, "market", {}))
    inventory = {
        item: int(value)
        for item, value in _plain_mapping(_get(market, "inventory", {})).items()
    }
    prices = {
        item: int(value)
        for item, value in _plain_mapping(_get(market, "prices", {})).items()
    }
    cash = []
    for farm in farms:
        cash.append(float(_get(farm, "money", 0.0) or 0.0))
    shed = []
    for state in env.state:
        private = _plain_mapping(_get(state.observation, "private", {}))
        shed.append({
            item: int(value)
            for item, value in _plain_mapping(_get(private, "shed", {})).items()
            if int(value) != 0
        })
    return {
        "cash": cash,
        "shed": shed,
        "market_inventory": inventory,
        "market_prices": prices,
        "reward": terminal_rewards(env),
        "status": [str(state.status) for state in env.state],
    }


def official_one_turn(
    actions: Sequence[Mapping[str, Any]],
    *,
    seed: int = 0,
    sheds: Optional[Sequence[Mapping[str, int]]] = None,
) -> Dict[str, Any]:
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    for pid, shed in enumerate(sheds or []):
        env.state[pid].observation.private.shed.update(dict(shed))
    env.step([_normalize_action(action) for action in actions])
    return _official_snapshot(env)


def simulated_one_turn(
    actions: Sequence[Mapping[str, Any]],
    *,
    sheds: Optional[Sequence[Mapping[str, int]]] = None,
    step: int = 0,
) -> Dict[str, Any]:
    players = [
        {"cash": STARTING_MONEY, "shed": dict(shed or {}), "seeds": {}, "hires": 0, "land": 0}
        for shed in (sheds or [{} for _ in actions])
    ]
    while len(players) < len(actions):
        players.append({"cash": STARTING_MONEY, "shed": {}, "seeds": {}, "hires": 0, "land": 0})
    result = simulate_market_turn(
        players,
        None,
        [_normalize_action(action).get("market", []) for action in actions],
        step=int(step),
    )
    inventory = {
        item: int(value)
        for item, value in result["market_inventory"].items()
    }
    return {
        "cash": [float(player["cash"]) for player in result["players"]],
        "shed": [
            {item: int(value) for item, value in player["shed"].items() if int(value) != 0}
            for player in result["players"]
        ],
        "market_inventory": inventory,
        "market_prices": _market_prices(inventory),
        "reward": [0.0 for _ in result["players"]],
        "status": ["ACTIVE" for _ in result["players"]],
        "trace": result["trace"],
        "failed_orders": result["failed_orders"],
    }


def compare_market_turn(
    actions: Sequence[Mapping[str, Any]],
    *,
    seed: int = 0,
    sheds: Optional[Sequence[Mapping[str, int]]] = None,
    step: int = 0,
) -> Dict[str, Any]:
    official = official_one_turn(actions, seed=seed, sheds=sheds)
    simulated = simulated_one_turn(actions, sheds=sheds, step=step)
    fields = ("cash", "shed", "market_inventory", "market_prices", "reward", "status")
    mismatches = [
        {"field": field, "official": official[field], "simulated": simulated[field]}
        for field in fields
        if official[field] != simulated[field]
    ]
    return {
        "kind": "d1_plan_compiler_micro_oracle_diff",
        "seed": int(seed),
        "fields": list(fields),
        "mismatches": mismatches,
        "official": official,
        "simulated": simulated,
        "provenance": {
            "engine": "pinned kaggle_environments:kaggriculture",
            "ledger": "src.agent.ledger.timeline.simulate_market_turn",
            "claim_limit": "mechanism alignment only; not a frontier-gap result",
        },
    }


def _scenario(name: str) -> Dict[str, Any]:
    if name == "buy_hire":
        return {
            "actions": [
                {"farmer": ["PASS"], "hands": [], "market": [["BUY_PRODUCT", "WHEAT", 2], ["HIRE"]]},
                PASS_ACTION,
            ],
            "sheds": [{}, {}],
        }
    if name == "sell_town":
        return {
            "actions": [
                {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 2]]},
                {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 1]]},
            ],
            "sheds": [{"WHEAT": 2}, {"WHEAT": 1}],
        }
    return {"actions": [PASS_ACTION, PASS_ACTION], "sheds": [{}, {}]}


def main(argv: Optional[Iterable[str]] = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=("pass", "buy_hire", "sell_town"), default="buy_hire")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out-json")
    args = parser.parse_args(list(argv) if argv is not None else None)

    scenario = _scenario(args.scenario)
    result = compare_market_turn(
        scenario["actions"],
        seed=args.seed,
        sheds=scenario["sheds"],
        step=0,
    )
    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    print(json.dumps({
        "kind": result["kind"],
        "scenario": args.scenario,
        "mismatch_count": len(result["mismatches"]),
        "fields": result["fields"],
    }, ensure_ascii=False))
    return 1 if result["mismatches"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
