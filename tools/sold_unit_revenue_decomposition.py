"""Split a candidate's revenue gain into the units it sold and the prices it sold them at.

Gate G2 of CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923 measures paired cash, and the cash difference turned
out to be far larger than the extra units it was supposed to come from: the surviving arm delivers a
handful more wheat, whose realized price on the parent's own season is about 31 coins. A gain of several
thousand therefore cannot be the wheat. This probe settles where the coin actually comes from on one
world, product by product, using the two-way split

    revenue_change = units_change * parent_price + parent_units * price_change
                     + units_change * price_change

so the first term is what extra selling earned, the second is what the shared price path paid for the
same volume, and the third is left stated rather than folded into either story. It is a mechanism probe
on one seed, not a magnitude estimate: the screen's own clusters are the magnitude.

Offline evaluation only; nothing here ships.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import delivered_units_recorder as recorder  # noqa: E402
from tools import dominance_arm_enumerator as arms  # noqa: E402
from tools import sold_unit_cash_screen as screen  # noqa: E402


def product_rows(candidate_delivered: dict, parent_delivered: dict) -> list[dict]:
    """Per-product unit and price changes with the two-way revenue split."""
    rows = []
    for product in sorted(set(candidate_delivered) | set(parent_delivered)):
        candidate = candidate_delivered.get(product, {})
        parent = parent_delivered.get(product, {})
        candidate_units = candidate.get("units", 0)
        parent_units = parent.get("units", 0)
        candidate_revenue = candidate.get("revenue", 0.0)
        parent_revenue = parent.get("revenue", 0.0)
        candidate_price = candidate_revenue / candidate_units if candidate_units else 0.0
        parent_price = parent_revenue / parent_units if parent_units else 0.0
        rows.append({
            "product": product,
            "units_candidate": candidate_units, "units_parent": parent_units,
            "units_change": candidate_units - parent_units,
            "mean_price_candidate": round(candidate_price, 3),
            "mean_price_parent": round(parent_price, 3),
            "revenue_candidate": candidate_revenue, "revenue_parent": parent_revenue,
            "revenue_change": round(candidate_revenue - parent_revenue, 3),
            "earned_by_extra_units": round((candidate_units - parent_units) * parent_price, 3),
            "earned_by_price_path": round(parent_units * (candidate_price - parent_price), 3),
            "interaction": round((candidate_units - parent_units)
                                 * (candidate_price - parent_price), 3),
        })
    return rows


def decompose(entry: pathlib.Path, arm: dict, examiners: list[dict], seed: int,
              workdir: pathlib.Path, seat: int = 0) -> dict:
    """One world, both sides, every examiner, with the coin and the split laid side by side."""
    candidate_entry, touched = arms.build_candidate(entry, workdir, arm["moves"])
    seasons = {}
    for examiner in examiners:
        played = {
            "candidate": recorder.play(candidate_entry, examiner["path"], seed) if seat == 0
            else recorder.play(examiner["path"], candidate_entry, seed),
            "parent": recorder.play(entry, examiner["path"], seed) if seat == 0
            else recorder.play(examiner["path"], entry, seed),
        }
        own = str(seat)
        rows = product_rows(played["candidate"]["seats"][own]["delivered"],
                            played["parent"]["seats"][own]["delivered"])
        seasons[examiner["name"]] = {
            "cash_candidate": played["candidate"]["seats"][own]["terminal_cash"],
            "cash_parent": played["parent"]["seats"][own]["terminal_cash"],
            "paired_cash_difference": round(played["candidate"]["seats"][own]["terminal_cash"]
                                            - played["parent"]["seats"][own]["terminal_cash"], 3),
            "revenue_change_total": round(sum(row["revenue_change"] for row in rows), 3),
            "earned_by_extra_units_total": round(sum(row["earned_by_extra_units"] for row in rows), 3),
            "earned_by_price_path_total": round(sum(row["earned_by_price_path"] for row in rows), 3),
            "interaction_total": round(sum(row["interaction"] for row in rows), 3),
            "statuses": played["candidate"]["statuses"],
            "products": rows,
        }
    return {"seed": seed, "seat": seat, "arm": arm["id"], "edited_orders_built": touched,
            "examiners": seasons, "games": 2 * len(examiners)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", default=str(ROOT / "main.py"))
    parser.add_argument("--arm", default="single_days_1_5_x20")
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path,
                        default=screen.RESULTS / "g2_revenue_decomposition.json")
    args = parser.parse_args()

    entry = pathlib.Path(args.entry)
    examiners = screen.frozen_examiners()
    arm = screen.survivor_arm(entry, args.arm)
    workdir = args.out.parent / "g2_decomposition_workspaces"
    started = time.time()
    worlds = [decompose(entry, arm, examiners, seed, workdir) for seed in args.seeds]
    report = {
        "schema_version": 1, "kind": "sold_unit_revenue_decomposition", "card": screen.CARD,
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/sold_unit_revenue_decomposition.py --arm %s --seeds %s"
                  % (args.arm, " ".join(str(seed) for seed in args.seeds)),
        "why": "G2's cash gain is far larger than the extra units reported by G1's certificate, so this "
               "probe separates the volume story from the price-path story on named worlds.",
        "seating_note": "one seat per examiner per world: the screen measured the two seatings as the "
                        "same pair of farms, so the second seating is a determinism check, not money",
        "seconds": round(time.time() - started, 1),
        "games": sum(world["games"] for world in worlds),
        "worlds": worlds,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for world in worlds:
        for name, season in world["examiners"].items():
            print(json.dumps({"seed": world["seed"], "examiner": name,
                              "cash": season["paired_cash_difference"],
                              "by_units": season["earned_by_extra_units_total"],
                              "by_price": season["earned_by_price_path_total"],
                              "interaction": season["interaction_total"]}), flush=True)
    print(json.dumps({"games": report["games"], "out": str(args.out)}))
    shutil.rmtree(workdir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
