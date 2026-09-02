"""Extract daily market-price and inventory paths for the crash / healthy cohorts.

``tools/compare_crash_cohorts.py`` showed that our *physical* trajectory
(land day, herd size, hired hands, planted tiles) is essentially identical
between collapsed episodes and the best episodes, yet final bank balance
differs by ~2x. This tool tests the remaining explanation: the realised
*price path* of the shared market, and goods stranded in carriers at the
final whistle.

For each episode it records, at the last turn of every day:

* ``prices``       - town market price for every tradeable good
* ``inv_units``    - units held across all carriers (farmer + hands)
* ``inv_value``    - those units valued at the current market price
* ``shed_units``   - units in the central shed
* ``money``        - bank balance

Offline diagnostic only. It does not read or modify production parameters.

Usage::

    python tools/diagnose_price_paths.py
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
from collections import Counter, defaultdict

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TRACE = os.path.join(
    REPO, "replay_catalog", "references", "55931105-crash-diagnosis.json"
)
DEFAULT_REPLAY_DIR = os.path.join(REPO, "replay", "submissions", "55931105", "episodes")
DEFAULT_OUT = os.path.join(
    REPO, "replay_catalog", "references", "55931105-price-paths.json"
)

GOODS = [
    "CARROT", "EGG", "FERTILIZER", "MELON",
    "MILK", "STRAWBERRY", "TOMATO", "WHEAT", "WOOL",
]


def _median(v):
    return statistics.median(v) if v else float("nan")


def _fmt(v, nd=0):
    if v != v:
        return "    -"
    return f"{v:,.{nd}f}"


def snapshot(obs, seat):
    market = obs["market"]
    prices = market.get("prices", {})
    private = obs["private"]
    inv = Counter()
    for carrier in private.get("inventories", []):
        inv.update(carrier)
    shed = Counter(private.get("shed", {}))
    inv_value = sum(prices.get(g, 0) * n for g, n in inv.items())
    return {
        "day": obs["day"],
        "money": obs["farms"][seat]["money"],
        "prices": {g: prices.get(g) for g in GOODS},
        "inv_units": sum(inv.values()),
        "inv_value": inv_value,
        "inv_mix": dict(inv),
        "shed_units": sum(shed.values()),
    }


def episode_trace(path, seat):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    steps = data["steps"]
    out = []
    for day in range(30):
        idx = day * 24 + 23
        if idx >= len(steps):
            break
        obs = steps[idx][seat]["observation"]
        out.append(snapshot(obs, seat))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", default=DEFAULT_TRACE)
    ap.add_argument("--replay-dir", default=DEFAULT_REPLAY_DIR)
    ap.add_argument("--out", default=DEFAULT_OUT)
    args = ap.parse_args()

    with open(args.trace, encoding="utf-8") as fh:
        trace = json.load(fh)

    episodes = trace["episodes"]
    result = {
        "source_trace": "replay_catalog/references/55931105-crash-diagnosis.json",
        "crash_floor": trace["crash_floor"],
        "goods": GOODS,
        "episodes": {},
    }

    for eid, ep in episodes.items():
        path = os.path.join(args.replay_dir, f"episode-{eid}-replay.json")
        if not os.path.exists(path):
            print(f"[skip] {eid}: replay missing")
            continue
        seat = ep["our_seat"]
        result["episodes"][eid] = {
            "cohort": ep["cohort"],
            "seed": ep["seed"],
            "seat": seat,
            "reward": ep["our_reward"],
            "ours": episode_trace(path, seat),
            "opps": episode_trace(path, 1 - seat),
        }
        print(f"[{ep['cohort']}] {eid} (reward {ep['our_reward']:.0f})")

    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, separators=(",", ":"))
    print(f"\nwrote {args.out} ({len(result['episodes'])} episodes)")

    # ---- cohort comparison of the price path -------------------------------
    crash = [e for e in result["episodes"].values() if e["cohort"] == "crash"]
    healthy = [e for e in result["episodes"].values() if e["cohort"] != "crash"]

    print(f"\n{'=' * 92}")
    print("  MARKET PRICE PATH  (median across episodes, ours cohort)")
    print(f"{'=' * 92}")
    for good in ("MELON", "STRAWBERRY", "WOOL", "MILK", "WHEAT"):
        print(f"\n  {good}")
        print(f"    {'day':>4} {'crash':>9} {'healthy':>9} {'delta':>9} "
              f"{'ratio':>7} {'nCrash':>7} {'nHealthy':>9}")
        for day in (6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 29):
            c = [
                e["ours"][day]["prices"][good] for e in crash
                if day < len(e["ours"]) and e["ours"][day]["prices"][good] is not None
            ]
            h = [
                e["ours"][day]["prices"][good] for e in healthy
                if day < len(e["ours"]) and e["ours"][day]["prices"][good] is not None
            ]
            if not c or not h:
                continue
            cm, hm = _median(c), _median(h)
            ratio = cm / hm if hm else float("nan")
            print(f"    {day:>4} {_fmt(cm):>9} {_fmt(hm):>9} "
                  f"{_fmt(cm - hm):>9} {ratio:>7.2f} {len(c):>7} {len(h):>9}")

    print(f"\n{'=' * 92}")
    print("  STRANDED INVENTORY  (units still in carriers at end of day)")
    print(f"{'=' * 92}")
    print(f"  {'day':>4} {'crashUnits':>11} {'healthUnits':>12} "
          f"{'crashValue':>11} {'healthValue':>12}")
    for day in (10, 15, 20, 25, 28, 29):
        cu = [_median([e["ours"][day]["inv_units"] for e in crash
                       if day < len(e["ours"])])]
        hu = [_median([e["ours"][day]["inv_units"] for e in healthy
                       if day < len(e["ours"])])]
        cv = [_median([e["ours"][day]["inv_value"] for e in crash
                       if day < len(e["ours"])])]
        hv = [_median([e["ours"][day]["inv_value"] for e in healthy
                       if day < len(e["ours"])])]
        print(f"  {day:>4} {_fmt(cu[0], 1):>11} {_fmt(hu[0], 1):>12} "
              f"{_fmt(cv[0]):>11} {_fmt(hv[0]):>12}")

    mix_c, mix_h = Counter(), Counter()
    for e in crash:
        if e["ours"]:
            mix_c.update(e["ours"][-1]["inv_mix"])
    for e in healthy:
        if e["ours"]:
            mix_h.update(e["ours"][-1]["inv_mix"])
    print(f"\n  final-day carrier mix   crash={dict(mix_c)}")
    print(f"                        healthy={dict(mix_h)}")


if __name__ == "__main__":
    main()
