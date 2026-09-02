"""Is the town-shop draw exploitable, or just shared luck?

``attribute_shop_draw.py`` showed that realised town demand correlates with
our reward at r ~= 0.70 across the 34 public episodes. That correlation is
only *actionable* if it is asymmetric: if the opponent's reward moves by the
same amount, then adapting to the draw earns us nothing in head-to-head terms,
because the public score comes from beating opponents, not from absolute money.

For every public episode this tool reports:

* our reward, the opponent reward, and the paired margin (ours - opponent)
* realised per-product town demand
* the day on which each shop first appears in ``town.unlocked_shops``

and then correlates demand against all three outcomes.

Interpretation:
* demand vs our reward strongly positive  -> the draw moves our income
* demand vs *margin* still positive       -> the draw is exploitable: we gain
                                             more than the opponent does
* demand vs margin ~ 0                    -> shared luck; adapting is a
                                             zero-sum-neutral change unless we
                                             out-adapt the field

Offline diagnostic only.

Usage::

    python tools/attribute_shop_leverage.py
"""

from __future__ import annotations

import argparse
import json
import os
from collections import Counter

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
PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL"]
CONSUMES_PER_DAY = 24 // 4
CENTER_PER_DAY = 24 // 24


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


def shop_open_days(path, seat):
    """Day each shop instance first becomes visible."""
    with open(path, encoding="utf-8") as fh:
        steps = json.load(fh)["steps"]
    seen = Counter()
    firsts = []
    for day in range(30):
        idx = day * 24 + 23
        if idx >= len(steps):
            break
        shops = steps[idx][seat]["observation"].get("town", {}).get(
            "unlocked_shops", [])
        if len(shops) > sum(seen.values()):
            cur = Counter(shops)
            for name, n in cur.items():
                while seen[name] < n:
                    seen[name] += 1
                    firsts.append((day, name))
    return firsts


def corr(xs, ys):
    n = len(xs)
    if n < 3:
        return float("nan")
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = sum((x - mx) ** 2 for x in xs) ** 0.5
    dy = sum((y - my) ** 2 for y in ys) ** 0.5
    return num / (dx * dy) if dx and dy else float("nan")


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
    open_days = []
    for e in cat.get("episodes", []):
        if e.get("self_play"):
            continue
        eid = str(e["episode_id"])
        path = os.path.join(args.replay_dir, f"episode-{eid}-replay.json")
        if not os.path.exists(path):
            continue
        if eid in t_eps:
            seat = t_eps[eid]["our_seat"]
        else:
            seats = e.get("our_seats") or []
            seat = seats[0] if seats else 0
        rewards = e.get("rewards") or []
        if len(rewards) < 2:
            continue
        our = rewards[seat]
        opp = rewards[1 - seat]
        firsts = shop_open_days(path, seat)
        open_days.extend(firsts)
        shops = [n for _, n in firsts]
        rows.append({
            "id": eid,
            "seat": seat,
            "our": our,
            "opp": opp,
            "margin": our - opp,
            "demand": shop_demand(shops),
            "n_shops": len(shops),
            "firsts": firsts,
        })

    print(f"episodes: {len(rows)}\n")

    print("=" * 88)
    print("  SHOP UNLOCK SCHEDULE  (day each instance first visible)")
    print("=" * 88)
    by_day = {}
    for day, name in open_days:
        by_day.setdefault(day, Counter())[name] += 1
    for day in sorted(by_day):
        print(f"  day {day:>2}: {dict(by_day[day])}")
    days = sorted(d for d, _ in open_days)
    print(f"\n  unlock days observed: {sorted(set(days))}")
    print(f"  mean shops per episode: "
          f"{sum(r['n_shops'] for r in rows)/len(rows):.2f}")

    print("\n" + "=" * 88)
    print("  CORRELATION WITH REALISED TOWN DEMAND")
    print("=" * 88)
    our_r = [r["our"] for r in rows]
    opp_r = [r["opp"] for r in rows]
    mar = [r["margin"] for r in rows]
    print(f"  {'product':<12} {'r(our)':>9} {'r(opp)':>9} {'r(margin)':>11}")
    for p in PRODUCTS:
        d = [r["demand"].get(p, 0) for r in rows]
        print(f"  {p:<12} {corr(d, our_r):>9.3f} {corr(d, opp_r):>9.3f} "
              f"{corr(d, mar):>11.3f}")
    combo = [r["demand"].get("MILK", 0) + r["demand"].get("WOOL", 0)
             + r["demand"].get("STRAWBERRY", 0) for r in rows]
    print(f"  {'MILK+WOOL+STRW':<12} {corr(combo, our_r):>9.3f} "
          f"{corr(combo, opp_r):>9.3f} {corr(combo, mar):>11.3f}")
    tot = [sum(r["demand"].values()) for r in rows]
    print(f"  {'TOTAL':<12} {corr(tot, our_r):>9.3f} {corr(tot, opp_r):>9.3f} "
          f"{corr(tot, mar):>11.3f}")

    print("\n" + "=" * 88)
    print("  OUR REWARD / OPPONENT REWARD BY STRAWBERRY DEMAND BAND")
    print("=" * 88)
    bands = {}
    for r in rows:
        bands.setdefault(r["demand"].get("STRAWBERRY", 0), []).append(r)
    print(f"  {'dSTRW':>6} {'n':>3} {'ourMean':>9} {'oppMean':>9} "
          f"{'marginMean':>11} {'winRate':>8}")
    for k in sorted(bands):
        g = bands[k]
        n = len(g)
        om = sum(x["our"] for x in g) / n
        pm = sum(x["opp"] for x in g) / n
        mm = sum(x["margin"] for x in g) / n
        wr = sum(1 for x in g if x["margin"] > 0) / n
        print(f"  {k:>6} {n:>3} {om:>9,.0f} {pm:>9,.0f} {mm:>11,.0f} {wr:>8.2f}")

    print("\n" + "=" * 88)
    print("  OUR REWARD / OPPONENT REWARD BY MILK DEMAND BAND")
    print("=" * 88)
    bands = {}
    for r in rows:
        bands.setdefault(r["demand"].get("MILK", 0), []).append(r)
    print(f"  {'dMILK':>6} {'n':>3} {'ourMean':>9} {'oppMean':>9} "
          f"{'marginMean':>11} {'winRate':>8}")
    for k in sorted(bands):
        g = bands[k]
        n = len(g)
        om = sum(x["our"] for x in g) / n
        pm = sum(x["opp"] for x in g) / n
        mm = sum(x["margin"] for x in g) / n
        wr = sum(1 for x in g if x["margin"] > 0) / n
        print(f"  {k:>6} {n:>3} {om:>9,.0f} {pm:>9,.0f} {mm:>11,.0f} {wr:>8.2f}")


if __name__ == "__main__":
    main()
