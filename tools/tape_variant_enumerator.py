#!/usr/bin/env python3
"""CARD-TAPE-VARIANT-ROLLOUT-SEARCH-20260919: enumerate the structural edits to the base tape.

Every variant is the shipped thirteen-tape library with one edit applied to plan 0, the tape the
inherited router selects on seven of the eight sampled seeds. The edit classes and their settings are
fixed in the preregistration; this module only materialises them and reports what changed, so the list
that gets screened is on disk before any episode is played.

Offline tooling. Never imported by online code.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-TAPE-VARIANT-ROLLOUT-SEARCH-20260919"
PREREG = "src/agent/experiments/prereg/tape_variant_rollout_search_20260919.json"
TURNS_PER_DAY = 24
LAST_STEP = 718
BASE_PLAN = 0
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")


def market(step):
    return step.get("market") or []


def set_market(step, orders):
    step["market"] = orders


def _each_day(tape):
    """(day, [step indices whose market block holds hires, buys or sales for that day])."""
    days = {}
    for index in range(len(tape)):
        if market(tape[index]):
            days.setdefault(index // TURNS_PER_DAY, []).append(index)
    return sorted(days.items())


def hires_by_day(tape):
    days = {}
    for index in range(len(tape)):
        count = sum(1 for order in market(tape[index]) if order and order[0] == "HIRE")
        if count:
            days.setdefault(index // TURNS_PER_DAY, []).append(index)
    return days


def drop_hires(tape, keep_after_day=None, per_day=0):
    """Per-day hiring change: one step of the day's last hiring block, added to its first block."""
    changed = 0
    for day, indices in sorted(hires_by_day(tape).items()):
        if keep_after_day is not None and day > keep_after_day:
            remove_all = True
            wanted_delta = 0
        else:
            remove_all = False
            wanted_delta = per_day
        if remove_all:
            for index in indices:
                orders = market(tape[index])
                kept = [order for order in orders if not (order and order[0] == "HIRE")]
                changed += len(orders) - len(kept)
                set_market(tape[index], kept)
            continue
        if not wanted_delta:
            continue
        if wanted_delta < 0:
            still_to_remove = -wanted_delta
            for index in reversed(indices):
                while still_to_remove:
                    orders = market(tape[index])
                    positions = [i for i, order in enumerate(orders) if order and order[0] == "HIRE"]
                    if not positions:
                        break
                    del orders[positions[-1]]
                    set_market(tape[index], orders)
                    changed += 1
                    still_to_remove -= 1
                if not still_to_remove:
                    break
            continue
        first = indices[0]
        orders = market(tape[first])
        last_hire = max(i for i, order in enumerate(orders) if order and order[0] == "HIRE")
        orders[last_hire + 1:last_hire + 1] = [["HIRE"]] * wanted_delta
        set_market(tape[first], orders)
        changed += wanted_delta
    return changed


def scale_seed_buys(tape, crop, days, factor):
    changed = 0
    for index in range(len(tape)):
        if index // TURNS_PER_DAY not in days:
            continue
        orders = market(tape[index])
        for order in orders:
            if order and order[0] == "BUY_SEED" and len(order) >= 3 and order[1] == crop:
                quantity = int(order[2])
                order[2] = max(0, int(round(quantity * factor)))
                if order[2] != quantity:
                    changed += 1
        set_market(tape[index], orders)
    return changed


def move_land_purchase(tape, shift_days=0, remove=False):
    orders_out = []
    for index in range(len(tape)):
        orders = market(tape[index])
        land = [order for order in orders if order and order[0] == "BUY_LAND"]
        if not land:
            continue
        kept = [order for order in orders if not (order and order[0] == "BUY_LAND")]
        set_market(tape[index], kept)
        if remove:
            orders_out.extend(land)
            continue
        target = min(LAST_STEP, max(1, index + shift_days * TURNS_PER_DAY))
        orders_out.append((target, land))
    if not remove and orders_out:
        for target, land in orders_out:
            set_market(tape[target], market(tape[target]) + land)
    return len(orders_out)


def edit_animals(tape, day=0, remove=False, double=False):
    changed = 0
    for index in range(len(tape)):
        if index // TURNS_PER_DAY != day:
            continue
        orders = market(tape[index])
        animals = [order for order in orders if order and order[0] == "BUY_ANIMAL"]
        if not animals:
            continue
        if remove:
            set_market(tape[index], [order for order in orders if not (order and order[0] == "BUY_ANIMAL")])
        elif double:
            set_market(tape[index], orders + [copy.deepcopy(order) for order in animals])
        changed += len(animals)
    return changed


def drop_fertiliser_sales(tape):
    changed = 0
    for index in range(len(tape)):
        orders = market(tape[index])
        kept = [order for order in orders if not (order and order[0] == "SELL"
                                                  and len(order) > 1 and order[1] == "FERTILIZER")]
        if len(kept) != len(orders):
            changed += len(orders) - len(kept)
            set_market(tape[index], kept)
    return changed


