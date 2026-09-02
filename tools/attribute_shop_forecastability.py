"""Can the agent act on the shop draw *before* the outcome is decided?

``attribute_shop_leverage.py`` correlated final reward with the town demand
derived from the **final** shop list. That is hindsight: the agent only ever
sees the shops unlocked so far (days 3, 6, 9, 12, 15, 18, 21, 24). If the
correlation only appears with the complete list, the draw is not actionable.

This tool recomputes the correlation using the shop list as it stood at each
observation day, so the numbers describe what an online agent could actually
know at decision time. It also reports how early the strawberry-shop count
separates the eventual winners from the eventual losers, because strawberry
demand was the strongest single predictor.

A result is only actionable if demand estimated at a day well before the
planting deadline still separates outcomes.

Offline diagnostic only.

Usage::

    python tools/attribute_shop_forecastability.py
"""

from __future__ import annotations

import argparse
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CATALOG = os.path.join(REPO, "replay_catalog", "submissions", "55931105.json")
DEFAULT_TRACE = os.path.join(
    REPO, "replay_catalog", "references", "55931105-crash-diagnosis.json"
)
DEFAULT_REPLAY_DIR = os.path.join(REPO, "replay", "submissions", "55931105", "episodes")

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
STRAWBERRY_SHOPS = {"BRUNCH_SPOT", "ICE_CREAM_SHOP", "SMOOTHIE_SHOP",
                    "FARMERS_MARKET"}
PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL"]
CONSUMES_PER_DAY = 24 // 4
CENTER_PER_DAY = 24 // 24
SHOP_DAYS = (3, 6, 9, 12, 15, 18, 21, 24)


def shop_demand(shops):
    d = {p: CENTER_PER_DAY for p in PRODUCTS}
    for name in shops:
        products = SHOPS.get(name)
        if not products:
            continue
        mult = 2 if len(products) == 1 else 1
        for item in products:
            d[item] = d.get(item, 0) + mult * CONSUMES_PER_DAY
    return d


def shops_by_day(path, seat):
    """Shop list visible at the end of each day."""
    with open(path, encoding="utf-8") as fh:
        steps = json.load(fh)["steps"]
    out = {}
    for day in range(30):
        idx = day * 24 + 23
        if idx >= len(steps):
            break
        out[day] = list(steps[idx][seat]["observation"].get(
            "town", {}).get("unlocked_shops", []))
    return out


def corr(xs, ys):
    n = len(xs)
    if n < 3:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs) ** 0.5
    dy = sum((y - my) ** 2 for y in ys) ** 0.5
    return num / (dx * dy) if dx and dy else float("nan")


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5
    return ((c - m) / d, (c + m) / d)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default=DEFAULT_CATALOG)
    ap.add_argument("--trace", default=DEFAULT_TRACE)
    ap.add_argument("--replay-dir", default=DEFAULT_REPLAY_DIR)
    args = ap.parse_args()

    cat = json.load(open(args.catalog, encoding="utf-8"))
    trace = json.load(open(args.trace, encoding="utf-8"))
    t_eps = trace["episodes"]

    rows = []
    for e in cat.get("episodes", []):
        if e.get("self_play"):
            continue
        eid = str(e["episode_id"])
        path = os.path.join(args.replay_dir, f"episode-{eid}-replay.json")
        if not os.path.exists(path):
            continue
        seat = (t_eps[eid]["our_seat"] if eid in t_eps
                else (e.get("our_seats") or [0])[0])
        rewards = e.get("rewards") or []
        if len(rewards) < 2:
            continue
        rows.append({
            "id": eid,
            "seat": seat,
            "our": rewards[seat],
            "opp": rewards[1 - seat],
            "margin": rewards[seat] - rewards[1 - seat],
            "shops_by_day": shops_by_day(path, seat),
        })

    print(f"episodes: {len(rows)}\n")
    our = [r["our"] for r in rows]
    mar = [r["margin"] for r in rows]

    print("=" * 92)
    print("  r(reward, demand estimated from shops visible at END of day D)")
    print("=" * 92)
    print(f"  {'day':>4} {'nShops':>7} {'STRAWBERRY':>11} {'MILK':>8} "
          f"{'M+W+S':>8} {'r(margin,STRW)':>15}")
    for day in SHOP_DAYS:
        dem = [shop_demand(r["shops_by_day"].get(day, [])) for r in rows]
        s = [d.get("STRAWBERRY", 0) for d in dem]
        m = [d.get("MILK", 0) for d in dem]
        c = [d.get("MILK", 0) + d.get("WOOL", 0) + d.get("STRAWBERRY", 0)
             for d in dem]
        nshops = sum(len(r["shops_by_day"].get(day, [])) for r in rows) / len(rows)
        print(f"  {day:>4} {nshops:>7.2f} {corr(s, our):>11.3f} "
              f"{corr(m, our):>8.3f} {corr(c, our):>8.3f} {corr(s, mar):>15.3f}")

    print("\n" + "=" * 92)
    print("  STRAWBERRY SHOP COUNT AT DAY 12  vs  OUTCOME")
    print("=" * 92)
    for probe_day in (9, 12, 15):
        print(f"\n  -- shops visible at end of day {probe_day} --")
        bands = {}
        for r in rows:
            sh = r["shops_by_day"].get(probe_day, [])
            k = sum(1 for s in sh if s in STRAWBERRY_SHOPS)
            bands.setdefault(k, []).append(r)
        print(f"  {'nStrShops':>10} {'n':>3} {'ourMean':>9} {'oppMean':>9} "
              f"{'margin':>9} {'W-L':>7} {'winRate':>8} {'Wilson95':>16}")
        for k in sorted(bands):
            g = bands[k]
            n = len(g)
            om = sum(x["our"] for x in g) / n
            pm = sum(x["opp"] for x in g) / n
            mm = sum(x["margin"] for x in g) / n
            w = sum(1 for x in g if x["margin"] > 0)
            lo, hi = wilson(w, n)
            print(f"  {k:>10} {n:>3} {om:>9,.0f} {pm:>9,.0f} {mm:>9,.0f} "
                  f"{w}-{n-w:<5} {w/n:>8.2f} [{lo:.2f},{hi:.2f}]")


if __name__ == "__main__":
    main()
