"""Test the town-shop-draw hypothesis for the crash / healthy split.

Engine facts (kaggriculture 1.32.7):
  * every ``townShopUnlockInterval`` (default 3) days the town unlocks one shop,
    drawn with replacement, up to ``MAX_SHOP_INSTANCES`` = 8
  * every ``townShopSellInterval`` (default 4) steps each unlocked shop consumes
    its product list; single-product shops consume 2 units
  * every ``townCenterSellInterval`` (default 24) steps the town center consumes
    1 unit of every product except FERTILIZER

The draw is environment RNG driven, therefore exogenous to both players and
identical for both seats within one episode. If the realised per-product town
demand explains the price collapse - and therefore the reward split - the
collapse is *forecastable* rather than random, because the shop list is
visible in ``observation.town.unlocked_shops`` from the day each shop opens.

For every episode this tool reports:
  * the shop list and the derived per-product units/day demand
  * the day-by-day net town inventory change for each product
  * the realised end price

and then correlates the per-product demand with final reward across all
public episodes of the submission.

Offline diagnostic only.

Usage::

    python tools/attribute_shop_draw.py
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_CATALOG = os.path.join(REPO, "replay_catalog", "submissions", "55931105.json")
DEFAULT_TRACE = os.path.join(
    REPO, "replay_catalog", "references", "55931105-crash-diagnosis.json"
)
DEFAULT_REPLAY_DIR = os.path.join(REPO, "replay", "submissions", "55931105", "episodes")

# Engine constants (kaggriculture 1.32.7).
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
CONSUMES_PER_DAY = 24 // 4          # 6 shop consumptions per day
CENTER_PER_DAY = 24 // 24           # 1 town-center consumption per day


def shop_demand(shops):
    """Units/day the town consumes of each product for a given shop list."""
    d = {p: CENTER_PER_DAY for p in PRODUCTS}
    for name in shops:
        products = SHOPS.get(name)
        if not products:
            continue
        mult = 2 if len(products) == 1 else 1
        for item in products:
            d[item] = d.get(item, 0) + mult * CONSUMES_PER_DAY
    return d


def episode_shop_path(path, seat):
    with open(path, encoding="utf-8") as fh:
        steps = json.load(fh)["steps"]
    out = []
    for day in range(30):
        idx = day * 24 + 23
        if idx >= len(steps):
            break
        obs = steps[idx][seat]["observation"]
        m = obs["market"]
        out.append({
            "day": day,
            "shops": list(obs.get("town", {}).get("unlocked_shops", [])),
            "inv": dict(m.get("inventory", {})),
            "prices": dict(m.get("prices", {})),
        })
    return out


def med(v):
    return statistics.median(v) if v else float("nan")


def f(v, nd=0):
    if v != v:
        return "     -"
    return f"{v:,.{nd}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--catalog", default=DEFAULT_CATALOG)
    ap.add_argument("--trace", default=DEFAULT_TRACE)
    ap.add_argument("--replay-dir", default=DEFAULT_REPLAY_DIR)
    ap.add_argument("--all", action="store_true",
                    help="use every public episode, not just the 20 traced ones")
    args = ap.parse_args()

    cat = json.load(open(args.catalog, encoding="utf-8"))
    trace = json.load(open(args.trace, encoding="utf-8"))
    t_eps = trace["episodes"]

    eps = {}
    for e in cat.get("episodes", []):
        eid = str(e.get("episode_id") or e.get("id"))
        if e.get("self_play"):
            continue
        eps[eid] = e

    def _seat_of(e, eid):
        if eid in t_eps:
            return t_eps[eid]["our_seat"]
        seats = e.get("our_seats") or []
        return seats[0] if seats else 0

    def _reward_of(e, eid):
        if eid in t_eps:
            return t_eps[eid]["our_reward"]
        seats = e.get("our_seats") or []
        rewards = e.get("rewards") or []
        for s in seats:
            if isinstance(s, int) and s < len(rewards):
                return rewards[s]
        return 0.0

    if args.all:
        ids = [k for k in eps if os.path.exists(
            os.path.join(args.replay_dir, f"episode-{k}-replay.json"))]
        cohort = {k: ("crash" if k in t_eps and t_eps[k]["cohort"] == "crash"
                      else "other") for k in ids}
        seat = {k: _seat_of(eps[k], k) for k in ids}
        reward = {k: _reward_of(eps[k], k) for k in ids}
    else:
        ids = list(t_eps.keys())
        cohort = {k: t_eps[k]["cohort"] for k in ids}
        seat = {k: t_eps[k]["our_seat"] for k in ids}
        reward = {k: t_eps[k]["our_reward"] for k in ids}

    print(f"episodes: {len(ids)}")

    rows = []
    for k in ids:
        path = os.path.join(args.replay_dir, f"episode-{k}-replay.json")
        if not os.path.exists(path):
            continue
        tr = episode_shop_path(path, seat[k])
        if not tr:
            continue
        shops = tr[-1]["shops"]
        dem = shop_demand(shops)
        rows.append({
            "id": k,
            "cohort": cohort[k],
            "reward": reward[k],
            "seat": seat[k],
            "shops": shops,
            "demand": dem,
            "trace": tr,
        })

    print(f"traced   : {len(rows)}\n")

    # ---- shop composition by cohort ---------------------------------------
    print("=" * 92)
    print("  TOWN SHOP DRAW at end of game (counts across episodes)")
    print("=" * 92)
    crash = [r for r in rows if r["cohort"] == "crash"]
    other = [r for r in rows if r["cohort"] != "crash"]
    cc, oc = Counter(), Counter()
    for r in crash:
        cc.update(r["shops"])
    for r in other:
        oc.update(r["shops"])
    print(f"  {'shop':<18} {'crash':>8} {'healthy':>9} {'delta':>8}")
    for name in sorted(SHOPS):
        print(f"  {name:<18} {cc.get(name,0):>8} {oc.get(name,0):>9} "
              f"{cc.get(name,0)-oc.get(name,0):>8}")

    # ---- derived demand by cohort -----------------------------------------
    print("\n" + "=" * 92)
    print("  TOWN DEMAND  units/day (median across episodes)")
    print("=" * 92)
    print(f"  {'product':<12} {'crash':>9} {'healthy':>9} {'delta':>9} {'ratio':>7}")
    for p in PRODUCTS:
        c = med([r["demand"].get(p, 0) for r in crash])
        h = med([r["demand"].get(p, 0) for r in other])
        ratio = c / h if h else float("nan")
        print(f"  {p:<12} {f(c,1):>9} {f(h,1):>9} {f(c-h,1):>9} {ratio:>7.2f}")

    # ---- demand vs reward correlation over public episodes ----------------
    if args.all:
        print("\n" + "=" * 92)
        print("  REWARD BY REALISED MILK+WOOL+STRAWBERRY DEMAND (all public eps)")
        print("=" * 92)
        rows.sort(key=lambda r: r["demand"].get("MILK", 0))
        print(f"  {'id':>10} {'seat':>4} {'reward':>9} "
              f"{'dMILK':>6} {'dWOOL':>6} {'dSTRW':>6} {'dMELON':>7}")
        for r in rows:
            d = r["demand"]
            print(f"  {r['id']:>10} {r['seat']:>4} {r['reward']:>9,.0f} "
                  f"{d.get('MILK',0):>6} {d.get('WOOL',0):>6} "
                  f"{d.get('STRAWBERRY',0):>6} {d.get('MELON',0):>7}")

        def corr(xs, ys):
            n = len(xs)
            if n < 3:
                return float("nan")
            mx, my = sum(xs) / n, sum(ys) / n
            num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
            dx = sum((x - mx) ** 2 for x in xs) ** 0.5
            dy = sum((y - my) ** 2 for y in ys) ** 0.5
            return num / (dx * dy) if dx and dy else float("nan")

        rew = [r["reward"] for r in rows]
        print("\n  Pearson r (reward vs demand):")
        for p in PRODUCTS:
            r_ = corr([r["demand"].get(p, 0) for r in rows], rew)
            print(f"    {p:<12} r = {r_:>6.3f}")
        combo = [r["demand"].get("MILK", 0) + r["demand"].get("WOOL", 0)
                 + r["demand"].get("STRAWBERRY", 0) for r in rows]
        print(f"    {'MILK+WOOL+STRW':<12} r = {corr(combo, rew):>6.3f}")


if __name__ == "__main__":
    main()
