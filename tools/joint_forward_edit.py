#!/usr/bin/env python3
"""Post-hoc diagnostic for CARD-PRODUCTION-CHAIN-GENERATION-20260921: move the money and the commitment.

This is not the card's registered gate G2, which is a generator yield gate that may only open after G1
passes. G1 did not pass and the card's stop condition 1 fired, so what follows is booked as a diagnostic
run against the same instrument, with no weight in any promotion decision. It is recorded because it
answers a question the registered gates left open: whether the wall G1 found is a funding wall that a
joint edit could walk around.

G1 found the wall at an instant. The parent asks for its first expansion plot at row 150 and cannot get it
two rows earlier, where it holds 976 coins against a price of 1,000. What pays for it is not a windfall:
inside row 150 the SELL orders sit at lower indices than the BUY_LAND order, and the engine processes a
row in index order, so the same row's clip funds the same row's plot. An earlier plot therefore needs that
clip moved with it, which is what this plays.

Two facts about the shipped entry shape the edit, and both were learned the hard way by an earlier version
of this tool that moved tape 0's row-149 sale and wondered why eleven of thirteen tapes ignored it:

  * The entry selects its tape at step 144 from the first two unlocked shops, and again at step 648. Rows
    below 144 are therefore played from tape 0 by every episode, and rows above 648 from tape 2.
  * The rows in the tape are not the orders that fire: `advance_sales` pulls the next row's sells forward
    by one turn, so a row can be funded by a clip the tape booked for the row after it.

So each tape is edited from its own rows: the sells that precede its own first BUY_LAND and that order
move together to the target row, and the tape that never plays a row cannot be disturbed by it. Targets
stay at or above step 144 so the routed tape is the one that answers. The engine is the only judge; this
reports, for every target row, whether the plot was bought and when, which purchases the two arms differ
by, and how terminal cash moved against the same-seed parent control.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.affordability_audit import build_package  # noqa: E402
from tools.cash_prefix_audit import audit_episode, require_shipped_shape  # noqa: E402

# The entry fixes its tape at these two steps, so a row below the first one is played from tape 0 by
# every episode no matter which continuation the shops routed.
ROUTE_STEP = 144


def land_row_and_funding(tape):
    """The row where this tape first asks for a plot, and the sells that pay for it in that row."""
    for step, row in enumerate(tape):
        if step == 0:
            continue
        orders = row.get("market") or []
        for index, order in enumerate(orders):
            if order and order[0] == "BUY_LAND":
                sells = [list(o) for o in orders[:index] if o and o[0] == "SELL"]
                return step, sells
    return None, []


def joint_edit(tapes, target):
    """Move each tape's own funding sells and first land order to one earlier row, sells first.

    Returns the mutated tapes and, per tape, what was moved, so a no-op can be told apart from a refusal.
    """
    mutated = copy.deepcopy(tapes)
    moved = {}
    for index, tape in enumerate(mutated):
        land_step, sells = land_row_and_funding(tape)
        if land_step is None or land_step <= target or not sells:
            moved[index] = {"moved": False, "land_row": land_step,
                            "funding_sells": [list(s) for s in sells]}
            continue
        row = tape[land_step]
        orders = [o for o in row.get("market") or [] if o]
        land_index = next(i for i, o in enumerate(orders) if o[0] == "BUY_LAND")
        # The funding is precisely the sells ahead of the plot order; every other order in the row,
        # and everything after the plot, stays where it was.
        row["market"] = [list(o) for o in orders[:land_index]
                         if o[0] != "SELL"] + [list(o) for o in orders[land_index + 1:]]
        tape[target]["market"] = [o for o in tape[target].get("market") or [] if o] + sells \
            + [["BUY_LAND"]]
        moved[index] = {"moved": True, "land_row": land_step,
                        "funding_sells": sells, "target_row": target}
    return mutated, moved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--steps-back", type=int, nargs="+", default=[1, 2, 3, 4, 5, 6])
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    require_shipped_shape(args.entry)
    tapes = json.loads((args.entry.resolve().parent / "actions.json").read_text(encoding="utf-8"))

    structure = {index: land_row_and_funding(tape) for index, tape in enumerate(tapes)}
    print("per-tape funding (tape: land row, sells before it in that row)")
    for index, (land_step, sells) in structure.items():
        print("  %2d: row %s funded by %s" % (index, land_step, sells))

    episodes = []
    moves = {}
    workspace = tempfile.mkdtemp(prefix="joint_edit_")
    try:
        for seed in args.seeds:
            control = audit_episode(str(args.entry), str(args.opponent), 0, seed)
            record = control["purchases"].get("BUY_LAND:", {})
            episodes.append({"seed": seed, "steps_back": 0, "land_committed": record.get("committed", 0),
                             "land_attempts": record.get("attempts", 0),
                             "first_plot_step": record.get("first_committed_step"),
                             "purchases": control["purchases"],
                             "terminal_cash": control["terminal_cash"],
                             "identity_exact": control["identity"]["daily_identity_ok"],
                             "statuses": control["statuses"]})
            print("control  seed %d: plot at step %s, %s of %s bought, terminal %.0f"
                  % (seed, episodes[-1]["first_plot_step"], episodes[-1]["land_committed"],
                     episodes[-1]["land_attempts"], control["terminal_cash"]))
        for back in args.steps_back:
            targets = sorted({structure[index][0] - back for index in structure if structure[index][0]})
            if len(targets) != 1:
                raise SystemExit("the tapes do not share a first land row, so a single target is "
                                 "not well defined: %s" % targets)
            target = targets[0]
            if target < ROUTE_STEP:
                raise SystemExit("target row %d is below the entry's routing step %d, where every "
                                 "episode plays tape 0, so the edit would not test the routed tape"
                                 % (target, ROUTE_STEP))
            mutated, moved = joint_edit(tapes, target)
            moves[str(target)] = moved
            entry = str(build_package(args.entry, mutated,
                                      pathlib.Path(workspace) / ("back%d" % back)))
            for seed in args.seeds:
                episode = audit_episode(entry, str(args.opponent), 0, seed)
                record = episode["purchases"].get("BUY_LAND:", {})
                episodes.append({"seed": seed, "steps_back": back, "target_step": target,
                                 "land_committed": record.get("committed", 0),
                                 "land_attempts": record.get("attempts", 0),
                                 "first_plot_step": record.get("first_committed_step"),
                                 "purchases": episode["purchases"],
                                 "terminal_cash": episode["terminal_cash"],
                                 "identity_exact": episode["identity"]["daily_identity_ok"],
                                 "first_unsolvent_day": episode["first_unsolvent_day"],
                                 "statuses": episode["statuses"]})
                print("back %-3d row %3d seed %d: plot at step %s, %s of %s bought, terminal %.0f"
                      % (back, target, seed, episodes[-1]["first_plot_step"],
                         record.get("committed", 0), record.get("attempts", 0),
                         episode["terminal_cash"]))
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    controls = {row["seed"]: row for row in episodes if row["steps_back"] == 0}
    for row in episodes:
        if row["steps_back"]:
            row["cash_against_parent"] = round(row["terminal_cash"] - controls[row["seed"]]["terminal_cash"], 1)
            row["plot_bought_earlier"] = bool(row["first_plot_step"] is not None
                                              and controls[row["seed"]]["first_plot_step"] is not None
                                              and row["first_plot_step"] < controls[row["seed"]]["first_plot_step"])
            row["lost_the_plot"] = row["land_committed"] < controls[row["seed"]]["land_committed"]
            parent_purchases = controls[row["seed"]]["purchases"]
            row["purchases_differ_from_parent"] = {
                key: {"parent": parent_purchases.get(key, {}).get("committed", 0),
                      "edit": value.get("committed", 0)}
                for key, value in row["purchases"].items()
                if value.get("committed", 0) != parent_purchases.get(key, {}).get("committed", 0)}
    report = {"kind": "joint_forward_edit_probe",
              "card_id": "CARD-PRODUCTION-CHAIN-GENERATION-20260921",
              "registered_gate": "none: run after the card's stop condition 1 fired, booked as a diagnostic",
              "question": "does moving a plot together with the sells that fund it in the same row buy the "
                          "plot earlier, and what does that cost the rest of the season",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/joint_forward_edit.py --opponent %s --seeds %s --steps-back %s"
                        % (args.opponent, " ".join(str(seed) for seed in args.seeds),
                           " ".join(str(b) for b in args.steps_back)),
              "entry_facts": {"route_step": ROUTE_STEP,
                             "tape_funding_structure": {str(i): {"land_row": structure[i][0],
                                                                 "funding_sells": structure[i][1]}
                                                       for i in structure}},
              "moves": moves,
              "episodes": episodes,
              "earlier_plot_bought": sorted({row["steps_back"] for row in episodes
                                             if row.get("plot_bought_earlier")}),
              "cash_when_earlier": {str(row["steps_back"]): row["cash_against_parent"]
                                    for row in episodes
                                    if row.get("plot_bought_earlier")}}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"earlier_plot_bought_at_steps_back": report["earlier_plot_bought"],
                      "cash_against_parent_when_earlier": report["cash_when_earlier"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
