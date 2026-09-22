"""Enumerate bounded tape arms and keep only those that dominate on delivered units.

Gate G1 of CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923. The move vocabulary is the one cards 30 and 42
already registered - per-window quantity scalars on the orders the parent actually emits - reused
unchanged so the population stays comparable with those decided cards. What is new is only the
objective: an arm survives when, on the same seed and the same examiner, the engine committed at
least as many units of every product as the parent committed and strictly more of some product. No
cash term appears in the ranking, because cash is what earlier screens optimised and is exactly what
a shared-price move can change without anything being produced.

An arm edits the shipped tape, never the code: the candidate directory holds a copy of the entry's
own ``main.py`` beside an edited ``actions.json``, which is the layout the entry reads. ``actions.json``
is a list of 13 tapes of 719 action rows, so the edit walks rows and rescales the third field of the
order kinds that carry a quantity.

Offline tooling; nothing here ships.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import pathlib
import shutil
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import delivered_units_recorder as recorder  # noqa: E402

TURNS_PER_DAY = 24
QUANTITY_ORDER_KINDS = {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL"}
FACTORS = (0.5, 2.0)
DAY_WINDOWS = (("days_1_5", 1, 6), ("days_6_12", 6, 13), ("days_13_30", 13, 30))


def load_tapes(entry):
    """The 13 x 719 action rows the shipped entry plays, read the way the entry reads them."""
    sidecar = pathlib.Path(entry).resolve().parent / "actions.json"
    return json.loads(sidecar.read_text(encoding="utf-8")), sidecar


def step_range(move):
    first_day, last_day = move["days"]
    return first_day * TURNS_PER_DAY, last_day * TURNS_PER_DAY


def apply_moves(tapes, moves):
    """Rescale quantity-carrying orders inside each move's window; return new tapes and a tally."""
    edited = json.loads(json.dumps(tapes))
    touched = 0
    for move in moves:
        factor = move["factor"]
        first, last = step_range(move)
        for tape in edited:
            for step in range(min(first, len(tape)), min(last, len(tape))):
                for order in tape[step].get("market") or []:
                    # Slots are padded with empty lists, so length is checked before the verb.
                    if len(order) < 3 or order[0] not in QUANTITY_ORDER_KINDS:
                        continue
                    if not isinstance(order[2], (int, float)):
                        continue
                    replacement = max(0, int(round(order[2] * factor)))
                    if replacement != order[2]:
                        order[2] = replacement
                        touched += 1
    return edited, touched


def build_candidate(entry, workspace, moves):
    """Copy the entry beside an edited tape so the file loader runs the candidate, not the parent."""
    workspace = pathlib.Path(workspace)
    workspace.mkdir(parents=True, exist_ok=True)
    tapes, sidecar = load_tapes(entry)
    edited, touched = apply_moves(tapes, moves)
    shutil.copyfile(entry, workspace / "main.py")
    (workspace / sidecar.name).write_text(json.dumps(edited, separators=(",", ":")),
                                           encoding="utf-8")
    return workspace / "main.py", touched


def registered_arms(entry, joint_arms=4):
    """The frozen grid: one window x one factor per arm, then a few arms composing two windows.

    Joint arms are the reason this card exists - single-factor edits were enumerated by cards 13
    and 42 - and which singles to combine is decided by how many orders the move touches, which is
    knowable from the tape without playing anything.
    """
    tapes, _sidecar = load_tapes(entry)
    arms = []
    for name, first_day, last_day in DAY_WINDOWS:
        for factor in FACTORS:
            moves = [{"name": name, "days": [first_day, last_day], "factor": factor}]
            _edited, touched = apply_moves(tapes, moves)
            arms.append({"id": "single_%s_x%s" % (name, str(factor).replace(".", "")),
                         "moves": moves, "touched_orders": touched})
    by_mass = sorted((arm for arm in arms if arm["touched_orders"]),
                     key=lambda arm: (-arm["touched_orders"], arm["id"]))
    for left, right in list(zip(by_mass, by_mass[1:]))[:joint_arms]:
        moves = left["moves"] + right["moves"]
        _edited, touched = apply_moves(tapes, moves)
        arms.append({"id": "joint_%s__%s" % (left["id"], right["id"]),
                     "moves": moves, "touched_orders": touched})
    return arms


