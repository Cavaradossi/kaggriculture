#!/usr/bin/env python3
"""Gate G1 of CARD-PRODUCTION-CHAIN-GENERATION-20260921: does the affordability prohibition block
purchases the engine would in fact have afforded?

The repo refuses an earlier land purchase with a comment rather than a computation:
``tools/method_suite_arms.py`` line 535 appends "BUY_LAND moved earlier than the parent, where cash
cannot cover it" and the archived extraction record reports 20 of 25 expansion candidates dying on
conservative negative-money checks. Nobody has asked the engine whether that is true.

Two phases. ``--offline`` draws the rewrites, applies the prohibition and reports what it did, without
playing anything. ``--play`` then runs each rewrite on the pinned engine, through the same package shape
the shipped agent uses, and reads the real cash path with tools/cash_prefix_audit.py.

A rewrite moves the first BUY_LAND of every tape earlier by the same number of steps, because which tape
the entry plays depends on the shops that open and the audit must bite whichever one is chosen.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.cash_prefix_audit import audit_episode, require_shipped_shape  # noqa: E402
from tools.method_suite_arms import validate_variant  # noqa: E402

AUDIT_WINDOW = (1, 700)


def first_land_step(tape):
    for step, row in enumerate(tape):
        if step == 0:
            continue
        for order in row.get("market") or []:
            if order and order[0] == "BUY_LAND":
                return step
    return None


def draw_rewrites(tapes, deltas=range(1, 7)):
    """One rewrite per tape-0 delta, applied to every tape's own first land buy."""
    drawn = []
    for delta in deltas:
        rewritten = copy.deepcopy(tapes)
        moved = {}
        for index, tape in enumerate(rewritten):
            step = first_land_step(tape)
            if step is None or step - delta < 1:
                continue
            source_row, target_row = tape[step], tape[step - delta]
            order = next(order for order in source_row["market"] if order and order[0] == "BUY_LAND")
            source_row["market"] = [o for o in source_row["market"] if o is not order]
            target_row["market"] = (target_row.get("market") or []) + [order]
            moved[index] = {"from": step, "to": step - delta}
        if moved:
            drawn.append({"delta": delta, "tapes_moved": len(moved), "moves": moved})
    return drawn


def build_package(entry_path, tapes, workspace):
    package = pathlib.Path(workspace) / "pkg"
    package.mkdir(parents=True, exist_ok=True)
    shutil.copy(entry_path, package / "main.py")
    shutil.copy(pathlib.Path(entry_path).resolve().parent / "LICENSE.txt", package / "LICENSE.txt")
    (package / "actions.json").write_text(json.dumps(tapes), encoding="utf-8")
    return package / "main.py"


def checker_money_path(tape, start_money):
    """The archived conservative money walk, on one tape's own command stream.

    Reused rather than rewritten because the point of the audit is this implementation's calibration.
    Inventory aborts are left out: the question here is only what its money arithmetic says.
    """
    from tools.expansion_option_extraction import _conservative_action_cost, iter_commands

    money = float(start_money)
    path = {}
    for step, row in enumerate(tape):
        if step == 0:
            continue
        compact = {"farmer": row.get("farmer"), "hands": row.get("hands") or [],
                   "market": row.get("market") or []}
        for cmd in iter_commands(compact):
            if not cmd:
                continue
            delta, _verb, _aux = _conservative_action_cost(cmd)
            money -= delta
        path[step] = money
    return path


