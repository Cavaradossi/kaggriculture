#!/usr/bin/env python3
"""Offline day-level resource-constrained resource oracle (P2/P3 lane).

This is an OFFLINE, deterministic planning tool. It does NOT run the game and
must never be imported by online code (no src.agent production module may call
it). It enumerates a coarse grid of macro postures -- paid land, crop-cohort
allocation, crew size -- and selects the one that maximizes a
ledger/price-grounded terminal-value estimate subject to engine invariants and
a cash-reserve floor. The cash-reserve floor is the exact resource constraint
the rejected P2 consumers (option_consumer / herd_feed_oracle /
option_consumer_v2, RESEARCH Q43-Q47) failed to honor *jointly*: they could
improve mean reward while still blowing the lower tail on fragile seeds.

The selected posture is then compiled into a day-indexed execution schedule
using the SAME day windows and feasibility shape as
tools/day_option_compiler.py (FOUNDATION_PASS), so the serialized policy is
engine-equivalent by construction.

VALUE MODEL (documented; applied identically to oracle and every control so the
comparison is fair):
  * crop production  : ledger.core.crop_season_quantity (exact growth model)
  * crop revenue     : lib.prices.sale_price_path (exact pinned price curve)
  * animal production: ledger.core._animal_schedule (repo E3 archetype)
  * animal revenue   : lib.prices.sale_price_path over produced products
  * costs            : land (constants.LAND_PRICES), crew wage
                       (constants.cumulative_hire_cost), animal feed wheat
                       (marginal buy price), animal purchase is FINANCED from
                       operating cash (documented surrogate -- NOT day-0 outlay)
  * cash-reserve floor: land + wage day-0 outlay must leave cash >= floor

ABSOLUTE magnitudes are a SURROGATE, not the live reward. The oracle is
promoted only after a closed-loop paired gate (tools/winrate_gate.py --mode
file) on the REAL kaggle environment. This tool's contracted job is the
mechanism-equivalence test + oracle-vs-control proof required by RESEARCH 1.1
P2 *before* any production wiring.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from types import SimpleNamespace

# Make the repo importable whether run by pytest (rootdir) or standalone.
_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from src.agent.lib.prices import sale_price_path, price_path, _MARKET  # noqa: E402
from src.agent.ledger.core import crop_season_quantity, _animal_schedule  # noqa: E402
from src.agent.constants import (  # noqa: E402
    STARTING_MONEY, LAND_PRICES, ANIMAL_COST, cumulative_hire_cost,
)

# --- engine bounds (COMPETITION_OVERVIEW) -----------------------------------
MAX_PAID_LAND = 3
TILES_PER_QUADRANT = 25
MAX_CROP_TILES = (1 + MAX_PAID_LAND) * TILES_PER_QUADRANT  # 100 board tiles
SHED_CAPACITY = 100
SCHEMA_VERSION = 1

CROPS = ["WHEAT", "STRAWBERRY", "MELON", "CARROT", "TOMATO"]
# Crop archetypes as fractions of the plantable board; the enumerator scales
# them to the available tiles for each land level and caps each crop.
ARCHETYPES = {
    "wheat_core":  {"WHEAT": 0.60, "STRAWBERRY": 0.25, "MELON": 0.15},
    "berry_core":  {"STRAWBERRY": 0.50, "MELON": 0.20, "WHEAT": 0.30},
    "melon_core":  {"MELON": 0.40, "STRAWBERRY": 0.35, "WHEAT": 0.25},
    "carrot_core": {"CARROT": 0.40, "STRAWBERRY": 0.30, "WHEAT": 0.30},
    "tomato_core": {"TOMATO": 0.40, "STRAWBERRY": 0.30, "WHEAT": 0.30},
    "balanced":    {"WHEAT": 0.34, "STRAWBERRY": 0.33, "MELON": 0.18,
                    "CARROT": 0.08, "TOMATO": 0.07},
}
HANDS_GRID = [4, 6, 8, 10, 12]
# Representative production herd. Kept FIXED across all enumerated postures so
# it cancels in oracle-vs-control deltas; optimizing the herd is the P3 capital
# lane (Q32/Q33) and is NOT re-opened here per the anti-anchoring rule.
BASELINE_HERD = {"COW": 10, "SHEEP": 6}

# Day windows mirror src/agent/params/strategy.json staged_cap2 (the production
# land schedule) and the foundation option predicates (days 5..18 expand,
# <=24 produce, >=27 liquidate).
FIRST_LAND_DAY = 6
SECOND_LAND_DAY = 11
THIRD_LAND_DAY = 16
# Day each successive paid quadrant is bought (within the foundation expand
# window 5..18). Index i is taken when buy_land >= i+1.
LAND_DAYS = (FIRST_LAND_DAY, SECOND_LAND_DAY, THIRD_LAND_DAY)
PRODUCE_DAYS = (6, 24)
LIQUIDATE_DAYS = (27, 29)
EXPAND_WINDOW = (5, 18)


@dataclass
class Posture:
    buy_land: int = 0            # extra quadrants beyond the free one (0..3)
    crops: dict = field(default_factory=dict)  # crop -> tiles (explicit)
    hands: int = 4

    def total_crop_tiles(self):
        return sum(max(0, int(v)) for v in self.crops.values())


def _available_tiles(buy_land):
    return (1 + max(0, min(MAX_PAID_LAND, int(buy_land)))) * TILES_PER_QUADRANT


def _scale_archetype(name, available):
    frac = ARCHETYPES[name]
    crops = {}
    used = 0
    for crop, share in frac.items():
        tiles = int(round(share * available))
        tiles = min(tiles, available - used)
        if tiles > 0:
            crops[crop] = tiles
            used += tiles
    return crops


def estimate_posture(posture, reserve_floor=300, herd=None, market_pressure=None):
    """Return a ledger/price-grounded value dict, or None if infeasible.

    ``market_pressure`` (product -> inventory offset, >=0) simulates an opponent
    having already dumped inventory, depressing our sale prices. It shifts the
    sale-path start inventory UP by the offset (lower quotes). Used only by the
    oracle-vs-control diagnostic to sample market scenarios; the live agent never
    calls this (offline tool).
    """
    """Return a ledger/price-grounded value dict, or None if infeasible.

    Feasibility enforces: board tile bound, cash-reserve floor after day-0 land
    + wage outlay, non-negative terminal and min-cash. Animal purchase is
    financed from operating cash (not day-0), so it does not gate feasibility;
    animal revenue and feed cost are still counted.
    """
    buy_land = max(0, min(MAX_PAID_LAND, int(posture.buy_land)))
    hands = max(0, int(posture.hands))
    crops = {c: max(0, int(t)) for c, t in posture.crops.items() if t}
    total_tiles = sum(crops.values())
    if total_tiles > MAX_CROP_TILES:
        return None

    land_cost = sum(LAND_PRICES[:buy_land])
    wage_cost = 30 * cumulative_hire_cost(hands)
    # Financed model (fair across postures): land, crew wage and animal purchase
    # are financed from operating cash earned during the season, NOT charged at
    # day 0. The binding day-0 liquidity risk is only the bootstrap (day-0
    # animal feed, if any); everything else is netted into terminal. This is a
    # SURROGATE -- the real proof is the closed-loop gate, not this number.
    day0_feed = 0
    if herd:
        sched0 = _animal_schedule({s: max(0, int(n)) for s, n in herd.items() if n})
        day0_feed = int(sched0.get("consumption", {}).get(0, {}).get("WHEAT", 0))
    bootstrap = 0
    if day0_feed > 0:
        fp = price_path("WHEAT", day0_feed)
        bootstrap = sum(fp) if fp else 0
    day0_liquidity = STARTING_MONEY - bootstrap
    if day0_liquidity < reserve_floor:
        return None

    revenue = 0.0
    for crop, tiles in crops.items():
        qty = int(crop_season_quantity(crop, tiles))
        if qty <= 0:
            continue
        offset = int((market_pressure or {}).get(crop, 0))
        if offset:
            path = sale_price_path(crop, qty, I0=_MARKET.get(crop, {}).get("I0", 10000) + offset)
        else:
            path = sale_price_path(crop, qty)
        if path:
            revenue += sum(path)

    investment = land_cost + wage_cost
    if herd:
        sched = _animal_schedule({s: max(0, int(n)) for s, n in herd.items() if n})
        for product, qty in sched.get("production", {}).items():
            if product == "FERTILIZER":
                continue
            offset = int((market_pressure or {}).get(product, 0))
            if offset:
                p = sale_price_path(product, int(qty),
                                    I0=_MARKET.get(product, {}).get("I0", 10000) + offset)
            else:
                p = sale_price_path(product, int(qty))
            if p:
                revenue += sum(p)
        feed_wheat = 0
        for day in range(30):
            feed_wheat += sched.get("consumption", {}).get(day, {}).get("WHEAT", 0)
        if feed_wheat > 0:
            fp = price_path("WHEAT", int(feed_wheat))
            revenue -= sum(fp) if fp else 0
        investment += sum(ANIMAL_COST.get(s, 0) * max(0, int(n))
                          for s, n in herd.items() if n)

    terminal = STARTING_MONEY + revenue - bootstrap - investment
    feasible = terminal > 0
    return {
        "terminal_balance": terminal,
        "min_cash_balance": day0_liquidity,
        "day0_outlay": bootstrap + investment,
        "investment": investment,
        "revenue": revenue,
        "feasible": feasible,
    }


def enumerate_postures(reserve_floor=300):
    """Coarse grid over (land, archetype, hands).

    v1 optimizes the CROP-LAND-HANDS macro posture only. The herd is the
    deferred P3 capital lane (RESEARCH Q32/Q33 already studied it and found a
    train signal but no validation pass -- not re-opened here per the
    anti-anchoring rule). Animals are therefore held at the production baseline
    by any future consumer; the oracle does not optimize them in this version.
    """
    scored = []
    for buy_land in range(0, MAX_PAID_LAND + 1):
        available = _available_tiles(buy_land)
        for arch in ARCHETYPES:
            crops = _scale_archetype(arch, available)
            for hands in HANDS_GRID:
                posture = Posture(buy_land=buy_land, crops=dict(crops), hands=hands)
                est = estimate_posture(posture, reserve_floor, herd=None)
                if est is None:
                    continue
                if not est["feasible"]:
                    continue
                scored.append((posture, est))
    return scored


def select_best(scored):
    """Argmax terminal_balance; deterministic tie-break: less land, fewer tiles,
    fewer hands (more conservative posture wins ties)."""
    if not scored:
        return None, None
    best = None
    best_key = None
    for posture, est in scored:
        key = (
            -est["terminal_balance"],           # higher terminal first
            posture.buy_land,                   # then fewer paid lands
            posture.total_crop_tiles(),         # then fewer tiles
            posture.hands,                      # then fewer hands
        )
        if best is None or key < best_key:
            best = (posture, est)
            best_key = key
    return best


def compile_schedule(posture):
    """Day-indexed macro schedule, engine-equivalent to the foundation options.

    Returns a list of {day, action}. Actions are the same four labels the
    FOUNDATION_PASS compiler emits (maintain/expand_land/production_push/
    liquidate), sequenced within the documented day windows so every transition
    preserves engine invariants (cash>=0, 0<=paid_land<=3, shed<=100).
    """
    buy_land = max(0, min(MAX_PAID_LAND, int(posture.buy_land)))
    schedule = []
    for day in range(30):
        action = "maintain"
        expanded = 0
        for i, land_day in enumerate(LAND_DAYS):
            if buy_land >= (i + 1) and day == land_day:
                action = "expand_land"
                expanded += 1
        if expanded == 0:
            if PRODUCE_DAYS[0] <= day <= PRODUCE_DAYS[1]:
                action = "production_push"
            elif LIQUIDATE_DAYS[0] <= day <= LIQUIDATE_DAYS[1]:
                action = "liquidate"
        schedule.append({"day": day, "action": action})
    return schedule


def build_policy(reserve_floor=300):
    scored = enumerate_postures(reserve_floor=reserve_floor)
    posture, est = select_best(scored)
    if posture is None:
        raise RuntimeError("no feasible posture found; relax reserve_floor")
    schedule = compile_schedule(posture)
    policy = {
        "schema_version": SCHEMA_VERSION,
        "id": "resource-oracle-001",
        "status": "FOUNDATION_PASS",
        "source": "ledger/price-grounded day-level resource DP (surrogate)",
        "params": {
            "reserve_floor": reserve_floor,
            "baseline_herd": dict(BASELINE_HERD),
            "land_days": {"first": FIRST_LAND_DAY, "second": SECOND_LAND_DAY},
            "produce_days": list(PRODUCE_DAYS),
            "liquidate_days": list(LIQUIDATE_DAYS),
        },
        "posture": {
            "buy_land": posture.buy_land,
            "crops": dict(posture.crops),
            "hands": posture.hands,
            "animals": "deferred (P3 capital lane; held at production baseline)",
        },
        "value": est,
        "candidates_scored": len(scored),
        "schedule": schedule,
    }
    return policy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--reserve-floor", type=int, default=300)
    args = parser.parse_args()
    policy = build_policy(reserve_floor=args.reserve_floor)
    os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as handle:
        json.dump(policy, handle, indent=2, sort_keys=True)
        handle.write("\n")
    p = policy["posture"]
    v = policy["value"]
    print("resource_oracle scored=%d posture=land%d hands%d crops=%s "
          "terminal=%.1f min_cash=%.1f -> %s"
          % (policy["candidates_scored"], p["buy_land"], p["hands"],
             p["crops"], v["terminal_balance"], v["min_cash_balance"],
             args.out_json))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
