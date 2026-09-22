"""Per-product delivered units, read from the pinned engine's own commit events.

A delivered unit is one whose sale the engine actually committed: ``_commit_unit`` takes a single unit
at a time (``kaggriculture.py:652`` decrements the shed by one and adds the price to the farm), so a
committed ``SELL`` row is exactly one unit and its coin delta is exactly that unit's realised price.
Counting those rows is the only way to get a quantity that does not depend on any model of prices or
of the shared market, which is what a dominance filter needs: cash can move because the price moved,
but a unit that left the shed for a buyer either left or it did not.

``tools/market_cash_recorder.py`` already records every coin the engine moves, tagged by seat,
operation, item and whether it committed. This module only re-keys those rows by product; it adds no
new patch of the engine, so the two instruments cannot disagree about what happened.

Produced units are deliberately absent. The recorder sees the shed before the field verbs of a turn
run, and the reason is written up in that module: a same-turn harvest can fill a same-turn sell, so a
count reconstructed from observations would silently double-count or drop those units. Delivered
units are the certificate's quantity anyway, so this instrument reports what it can prove.

Offline measurement only: it reads the engine's private bookkeeping, so nothing derived here is a
legal online input.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from tools.market_cash_recorder import recording  # noqa: E402

STEP_KEYS = ("seat", "operation", "item", "coins", "committed")


def delivered_counts(rows):
    """{seat: {product: {"units": int, "revenue": float}}} for sales the engine committed."""
    counts = {}
    for step, seat, operation, item, coins, committed in rows:
        if operation != "SELL" or not committed:
            continue
        per_product = counts.setdefault(seat, {})
        entry = per_product.setdefault(item, {"units": 0, "revenue": 0.0})
        entry["units"] += 1
        entry["revenue"] += coins
    return {str(seat): dict(sorted(products.items())) for seat, products in sorted(counts.items())}


def coin_delta_total(rows, seat):
    """Every coin the engine moved for one seat, which must equal its observed cash change."""
    return sum(coins for _step, row_seat, _op, _item, coins, _ok in rows if row_seat == seat)


def reconcile(rows, steps, seat):
    """Return the gap between counted coins and the money the seat actually gained.

    The starting money is read from the initial observation, before any action has landed, so every
    engine-moved coin in the episode lies between it and the final one.
    """
    start = float(steps[0][seat]["observation"]["farms"][seat]["money"])
    end = float(steps[-1][seat]["observation"]["farms"][seat]["money"])
    counted = coin_delta_total(rows, seat)
    return {"counted_coins": counted, "observed_money_change": end - start,
            "gap": round(counted - (end - start), 6)}


def play(entry, opponent, seed):
    """One season with the recorder attached, returned as counts plus the checks that came with it."""
    with recording() as rows:
        env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
        env.run([str(entry), str(opponent)])
    steps = env.steps
    statuses = [steps[-1][seat].status for seat in (0, 1)]
    per_seat = {}
    for seat in (0, 1):
        per_seat[str(seat)] = {
            "delivered": delivered_counts(rows).get(str(seat), {}),
            "reconciliation": reconcile(rows, steps, seat),
            "terminal_cash": float(steps[-1][seat].reward),
        }
    return {"seed": seed, "entry": str(entry), "opponent": str(opponent),
            "statuses": statuses, "sell_rows": sum(1 for row in rows if row[2] == "SELL"),
            "committed_sell_rows": sum(1 for row in rows if row[2] == "SELL" and row[5]),
            "seats": per_seat,
            "action_stream_sha256": hashlib.sha256(json.dumps(
                [steps[step][0].action for step in range(1, len(steps))],
                sort_keys=True).encode("utf-8")).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", default=str(ROOT / "main.py"))
    parser.add_argument("--opponent", required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--repeat", type=int, default=2,
                        help="run each seed this many times and require identical counts")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    runs = []
    for seed in args.seeds:
        for _ in range(args.repeat):
            runs.append(play(args.entry, args.opponent, seed))

    identity_exact = True
    for seed in args.seeds:
        group = [run for run in runs if run["seed"] == seed]
        identity_exact &= all(json.dumps(run, sort_keys=True) == json.dumps(group[0], sort_keys=True)
                              for run in group)
    gaps = {str(run["seed"]): {seat: run["seats"][seat]["reconciliation"]["gap"]
                               for seat in ("0", "1")} for run in runs}
    report = {
        "schema_version": 1, "kind": "delivered_units_recorder_acceptance",
        "card": "CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923",
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/delivered_units_recorder.py --opponent %s --seeds %s --repeat %d" % (
            args.opponent, " ".join(str(seed) for seed in args.seeds), args.repeat),
        "games": len(runs),
        "repeats_are_identical": identity_exact,
        "reconciliation_gaps": gaps,
        "all_gaps_zero": all(value == 0.0 for seat in gaps.values() for value in seat.values()),
        "produced_units": "not instrumented here, see the module docstring",
        "runs": runs,
    }
    path = pathlib.Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({key: report[key] for key in ("games", "repeats_are_identical",
                                                   "all_gaps_zero", "reconciliation_gaps")},
                     ensure_ascii=False))
    return 0 if report["repeats_are_identical"] and report["all_gaps_zero"] else 1


if __name__ == "__main__":
    sys.exit(main())