def variants():
    """The registered edit list: identifier, description, and the edit applied to plan 0."""
    listed = []
    for label, kwargs in (
            ("E1_hire_one_less_per_day", {"per_day": -1}),
            ("E1_hire_two_less_per_day", {"per_day": -2}),
            ("E1_hire_one_more_per_day", {"per_day": 1}),
            ("E1_hire_two_more_per_day", {"per_day": 2}),
            ("E1_hire_stop_after_day_3", {"keep_after_day": 3}),
            ("E1_hire_stop_after_day_6", {"keep_after_day": 6}),
            ("E1_hire_stop_after_day_9", {"keep_after_day": 9}),
            ("E1_hire_day_12_onwards", {"keep_after_day": 12})):
        listed.append((label, "hiring: " + json.dumps(kwargs, sort_keys=True),
                       lambda tape, kwargs=kwargs: drop_hires(tape, **kwargs)))
    for crop in CROPS:
        for factor, tag in ((0.5, "half"), (2.0, "double")):
            listed.append(("E2_seed_%s_%s_days_1_4" % (crop.lower(), tag),
                           "scale BUY_SEED %s in days 1 to 4 by %s" % (crop, factor),
                           lambda tape, crop=crop, factor=factor: scale_seed_buys(tape, crop, {0, 1, 2, 3}, factor)))
    for label, kwargs in (("E3_land_three_days_earlier", {"shift_days": -3}),
                          ("E3_land_three_days_later", {"shift_days": 3}),
                          ("E3_land_not_bought", {"remove": True})):
        listed.append((label, "land purchase: " + json.dumps(kwargs, sort_keys=True),
                       lambda tape, kwargs=kwargs: move_land_purchase(tape, **kwargs)))
    listed.append(("E4_animals_day1_removed", "drop the day-1 BUY_ANIMAL orders",
                   lambda tape: edit_animals(tape, remove=True)))
    listed.append(("E4_animals_day1_doubled", "double the day-1 BUY_ANIMAL orders",
                   lambda tape: edit_animals(tape, double=True)))
    listed.append(("E5_fertiliser_kept", "remove the recurring SELL FERTILIZER orders",
                   drop_fertiliser_sales))
    return listed


def build(base_tapes, identifier, edit):
    tapes = copy.deepcopy(base_tapes)
    report = {"identifier": identifier, "edit": edit.__doc__ or "", "changed_orders": 0}
    report["changed_orders"] = edit(tapes[BASE_PLAN])
    tapes[BASE_PLAN] = _normalise(tapes[BASE_PLAN])
    return tapes, report


def _normalise(tape):
    """Copy the tape without touching anything the edit did not change.

    The first version dropped empty market placeholders here. That is not cosmetic: the shipped tapes
    carry `[[]]` slots, and removing them changed outcomes by a few cash on edits that changed nothing
    else, which broke the identity controls this card's determinism gate depends on.
    """
    return [dict(step, market=list(step.get("market") or [])) for step in tape]


def shape_failures(tapes):
    problems = []
    if len(tapes) != 13:
        problems.append("library holds %d tapes" % len(tapes))
    for index, tape in enumerate(tapes):
        if len(tape) != LAST_STEP + 1:
            problems.append("tape %d holds %d steps" % (index, len(tape)))
        for step in tape:
            for order in step.get("market") or []:
                if not isinstance(order, list):
                    problems.append("non-list market order in tape %d" % index)
                    break
            for key in ("farmer", "hands", "market"):
                if key not in step:
                    problems.append("tape %d step missing %s" % (index, key))
    return problems


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "tape_variant_rollout_search_20260919",
        "variant_list.json"))
    parser.add_argument("--write-tapes", action="store_true",
                        help="also write each variant library to the folder stage 1 runs from")
    args = parser.parse_args()

    base_path = os.path.join(ROOT, "actions.json")
    base_tapes = json.loads(open(base_path, encoding="utf-8").read())
    listed = []
    folders = os.path.join(os.path.dirname(args.out), "variants")
    if args.write_tapes:
        os.makedirs(folders, exist_ok=True)
    for identifier, description, edit in variants():
        tapes, report = build(base_tapes, identifier, edit)
        problems = shape_failures(tapes)
        report.update({"description": description, "shape_failures": problems,
                       "edit_class": identifier.split("_")[0],
                       "is_identity_control": report["changed_orders"] == 0})
        if args.write_tapes and not problems:
            folder = os.path.join(folders, identifier)
            os.makedirs(folder, exist_ok=True)
            with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
                json.dump(tapes, handle)
        listed.append(report)
        print("%-34s changed_orders=%4d shape=%s" %
              (identifier, report["changed_orders"], "ok" if not problems else problems[:1]))
    record = {"schema_version": 1, "kind": "variant_list", "card": CARD, "prereg": PREREG,
              "base_actions_sha256": digest(base_path), "base_plan": BASE_PLAN,
              "variant_count": len(listed), "variants": listed}
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=1)
    print("%d variants, written to %s" % (len(listed), args.out))
    bad = [item["identifier"] for item in listed if item["shape_failures"]]
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
