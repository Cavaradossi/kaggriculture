#!/usr/bin/env python3
"""Explain TOP10 basin axes with engine/ledger facts. Not a teacher."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.constants import (  # noqa: E402
    LAND_PRICES,
    SOURCE_HASH,
    STARTING_MONEY,
    TILES_PER_QUADRANT,
    WORKING_CAPITAL,
)
from src.agent.lib.prices import sale_price_path  # noqa: E402
from src.agent.planner_day import LAND_CASH_RESERVE  # noqa: E402

TILES_PER_ANIMAL = 2  # 1 occupancy + 1 pasture; COMPETITION_OVERVIEW animals table


def _revenue(item, qty, i0=10000):
    path = sale_price_path(item, int(qty), I0=i0)
    return int(sum(path)), int(path[-1]) if path else 0


def build_explain():
    fert266_sum, fert266_last = _revenue("FERTILIZER", 266)
    fert2000_sum, fert2000_last = _revenue("FERTILIZER", 2000)
    wheat370_sum, wheat370_last = _revenue("WHEAT", 370)
    wheat1100_sum, wheat1100_last = _revenue("WHEAT", 1100)
    prod_reserve = int(LAND_CASH_RESERVE) + int(WORKING_CAPITAL)
    first_land = int(LAND_PRICES[0])
    prod_need = first_land + prod_reserve
    pack_tetsuya = 8 * TILES_PER_ANIMAL + 13
    pack_dump = 6 * TILES_PER_ANIMAL + 19

    edges = [
        {
            "id": "engine_first_land_price",
            "claim": "First paid quadrant costs 1000 cash in the pinned engine.",
            "status": "engine_derived",
            "synthesize": "allow_as_option",
            "evidence": {
                "LAND_PRICES[0]": first_land,
                "source_hash": SOURCE_HASH,
            },
        },
        {
            "id": "production_land_reserve_delay",
            "claim": (
                "Production first-land needs cash >= 1000 + LAND_CASH_RESERVE + "
                "WORKING_CAPITAL (=2000) and herd>=5 and day>=6. Extra 1000 "
                "reserve is policy, not an engine BUY_LAND rule."
            ),
            "status": "engine_derived",
            "synthesize": "allow_as_option",
            "evidence": {
                "LAND_CASH_RESERVE": int(LAND_CASH_RESERVE),
                "WORKING_CAPITAL": int(WORKING_CAPITAL),
                "production_cash_need": prod_need,
                "engine_cash_need": first_land,
                "first_land_min_herd": 5,
                "first_land_day": 6,
            },
        },
        {
            "id": "land2_day_6_7_feasible",
            "claim": (
                "TOP10 land2 day 6/7 is engine-feasible (cash>=1000). Local "
                "land2 day 8 is explained by the production 2000 cash gate, "
                "not by missing TOP10 imitation."
            ),
            "status": "engine_derived",
            "synthesize": "allow_as_option",
            "evidence": {
                "observe_land2_tetsuya": 7,
                "observe_land2_others": 6,
                "production_typical_land2": "8 or 9 (yarn14 public catalog)",
            },
        },
        {
            "id": "land2_cash_regimes",
            "claim": (
                "Tight leftover 200-670 after/at land2 cannot keep the "
                "production 1000 post-land reserve. tetsuya ~2127 is enough "
                "for that reserve. Both are legal engine cash paths from "
                "STARTING_MONEY=3000 plus early sales."
            ),
            "status": "engine_derived",
            "synthesize": "allow_as_option",
            "evidence": {
                "STARTING_MONEY": STARTING_MONEY,
                "tight_observe": "200-670",
                "tetsuya_observe": 2127,
            },
        },
        {
            "id": "day6_tile_packing",
            "claim": (
                "8 herd + 13 crop uses 29 tiles at 2 tiles/animal; 6 herd + 19 "
                "crop uses 31. Both exceed one 25-tile quadrant, so day6 "
                "boards in those basins require the second quadrant (or a "
                "weaker occupancy model)."
            ),
            "status": "engine_derived",
            "synthesize": "forbid_as_label",
            "note": (
                "Feasibility only. Ranking crop-heavy vs herd-heavy still "
                "needs engine counterfactual; do not clone either basin."
            ),
            "evidence": {
                "TILES_PER_QUADRANT": TILES_PER_QUADRANT,
                "TILES_PER_ANIMAL": TILES_PER_ANIMAL,
                "tetsuya_tiles": pack_tetsuya,
                "dump_tiles": pack_dump,
            },
        },
        {
            "id": "fertilizer_price_path",
            "claim": (
                "Selling 266 vs 2000 fertilizer is two points on the same "
                "pinned linear curve. Dumping 2000 units drives the last "
                "unit to the floor; 266 does not. This explains why both "
                "sell scales can exist. It does not rank dump vs withhold."
            ),
            "status": "engine_derived",
            "synthesize": "allow_as_option",
            "evidence": {
                "fert_266_revenue": fert266_sum,
                "fert_266_last_unit": fert266_last,
                "fert_2000_revenue": fert2000_sum,
                "fert_2000_last_unit": fert2000_last,
            },
        },
        {
            "id": "wheat_sell_scale",
            "claim": "Wheat 370 vs 1100 is likewise a shared-market path length, not a behavior label.",
            "status": "engine_derived",
            "synthesize": "allow_as_option",
            "evidence": {
                "wheat_370_revenue": wheat370_sum,
                "wheat_370_last_unit": wheat370_last,
                "wheat_1100_revenue": wheat1100_sum,
                "wheat_1100_last_unit": wheat1100_last,
            },
        },
        {
            "id": "concentrated_sell_day_10_vs_13",
            "claim": (
                "Melon/strawberry first_yield_day=10 can put a mass sell on "
                "day 10. Day 13 may be a later cohort. Which window wins is "
                "not implied by the yield table alone."
            ),
            "status": "empirical_hypothesis",
            "synthesize": "forbid_as_label",
            "evidence": {
                "MELON.first_yield_day": 10,
                "STRAWBERRY.first_yield_day": 10,
                "observe_tetsuya": 13,
                "observe_dump": 10,
            },
        },
        {
            "id": "hands_zero_and_hire_counts",
            "claim": "day6 hands=0 and hire≈277 are observation/schema artifacts.",
            "status": "metric_defect",
            "synthesize": "forbid_as_label",
            "evidence": {
                "hands": "hour-0 obs may omit farm.hands",
                "hire_orders": "counts HIRE ops, not unique crew",
            },
        },
        {
            "id": "market_opp_not_closed",
            "claim": (
                "tetsuya low-fert and dump high-fert coexist at the public "
                "frontier. MARKET-01/OPP-01 stay OPEN/PORTFOLIO_FROZEN."
            ),
            "status": "engine_derived",
            "synthesize": "forbid_as_label",
            "evidence": {
                "reason": "shared inventory curve is real; current bottleneck is reaching those boards",
            },
        },
    ]
    allowed = [
        e["id"] for e in edges
        if e["status"] == "engine_derived" and e["synthesize"] == "allow_as_option"
    ]
    return {
        "kind": "explain_frozen",
        "protocol": "MODELING.md §2.3 Explain",
        "not_teacher": True,
        "source_hash": SOURCE_HASH,
        "infer_grid": "infer_grid.json",
        "edges": edges,
        "synthesize_allowed_edge_ids": allowed,
        "synthesize_forbidden": [
            "clone_tetsuya_actions",
            "clone_dump_fert_qty",
            "strategy_json_cartesian",
            "behavior_label",
        ],
    }


def main():
    report = build_explain()
    out = os.path.join(
        ROOT, "src", "agent", "experiments", "results",
        "oracle_above_frontier", "explain_frozen.json",
    )
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("explain_frozen", out)
    print("allowed", report["synthesize_allowed_edge_ids"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
