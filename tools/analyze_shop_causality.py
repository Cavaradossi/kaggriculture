#!/usr/bin/env python3
"""Test the SHOP-DEMAND causal hypothesis against top-player replays.

Question we are answering
-------------------------
Our take-over review concluded "top players run 30-42 STRAWBERRY tiles", and a
naive copy of that (3 quadrants + strawberry scaling) REGRESSED seed-0 smoke
reward from 101457 to 72729.  So tile counts are the wrong unit of imitation.

The environment says market depth is not a crop property, it is a *town*
property:

  * ``_town_consume`` (kaggriculture.py:715) removes ``multiplier`` units of
    every product listed by every unlocked shop instance, every 4 turns, plus
    1 unit of every non-FERTILIZER product every 24 turns.
  * Shops unlock automatically every 3 days, drawn WITH REPLACEMENT from 8
    shops, capped at 8 instances, seeded by ``env.info["seed"]``.
  * MELON is in NO shop -- its only demand is 1/day from the town center.

So the *same* crop mix is excellent or worthless depending on which shops the
town happened to draw.  If top players are actually good (rather than lucky),
their per-product SELL volume should track that episode's shop demand, not a
fixed favourite crop.

This script measures, per replay:
  - the unlocked-shop timeline and the resulting per-product town demand,
  - each seat's realised SELL volume per product,
  - the rank correlation between demand and sold volume,
  - final scores,
so the imitation target becomes the *policy* (sell into town demand) rather
than the *artefact* (30 strawberry tiles).
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

SHOPS = {
    "BAKERY": ["EGG", "WHEAT"],
    "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
    "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"],
    "YARN_STORE": ["WOOL"],
    "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"],
    "PET_CAFE": ["CARROT"],
    "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
    "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
}
PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER"]
TOWN_CENTER_PRODUCTS = [p for p in PRODUCTS if p != "FERTILIZER"]
SHOP_INTERVAL = 4
CENTER_INTERVAL = 24
TOTAL_STEPS = 720


def shop_demand_curve(shop_timeline):
    """Total units of each product the town will consume over the episode.

    ``shop_timeline`` maps step -> shop multiset present from that step on.
    We integrate the real consumption rule over all 720 steps.
    """
    demand = defaultdict(int)
    steps = sorted(shop_timeline)
    for step in range(TOTAL_STEPS):
        # shops present at this step = latest snapshot at or before step
        snap = []
        for s in steps:
            if s <= step:
                snap = shop_timeline[s]
            else:
                break
        if step % SHOP_INTERVAL == 0:
            for shop in snap:
                products = SHOPS.get(shop) or []
                mult = 2 if len(products) == 1 else 1
                for item in products:
                    demand[item] += mult
        if step % CENTER_INTERVAL == 0:
            for item in TOWN_CENTER_PRODUCTS:
                demand[item] += 1
    return dict(demand)


def spearman(xs, ys):
    """Rank correlation without scipy."""
    def rank(vals):
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        r = [0.0] * len(vals)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    if len(xs) < 3:
        return None
    rx, ry = rank(xs), rank(ys)
    n = len(xs)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = sum((a - mx) ** 2 for a in rx) ** 0.5
    dy = sum((b - my) ** 2 for b in ry) ** 0.5
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def analyse(path):
    with open(path) as fh:
        rep = json.load(fh)
    steps = rep.get("steps") or []
    if not steps:
        return None

    shop_timeline = {}
    last_shops = None
    sells = [defaultdict(int), defaultdict(int)]
    buys = [defaultdict(int), defaultdict(int)]
    plants = [defaultdict(int), defaultdict(int)]
    land_days = [{}, {}]

    for t, step in enumerate(steps):
        if not step:
            continue
        rec0 = step[0]
        obs0 = rec0.get("observation") or {}
        town = obs0.get("town") or {}
        shops = list(town.get("unlocked_shops") or [])
        if shops != last_shops:
            shop_timeline[t] = shops
            last_shops = shops
        farms = obs0.get("farms") or []
        for seat, farm in enumerate(farms[:2]):
            quads = farm.get("unlocked_quadrants") or ["NW"]
            n = len(list(quads))
            if n not in land_days[seat]:
                land_days[seat][n] = t // 24

        for seat, rec in enumerate(step[:2]):
            action = rec.get("action") or {}
            if not isinstance(action, dict):
                continue
            for order in (action.get("market") or []):
                if not isinstance(order, (list, tuple)) or len(order) < 3:
                    continue
                op, item, qty = order[0], order[1], order[2]
                try:
                    qty = int(qty)
                except (TypeError, ValueError):
                    continue
                if op == "SELL":
                    sells[seat][item] += qty
                elif op == "BUY_PRODUCT":
                    buys[seat][item] += qty
            for grp in ("farmer", "hands"):
                entries = action.get(grp) or []
                if grp == "farmer":
                    entries = [entries]
                for cmd in entries:
                    if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "PLANT":
                        if len(cmd) > 1:
                            plants[seat][cmd[1]] += 1

    if not shop_timeline:
        shop_timeline = {0: []}
    demand = shop_demand_curve(shop_timeline)

    final = steps[-1]
    rewards = []
    for rec in final[:2]:
        rewards.append(rec.get("reward"))

    return {
        "path": os.path.relpath(path, ROOT),
        "shops_final": shop_timeline[max(shop_timeline)],
        "shop_timeline": {str(k): v for k, v in shop_timeline.items()},
        "demand": demand,
        "sells": [dict(s) for s in sells],
        "buys": [dict(b) for b in buys],
        "plants": [dict(p) for p in plants],
        "land_days": land_days,
        "rewards": rewards,
    }


def main():
    root = os.path.join(ROOT, "replay", "reference", "top-live")
    targets = []
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if name.endswith(".json"):
                targets.append(os.path.join(dirpath, name))
    targets.sort()
    limit = int(os.environ.get("LIMIT", "0"))
    if limit:
        targets = targets[:limit]

    results = []
    for path in targets:
        try:
            res = analyse(path)
        except Exception as exc:  # noqa: BLE001
            print("SKIP", os.path.basename(path), type(exc).__name__, exc)
            continue
        if res:
            results.append(res)
            print("OK  ", os.path.relpath(path, ROOT), "reward=", res["rewards"])

    out = os.path.join(ROOT, "replay_catalog", "references", "shop-causality.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        json.dump(results, fh, indent=1, sort_keys=True)
    print("\nwrote", os.path.relpath(out, ROOT), len(results), "episodes")

    # --- aggregate: does sold volume track town demand? -------------------
    rhos = []
    for res in results:
        for seat in (0, 1):
            items = [p for p in PRODUCTS if p != "FERTILIZER"]
            d = [res["demand"].get(i, 0) for i in items]
            s = [res["sells"][seat].get(i, 0) for i in items]
            if sum(s) == 0:
                continue
            rho = spearman(d, s)
            if rho is not None:
                rhos.append((rho, res["rewards"][seat] if seat < len(res["rewards"]) else None))
    if rhos:
        vals = [r for r, _ in rhos]
        vals.sort()
        mid = vals[len(vals) // 2]
        print("demand-vs-sold spearman: n=%d median=%.3f min=%.3f max=%.3f"
              % (len(vals), mid, vals[0], vals[-1]))


if __name__ == "__main__":
    main()
