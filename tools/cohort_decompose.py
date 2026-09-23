#!/usr/bin/env python3
"""Per-product replay decomposition for the cohort challenger vs champion.

Reproduces a deterministic (candidate vs champion) episode with a full
env.toJSON() replay capture, then decomposes BOTH seats by product:

  * gross production (inventory-flow estimate: sum of positive inv deltas
    corrected for same-step buys/sells -- robust to terminal liquidation)
  * sold qty / sold cash / realized avg price / price ratio vs base
  * peak inventory held (stranded potential) and end inventory
  * land-expansion timeline (detected via unlocked_quadrants growth) and
    per-quadrant end-state crop counts, plus a transparent ESTIMATE of the
    2nd-land marginal cashflow

Usage:
  .venv/bin/python tools/cohort_decompose.py --seed 8 --staged-cap2 \
      --p1 .wt_fert_base/main.py \
      --replay-out replay/references/cohort-decompose/seed8.json \
      --out replay_catalog/references/cohort-decompose-seed8.json

  .venv/bin/python tools/cohort_decompose.py --load <replay.json> --out <analysis.json>
"""
import argparse
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.constants import (
    CROPS, MARKET_BASE, LAND_PRICES, BOARD_SIZE, TURNS_PER_DAY,
)
from src.agent.ledger.core import crop_yield

SELLABLE = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER", "GOOSE"]


def load_agent(spec):
    if spec in ("pass", "random", "starter"):
        return spec
    ns = {}
    code = open(spec).read()
    exec(compile(code, spec, "exec"), ns)
    return ns["agent"]


def parse_action(action):
    """Return (sells, buys_product, land_flag).

    market ops are lists like ['SELL','FERTILIZER',5] or ['BUY_PRODUCT','WHEAT',5];
    farmer/hands ops are strings or lists. BUY_LAND is ['BUY_LAND'] (no quadrant).
    """
    sells = []
    buys = []
    land = False
    if not isinstance(action, dict):
        return sells, buys, land
    for grp in ("farmer", "hands", "market"):
        v = action.get(grp)
        items = []
        if isinstance(v, str):
            items = [[v]]
        elif isinstance(v, list):
            for i in v:
                if isinstance(i, str):
                    items.append([i])
                elif isinstance(i, list):
                    items.append(i)
        for op in items:
            if not op or not isinstance(op, list):
                continue
            head = op[0]
            if head == "BUY_LAND":
                land = True
            elif head == "SELL" and len(op) >= 3 and isinstance(op[1], str):
                sells.append((op[1], int(op[2])))
            elif head == "BUY_PRODUCT" and len(op) >= 3 and isinstance(op[1], str):
                buys.append((op[1], int(op[2])))
    return sells, buys, land


def quadrant_of(x, y):
    col = "W" if x < BOARD_SIZE // 2 else "E"
    row = "N" if y < BOARD_SIZE // 2 else "S"
    return f"{row}{col}"


def inv_snapshot(obs):
    sh = (obs.get("private", {}) or {}).get("shed", {}) or {}
    invs = (obs.get("private", {}) or {}).get("inventories", []) or []
    out = defaultdict(int)
    for p, v in sh.items():
        out[p] += int(v)
    for inv in invs:
        if isinstance(inv, dict):
            for p, v in inv.items():
                out[p] += int(v)
    return out


