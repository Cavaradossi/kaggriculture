"""Attribute the milk/wool/strawberry price collapse to a supplier.

``diagnose_price_paths.py`` established that collapsed episodes differ from
healthy ones almost entirely through the *price path* of MILK (and later
WOOL / STRAWBERRY / MELON), while WHEAT is untouched. Our own physical
trajectory is identical across the two cohorts, so this tool asks the
decisive question: who is flooding the market?

It reports, per day and per cohort:

* opponent herd size, crop count and bank balance
* town market inventory for each good (the supply side of the price curve)
* our own herd / crop counts, for the supply we contribute

If the opponent's herd is the same in both cohorts while the town inventory
and price diverge, the collapse is *not* explained by the opponent's supply
either, and the remaining candidate is our own sell timing.

Offline diagnostic only.

Usage::

    python tools/attribute_price_collapse.py
"""

from __future__ import annotations

import argparse
import json
import os
import statistics

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TRACE = os.path.join(
    REPO, "replay_catalog", "references", "55931105-crash-diagnosis.json"
)
DEFAULT_PRICES = os.path.join(
    REPO, "replay_catalog", "references", "55931105-price-paths.json"
)
DEFAULT_REPLAY_DIR = os.path.join(REPO, "replay", "submissions", "55931105", "episodes")

DAYS = (6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 29)


def med(v):
    return statistics.median(v) if v else float("nan")


def f(v, nd=0):
    if v != v:
        return "    -"
    return f"{v:,.{nd}f}"


def load_market_inventory(replay_dir, eid, seat):
    """Town inventory per day for one episode."""
    path = os.path.join(replay_dir, f"episode-{eid}-replay.json")
    with open(path, encoding="utf-8") as fh:
        steps = json.load(fh)["steps"]
    out = []
    for day in range(30):
        idx = day * 24 + 23
        if idx >= len(steps):
            break
        out.append(steps[idx][seat]["observation"]["market"].get("inventory", {}))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trace", default=DEFAULT_TRACE)
    ap.add_argument("--prices", default=DEFAULT_PRICES)
    ap.add_argument("--replay-dir", default=DEFAULT_REPLAY_DIR)
    args = ap.parse_args()

    trace = json.load(open(args.trace, encoding="utf-8"))
    prices = json.load(open(args.prices, encoding="utf-8"))
    t_eps, p_eps = trace["episodes"], prices["episodes"]

    ids = [k for k in t_eps if k in p_eps]
    crash = [k for k in ids if t_eps[k]["cohort"] == "crash"]
    healthy = [k for k in ids if t_eps[k]["cohort"] != "crash"]

    inv = {k: load_market_inventory(args.replay_dir, k, t_eps[k]["our_seat"])
           for k in ids}
    print(f"loaded town inventory for {len(inv)} episodes")

    def block(title, getter, good=None):
        print(f"\n{'=' * 88}")
        print(f"  {title}")
        print(f"{'=' * 88}")
        print(f"  {'day':>4} {'crash':>10} {'healthy':>10} {'delta':>10} {'ratio':>7}")
        for d in DAYS:
            c = [getter(k, d) for k in crash if d < len(t_eps[k]["ours"])]
            h = [getter(k, d) for k in healthy if d < len(t_eps[k]["ours"])]
            c = [x for x in c if x is not None]
            h = [x for x in h if x is not None]
            if not c or not h:
                continue
            cm, hm = med(c), med(h)
            r = cm / hm if hm else float("nan")
            print(f"  {d:>4} {f(cm,1):>10} {f(hm,1):>10} {f(cm-hm,1):>10} {r:>7.2f}")

    block("OPPONENT herd size (animals)",
          lambda k, d: t_eps[k]["opps"][d]["animal_total"])
    block("OPPONENT crop tiles",
          lambda k, d: t_eps[k]["opps"][d]["crop_total"])
    block("OPPONENT bank balance",
          lambda k, d: p_eps[k]["opps"][d]["money"])
    block("OUR herd size (animals)",
          lambda k, d: t_eps[k]["ours"][d]["animal_total"])
    block("OUR crop tiles",
          lambda k, d: t_eps[k]["ours"][d]["crop_total"])
    block("OUR hired hands",
          lambda k, d: t_eps[k]["ours"][d]["hands"])

    for good in ("MILK", "WOOL", "STRAWBERRY", "MELON", "WHEAT"):
        block(f"TOWN INVENTORY  {good}",
              lambda k, d, g=good: inv[k][d].get(g) if d < len(inv[k]) else None)


if __name__ == "__main__":
    main()
