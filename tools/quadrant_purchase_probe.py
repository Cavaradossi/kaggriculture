"""G1a of CARD-LOCKED-QUADRANT-ASK-20260921: does a spliced purchase order actually reach the engine?

This is a control, not a candidate. The engine microtests in
tests/t1_capability/test_locked_quadrant_handle.py show the last quadrant is farmable once paid for,
and the season probe has to show the same thing through the real deployed path: one BUY_LAND order
spliced into the shipped tape at a funded row, run through the shipped entry, against the same
opponent on the same seeds.

Two things must hold before any of it is read as a number:

  the season must end with SE unlocked - if it does not, the splice never reached the engine, and the
    lesson from the branch before this one is that a silent no-op looks exactly like a zero effect;
  the cash difference should come out at about the 4,000 price with nothing else moving, because this
    arm buys the ground and does no work on it. If it does not, the tape is coupled to the purchase in
    some way that the chain has to respect.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

LAST_ORDER_SLOT = 10
ORDER = ["BUY_LAND"]


def splice(tapes, row):
    """Put one BUY_LAND into `row` of every tape, preferring a slot the tape already left empty."""
    placed, no_room = [], []
    for index, tape in enumerate(tapes):
        orders = [list(order) for order in tape[row]["market"]]
        for slot, order in enumerate(orders):
            if not order:
                orders[slot] = list(ORDER)
                placed.append((index, "filled an empty slot"))
                break
        else:
            if len(orders) < LAST_ORDER_SLOT:
                orders.append(list(ORDER))
                placed.append((index, "appended"))
            else:
                no_room.append(index)
                continue
        tape[row]["market"] = orders
    return placed, no_room


def build_variant(entry, workspace, row):
    source = pathlib.Path(entry).resolve().parent
    package = pathlib.Path(workspace)
    package.mkdir(parents=True, exist_ok=True)
    shutil.copy(source / "LICENSE.txt", package / "LICENSE.txt")
    shutil.copy(source / "main.py", package / "main.py")
    tapes = json.loads((source / "actions.json").read_text(encoding="utf-8"))
    before = json.dumps(tapes, sort_keys=True)
    placed, no_room = splice(tapes, row)
    assert json.dumps(tapes, sort_keys=True) != before, "the splice changed nothing"
    (package / "actions.json").write_text(json.dumps(tapes), encoding="utf-8")
    return package / "main.py", placed, no_room


def play(entry, opponent, seed):
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
    env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720 or {steps[-1][0].status, steps[-1][1].status} != {"DONE"}:
        raise RuntimeError("seed %d stopped after %d steps as %s/%s"
                           % (seed, len(steps), steps[-1][0].status, steps[-1][1].status))
    farm = steps[-1][0]["observation"]["farms"][0]
    held = sum(1 for row in farm["tiles"] for tile in row
               if tile is not None and tile != "LOCKED")
    return {"cash": float(steps[-1][0].reward), "quadrants": sorted(farm["unlocked_quadrants"]),
            "tiles_holding_a_crop_or_structure": held}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--row", type=int, default=300)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="quadrant_probe_"))
    rows = []
    try:
        variant, placed, no_room = build_variant(args.entry, workspace, args.row)
        print("splice placed on %d of 13 tapes, no room on %d" % (len(placed), len(no_room)))
        for seed in args.seeds:
            parent = play(args.entry, args.opponent, seed)
            probe = play(variant, args.opponent, seed)
            if "SE" not in probe["quadrants"]:
                raise RuntimeError(
                    "seed %d: the season ended with %s and never unlocked SE, so the spliced order "
                    "did not reach the engine; no cash figure from this run may be read"
                    % (seed, probe["quadrants"]))
            rows.append({"seed": seed, "parent_cash": parent["cash"], "probe_cash": probe["cash"],
                         "gain": round(probe["cash"] - parent["cash"], 1),
                         "parent_quadrants": parent["quadrants"],
                         "probe_quadrants": probe["quadrants"],
                         "parent_tiles_held": parent["tiles_holding_a_crop_or_structure"],
                         "probe_tiles_held": probe["tiles_holding_a_crop_or_structure"]})
            print("seed %d: %+.0f cash | quadrants %s -> %s | tiles holding something %d -> %d"
                  % (seed, rows[-1]["gain"], parent["quadrants"], probe["quadrants"],
                     parent["tiles_holding_a_crop_or_structure"],
                     probe["tiles_holding_a_crop_or_structure"]))
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    report = {"kind": "locked_quadrant_purchase_control",
              "card_id": "CARD-LOCKED-QUADRANT-ASK-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/quadrant_purchase_probe.py --opponent %s --row %d --seeds %s"
                        % (args.opponent, args.row, " ".join(str(s) for s in args.seeds)),
              "splice_row": args.row, "tapes_spliced": len(placed), "tapes_without_room": no_room,
              "episodes": rows,
              "note": "control arm only: this buys the last quadrant and works no ground on it, so it "
                      "prices the plumbing and the bare asset, not a candidate"}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"gain_per_seed": [row["gain"] for row in rows]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
