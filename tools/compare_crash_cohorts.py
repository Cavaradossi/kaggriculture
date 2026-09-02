"""Compare the crash cohort against the healthy-top cohort day by day.

Reads the per-episode traces produced by ``tools/diagnose_crash_cohort.py`` and
reports, per cohort, the daily medians of the quantities that distinguish a
collapsed episode from a healthy one:

* cash (ours, opponent, and the cash lead = ours - opponent)
* unlocked quadrant count and the day each paid land was bought
* crop / animal totals and their composition
* hired hands
* shed units still unsold at the end of the game (terminal liquidation failure)

Usage::

    python tools/compare_crash_cohorts.py
    python tools/compare_crash_cohorts.py --input <trace.json>

This is an offline diagnostic. It never touches production code or parameters.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_INPUT = os.path.join(
    REPO, "replay_catalog", "references", "55931105-crash-diagnosis.json"
)

# Land prices are frozen by the engine: 1000 / 2000 / 4000.
LAND_PRICES = {2: 1000.0, 3: 2000.0, 4: 4000.0}


def _median(values):
    return statistics.median(values) if values else float("nan")


def _fmt(v, nd=0):
    if v != v:  # NaN
        return "   -"
    return f"{v:,.{nd}f}"


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def land_days(trace):
    """Day each additional quadrant first appears (>=1 while unlocked)."""
    days = {}
    prev = 1
    for snap in trace:
        q = snap["quadrants"]
        if q > prev:
            for level in range(prev + 1, q + 1):
                days.setdefault(level, snap["day"])
            prev = q
    return days


def episode_metrics(ep):
    ours, opps = ep["ours"], ep["opps"]
    last = ours[-1]
    our_land = land_days(ours)
    opp_land = land_days(opps)

    # Terminal liquidation: units still sitting in the shed on the last day.
    terminal_shed = last["shed_units"]
    terminal_crops = last["crop_total"]
    # Peak field size over the game.
    peak_crops = max(s["crop_total"] for s in ours)
    peak_animals = max(s["animal_total"] for s in ours)
    peak_hands = max(s["hands"] for s in ours)

    # Worst cash drawdown relative to the running peak.
    peak_cash = -1.0
    worst_dd = 0.0
    for s in ours:
        peak_cash = max(peak_cash, s["money"])
        worst_dd = max(worst_dd, peak_cash - s["money"])

    # Cash lead series (negative = behind the opponent).
    lead = [
        o["money"] - p["money"] for o, p in zip(ours, opps)
    ]

    return {
        "id": ep.get("_id"),
        "seed": ep["seed"],
        "seat": ep["our_seat"],
        "reward": ep["our_reward"],
        "opp_reward": ep.get("opponent_reward"),
        "our_land": our_land,
        "opp_land": opp_land,
        "final_money": last["money"],
        "terminal_shed": terminal_shed,
        "terminal_crops": terminal_crops,
        "terminal_animals": last["animal_total"],
        "peak_crops": peak_crops,
        "peak_animals": peak_animals,
        "peak_hands": peak_hands,
        "worst_drawdown": worst_dd,
        "min_cash": min(s["money"] for s in ours),
        "lead": lead,
        "money": [s["money"] for s in ours],
        "opp_money": [p["money"] for p in opps],
        "crops": [s["crop_total"] for s in ours],
        "animals": [s["animal_total"] for s in ours],
        "hands": [s["hands"] for s in ours],
        "final_crop_mix": last["crops"],
        "final_animal_mix": last["animals"],
    }


def daily_median(series_list):
    """Median across episodes for each day."""
    n = min(len(s) for s in series_list)
    return [_median([s[d] for s in series_list]) for d in range(n)]


def cohort_report(name, episodes):
    mets = [episode_metrics(e) for e in episodes]
    print(f"\n{'=' * 78}")
    print(f"  {name}  (n={len(mets)})")
    print(f"{'=' * 78}")

    print("\n-- per-episode --")
    hdr = (
        f"{'id':>10} {'seat':>4} {'reward':>8} {'opp':>7} "
        f"{'q2d':>4} {'q3d':>4} {'oq2d':>5} {'oq3d':>5} "
        f"{'pkCrop':>7} {'pkAnm':>6} {'pkHnd':>6} {'minCash':>8} {'shedEnd':>8}"
    )
    print(hdr)
    for m in sorted(mets, key=lambda x: x["reward"]):
        q2 = m["our_land"].get(2, -1)
        q3 = m["our_land"].get(3, -1)
        oq2 = m["opp_land"].get(2, -1)
        oq3 = m["opp_land"].get(3, -1)
        print(
            f"{m['id']:>10} {m['seat']:>4} {m['reward']:>8,.0f} "
            f"{(m['opp_reward'] if m['opp_reward'] is not None else -1):>7,.0f} "
            f"{q2:>4} {q3:>4} {oq2:>5} {oq3:>5} "
            f"{m['peak_crops']:>7} {m['peak_animals']:>6} {m['peak_hands']:>6} "
            f"{m['min_cash']:>8,.0f} {m['terminal_shed']:>8}"
        )

    print("\n-- daily medians (ours) --")
    print(f"{'day':>4} {'money':>9} {'oppMoney':>10} {'lead':>9} "
          f"{'crops':>7} {'animals':>8} {'hands':>6}")
    money = daily_median([m["money"] for m in mets])
    opp_money = daily_median([m["opp_money"] for m in mets])
    lead = daily_median([m["lead"] for m in mets])
    crops = daily_median([m["crops"] for m in mets])
    animals = daily_median([m["animals"] for m in mets])
    hands = daily_median([m["hands"] for m in mets])
    for d in range(len(money)):
        if d % 2 and d < 20:
            continue
        print(
            f"{d:>4} {_fmt(money[d]):>9} {_fmt(opp_money[d]):>10} "
            f"{_fmt(lead[d]):>9} {_fmt(crops[d]):>7} {_fmt(animals[d]):>8} "
            f"{_fmt(hands[d]):>6}"
        )
    # Always show the last day.
    d = len(money) - 1
    print(
        f"{d:>4} {_fmt(money[d]):>9} {_fmt(opp_money[d]):>10} "
        f"{_fmt(lead[d]):>9} {_fmt(crops[d]):>7} {_fmt(animals[d]):>8} "
        f"{_fmt(hands[d]):>6}"
    )

    print("\n-- cohort aggregates --")
    q2 = [m["our_land"].get(2) for m in mets if 2 in m["our_land"]]
    q3 = [m["our_land"].get(3) for m in mets if 3 in m["our_land"]]
    oq2 = [m["opp_land"].get(2) for m in mets if 2 in m["opp_land"]]
    oq3 = [m["opp_land"].get(3) for m in mets if 3 in m["opp_land"]]
    print(f"  land2 day  ours={_fmt(_median(q2), 1)} (n={len(q2)})   "
          f"opp={_fmt(_median(oq2), 1)} (n={len(oq2)})")
    print(f"  land3 day  ours={_fmt(_median(q3), 1)} (n={len(q3)})   "
          f"opp={_fmt(_median(oq3), 1)} (n={len(oq3)})")
    print(f"  no land3   ours={sum(1 for m in mets if 3 not in m['our_land'])}"
          f"/{len(mets)}   "
          f"opp={sum(1 for m in mets if 3 not in m['opp_land'])}/{len(mets)}")
    print(f"  median peak crops   {_fmt(_median([m['peak_crops'] for m in mets]), 1)}")
    print(f"  median peak animals {_fmt(_median([m['peak_animals'] for m in mets]), 1)}")
    print(f"  median peak hands   {_fmt(_median([m['peak_hands'] for m in mets]), 1)}")
    print(f"  median min cash     {_fmt(_median([m['min_cash'] for m in mets]))}")
    print(f"  median worst cash drawdown "
          f"{_fmt(_median([m['worst_drawdown'] for m in mets]))}")
    print(f"  median terminal shed units "
          f"{_fmt(_median([m['terminal_shed'] for m in mets]), 1)}")
    print(f"  median terminal crops left "
          f"{_fmt(_median([m['terminal_crops'] for m in mets]), 1)}")
    print(f"  median terminal animals "
          f"{_fmt(_median([m['terminal_animals'] for m in mets]), 1)}")
    print(f"  median final money  {_fmt(_median([m['final_money'] for m in mets]))}")

    mix = Counter()
    for m in mets:
        mix.update(m["final_crop_mix"])
    amix = Counter()
    for m in mets:
        amix.update(m["final_animal_mix"])
    print(f"  final crop mix   {dict(mix)}")
    print(f"  final animal mix {dict(amix)}")
    return mets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=DEFAULT_INPUT)
    args = ap.parse_args()

    data = load(args.input)
    episodes = data["episodes"]
    for eid, ep in episodes.items():
        ep.setdefault("_id", eid)

    crash = [ep for ep in episodes.values() if ep["cohort"] == "crash"]
    healthy = [ep for ep in episodes.values() if ep["cohort"] != "crash"]

    print(f"source      : {data['source_catalog']}")
    print(f"crash floor : {data['crash_floor']:,.0f}  (n_total={data['n_total']}, "
          f"n_crash={data['n_crash']}, n_healthy={data['n_healthy']})")

    cm = cohort_report("CRASH cohort  (our reward < floor)", crash)
    hm = cohort_report("HEALTHY-TOP cohort  (best 10 by reward)", healthy)

    print(f"\n{'=' * 78}")
    print("  DELTA  (crash - healthy, medians)")
    print(f"{'=' * 78}")
    keys = [
        ("peak crops", "peak_crops"),
        ("peak animals", "peak_animals"),
        ("peak hands", "peak_hands"),
        ("min cash", "min_cash"),
        ("worst drawdown", "worst_drawdown"),
        ("terminal shed", "terminal_shed"),
        ("terminal crops", "terminal_crops"),
        ("terminal animals", "terminal_animals"),
        ("final money", "final_money"),
    ]
    for label, k in keys:
        c = _median([m[k] for m in cm])
        h = _median([m[k] for m in hm])
        print(f"  {label:<18} crash={_fmt(c, 1):>12}   healthy={_fmt(h, 1):>12}   "
              f"delta={_fmt(c - h, 1):>12}")

    for lvl in (2, 3):
        c = [m["our_land"].get(lvl) for m in cm if lvl in m["our_land"]]
        h = [m["our_land"].get(lvl) for m in hm if lvl in m["our_land"]]
        print(f"  land{lvl} day         crash={_fmt(_median(c), 1):>12} "
              f"(n={len(c)})   healthy={_fmt(_median(h), 1):>12} (n={len(h)})")
        oc = [m["opp_land"].get(lvl) for m in cm if lvl in m["opp_land"]]
        oh = [m["opp_land"].get(lvl) for m in hm if lvl in m["opp_land"]]
        print(f"  land{lvl} day (opp)   crash={_fmt(_median(oc), 1):>12} "
              f"(n={len(oc)})   healthy={_fmt(_median(oh), 1):>12} (n={len(oh)})")


if __name__ == "__main__":
    main()
