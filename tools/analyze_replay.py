#!/usr/bin/env python3
"""Per-day diagnostic + action analysis of a Kaggle Kaggriculture replay.

Read-only over the replay file. For each seat it extracts:
  * a daily trajectory (cash, unlocked quadrants, actor count, crop tiles,
    free/weed cells, shed + backpack load, market prices);
  * an action-op histogram split into first half (days 0-14) vs second half
    (days 15-29), which exposes *task definition* (where the agent spends its
    actions) and *market response* (SELL/BUY timing and products);
  * a per-day cash-lead timeline (our seat minus opponent seat) to locate
    *when* the gap opens -- the second-half routing question.

Usage:
  .venv/bin/python tools/analyze_replay.py <replay.json> [--seat 0|1]
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

PLANT_CROPS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
               "PUMPKIN", "CORN", "SUGAR"]
SELLABLE = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "FERTILIZER"]


def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def collect_ops(action):
    ops = []
    if not isinstance(action, dict):
        return ops
    for grp in ("farmer", "hands", "market"):
        val = action.get(grp)
        if val is None:
            continue
        if isinstance(val, str):
            ops.append(val)
        elif isinstance(val, list):
            for item in val:
                if isinstance(item, str):
                    ops.append(item)
                elif isinstance(item, list):
                    ops.extend(x for x in item if isinstance(x, str))
    return ops


def op_hist(ops):
    hist = {}
    for op in ops:
        code = op.split(" ")[0]
        hist[code] = hist.get(code, 0) + 1
    return hist


def tile_counts(farm):
    counts = {c: 0 for c in PLANT_CROPS}
    animals = {}
    weed = 0
    free = 0
    for row in farm["tiles"]:
        for t in row:
            if t is None:
                free += 1
            elif isinstance(t, dict):
                kind = t.get("kind")
                if kind == "PLANT":
                    c = t.get("crop")
                    if c in counts:
                        counts[c] += 1
                elif kind in ("ANIMAL", "PASTURE"):
                    a = t.get("animal", t.get("type", "?"))
                    animals[a] = animals.get(a, 0) + 1
                elif kind == "WEED":
                    weed += 1
    return counts, animals, weed, free


def detect_our_seat(replay, name=None):
    """Locate our seat by current or former team name. None if absent."""
    from tools.operator_identity import is_our_team_name, team_name_aliases

    names = replay.get("info", {}).get("TeamNames", [])
    wanted = set(team_name_aliases()) if name is None or is_our_team_name(name) else {name}
    for i, n in enumerate(names):
        if n in wanted:
            return i
    return None


def winner_seat(replay):
    rewards = replay.get("rewards", [0, 0])
    return 0 if rewards[0] >= rewards[1] else 1


def seat_name(replay, seat):
    names = replay.get("info", {}).get("TeamNames", [])
    if seat < len(names):
        return names[seat]
    return f"seat{seat}"


def analyze(replay, our_seat):
    steps = replay.get("steps", ())
    info = replay.get("info", {})
    rewards = replay.get("rewards", [])
    out = {"info": {k: info.get(k) for k in ("EpisodeId", "TeamNames", "seed")},
           "rewards": rewards, "seats": []}
    for seat in (0, 1):
        daily = {}
        ops_all = []
        for s in range(1, len(steps)):
            row = steps[s]
            if not isinstance(row, list) or len(row) <= seat:
                continue
            seat_step = row[seat]
            if not isinstance(seat_step, dict):
                continue
            obs = seat_step.get("observation")
            action = seat_step.get("action")
            if not isinstance(obs, dict):
                continue
            day = obs.get("day", s // 24)
            if day not in daily:
                farm = obs["farms"][seat]
                counts, animals, weed, free = tile_counts(farm)
                mkt = obs.get("market", {})
                prices = mkt.get("prices", {})
                priv = obs.get("private", {})
                shed = sum((priv.get("shed") or {}).values())
                pack = sum(sum(i.values()) for i in (priv.get("inventories") or []))
                daily[day] = {
                    "cash": farm.get("money"),
                    "quads": len(farm.get("unlocked_quadrants", [])),
                    "actors": 1 + len(farm.get("hands", [])),
                    "crops": counts,
                    "animals": animals,
                    "weed": weed,
                    "free": free,
                    "shed": shed,
                    "pack": pack,
                    "prices": {c: prices.get(c) for c in SELLABLE if c in prices},
                }
            ops_all.extend(collect_ops(action or {}))
        hist_all = op_hist(ops_all)
        half = len(ops_all) // 2
        # approximate first/second split by index is unreliable across days;
        # instead recompute per-day-op pools from steps
        first_ops, second_ops = [], []
        for s in range(1, len(steps)):
            row = steps[s]
            if not isinstance(row, list) or len(row) <= seat:
                continue
            seat_step = row[seat]
            if not isinstance(seat_step, dict):
                continue
            obs = seat_step.get("observation") or {}
            day = obs.get("day", s // 24)
            ops = collect_ops(seat_step.get("action", {}) or {})
            if day <= 14:
                first_ops.extend(ops)
            else:
                second_ops.extend(ops)
        out["seats"].append({
            "seat": seat,
            "name": seat_name(replay, seat),
            "is_our": seat == our_seat,
            "daily": daily,
            "hist_all": hist_all,
            "hist_first": op_hist(first_ops),
            "hist_second": op_hist(second_ops),
            "ops_all": ops_all,
        })
    return out


def fmt_hist(hist):
    return " ".join(f"{k}:{v}" for k, v in sorted(hist.items(), key=lambda kv: -kv[1]))


def market_breakdown(ops):
    """Split SELL/BUY ops into product-level counts."""
    out = {}
    for op in ops:
        parts = op.split(" ")
        if parts and parts[0] in ("SELL", "BUY", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL"):
            key = parts[0] + ":" + (parts[1] if len(parts) > 1 else "?")
            out[key] = out.get(key, 0) + 1
    return out


def print_report(path, rep):
    print("=" * 100)
    print("REPLAY:", os.path.basename(path))
    print("  EpisodeId:", rep["info"].get("EpisodeId"),
          "| seed:", rep["info"].get("seed"),
          "| teams:", rep["info"].get("TeamNames"),
          "| rewards:", rep["rewards"])
    for st in rep["seats"]:
        tag = " [OURS]" if st["is_our"] else ""
        print(f"\n--- seat {st['seat']} ({st['name']}){tag} ---")
        print(f"  action ops (all):      {fmt_hist(st['hist_all'])}")
        print(f"  action ops (days0-14):{fmt_hist(st['hist_first'])}")
        print(f"  action ops (days15-29):{fmt_hist(st['hist_second'])}")
        print(f"  market ops (all):      {fmt_hist(market_breakdown(st['ops_all']))}")
        print(f"  {'day':>3} {'cash':>9} {'q':>2} {'act':>3} "
              f"{'wht':>4} {'car':>4} {'tom':>4} {'str':>4} {'mel':>4} "
              f"{'free':>4} {'weed':>4} {'shed':>5} {'pack':>5}  animals / prices")
        for day in sorted(st["daily"]):
            d = st["daily"][day]
            cr = d["crops"]
            an = ",".join(f"{k}{v}" for k, v in d["animals"].items()) or "-"
            pr = " ".join(f"{c[:2]}{v}" for c, v in d["prices"].items() if v is not None)
            print(f"  {day:>3} {d['cash']:>9.0f} {d['quads']:>2} {d['actors']:>3} "
                  f"{cr['WHEAT']:>4} {cr['CARROT']:>4} {cr['TOMATO']:>4} "
                  f"{cr['STRAWBERRY']:>4} {cr['MELON']:>4} "
                  f"{d['free']:>4} {d['weed']:>4} {d['shed']:>5} {d['pack']:>5}  "
                  f"{an} / {pr}")
    # cash-lead timeline between our seat and the other
    ours = next((s for s in rep["seats"] if s["is_our"]), rep["seats"][0])
    other = next((s for s in rep["seats"] if s["seat"] != ours["seat"]), rep["seats"][1])
    print(f"\n  cash-lead (OURS[{ours['name']}] - OPP[{other['name']}]) per day:")
    lead_bits = []
    for day in sorted(set(ours["daily"]) & set(other["daily"])):
        lead = (ours["daily"][day]["cash"] or 0) - (other["daily"][day]["cash"] or 0)
        lead_bits.append(f"d{day}:{lead:+.0f}")
    print("   " + " ".join(lead_bits))
    if rep["rewards"]:
        print(f"  final rewards: ours={rep['rewards'][ours['seat']]} "
              f"opp={rep['rewards'][other['seat']]}")


def main():
    # Team names in a live replay are whatever the other team typed; the Windows console default
    # codec raises UnicodeEncodeError and kills the run partway through a batch.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("replay")
    ap.add_argument("--seat", type=int, default=None)
    ap.add_argument(
        "--ours",
        default=None,
        help="team name to mark as ours; default accepts every operator alias",
    )
    ap.add_argument("--winner", action="store_true", help="analyze winner seat")
    args = ap.parse_args()
    replay = load(args.replay)
    if args.seat is not None:
        our_seat = args.seat
    elif args.winner:
        our_seat = winner_seat(replay)
    else:
        our_seat = detect_our_seat(replay, args.ours)
        if our_seat is None:
            # top-player / no operator alias present -> analyze the winner as template
            our_seat = winner_seat(replay)
            label = args.ours if args.ours is not None else "operator alias"
            print(f"(no {label!r} seat; analyzing WINNER seat {our_seat})")
    rep = analyze(replay, our_seat)
    print_report(args.replay, rep)


if __name__ == "__main__":
    main()
