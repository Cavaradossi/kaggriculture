"""Special action 2026-09-19: macro-decision arms for the base tape and their fail-closed validator.

Every arm is a pure edit of tape 0 inside the day 6..9 window (steps 144..239), plus, only for the
herd-rename arms, the species argument of PLACE:COW / PLACE:SHEEP rows in steps 240..264 (an animal
bought inside the window can be placed after it). Nothing else in the package may change: the entry
point, the other twelve tapes and every other row are byte-identical to the base, which is what makes
a difference in outcome attributable to one macro decision.

Offline research tooling. It is never imported by online code and writes nothing into the package.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY_POINT = os.path.join(ROOT, "main.py")
TAPES_FILE = os.path.join(ROOT, "actions.json")
LICENSE_FILE = os.path.join(ROOT, "LICENSE.txt")

WINDOW_START = 144
WINDOW_END = 239
FOLLOW_START = 240
FOLLOW_END = 264
FOLLOW_KINDS = ("COW", "SHEEP")

DAY_STARTS = {5: 120, 6: 144, 7: 168, 8: 192, 9: 216, 10: 240}


def base_tapes():
    with open(TAPES_FILE, encoding="utf-8") as handle:
        return json.load(handle)


# --------------------------------------------------------------------------
# low-level edit helpers (each records which steps it touched into `meta`)


def _touch(meta, step):
    meta.setdefault("steps", set()).add(step)


def market_edit(tape, meta, step, transform):
    row = tape[step]
    orders = [list(order) for order in (row.get("market") or []) if order]
    kept = [order for order in transform(orders) if order]
    row["market"] = kept
    _touch(meta, step)


def move_order(tape, meta, step, predicate, target_step, index=0):
    moved = []

    def steal(orders):
        rest = []
        for order in orders:
            if not moved and predicate(order):
                moved.append(order)
            else:
                rest.append(order)
        return rest

    market_edit(tape, meta, step, steal)
    if moved:
        def place(orders):
            orders.insert(index, moved[0])
            return orders
        market_edit(tape, meta, target_step, place)
    return bool(moved)


def relabel_order(tape, meta, step, predicate, new_order):
    def swap(orders):
        for index, order in enumerate(orders):
            if predicate(order):
                orders[index] = list(new_order)
        return orders
    market_edit(tape, meta, step, swap)


def remove_orders(tape, meta, step, predicate):
    market_edit(tape, meta, step, lambda orders: [o for o in orders if not predicate(o)])


def relabel_unit(tape, meta, step, index, predicate, new_row):
    """index 0 is the farmer, 1.. are hands. Relabels one in-place row (plant/PLACE species)."""
    row = tape[step]
    slots = ([row["farmer"]] if index == 0 else row.setdefault("hands", []))
    if index and index >= len(row.get("hands") or []):
        return False
    target = row["farmer"] if index == 0 else row["hands"][index - 1]
    if predicate(target):
        if index == 0:
            row["farmer"] = list(new_row)
        else:
            row["hands"][index - 1] = list(new_row)
        _touch(meta, step)
        return True
    return False


def fence_index(tape, meta, start, end, index, until_day_end=True):
    """Zero out one unit row from `start` on: used when an action it depended on disappears."""
    for step in range(start, end + 1):
        row = tape[step]
        if index == 0:
            if row.get("farmer"):
                row["farmer"] = ["PASS"]
                _touch(meta, step)
        else:
            hands = row.get("hands") or []
            if index - 1 < len(hands):
                hands[index - 1] = ["PASS"]
                _touch(meta, step)


def crew_of(tape, step):
    """Workers a live agent can address at `step`: hires earlier in the same day."""
    day_start = (step // 24) * 24
    crew = 0
    for earlier in range(day_start, step):
        for order in tape[earlier].get("market") or []:
            if order and order[0] == "HIRE":
                crew += 1
    return crew


def rebuild_hands(tape, meta, start, end):
    """Make every row's hands length match the tape's own hire schedule (tail-only edits)."""
    for step in range(start, end + 1):
        row = tape[step]
        hands = row.setdefault("hands", [])
        crew = crew_of(tape, step)
        while len(hands) > crew:
            hands.pop()
        while len(hands) < crew:
            hands.append(["PASS"])
        _touch(meta, step)


# --------------------------------------------------------------------------
# arms. Each takes (tape, meta); the control is included for pairing.

def arm_noop(tape, meta):
    return False


def _land_arm(step_target):
    def apply(tape, meta):
        return move_order(tape, meta, 150, lambda o: o and o[0] == "BUY_LAND", step_target, index=0)
    return apply


def arm_land_out(tape, meta):
    remove_orders(tape, meta, 150, lambda o: o and o[0] == "BUY_LAND")
    return True


def _rename_buy(step, kind_from, kind_to, count=None):
    def one(tape, meta):
        changed = False
        def swap(orders):
            nonlocal changed
            for index, order in enumerate(orders):
                if (order and order[0] == "BUY_ANIMAL" and order[1:2] == [kind_from]
                        and (count is None or order[2:3] == [count])):
                    orders[index] = ["BUY_ANIMAL", kind_to] + list(order[2:])
                    changed = True
            return orders
        market_edit(tape, meta, step, swap)
        return changed
    return one


def _place_followthrough(tape, meta, kind_from, kind_to):
    changed = False
    for step in range(WINDOW_START, FOLLOW_END + 1):
        row = tape[step]
        slots = [(0, row.get("farmer") or [])] + [(index + 1, hand)
                                                  for index, hand in enumerate(row.get("hands") or [])]
        for index, slot in slots:
            if slot and slot[0] == "PLACE" and slot[1:2] == [kind_from]:
                if relabel_unit(tape, meta, step, index,
                                 lambda row_now: bool(row_now) and row_now[0:2] == ["PLACE", kind_from],
                                 ["PLACE", kind_to]):
                    changed = True
    return changed


def arm_herd_all_cow(tape, meta):
    changed = _rename_buy(196, "SHEEP", "COW", 2)(tape, meta)
    changed |= _rename_buy(217, "SHEEP", "COW", 1)(tape, meta)
    changed |= _rename_buy(226, "SHEEP", "COW", 1)(tape, meta)
    return changed | _place_followthrough(tape, meta, "SHEEP", "COW")


def arm_herd_all_sheep(tape, meta):
    changed = _rename_buy(150, "COW", "SHEEP", 2)(tape, meta)
    changed |= _rename_buy(169, "COW", "SHEEP", 1)(tape, meta)
    changed |= _rename_buy(176, "COW", "SHEEP", 1)(tape, meta)
    return changed | _place_followthrough(tape, meta, "COW", "SHEEP")


def arm_herd_minus1(tape, meta):
    remove_orders(tape, meta, 226, lambda o: o and o[0] == "BUY_ANIMAL" and o[1:3] == ["SHEEP", 1])
    # one of the four sheep never gets placed: drop the last placement row inside the declared scope.
    last = None
    for step in range(WINDOW_START, FOLLOW_END + 1):
        row = tape[step]
        for index, slot in [(0, row.get("farmer") or [])] + [(i + 1, hand)
                                                             for i, hand in enumerate(row.get("hands") or [])]:
            if slot and slot[0] == "PLACE" and slot[1:2] == ["SHEEP"]:
                last = (step, index)
    if last:
        step, index = last
        relabel_unit(tape, meta, step, index,
                     lambda row_now: bool(row_now) and row_now[0] == "PLACE", ["PASS"])
    return True


def arm_wheat_up(tape, meta):
    for step, old, new in ((196, 6, 9), (198, 3, 6), (200, 3, 6)):
        relabel_order(tape, meta, step,
                      lambda o: o and o[0:2] == ["BUY_PRODUCT", "WHEAT"] and o[2:3] == [old],
                      ["BUY_PRODUCT", "WHEAT", new])
    return True


def arm_wheat_down(tape, meta):
    relabel_order(tape, meta, 196,
                  lambda o: o and o[0:2] == ["BUY_PRODUCT", "WHEAT"] and o[2:3] == [6],
                  ["BUY_PRODUCT", "WHEAT", 3])
    for step in (198, 200, 202, 204, 206):
        relabel_order(tape, meta, step,
                      lambda o: o and o[0:2] == ["BUY_PRODUCT", "WHEAT"] and o[2:3] == [3],
                      ["BUY_PRODUCT", "WHEAT", 2])
    return True


def arm_wheat_sell_out(tape, meta):
    for step, old, new in ((164, 9, 14), (212, 2, 5), (236, 2, 6)):
        relabel_order(tape, meta, step,
                      lambda o: o and o[0:2] == ["SELL", "WHEAT"] and o[2:3] == [old],
                      ["SELL", "WHEAT", new])
    return True


def arm_wheat_hold(tape, meta):
    for step in (164, 212, 236):
        remove_orders(tape, meta, step, lambda o: o and o[0:2] == ["SELL", "WHEAT"])
    return True


PLANT_AFTER_MARKET = True  # engine settles unit actions before market orders within a step


def seed_prefix_walk(tape, crop):
    """Seeds held minus seeds promised, walking the tape: plantings consume before purchases land."""
    supply = demand = 0
    worst = 0
    for row in tape:
        slots = [row.get("farmer") or []] + list(row.get("hands") or [])
        for slot in slots:
            if slot and slot[0] == "PLANT" and slot[1:2] == [crop]:
                demand += 1
        worst = min(worst, supply - demand)
        for order in row.get("market") or []:
            if order and order[0] == "BUY_SEED" and order[1:2] == [crop]:
                supply += int(order[2])
    return worst


def _crop_events(tape, crop, want_plants, steps=None):
    events = []
    for step in range(*(steps or (0, 719))):
        row = tape[step]
        for index, slot in [(0, row.get("farmer") or [])] + [(i + 1, hand)
                                                             for i, hand in enumerate(row.get("hands") or [])]:
            if slot and slot[0] == "PLANT" and slot[1:2] == [crop]:
                events.append((step, index))
    return events if want_plants else events


def _seed_purchases(tape, crop, steps):
    out = []
    for step in range(*steps):
        for position, order in enumerate(tape[step].get("market") or []):
            if order and order[0] == "BUY_SEED" and order[1:2] == [crop]:
                out.append((step, position, int(order[2])))
    return out


def _prefix_arrays(tape, crop):
    """Per-step seed prefix curves for one crop: demand processed before supply inside a step."""
    import numpy as np
    demand = np.zeros(720, dtype=int)
    supply = np.zeros(720, dtype=int)
    for step, row in enumerate(tape):
        slots = [row.get("farmer") or []] + list(row.get("hands") or [])
        for slot in slots:
            if slot and slot[0] == "PLANT" and slot[1:2] == [crop]:
                demand[step] += 1
        for order in row.get("market") or []:
            if order and order[0] == "BUY_SEED" and order[1:2] == [crop]:
                supply[step + 1] += int(order[2])
    prefix = supply.cumsum(0) - demand.cumsum(0)
    return prefix


def build_mix(tape, meta, from_crop, to_crop, count):
    """Constraint search, not a hand-written table: choose `count` plantings of from_crop inside the
    window to relabel and `count` seed purchases to swap so neither crop's seed ledger runs below
    zero anywhere. Combinations are tried latest-events-first, which is where slack lives.
    """
    from itertools import combinations
    import numpy as np
    parent0 = base_tapes()[0]
    prefix_from = _prefix_arrays(parent0, from_crop)[:719]
    prefix_to = _prefix_arrays(parent0, to_crop)[:719]
    plants = sorted(_crop_events(tape, from_crop, True, (WINDOW_START, WINDOW_END + 1)), reverse=True)
    buys = sorted(_seed_purchases(tape, from_crop, (WINDOW_START, WINDOW_END + 1)), reverse=True)
    for plant_set in combinations(plants, count):
        psteps = [p[0] for p in plant_set]
        dfrom = np.zeros(720, dtype=int)
        dto = np.zeros(720, dtype=int)
        for step in psteps:  # removed from_crop demand raises prefix from that step; added demand lowers it
            dfrom[step:] += 1
            dto[step:] -= 1
        for buy_set in combinations(buys, count):
            d2from = dfrom.copy()
            d2to = dto.copy()
            for step, _position, _qty in buy_set:
                d2from[step + 1:] -= 1  # one fewer from_crop seed bought, from the step after
                d2to[step + 1:] += 1
            if (prefix_from + d2from[:719]).min() < 0 or (prefix_to + d2to[:719]).min() < 0:
                continue
            # apply to the live tape
            for step, position, qty in reversed(sorted(buy_set, key=lambda b: (b[0], b[1]))):
                orders = tape[step]["market"]
                rest = int(orders[position][2]) - 1
                replacement = ([["BUY_SEED", from_crop, rest]] if rest > 0 else []) + [["BUY_SEED", to_crop, 1]]
                orders[position:position + 1] = replacement
                _touch(meta, step)
            for step, index in plant_set:
                row = tape[step]
                target = row["farmer"] if index == 0 else row["hands"][index - 1]
                if not (target and target[0] == "PLANT" and target[1] == from_crop):
                    return False
                if index == 0:
                    row["farmer"] = ["PLANT", to_crop]
                else:
                    row["hands"][index - 1] = ["PLANT", to_crop]
                _touch(meta, step)
            return True
    return False


def arm_mix_to_wheat(tape, meta):
    return build_mix(tape, meta, "STRAWBERRY", "WHEAT", 4)


def arm_mix_to_straw(tape, meta):
    return build_mix(tape, meta, "WHEAT", "STRAWBERRY", 4)


def arm_mix_split(tape, meta):
    return build_mix(tape, meta, "STRAWBERRY", "WHEAT", 2) and build_mix(tape, meta, "WHEAT", "STRAWBERRY", 2)


def _hire_cut(tape, meta, step, keep):
    def cut(orders):
        hires = [o for o in orders if o and o[0] == "HIRE"]
        keep_hires = hires[:keep]
        rest = [o for o in orders if not (o and o[0] == "HIRE")]
        return keep_hires + rest
    market_edit(tape, meta, step, cut)
    day = step // 24
    rebuild_hands(tape, meta, step, DAY_STARTS[day + 1] - 1)
    return True


def arm_crew_minus1_d6(tape, meta):
    return _hire_cut(tape, meta, 144, 6)


def arm_crew_minus1_d8(tape, meta):
    return _hire_cut(tape, meta, 192, 7)


def compose(*arms):
    def apply(tape, meta):
        changed = False
        for arm in arms:
            changed |= arm(tape, meta)
        return changed
    return apply


ARMS = {
    "control": (arm_noop, "neutral"),
    "land+1d": (compose(_land_arm(174)), "rng-breaking"),
    "land+2d": (compose(_land_arm(198)), "rng-breaking"),
    "land+3d": (compose(_land_arm(222)), "rng-breaking"),
    "land-out": (arm_land_out, "rng-breaking"),
    "herd-all-cow": (arm_herd_all_cow, "neutral"),
    "herd-all-sheep": (arm_herd_all_sheep, "neutral"),
    "herd-minus1": (arm_herd_minus1, "neutral"),
    "wheat-up": (arm_wheat_up, "neutral"),
    "wheat-down": (arm_wheat_down, "neutral"),
    "wheat-sell-out": (arm_wheat_sell_out, "neutral"),
    "wheat-hold": (arm_wheat_hold, "neutral"),
    "mix-to-wheat": (arm_mix_to_wheat, "neutral"),
    "mix-to-straw": (arm_mix_to_straw, "neutral"),
    "mix-split": (arm_mix_split, "neutral"),
    "crew-minus1-d6": (arm_crew_minus1_d6, "neutral"),
    "crew-minus1-d8": (arm_crew_minus1_d8, "neutral"),
    "joint-land2d-herdcow": (compose(_land_arm(198), arm_herd_all_cow), "rng-breaking"),
    "joint-land1d-wheatdown": (compose(_land_arm(174), arm_wheat_down), "rng-breaking"),
    "joint-herdcow-wheatup": (compose(arm_herd_all_cow, arm_wheat_up), "neutral"),
    "joint-crewminus-mixwheat": (compose(arm_crew_minus1_d6, arm_mix_to_wheat), "neutral"),
    "joint-landout-crewminus8": (compose(arm_land_out, arm_crew_minus1_d8), "rng-breaking"),
    "joint-sellout-mixwheat": (compose(arm_wheat_sell_out, arm_mix_to_wheat), "neutral"),
}


def build_variant_tapes(name):
    """The full 13-tape package with only tape 0 (and the declared follow-through rows) edited."""
    apply, _rng = ARMS[name]
    tapes = base_tapes()
    meta = {"steps": set()}
    tapes[0] = copy.deepcopy(tapes[0])
    applied = apply(tapes[0], meta)
    return tapes, sorted(meta["steps"]), applied


RNG_NEUTRAL = {name for name, (_apply, rng) in ARMS.items() if rng == "neutral"}


# --------------------------------------------------------------------------
# fail-closed validator


def validate_variant(name, parent, variant, window=None):
    """Every check is independent and adds a problem string on failure; empty list means accept.

    window=None is the named-beam contract (tape-0 rows 144..239 plus the declared placement
    follow-through). A pair (lo, hi) opens a plain editable band with no follow-through scope,
    used by the second-window jitter probe.
    """
    problems = []
    if window is not None:
        allowed_steps = set(range(window[0], window[1] + 1))
        follow_through = None
    else:
        allowed_steps = set(range(WINDOW_START, WINDOW_END + 1)) | set(range(FOLLOW_START, FOLLOW_END + 1))
        follow_through = (FOLLOW_START, FOLLOW_END)
    if len(variant) != len(parent) or any(len(a) != len(b) or len(a) != 719 for a, b in zip(variant, parent)):
        return ["shape: not 13 tapes of 719 steps"]
    for index, (tape_p, tape_v) in enumerate(zip(parent, variant)):
        if index == 0:
            continue
        if tape_p != tape_v:
            problems.append("tape %d changed but only tape 0 may change" % index)
    changed_steps = [step for step in range(719) if variant[0][step] != parent[0][step]]
    allowed = allowed_steps
    stray = [step for step in changed_steps if step not in allowed]
    if stray:
        problems.append("rows outside the declared window changed: %s" % stray[:6])
    for step in range(*(follow_through or (0, 0))):
        row_p, row_v = parent[0][step], variant[0][step]
        if row_p == row_v:
            continue
        if row_p.get("farmer") != row_v.get("farmer") or row_p.get("market") != row_v.get("market"):
            problems.append("step %d: follow-through rows may only change a PLACE species argument" % step)
            continue
        hands_p, hands_v = row_p.get("hands") or [], row_v.get("hands") or []
        if len(hands_p) != len(hands_v):
            problems.append("step %d: follow-through hands length changed" % step)
            continue
        for a, b in zip(hands_p, hands_v):
            if a == b:
                continue
            if b == ["PASS"] and a and a[0] == "PLACE" and a[1:2] == ["SHEEP"]:
                continue  # herd-minus1 drops one placement row outright
            if not (len(a) >= 2 and len(b) >= 2 and a[0] == b[0] == "PLACE"
                    and a[1] in FOLLOW_KINDS and b[1] in FOLLOW_KINDS):
                problems.append("step %d: illegal follow-through change %s -> %s" % (step, a, b))
    # hands-length == crew for all 719 rows of tape 0
    for step in range(719):
        hands = variant[0][step].get("hands") or []
        crew = crew_of(variant[0], step)
        if len(hands) != crew:
            problems.append("step %d: hands length %d != crew %d" % (step, len(hands), crew))
    # seed ledgers are absolute: no crop may ever promise more plantings than it bought,
    # counting every unit row including ones the entry point would silently drop.
    for crop in ("WHEAT", "STRAWBERRY", "CARROT", "TOMATO", "MELON"):
        prefix_p = _prefix_arrays(parent[0], crop)[:719]
        if int(prefix_p.min()) < 0:
            problems.append("parent calibration: %s prefix already negative; refusing to judge" % crop)
            continue
        prefix_v = _prefix_arrays(variant[0], crop)[:719]
        low = int(prefix_v.min())
        if low < 0:
            step_v = int(prefix_v.argmin())
            problems.append("step %d: %s seed ledger goes negative (%d)" % (step_v, crop, low))
    # market order slots, after the entry point's early-sale append (next step's non-wheat/fert SELL kinds)
    # The shipped tape already runs 11-12 orders on many day10-27 rows and lets the entry truncate
    # them, so an absolute cap would be wrong: only flag a row the arm made longer than the parent's.
    products = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")
    for step in range((window or (144, 239))[0], (window or (144, 239))[1]):
        orders = variant[0][step].get("market") or []
        parent_orders = parent[0][step].get("market") or []
        if len(orders) <= len(parent_orders):
            continue
        kinds = {order[1] for order in orders if order and order[0] == "SELL" and len(order) > 1}
        extra = 0
        if step + 1 < 719:
            for order in variant[0][step + 1].get("market") or []:
                if (order and order[0] == "SELL" and len(order) > 1 and order[1] in products
                        and order[1] not in ("WHEAT", "FERTILIZER") and order[1] not in kinds):
                    extra += 1
                    kinds.add(order[1])
        if len(orders) + extra > 10:
            problems.append("step %d: %d orders would exceed the ten-slot cap after the early-sale append"
                            % (step, len(orders) + extra))
    # land: never earlier than the parent, never doubled
    buys = [step for step in range((window or (144, 239))[0], (window or (144, 239))[1] + 1)
            for order in variant[0][step].get("market") or [] if order and order[0] == "BUY_LAND"]
    if len(buys) > 1:
        problems.append("more than one BUY_LAND inside the window: %s" % buys)
    if buys and window is None and buys[0] < 150:
        problems.append("BUY_LAND moved earlier than the parent, where cash cannot cover it")
    return problems


def arm_rng_class(name):
    return ARMS[name][1]


def write_package(name, folder, window=None):
    """One candidate package: mutated actions.json + verbatim entry point and license."""
    tapes, changed, applied = build_variant_tapes(name)
    problems = validate_variant(name, base_tapes(), tapes, window=window)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
        json.dump(tapes, handle, separators=(",", ":"))
    for source in (ENTRY_POINT, LICENSE_FILE):
        with open(source, "rb") as reader, open(os.path.join(folder, os.path.basename(source)), "wb") as writer:
            writer.write(reader.read())
    return {"arm": name, "applied": applied, "changed_steps": len(changed), "problems": problems}


def self_test():
    """Five hard-failure fixtures must each be caught; the real arms must each pass validation."""
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    parent = base_tapes()

    def mutate(step, fn):
        tapes = copy.deepcopy(parent)
        fn(tapes[0][step])
        return tapes

    bad_hands = mutate(150, lambda row: row.__setitem__("hands", list(row.get("hands") or [])[:6]))
    record("a hands array whose length disagrees with the day's hire ledger is refused",
           any("hands length" in problem for problem in validate_variant("x", parent, bad_hands)))
    bad_seed = mutate(159, lambda row: row.__setitem__("market", []))
    record("a wheat seed purchase dropped without a matching planting change is refused",
           any("seed ledger goes negative" in problem for problem in validate_variant("x", parent, bad_seed)))
    bad_land = mutate(144, lambda row: row.__setitem__("market", [["BUY_LAND"]] + (row.get("market") or [])))
    record("a BUY_LAND earlier than the parent (where cash cannot cover it) is refused",
           any("BUY_LAND moved earlier" in problem or "hands length" in problem
               for problem in validate_variant("x", parent, bad_land)))
    bad_orders = mutate(150, lambda row: row.__setitem__("market", [["SELL", "WOOL", 1]] * 11))
    record("an eleven-order step is refused",
           any("ten-slot cap" in problem for problem in validate_variant("x", parent, bad_orders)))
    bad_follow = mutate(250, lambda row: row["hands"].__setitem__(0, ["PLACE", "MELON", 3]))
    record("a follow-through row changed beyond its declared PLACE-species scope is refused",
           any("follow-through" in problem for problem in validate_variant("x", parent, bad_follow)))
    for name in ARMS:
        tapes, _changed, _applied = build_variant_tapes(name)
        problems = validate_variant(name, parent, tapes)
        record("arm %s validates clean" % name, not problems)
        record("arm %s actually changes the tape" % name, bool(_applied) if name != "control" else True)
        if problems:
            print("  %s problems: %s" % (name, problems[:4]))
    failed = [label for label, ok in checks if not ok]
    print(json.dumps({"checks": len(checks), "failed": failed}, ensure_ascii=False, indent=1))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(self_test())