def dominates(candidate, parent):
    """Componentwise non-degradation on delivered units, with at least one product strictly better."""
    products = set(candidate) | set(parent)
    lower = sorted(product for product in products
                   if candidate.get(product, {}).get("units", 0) <
                   parent.get(product, {}).get("units", 0))
    higher = sorted(product for product in products
                    if candidate.get(product, {}).get("units", 0) >
                    parent.get(product, {}).get("units", 0))
    return {"survives": not lower and bool(higher),
            "products_lower": lower, "products_higher": higher}


def run_arm(entry, opponent, arm, seed, workspace):
    candidate, touched = build_candidate(entry, workspace, arm["moves"])
    played = recorder.play(candidate, opponent, seed)
    parent = recorder.play(entry, opponent, seed)
    return {"arm": arm["id"], "moves": arm["moves"], "touched_orders_built": touched,
            "seed": seed,
            "statuses": played["statuses"],
            "stream_differs_from_parent": played["action_stream_sha256"]
            != parent["action_stream_sha256"],
            "candidate_stream_sha256": played["action_stream_sha256"],
            "parent_stream_sha256": parent["action_stream_sha256"],
            "candidate_coin_gap": played["seats"]["0"]["reconciliation"]["gap"],
            "candidate_delivered": played["seats"]["0"]["delivered"],
            "parent_delivered": parent["seats"]["0"]["delivered"],
            "verdict": dominates(played["seats"]["0"]["delivered"],
                                 parent["seats"]["0"]["delivered"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", default=str(ROOT / "main.py"))
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--workers", type=int, default=1,
                        help="keep at 1 unless the engine runs have been proven isolated; each "
                             "episode loads the shipped tape into process state")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()

    arms = registered_arms(args.entry)
    work = args.out.parent / (args.out.stem + "_workspaces")
    work.mkdir(parents=True, exist_ok=True)
    started = time.time()
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(run_arm, args.entry, args.opponent, arm, seed,
                               work / ("%s_%d" % (arm["id"], seed)))
                   for seed in args.seeds for arm in arms]
        for future in concurrent.futures.as_completed(futures):
            row = future.result()
            rows.append(row)
            print(json.dumps({"arm": row["arm"], "seed": row["seed"],
                              "changed_stream": row["stream_differs_from_parent"],
                              "survives": row["verdict"]["survives"],
                              "higher": row["verdict"]["products_higher"],
                              "lower": row["verdict"]["products_lower"]}), flush=True)

    survivors = sorted({row["arm"] for row in rows if row["verdict"]["survives"]})
    report = {
        "schema_version": 1, "kind": "sold_unit_dominance_census",
        "card": "CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923",
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/dominance_arm_enumerator.py --opponent %s --seeds %s" % (
            args.opponent, " ".join(str(seed) for seed in args.seeds)),
        "entry": str(args.entry), "opponent": str(args.opponent),
        "arms_registered": len(arms), "seeds": args.seeds, "games": 2 * len(rows),
        "seconds": round(time.time() - started, 1),
        "objective_contains_no_cash_term": True,
        "arms_that_left_the_stream_untouched": sorted(
            {row["arm"] for row in rows if not row["stream_differs_from_parent"]}),
        "worst_coin_reconciliation_gap": max(abs(row["candidate_coin_gap"]) for row in rows),
        "survivor_arms": survivors,
        "distinct_candidate_streams": len({row["candidate_stream_sha256"] for row in rows}),
        "rows": sorted(rows, key=lambda row: (row["seed"], row["arm"])),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(json.dumps({"arms": len(arms), "games": report["games"],
                      "distinct_streams": report["distinct_candidate_streams"],
                      "survivors": survivors}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