def decompose(replay):
    steps = replay.get("steps", ())
    names = replay.get("info", {}).get("TeamNames") or ["p0", "p1"]
    rewards = replay.get("rewards", [])
    result = {"info": {"EpisodeId": replay.get("info", {}).get("EpisodeId"),
                       "seed": replay.get("info", {}).get("seed"),
                       "TeamNames": names, "rewards": rewards},
              "seats": []}
    for seat in (0, 1):
        gross_prod = defaultdict(float)
        sold_qty = defaultdict(int)
        sold_cash = defaultdict(float)
        bought_qty = defaultdict(int)
        peak_inv = defaultdict(int)
        prev_inv = defaultdict(int)
        land_events = []
        prev_quads = set(["NW"])
        peak_crop_tiles = defaultdict(lambda: defaultdict(int))
        final_quadrants = []
        for s in range(1, len(steps)):
            row = steps[s]
            if not isinstance(row, list) or len(row) <= seat:
                continue
            st = row[seat]
            if not isinstance(st, dict):
                continue
            obs = st.get("observation")
            if not isinstance(obs, dict):
                continue
            day = int(obs.get("day", s // TURNS_PER_DAY))
            prices = (obs.get("market", {}) or {}).get("prices", {}) or {}
            sells, buys, land = parse_action(st.get("action"))
            step_sold = defaultdict(int)
            step_bought = defaultdict(int)
            for p, q in sells:
                price = prices.get(p, MARKET_BASE.get(p, 0))
                sold_qty[p] += q
                sold_cash[p] += q * price
                step_sold[p] += q
            for p, q in buys:
                bought_qty[p] += q
                step_bought[p] += q
            inv = inv_snapshot(obs)
            for p, v in inv.items():
                peak_inv[p] = max(peak_inv[p], v)
            # gross production this step (inv-flow, step-level deltas)
            for p in set(inv) | set(prev_inv):
                delta = inv.get(p, 0) - prev_inv.get(p, 0)
                prod = delta - step_bought.get(p, 0) + step_sold.get(p, 0)
                if prod > 0:
                    gross_prod[p] += prod
            prev_inv = inv
            # land expansion detection
            quads = set(obs.get("farms", [{}, {}])[seat].get("unlocked_quadrants", []) or [])
            newq = quads - prev_quads
            if newq:
                land_events.append((day, sorted(newq)[0]))
            if quads:
                prev_quads = quads
            # peak crop-tile map by quadrant (planted capacity proxy)
            farm = obs.get("farms", [{}, {}])[seat] if seat < len(obs.get("farms", [])) else {}
            cur = defaultdict(lambda: defaultdict(int))
            for y, row_t in enumerate(farm.get("tiles", []) or []):
                for x, t in enumerate(row_t or []):
                    if isinstance(t, dict) and t.get("kind") == "PLANT":
                        cur[quadrant_of(x, y)][t.get("crop")] += 1
            for q, crops in cur.items():
                for c, n in crops.items():
                    peak_crop_tiles[q][c] = max(peak_crop_tiles[q][c], n)
        final_quadrants = list(prev_quads)
        ending_inv = dict(prev_inv)
        prod_report = {}
        for p in sorted(set(list(gross_prod) + list(sold_qty) + list(peak_inv) + list(ending_inv))):
            sq = sold_qty.get(p, 0)
            sc = sold_cash.get(p, 0.0)
            avg_price = (sc / sq) if sq else 0.0
            base = MARKET_BASE.get(p, 0)
            ratio = (avg_price / base) if base else 0.0
            prod_report[p] = {
                "gross_production": round(gross_prod.get(p, 0), 1),
                "sold_qty": sq,
                "sold_cash": round(sc, 1),
                "avg_realized_price": round(avg_price, 1),
                "base_price": base,
                "price_ratio": round(ratio, 3),
                "peak_inventory": peak_inv.get(p, 0),
                "ending_inventory": ending_inv.get(p, 0),
            }
        land2 = estimate_2nd_land(land_events, peak_crop_tiles, sold_cash, sold_qty)
        result["seats"].append({
            "seat": seat,
            "name": names[seat] if seat < len(names) else f"seat{seat}",
            "reward": rewards[seat] if seat < len(rewards) else None,
            "land_events": land_events,
            "final_quadrants": final_quadrants,
            "peak_crop_tiles_by_quadrant": {q: dict(c) for q, c in peak_crop_tiles.items()},
            "products": prod_report,
            "second_land_estimate": land2,
        })
    return result


def estimate_2nd_land(land_events, end_crop_tiles, sales_cash, sales_qty):
    if len(land_events) < 2:
        return {"note": "fewer than 2 land expansions; n/a", "n_expansions": len(land_events),
                "all_land_events": land_events}
    day2, q2 = land_events[1]
    tiles = end_crop_tiles.get(q2, {})
    gross = 0.0
    detail = {}
    for crop, n in tiles.items():
        if crop not in CROPS:
            continue
        per_harvest = crop_yield(crop, fertilized=True)
        spec = CROPS[crop]
        fyd = spec.get("first_yield_day", 1)
        interval = spec.get("interval", 1)
        season = 30
        cycles = max(0, (season - fyd) // max(1, interval) + 1)
        sq = sales_qty.get(crop, 0)
        price = (sales_cash.get(crop, 0) / sq) if sq else MARKET_BASE.get(crop, 0)
        value = n * cycles * per_harvest * price
        gross += value
        detail[crop] = {"tiles": n, "cycles": cycles, "per_harvest": per_harvest,
                        "price": round(price, 1), "gross_value": round(value, 1)}
    land_cost = LAND_PRICES.get(q2, 0) if isinstance(LAND_PRICES, dict) else 0
    total_tiles = sum(tiles.values())
    seed_fert = total_tiles * 60
    cost = land_cost + seed_fert
    return {
        "quadrant": q2, "day_unlocked": day2, "n_expansions": len(land_events),
        "all_land_events": land_events,
        "crop_detail": detail,
        "gross_value_est": round(gross, 1),
        "land_cost": land_cost, "seed_fert_proxy": seed_fert,
        "cost_est": round(cost, 1), "net_marginal_est": round(gross - cost, 1),
        "caveat": "gross assumes all tiles' yield sells at the seat's avg realized price; cost is a rough seed+fert+land proxy; labor not fully attributed",
    }


def capture(seed, p0, p1, staged_land_expansion, replay_out):
    strat = os.path.join(ROOT, "src", "agent", "params", "strategy.json")
    orig = None
    if staged_land_expansion:
        with open(strat) as f:
            orig = f.read()
        obj = json.loads(orig)
        obj["layers"]["staged_land_expansion"] = True
        with open(strat, "w") as f:
            json.dump(obj, f, indent=2)
    try:
        from kaggle_environments import make
        env = make("kaggriculture", configuration={"seed": seed})
        agents = [load_agent(p0), load_agent(p1)]
        env.run(agents)
        rep = env.toJSON()
        if isinstance(rep, str):
            rep = json.loads(rep)
        os.makedirs(os.path.dirname(replay_out), exist_ok=True)
        with open(replay_out, "w") as f:
            json.dump(rep, f)
    finally:
        if orig is not None:
            with open(strat, "w") as f:
                f.write(orig)
    return rep


def print_report(rep):
    info = rep.get("info", {})
    seats = {st["seat"]: st for st in rep["seats"]}
    print("=" * 130)
    print(f"seed={info.get('seed')} teams={info.get('TeamNames')} rewards={info.get('rewards')}")
    for st in rep["seats"]:
        print(f"\n--- seat {st['seat']} ({st['name']}) reward={st['reward']} ---")
        print(f"  land events (day,quadrant): {st['land_events']}  final_quads={st['final_quadrants']}")
        print(f"  {'product':>11} {'grossProd':>9} {'sold':>7} {'cash':>10} "
              f"{'avgP':>7} {'base':>6} {'ratio':>6} {'peakInv':>8} {'endInv':>7}")
        for p, d in sorted(st["products"].items(), key=lambda kv: -kv[1]["sold_cash"]):
            print(f"  {p:>11} {d['gross_production']:>9.0f} {d['sold_qty']:>7} "
                  f"{d['sold_cash']:>10.0f} {d['avg_realized_price']:>7.1f} "
                  f"{d['base_price']:>6} {d['price_ratio']:>6.2f} "
                  f"{d['peak_inventory']:>8} {d['ending_inventory']:>7}")
        l2 = st["second_land_estimate"]
        print(f"  2nd-land est: {json.dumps(l2, ensure_ascii=False)}")
        for q, c in st["peak_crop_tiles_by_quadrant"].items():
            if c:
                print(f"    quadrant {q}: {dict(c)}")
    # comparative view: challenger(seat0) vs champion(seat1)
    if 0 in seats and 1 in seats:
        c0, c1 = seats[0]["products"], seats[1]["products"]
        print("\n=== COMPARATIVE (challenger seat0 vs champion seat1) ===")
        print(f"  {'product':>11} {'c_sold':>7} {'c_ratio':>7} {'c_gross':>8} | "
              f"{'k_sold':>7} {'k_ratio':>7} {'k_gross':>8}")
        for p in sorted(set(c0) | set(c1), key=lambda x: -(c0.get(x, {}).get("sold_cash", 0) + c1.get(x, {}).get("sold_cash", 0))):
            a = c0.get(p, {})
            b = c1.get(p, {})
            print(f"  {p:>11} {a.get('sold_qty',0):>7} {a.get('price_ratio',0):>7.2f} "
                  f"{a.get('gross_production',0):>8.0f} | {b.get('sold_qty',0):>7} "
                  f"{b.get('price_ratio',0):>7.2f} {b.get('gross_production',0):>8.0f}")


def main():
    # Live replay team names are user-chosen text; the console default codec raises on them.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=8)
    ap.add_argument("--p0", default="main.py")
    ap.add_argument("--p1", default=".wt_fert_base/main.py")
    ap.add_argument("--staged-cap2", action="store_true",
                   help="enable staged_land_expansion in root strategy.json during capture (reproduce cohort challenger)")
    ap.add_argument("--replay-out", default="replay/references/cohort-decompose/seed.json")
    ap.add_argument("--load", default=None, help="analyze an existing replay JSON instead of running")
    ap.add_argument("--out", default=None, help="write analysis JSON here")
    args = ap.parse_args()

    if args.load:
        with open(args.load) as f:
            rep = json.load(f)
    else:
        rep = capture(args.seed, args.p0, args.p1, args.staged_land_expansion, args.replay_out)
    analysis = decompose(rep)
    print_report(analysis)
    if args.out:
        os.makedirs(os.path.dirname(args.out), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)
        print(f"\nwrote analysis -> {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
