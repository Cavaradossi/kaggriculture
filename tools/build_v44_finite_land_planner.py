#!/usr/bin/env python3
"""Build source-locked V44 finite land-planner variants.

The generated agents stay off the repository production path.  They test one
bounded macro action: advance the third visible quadrant when current cash,
parent market orders, and optional shed funding can pay for it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pprint
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / (
    ".research/open_source/extracted_agents/"
    "ahmedberatozer__kaggriculture-v44-winning-the-same-turn-sale-race/"
    "capture-0cy6fglh/main.py"
)
EXPECTED_SHA256 = "797d9bca309d481e18cdbb675ce6d6de9967d266cbafb4c2352c68fb10264e2f"

LAND_PRICES = (1000, 2000, 4000)
SEED_PRICES = {"WHEAT": 10, "CARROT": 20, "TOMATO": 50, "STRAWBERRY": 100, "MELON": 80}
ANIMAL_PRICES = {"GOOSE": 300, "COW": 400, "SHEEP": 500}
FUNDING_PRIORITY = ("TOMATO", "CARROT", "STRAWBERRY", "MELON", "WOOL", "MILK", "EGG", "FERTILIZER", "WHEAT")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def next_land_cost(quadrants):
    extra_owned = max(0, int(quadrants) - 1)
    if extra_owned >= len(LAND_PRICES):
        return None
    return LAND_PRICES[extra_owned]


def hire_cost(index):
    a, b = 1, 1
    if index <= 1:
        return 1
    for _ in range(2, index + 1):
        a, b = b, a + b
    return b


def order_cash_delta(order, prices, quadrants, hires_today):
    if not isinstance(order, list) or not order:
        return 0, quadrants, hires_today
    op = order[0]
    item = order[1] if len(order) > 1 else None
    quantity = max(1, safe_int(order[2] if len(order) > 2 else 1, 1))
    if op == "SELL" and item:
        return prices.get(item, 0) * quantity, quadrants, hires_today
    if op == "BUY_LAND":
        cost = next_land_cost(quadrants) or 0
        return -cost, quadrants + 1, hires_today
    if op == "HIRE":
        return -hire_cost(hires_today), quadrants, hires_today + 1
    if op == "BUY_SEED" and item in SEED_PRICES:
        return -(SEED_PRICES[item] * quantity), quadrants, hires_today
    if op == "BUY_PRODUCT" and item:
        return -(prices.get(item, 0) * quantity), quadrants, hires_today
    if op == "BUY_ANIMAL" and item in ANIMAL_PRICES:
        return -(ANIMAL_PRICES[item] * quantity), quadrants, hires_today
    return 0, quadrants, hires_today


def projected_cash_after_orders(cash, orders, prices, quadrants, hires_today):
    projected = float(cash)
    current_quadrants = int(quadrants)
    current_hires = int(hires_today)
    for order in orders:
        delta, current_quadrants, current_hires = order_cash_delta(
            order, prices, current_quadrants, current_hires
        )
        projected += delta
    return projected


def funding_sells(shed, prices, existing_sells, needed_cash, config):
    orders = []
    raised = 0.0
    reserves = dict(config.get("reserves", {}))
    for item in FUNDING_PRIORITY:
        if raised >= needed_cash or len(orders) >= int(config["max_funding_sell_orders"]):
            break
        price = safe_int(prices.get(item), 0)
        if price < int(config["min_funding_price"]):
            continue
        available = (
            safe_int(shed.get(item), 0)
            - safe_int(existing_sells.get(item), 0)
            - safe_int(reserves.get(item), 0)
        )
        if available <= 0:
            continue
        quantity = min(available, int(config["max_funding_units_per_order"]))
        if quantity <= 0:
            continue
        orders.append(["SELL", item, quantity])
        raised += price * quantity
    return orders, raised


def land_plan(action, observation, config):
    step = safe_int(observation.get("step"), -1)
    day, hour = divmod(step, 24)
    if day < int(config["start_day"]) or day > int(config["end_day"]):
        return None
    if hour > int(config["last_hour"]):
        return None
    farm = (observation.get("farms") or [{}])[safe_int(observation.get("player"), 0)]
    quadrants = len(farm.get("unlocked_quadrants") or ["NW"])
    if quadrants != int(config["required_quadrants"]):
        return None
    market = list(action.get("market") or [])
    if len(market) >= 10 or any(order and order[0] == "BUY_LAND" for order in market):
        return None
    price = next_land_cost(quadrants)
    if price is None:
        return None
    prices = (observation.get("market") or {}).get("prices") or {}
    shed = (observation.get("private") or {}).get("shed") or {}
    existing_sells = {}
    for order in market:
        if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL":
            existing_sells[order[1]] = existing_sells.get(order[1], 0) + safe_int(order[2])
    projected = projected_cash_after_orders(
        farm.get("money", 0), market, prices, quadrants, farm.get("hires_today", 0)
    )
    needed = price + float(config["cash_reserve"]) - projected
    sell_orders = []
    raised = 0.0
    if needed > 0 and config.get("allow_inventory_funding"):
        free_slots = 9 - len(market)
        if free_slots <= 0:
            return None
        capped_config = dict(config)
        capped_config["max_funding_sell_orders"] = min(
            int(config["max_funding_sell_orders"]), free_slots
        )
        sell_orders, raised = funding_sells(shed, prices, existing_sells, needed, capped_config)
    if projected + raised < price + float(config["cash_reserve"]):
        return None
    return {
        "sell_orders": sell_orders,
        "land_order": ["BUY_LAND"],
        "projected_cash_before_land": projected + raised,
        "land_cost": price,
    }


WRAPPER = r'''

# Generated by tools/build_v44_finite_land_planner.py.
_FINITE_LAND_PARENT = agent
_FINITE_LAND_CONFIG = __FINITE_LAND_CONFIG__
_FINITE_LAND_REPORT = {
    "land_plan_trigger_turns": 0,
    "land_plan_funding_orders": 0,
    "land_plan_funding_units": 0,
    "land_plan_errors": 0,
}

def _finite_land_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

def _finite_land_next_cost(quadrants):
    prices = (1000, 2000, 4000)
    extra = max(0, int(quadrants) - 1)
    return None if extra >= len(prices) else prices[extra]

def _finite_land_hire_cost(index):
    if index <= 1:
        return 1
    a = b = 1
    for _ in range(2, index + 1):
        a, b = b, a + b
    return b

def _finite_land_order_delta(order, prices, quadrants, hires_today):
    if not order:
        return 0, quadrants, hires_today
    op = order[0]
    item = order[1] if len(order) > 1 else None
    quantity = max(1, _finite_land_int(order[2] if len(order) > 2 else 1, 1))
    if op == "SELL" and item:
        return _finite_land_int(prices.get(item), 0) * quantity, quadrants, hires_today
    if op == "BUY_LAND":
        cost = _finite_land_next_cost(quadrants) or 0
        return -cost, quadrants + 1, hires_today
    if op == "HIRE":
        return -_finite_land_hire_cost(hires_today), quadrants, hires_today + 1
    if op == "BUY_SEED" and item in {"WHEAT": 10, "CARROT": 20, "TOMATO": 50, "STRAWBERRY": 100, "MELON": 80}:
        return -{"WHEAT": 10, "CARROT": 20, "TOMATO": 50, "STRAWBERRY": 100, "MELON": 80}[item] * quantity, quadrants, hires_today
    if op == "BUY_PRODUCT" and item:
        return -_finite_land_int(prices.get(item), 0) * quantity, quadrants, hires_today
    if op == "BUY_ANIMAL" and item in {"GOOSE": 300, "COW": 400, "SHEEP": 500}:
        return -{"GOOSE": 300, "COW": 400, "SHEEP": 500}[item] * quantity, quadrants, hires_today
    return 0, quadrants, hires_today

def _finite_land_projected_cash(cash, orders, prices, quadrants, hires_today):
    total = float(cash)
    q = int(quadrants)
    h = int(hires_today)
    for order in orders:
        delta, q, h = _finite_land_order_delta(order, prices, q, h)
        total += delta
    return total

def _finite_land_funding_sells(shed, prices, existing, needed, cfg):
    output = []
    raised = 0.0
    reserves = dict(cfg.get("reserves", {}))
    for item in ("TOMATO", "CARROT", "STRAWBERRY", "MELON", "WOOL", "MILK", "EGG", "FERTILIZER", "WHEAT"):
        if raised >= needed or len(output) >= int(cfg["max_funding_sell_orders"]):
            break
        price = _finite_land_int(prices.get(item), 0)
        available = _finite_land_int(shed.get(item), 0) - _finite_land_int(existing.get(item), 0) - _finite_land_int(reserves.get(item), 0)
        if price < int(cfg["min_funding_price"]) or available <= 0:
            continue
        quantity = min(available, int(cfg["max_funding_units_per_order"]))
        if quantity > 0:
            output.append(["SELL", item, quantity])
            raised += price * quantity
    return output, raised

def _finite_land_plan(observation, action):
    cfg = _FINITE_LAND_CONFIG
    step = _finite_land_int(observation.get("step"), -1)
    day, hour = divmod(step, 24)
    if day < int(cfg["start_day"]) or day > int(cfg["end_day"]) or hour > int(cfg["last_hour"]):
        return None
    farms = observation.get("farms") or [{}]
    player = _finite_land_int(observation.get("player"), 0)
    farm = farms[player] if 0 <= player < len(farms) else {}
    quadrants = len(farm.get("unlocked_quadrants") or ["NW"])
    if quadrants != int(cfg["required_quadrants"]):
        return None
    market = list(action.get("market") or [])
    if len(market) >= 10 or any(order and order[0] == "BUY_LAND" for order in market):
        return None
    land_cost = _finite_land_next_cost(quadrants)
    if land_cost is None:
        return None
    prices = (observation.get("market") or {}).get("prices") or {}
    shed = (observation.get("private") or {}).get("shed") or {}
    existing = {}
    for order in market:
        if len(order) >= 3 and order[0] == "SELL":
            existing[order[1]] = existing.get(order[1], 0) + _finite_land_int(order[2])
    projected = _finite_land_projected_cash(farm.get("money", 0), market, prices, quadrants, farm.get("hires_today", 0))
    needed = land_cost + float(cfg["cash_reserve"]) - projected
    funding = []
    raised = 0.0
    if needed > 0 and cfg.get("allow_inventory_funding"):
        free_slots = 9 - len(market)
        if free_slots <= 0:
            return None
        limited = dict(cfg)
        limited["max_funding_sell_orders"] = min(int(cfg["max_funding_sell_orders"]), free_slots)
        funding, raised = _finite_land_funding_sells(shed, prices, existing, needed, limited)
    if projected + raised < land_cost + float(cfg["cash_reserve"]):
        return None
    return funding + [["BUY_LAND"]]

def agent(observation, configuration=None):
    action = _FINITE_LAND_PARENT(observation, configuration)
    try:
        if _finite_land_int(observation.get("step"), -1) == 0:
            _FINITE_LAND_REPORT.update(
                land_plan_trigger_turns=0,
                land_plan_funding_orders=0,
                land_plan_funding_units=0,
                land_plan_errors=0,
            )
        if configuration is not None and any(configuration.get(k, v) != v for k, v in (
            ("boardSize", 10), ("turnsPerDay", 24), ("shedCapacity", 100), ("maxMarketOrdersPerTurn", 10)
        )):
            return action
        extra = _finite_land_plan(observation, action)
        if extra:
            result = dict(action)
            result["market"] = list(action.get("market") or []) + extra
            _FINITE_LAND_REPORT["land_plan_trigger_turns"] += 1
            funding = [order for order in extra if order and order[0] == "SELL"]
            _FINITE_LAND_REPORT["land_plan_funding_orders"] += len(funding)
            _FINITE_LAND_REPORT["land_plan_funding_units"] += sum(_finite_land_int(order[2]) for order in funding if len(order) >= 3)
            action = result
    except Exception:
        _FINITE_LAND_REPORT["land_plan_errors"] += 1
    _FINITE_LAND_REPORT.update(getattr(_FINITE_LAND_PARENT, "telemetry", {}))
    return action

agent.telemetry = _FINITE_LAND_REPORT
'''


def build(source: str, config: dict) -> str:
    return source + WRAPPER.replace("__FINITE_LAND_CONFIG__", pprint.pformat(config, sort_dicts=True))


def variant_configs():
    base = {
        "start_day": 8,
        "end_day": 14,
        "required_quadrants": 2,
        "min_funding_price": 2,
        "max_funding_sell_orders": 2,
        "max_funding_units_per_order": 8,
        "reserves": {"WHEAT": 18, "FERTILIZER": 4},
    }
    return {
        "v44_source_locked": None,
        "v44_advance_land_conservative": {
            **base,
            "last_hour": 0,
            "cash_reserve": 3000,
            "allow_inventory_funding": False,
        },
        "v44_advance_land_balanced": {
            **base,
            "last_hour": 2,
            "cash_reserve": 1500,
            "allow_inventory_funding": False,
        },
        "v44_advance_land_funded": {
            **base,
            "last_hour": 2,
            "cash_reserve": 1200,
            "allow_inventory_funding": True,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    actual = sha256(SOURCE)
    if actual != EXPECTED_SHA256:
        raise RuntimeError(f"V44 source hash mismatch: expected {EXPECTED_SHA256}, got {actual}")

    out_dir = args.out_dir if args.out_dir.is_absolute() else ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    source = SOURCE.read_text(encoding="utf-8")
    manifest = {
        "kind": "generated_v44_finite_land_planner_sources",
        "source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"),
        "source_sha256": actual,
        "variants": {},
    }
    for name, config in variant_configs().items():
        path = out_dir / f"{name}.py"
        body = source if config is None else build(source, config)
        path.write_text(body, encoding="utf-8", newline="\n")
        manifest["variants"][name] = {
            "path": str(path.resolve().relative_to(ROOT)).replace("\\", "/"),
            "sha256": sha256(path),
            "config": config,
        }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
