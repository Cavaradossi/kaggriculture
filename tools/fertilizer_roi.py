#!/usr/bin/env python3
"""Per-crop marginal value of one FERTILIZE action, derived from the engine.

WHY (causal, not imitative)
---------------------------
Top replays issue 43-72 FERTILIZE actions per episode; we issue ZERO -- we
COLLECT_FERTILIZER and then SELL it. Before copying the action count, work out
what the action is actually worth, per crop, from the engine's own arithmetic.

Two engine facts do the work:

  * FERTILIZER is the ONLY product with no sink. TOWN_CENTER_PRODUCTS excludes
    it (kaggriculture.py:101) and no SHOPS entry lists it, so town consumption
    never removes a unit. Market inventory is therefore monotonically
    non-decreasing in what we dump, and the quote only decays. Selling it is a
    wasting asset; its shadow price as an INPUT does not decay.

  * One FERTILIZE covers `day..day+2` inclusive (kaggriculture.py:468) and
    doubles the yield increment on WATERED days only:
      - non-ongoing: +2 instead of +1 per watered day inside the ripening
        window [ (max_yield_day+1)//2, max_yield_day ]  (engine:429)
      - ongoing: +2 instead of +1 on each production day, and ONLY if the tile
        was watered that day (engine:786)
    Both are clamped by min(max_yield, ...), so the doubling is worthless once a
    tile would reach its cap anyway.

Run:  ./.venv/bin/python tools/fertilizer_roi.py
"""
from __future__ import annotations

import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments.envs.kaggriculture.kaggriculture import (  # noqa: E402
    CROPS, MARKET_PARAMS,
)

FERT_BASE = MARKET_PARAMS["FERTILIZER"]["base"]


def nonongoing_units(spec, fertilized, water_every_day=True):
    """Lifetime units of one non-ongoing tile.

    yield_units starts at 1 (engine:210) and each WATER inside the window adds
    +1, or +2 when fertilized, clamped at max_yield.
    """
    ws = (spec["max_yield_day"] + 1) // 2
    window = list(range(ws, spec["max_yield_day"] + 1))
    units = 1
    for i, _age in enumerate(window):
        watered = water_every_day or (i % 2 == 0)
        if not watered:
            continue
        units = min(spec["max_yield"], units + (2 if fertilized else 1))
    return units


def ongoing_units(spec, fertilized, water_on_production=True):
    """Lifetime units of one ongoing tile, harvested after every production.

    Production days are ages first_yield_day + k*interval for k=0..max_yield-1
    (engine:776-784). Each production adds +1, or +2 when the tile was watered
    that day AND is fertilized. We harvest whenever units>0, so per-event yield
    is banked rather than clamped across events.
    """
    total = 0
    for _k in range(spec["max_yield"]):
        gain = 2 if (fertilized and water_on_production) else 1
        total += min(spec["max_yield"], gain)
    return total


def fert_units_needed(spec):
    """FERTILIZE actions needed to cover the productive days (1 unit = 3 days)."""
    if spec["ongoing"]:
        first, interval, n = spec["first_yield_day"], spec["interval"], spec["max_yield"]
        days = [first + k * interval for k in range(n)]
    else:
        ws = (spec["max_yield_day"] + 1) // 2
        days = list(range(ws, spec["max_yield_day"] + 1))
    # Greedy interval cover: each unit covers [d, d+2].
    covered_to, units = -1, 0
    for d in days:
        if d > covered_to:
            units += 1
            covered_to = d + 2
    return units, days


def main():
    print("Marginal value of FERTILIZE, per tile lifetime, at BASE prices")
    print("(FERTILIZER base = %d, i.e. the revenue given up per unit applied)\n" % FERT_BASE)
    hdr = (f"{'crop':<11}{'type':>9}{'base':>6}{'units_no':>9}{'units_fert':>11}"
           f"{'d_units':>8}{'fert_n':>7}{'gain':>8}{'cost':>7}{'net':>8}")
    print(hdr)
    print("-" * len(hdr))
    rows = []
    for crop, spec in CROPS.items():
        base = MARKET_PARAMS[crop]["base"]
        if spec["ongoing"]:
            u0 = ongoing_units(spec, False)
            u1 = ongoing_units(spec, True)
            kind = "ongoing"
        else:
            u0 = nonongoing_units(spec, False)
            u1 = nonongoing_units(spec, True)
            kind = "one-shot"
        n_fert, days = fert_units_needed(spec)
        d_units = u1 - u0
        gain = d_units * base
        cost = n_fert * FERT_BASE
        rows.append((crop, kind, base, u0, u1, d_units, n_fert, gain, cost, gain - cost, days))
        print(f"{crop:<11}{kind:>9}{base:>6}{u0:>9}{u1:>11}{d_units:>8}{n_fert:>7}"
              f"{gain:>8}{cost:>7}{gain - cost:>8}")

    print("\nProduction / ripening days per tile (age in days):")
    for r in rows:
        print(f"  {r[0]:<11} {r[10]}")

    print("\nRanked by net value of the fertilizer programme per tile:")
    for r in sorted(rows, key=lambda t: -t[9]):
        verdict = "FERTILIZE" if r[9] > 0 else "do not fertilize"
        print(f"  {r[0]:<11} net {r[9]:>+6}  ({verdict})")

    print("""
Reading:
  * The ONGOING crops are the only profitable sink. STRAWBERRY doubles a
    120-base product for two fertilizer units, TOMATO doubles a 60-base one.
    Their production days are known exactly and are sparse (interval 2 for
    strawberry), so one unit's 3-day window can cover two production days.
  * WHEAT/CARROT do gain units (their windows are shorter than their caps, so
    unfertilized they can NEVER reach max_yield) but not enough to beat the
    fertilizer's own base price at their low bases.
  * MELON gains nothing: its 7-day window already reaches the cap of 6 under
    daily watering, and the clamp eats the doubling.
  * NOTE the ongoing gain requires WATER on the production day as well
    (engine:786 `was_watered and fertilized`). Water alone gives +1, fertilizer
    alone gives +1 -- only the PAIR gives +2. scheduler_turn._needs_water
    currently refuses to water ongoing crops for yield ("Ongoing crops gain no
    yield from water"), so today neither half of the pair is in place.
""")


if __name__ == "__main__":
    main()