def compare_checker_to_engine(tape, engine_cash, anchor=1):
    """Anchor the checker on the engine's cash at one step, then watch the two curves part.

    One-off indexing matters here, and it is the same trap the coin recorder hit on card 35: the cash
    the framework reports at step n is the cash *after* the actions that answered observation n-1, so the
    checker's reading of tape row s is compared against engine cash at step s + 1.
    """
    checker = checker_money_path(tape, engine_cash[anchor])
    compared = {step: checker[step] - engine_cash[min(step + 1, len(engine_cash) - 1)]
                for step in sorted(checker) if step + 1 < len(engine_cash)}
    first_false_alarm = next((step for step in sorted(compared)
                              if checker[step] < 0 and engine_cash[min(step + 1, len(engine_cash) - 1)] >= 0),
                             None)
    return {"anchored_at_step": anchor,
            "cash_read_shifted_by_one_step": True,
            "steps_compared": len(compared),
            "smallest_gap": min(compared.values()), "largest_gap": max(compared.values()),
            "median_gap": sorted(compared.values())[len(compared) // 2],
            "first_step_checker_calls_it_unaffordable_while_engine_is_not": first_false_alarm,
            "checker_terminal": checker[max(checker)], "engine_terminal": engine_cash[-1]}


def apply_rewrite(tapes, rewrite):
    mutated = copy.deepcopy(tapes)
    for index, movement in sorted(rewrite["moves"].items()):
        tape = mutated[index]
        order = next(o for o in tape[movement["from"]]["market"] if o and o[0] == "BUY_LAND")
        tape[movement["from"]]["market"] = [o for o in tape[movement["from"]]["market"] if o is not order]
        tape[movement["to"]]["market"] = (tape[movement["to"]].get("market") or []) + [order]
    return mutated


def offline_report(tapes, drawn):
    """What the prohibition says about each rewrite.

    The gate under audit takes the whole thirteen-tape package, because that is the shape the shipped
    entry loads, so a rewrite is judged as the bundle it is.
    """
    rows = []
    for rewrite in drawn:
        rows.append({"delta": rewrite["delta"], "tapes_moved": rewrite["tapes_moved"],
                     "prohibition_rejections": validate_variant("affordability-audit", tapes,
                                                                apply_rewrite(tapes, rewrite),
                                                                window=AUDIT_WINDOW)})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=[])
    parser.add_argument("--phase", choices=("offline", "checker", "play"), default="offline")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    require_shipped_shape(args.entry)
    tapes = json.loads((args.entry.resolve().parent / "actions.json").read_text(encoding="utf-8"))
    drawn = draw_rewrites(tapes)
    rejections_by_delta = {row["delta"]: row["prohibition_rejections"]
                           for row in offline_report(tapes, drawn)}

    if args.phase == "offline":
        report = {"kind": "affordability_audit_offline",
                  "card_id": "CARD-PRODUCTION-CHAIN-GENERATION-20260921",
                  "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                  "tapes": len(tapes),
                  "land_steps_per_tape": [first_land_step(tape) for tape in tapes],
                  "rewrites_drawn": len(drawn),
                  "rows": offline_report(tapes, drawn),
                  "prohibition_rule_under_test": "tools/method_suite_arms.py:535"}
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"rewrites_drawn": report["rewrites_drawn"],
                          "land_steps_per_tape": report["land_steps_per_tape"],
                          "rejections": [{"delta": row["delta"], "why": row["prohibition_rejections"]}
                                         for row in report["rows"]]}, indent=1)[:1600])
        return 0

    if args.phase == "checker":
        if not args.seeds or not args.opponent:
            raise SystemExit("--phase checker needs --seeds and --opponent")
        episodes = []
        for seed in args.seeds:
            episode = audit_episode(str(args.entry), str(args.opponent), 0, seed)
            comparison = compare_checker_to_engine(tapes[0], episode["cash_series"])
            episodes.append({"seed": seed, "identity_exact": episode["identity"]["daily_identity_ok"],
                             "engine_terminal": episode["terminal_cash"], "comparison": comparison})
            print("seed %d: checker terminal %.0f against engine %.0f, smallest gap %.0f, first false "
                  "alarm at step %s"
                  % (seed, comparison["checker_terminal"], comparison["engine_terminal"],
                     comparison["smallest_gap"],
                     comparison["first_step_checker_calls_it_unaffordable_while_engine_is_not"]))
        report = {"kind": "affordability_audit_checker_calibration",
                  "card_id": "CARD-PRODUCTION-CHAIN-GENERATION-20260921",
                  "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                  "checker_under_test": "tools/expansion_option_extraction.py:252 onward, the same cost "
                                         "model that reported negative money for 20 of 25 archived "
                                         "expansion candidates",
                  "tape_used": "tape 0; the thirteen tapes share every purchase step and differ only in "
                               "which optional sells are appended from step 96 or 144",
                  "episodes": episodes}
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0

    if not args.seeds or not args.opponent:
        raise SystemExit("--phase play needs --seeds and --opponent")
    results = []
    workspace = tempfile.mkdtemp(prefix="affordability_")
    try:
        for seed in args.seeds:
            parent = audit_episode(str(args.entry), str(args.opponent), 0, seed)
            results.append({"delta": 0, "seed": seed, "prohibition_rejections": [],
                            "purchases": parent["purchases"],
                            "land_committed": parent["purchases"].get("BUY_LAND:", {}).get("committed", 0),
                            "terminal_cash": parent["terminal_cash"],
                            "identity_exact": parent["identity"]["daily_identity_ok"],
                            "first_unsolvent_day": parent["first_unsolvent_day"],
                            "statuses": parent["statuses"]})
            print("parent      seed %d: land committed %s of %s, terminal %.0f"
                  % (seed, parent["purchases"].get("BUY_LAND:", {}).get("committed", 0),
                     parent["purchases"].get("BUY_LAND:", {}).get("attempts", 0),
                     parent["terminal_cash"]))
        for rewrite in drawn:
            mutated = apply_rewrite(tapes, rewrite)
            entry = build_package(args.entry, mutated, pathlib.Path(workspace) / ("d%d" % rewrite["delta"]))
            for seed in args.seeds:
                episode = audit_episode(str(entry), str(args.opponent), 0, seed)
                results.append({"delta": rewrite["delta"], "seed": seed,
                                "prohibition_rejections": rejections_by_delta[rewrite["delta"]],
                                "purchases": episode["purchases"],
                                "land_committed": episode["purchases"].get("BUY_LAND:", {})
                                                     .get("committed", 0),
                                "terminal_cash": episode["terminal_cash"],
                                "identity_exact": episode["identity"]["daily_identity_ok"],
                                "first_unsolvent_day": episode["first_unsolvent_day"],
                                "statuses": episode["statuses"]})
                print("delta %d seed %d: land committed %s, first unsolvent day %s, terminal %.0f, "
                      "identity %s"
                      % (rewrite["delta"], seed, episode["purchases"].get("BUY_LAND:", {}).get("committed", 0),
                         episode["first_unsolvent_day"], episode["terminal_cash"],
                         episode["identity"]["daily_identity_ok"]))
    finally:
        shutil.rmtree(workspace, ignore_errors=True)
    report = {"kind": "affordability_audit_play",
              "card_id": "CARD-PRODUCTION-CHAIN-GENERATION-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "entry_sha256": hashlib.sha256(args.entry.read_bytes()).hexdigest(),
              "episodes": len(results), "results": results,
              "engine_affordable_rejections": sum(1 for row in results if row["first_unsolvent_day"] is None)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"episodes": len(results),
                      "engine_affordable": report["engine_affordable_rejections"]}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
