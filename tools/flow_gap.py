#!/usr/bin/env python3
"""Compare OUR realised product flow against the top-player flow profile.

Motivation
----------
`tools/analyze_shop_causality.py` showed that the top-20 and bottom-20 seats of
the top-live replay set run an essentially IDENTICAL crop mix
(WHEAT ~136 plants, STRAWBERRY ~36, MELON ~19, zero CARROT/TOMATO/EGG).  The
separation between a 128k game and a 60k game is therefore not the mix, it is
realised throughput -- above all WHEAT units delivered to market (665 vs 457).

So the useful question is not "what do they plant" (copying that regressed our
smoke reward from 101457 to 72729) but "which of our flows is short, and what
physically limits it".  This script runs our packaged agent for a full episode
and tallies, per product: units SOLD, mean realised unit price, revenue, and
per crop: PLANT actions issued.  Output is directly comparable to the top-20
profile printed by analyze_shop_causality.py.
"""
from __future__ import annotations

import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

TOP20 = {  # mean units/episode, top-20 seats, median reward 128633
    "WHEAT": 665.1, "CARROT": 0.0, "TOMATO": 0.0, "STRAWBERRY": 301.5,
    "MELON": 117.9, "EGG": 0.0, "MILK": 290.2, "WOOL": 139.6,
    "FERTILIZER": 263.9,
}
PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER"]


def main():
    seed = int(os.environ.get("SEED", "0"))
    opponent = os.environ.get("OPPONENT", "pass")
    env = make("kaggriculture", configuration={"seed": seed})
    env.run([os.path.join(ROOT, "main.py"), opponent])

    sold = defaultdict(int)
    revenue = defaultdict(float)
    planted = defaultdict(int)
    price_at = defaultdict(list)
    shops_final = []
    quad_day = {}

    for t, step in enumerate(env.steps):
        if not step:
            continue
        rec = step[0]
        obs = rec.observation if hasattr(rec, "observation") else {}
        market = (obs.get("market") or {}) if isinstance(obs, dict) else {}
        prices = market.get("prices") or {}
        town = (obs.get("town") or {}) if isinstance(obs, dict) else {}
        shops_final = list(town.get("unlocked_shops") or [])
        farms = (obs.get("farms") or []) if isinstance(obs, dict) else []
        if farms:
            n = len(list(farms[0].get("unlocked_quadrants") or ["NW"]))
            quad_day.setdefault(n, t // 24)
        action = getattr(rec, "action", None)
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
                sold[item] += qty
                p = float(prices.get(item, 0) or 0)
                revenue[item] += qty * p
                price_at[item].append(p)
        for grp in ("farmer", "hands"):
            entries = action.get(grp) or []
            if grp == "farmer":
                entries = [entries]
            for cmd in entries:
                if isinstance(cmd, (list, tuple)) and cmd and cmd[0] == "PLANT":
                    if len(cmd) > 1:
                        planted[cmd[1]] += 1

    reward = env.state[0].reward
    print("seed        :", seed, " opponent:", opponent)
    print("reward      :", reward)
    print("shops final :", shops_final)
    print("quadrant day:", dict(sorted(quad_day.items())))
    print()
    print(f"{'product':11} {'ours':>8} {'top20':>8} {'gap':>8} "
          f"{'avg_px':>7} {'revenue':>10} {'rev_share':>9}")
    total_rev = sum(revenue.values()) or 1.0
    for item in PRODUCTS:
        px = (sum(price_at[item]) / len(price_at[item])) if price_at[item] else 0.0
        print(f"{item:11} {sold[item]:8d} {TOP20[item]:8.0f} "
              f"{sold[item]-TOP20[item]:+8.0f} {px:7.1f} "
              f"{revenue[item]:10.0f} {100*revenue[item]/total_rev:8.1f}%")
    print(f"{'TOTAL':11} {sum(sold.values()):8d} "
          f"{sum(TOP20.values()):8.0f} {'':8} {'':7} {total_rev:10.0f}")
    print()
    print("PLANT actions:", dict(sorted(planted.items(), key=lambda kv: -kv[1])))

    out = os.environ.get("OUT_JSON")
    if out:
        with open(out, "w") as fh:
            json.dump({
                "seed": seed, "opponent": opponent, "reward": reward,
                "sold": dict(sold), "revenue": dict(revenue),
                "planted": dict(planted), "shops_final": shops_final,
                "quad_day": quad_day,
            }, fh, indent=1, sort_keys=True)
        print("wrote", out)


if __name__ == "__main__":
    main()
