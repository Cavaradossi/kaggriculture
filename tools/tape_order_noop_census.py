"""Stage D census for CARD-TAPE-ORDER-REPAIR-20260919: where do unit orders go nowhere?

A tape chassis submits orders that were recorded against a different actual state. When an order's
target no longer matches, the engine's unit dispatcher returns without doing anything
(kaggriculture.py:312-313, "Invalid / illegal actions are silent no-ops") and that labour step is
lost with no error. The existing instrument counts that but stops at shed-side orders, so this
census measures, per verb and per cause, how many submitted unit orders change nothing an agent can
observe, on three chassis: our shipped production tape, the isolated V46 capture and the frozen
repaired Pipe7 capture.

Definitions, all computable from what an agent sees:
- the unit order list is ``action["farmer"]`` followed by ``action["hands"]``, and hand index i
  addresses ``farm["hands"][i]``; an order at an index past the hired count is discarded
  (``_farmer_position`` returns None at kaggriculture.py:278-282);
- an order is *applied* when, between this step and the next, at least one of these changed for its
  own unit: its position, the tile it stands on, a flag on that tile, its own knapsack, or the shed;
- an order is *no-op* when none of them changed, with one cause code read from the pre-step state;
- an order is *ambiguous* when another unit submitted the same verb from the same tile in the same
  step, so a change cannot be attributed to one of them.

Steps whose transition crosses the day boundary are not classified: in that one transition the
engine drops every knapsack into the shed, dismisses the hands, clears the daily flags and mutates
maturing plants, so a before-and-after comparison would attribute those effects to orders.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

MOVEMENT_OPS = {"NORTH", "SOUTH", "EAST", "WEST", "UP", "DOWN", "LEFT", "RIGHT"}
SHED_CAPACITY = 100
DAILY_FLAG_BY_OP = {"WATER": "watered_today", "FEED": "fed_today", "CARE": "cared_today"}
SHED_OPS = {"PICKUP", "DROP", "PLACE"}
TURNS_PER_DAY = 24


def source_hash(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read().replace(b"\r\n", b"\n")).hexdigest()


def require_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s: %s" % (label, path))
    actual = source_hash(path)
    if expected and actual != expected:
        raise SystemExit("%s identity mismatch: %s sha256=%s registered=%s"
                         % (label, path, actual, expected))
    return actual


def tile_at(farm, position):
    if not position:
        return None
    x, y = position
    rows = farm.get("tiles") or []
    if not (0 <= y < len(rows) and 0 <= x < len(rows[y])):
        return "OUT_OF_RANGE"
    return rows[y][x]


def unit_positions(farm):
    positions = [list(farm.get("farmer") or [])]
    positions.extend(list(hand or []) for hand in (farm.get("hands") or []))
    return positions


def knapsack_totals(private):
    totals = []
    for inventory in (private.get("inventories") or []):
        totals.append(sum(int(value or 0) for value in inventory.values()))
    return totals


def shed_state(private):
    shed = private.get("shed") or {}
    total = sum(int(value or 0) for value in shed.values())
    products = {key: int(value or 0) for key, value in shed.items()}
    return total, products


class EpisodeCensus:
    """Accumulates per-order outcomes for one chassis over one episode."""

    def __init__(self, seat):
        self.seat = seat
        self.orders = Counter()
        self.applied = Counter()
        self.noop_cause = Counter()
        self.ambiguous = Counter()
        self.steps_classified = 0
        self.steps_skipped_boundary = 0
        self.destroyed_products = Counter()
        self.destroyed_units = 0
        self.drop_orders = 0
        self.shed_clamp_events = 0
        self.steps_shed_full_with_drop = 0
        self.feed_successes = 0
        self.end_of_day_clamp_steps = 0
        self.end_of_day_destroyed_units = 0
        self.end_of_day_destroyed_products = Counter()
        self.value_of_noop_at_quote = 0.0
        self.quotes_seen = defaultdict(list)
        self.final_cash = None
        self.opponent_cash = None

    def add(self, op, outcome, cause=None):
        self.orders[op] += 1
        if outcome == "applied":
            self.applied[op] += 1
        elif outcome == "no_op":
            self.noop_cause["%s:%s" % (op, cause or "unknown")] += 1
        elif outcome == "ambiguous":
            self.ambiguous[op] += 1

    def as_dict(self):
        noop_total = sum(self.noop_cause.values())
        classified = sum(self.orders.values()) - self.orders.get("PASS", 0)
        return {"orders_by_op": dict(self.orders),
                "applied_by_op": dict(self.applied),
                "noop_by_op_and_cause": dict(self.noop_cause),
                "ambiguous_by_op": dict(self.ambiguous),
                "noop_total": noop_total,
                "noop_rate_of_classified_orders": round(noop_total / classified, 4) if classified else 0.0,
                "steps_classified": self.steps_classified,
                "steps_skipped_boundary": self.steps_skipped_boundary,
                "destroyed_products": dict(self.destroyed_products),
                "destroyed_units": self.destroyed_units,
                "drop_orders": self.drop_orders,
                "shed_clamp_events": self.shed_clamp_events,
                "end_of_day_clamp_steps": self.end_of_day_clamp_steps,
                "end_of_day_destroyed_units": self.end_of_day_destroyed_units,
                "end_of_day_destroyed_products": dict(self.end_of_day_destroyed_products),
                "steps_shed_full_with_drop": self.steps_shed_full_with_drop,
                "final_cash": self.final_cash,
                "opponent_cash": self.opponent_cash}


def cause_for(op, pre_tile):
    """One cause code for a non-firing order, from the pre-step state only."""
    if op in MOVEMENT_OPS:
        return "blocked_or_out_of_range_move"
    if op in DAILY_FLAG_BY_OP:
        flag = DAILY_FLAG_BY_OP[op]
        if not isinstance(pre_tile, dict):
            return "target_not_a_crop_or_animal"
        if pre_tile.get(flag):
            return "already_done_today"
        if op == "FEED":
            return "no_wheat_in_knapsack"
        return "tile_refused_%s" % op.lower()
    if op == "HARVEST":
        if not isinstance(pre_tile, dict):
            return "target_not_harvestable"
        if int(pre_tile.get("yield_units", 0) or 0) <= 0:
            return "no_yield_ready"
        return "below_first_yield_age"
    if op == "DIG":
        if pre_tile is None:
            return "tile_already_clear"
        if isinstance(pre_tile, dict) and "animal" in pre_tile:
            return "tile_holds_animal"
        return "tile_not_diggable"
    if op == "PLANT":
        if pre_tile is not None and pre_tile != "LOCKED":
            return "tile_not_empty"
        return "no_seeds_or_locked_tile"
    if op in SHED_OPS:
        return "shed_side_refused"
    return "unknown_op"


class NoopCensusAgent:
    """Wraps a chassis and scores its own submitted unit orders against the next observation."""

    def __init__(self, inner, seat):
        self.inner = inner
        self.census = EpisodeCensus(seat)
        self.pending = None
        self.seat = seat

    def __call__(self, observation, configuration=None):
        step = int(observation.get("step", 0) or 0)
        if self.pending is not None:
            previous_step, action, snapshot = self.pending
            if step == previous_step + 1:
                self._score(previous_step, action, snapshot, observation)
            self.pending = None
        action = self.inner(observation, configuration)
        self.pending = (step, action, self._snapshot(observation))
        return action

    def _snapshot(self, observation):
        farm = (observation.get("farms") or [{}])[self.seat]
        private = observation.get("private") or {}
        return {"step": int(observation.get("step", 0) or 0),
                "day": int(observation.get("day", 0) or 0),
                "positions": unit_positions(farm),
                "tiles": [tile_at(farm, pos) for pos in unit_positions(farm)],
                "n_units": 1 + len(farm.get("hands") or []),
                "knapsacks": private.get("inventories") or [],
                "shed_total": shed_state(private)[0],
                "shed_products": shed_state(private)[1],
                "prices": (observation.get("market") or {}).get("prices") or {}}

    def _score(self, step, action, pre, post_observation):
        if step % TURNS_PER_DAY == TURNS_PER_DAY - 1:
            # The day-boundary transition is not classified for order outcomes, but its shed clamp
            # is still computable from the pre-step state: every knapsack is dropped into the shed
            # and anything past the room is deleted (kaggriculture.py:843-857, 351-355).
            carried = sum(_total(pre["knapsacks"], index)
                          for index in range(len(pre["knapsacks"])))
            room = max(0, SHED_CAPACITY - pre["shed_total"])
            if carried > room:
                self.census.end_of_day_clamp_steps += 1
                self.census.end_of_day_destroyed_units += carried - room
                for inventory in pre["knapsacks"]:
                    for item, amount in (inventory or {}).items():
                        share = int(amount or 0) * (carried - room) // max(1, carried)
                        if share > 0:
                            self.census.end_of_day_destroyed_products[item] += share
                            self.census.value_of_noop_at_quote += share * int(
                                pre["prices"].get(item, 0) or 0)
            self.census.steps_skipped_boundary += 1
            return
        post_farm = (post_observation.get("farms") or [{}])[self.seat]
        post_private = post_observation.get("private") or {}
        post_positions = unit_positions(post_farm)
        post_tiles = [tile_at(post_farm, pos) for pos in post_positions]
        post_knapsacks = post_private.get("inventories") or []
        post_shed_total, post_shed_products = shed_state(post_private)
        shed_room_used = post_shed_total - pre["shed_total"]
        if shed_room_used < 0:
            self.census.steps_skipped_boundary += 1
            return
        self._account_shed_losses(action, pre, shed_room_used)

        orders = []
        farmer_order = action.get("farmer") if isinstance(action, dict) else None
        if isinstance(farmer_order, list) and farmer_order:
            orders.append((0, farmer_order))
        hands = action.get("hands") if isinstance(action, dict) else []
        if isinstance(hands, list):
            for index, hand_order in enumerate(hands):
                if isinstance(hand_order, list) and hand_order:
                    orders.append((index + 1, hand_order))

        same_tile_same_verb = Counter()
        for index, order in orders:
            if index < len(pre["tiles"]):
                same_tile_same_verb[(order[0], _key_of(pre["tiles"][index] if index < len(pre["tiles"]) else None),
                                    _position_key(pre["positions"][index]))] += 1

        for index, order in orders:
            op = order[0]
            if op == "PASS":
                self.census.orders["PASS"] += 1
                continue
            if index >= pre["n_units"]:
                self.census.add(op, "no_op", "order_for_unhired_unit")
                continue
            pre_tile = _plain(pre["tiles"][index] if index < len(pre["tiles"]) else None)
            post_tile = _plain(post_tiles[index] if index < len(post_tiles) else None)
            pre_position = pre["positions"][index] if index < len(pre["positions"]) else []
            post_position = post_positions[index] if index < len(post_positions) else []
            changed = (post_position != pre_position or post_tile != pre_tile
                       or _total(post_knapsacks, index) != _total(pre["knapsacks"], index)
                       or shed_room_used != 0)
            if not changed:
                self.census.add(op, "no_op", cause_for(op, pre_tile))
                continue
            duplicate = same_tile_same_verb[(op, _key_of(pre_tile),
                                             _position_key(pre_position))] > 1
            flag_mismatch = op in DAILY_FLAG_BY_OP and not _flag_set(op, pre_tile, post_tile)
            if duplicate or flag_mismatch:
                self.census.add(op, "ambiguous")
                continue
            self.census.add(op, "applied")
        self.census.steps_classified += 1


    def _account_shed_losses(self, action, pre, shed_room_used):
        """Exact shed-clamp loss: only a DROP order can destroy carried units.

        The engine drops the whole knapsack and deletes each item regardless of how much the shed
        accepted (kaggriculture.py:343-356), so on a DROP step the destroyed amount is what the
        knapsack held minus the room the shed had. Measuring it from the pre-step state avoids the
        confound that FEED also removes wheat from a knapsack for legitimate reasons.
        """
        room = max(0, self.shed_capacity(pre) - pre["shed_total"])
        for index, order in _unit_orders(action):
            if order[0] != "DROP":
                continue
            if index >= len(pre["knapsacks"]):
                continue
            carried = _total(pre["knapsacks"], index)
            self.census.drop_orders += 1
            if carried <= room:
                room -= carried
                continue
            destroyed = carried - room
            room = 0
            self.census.shed_clamp_events += 1
            self.census.destroyed_units += destroyed
            for item, amount in (pre["knapsacks"][index] or {}).items():
                share = int(amount or 0) * destroyed // max(1, carried)
                if share > 0:
                    self.census.destroyed_products[item] += share
                    self.census.value_of_noop_at_quote += share * int(
                        pre["prices"].get(item, 0) or 0)
            if pre["shed_total"] >= self.shed_capacity(pre):
                self.census.steps_shed_full_with_drop += 1

    @staticmethod
    def shed_capacity(pre):
        return SHED_CAPACITY


def _unit_orders(action):
    farmer_order = action.get("farmer") if isinstance(action, dict) else None
    if isinstance(farmer_order, list) and farmer_order:
        yield 0, farmer_order
    hands = action.get("hands") if isinstance(action, dict) else []
    if isinstance(hands, list):
        for index, hand_order in enumerate(hands):
            if isinstance(hand_order, list) and hand_order:
                yield index + 1, hand_order


def _position_key(position):
    return tuple(position or [])


def _key_of(tile):
    """A comparable identity for a tile, since a plant dict mutates every step."""
    if tile is None or isinstance(tile, str):
        return tile
    return (tile.get("kind"), tile.get("crop"), tile.get("animal"),
            tile.get("planted_day"), tile.get("structure"), tile.get("building"))


def _plain(tile):
    if tile is None or isinstance(tile, str):
        return tile
    return {key: value for key, value in tile.items()}


def _flag_set(op, pre_tile, post_tile):
    flag = DAILY_FLAG_BY_OP.get(op)
    if not flag or not isinstance(post_tile, dict):
        return True
    return bool(post_tile.get(flag)) and not (isinstance(pre_tile, dict) and pre_tile.get(flag))


def _total(knapsacks, index):
    if index >= len(knapsacks):
        return 0
    return sum(int(value or 0) for value in (knapsacks[index] or {}).values())


def _items_lost(pre_knapsacks, post_knapsacks):
    lost = Counter()
    for index in range(max(len(pre_knapsacks), len(post_knapsacks))):
        pre_item = pre_knapsacks[index] if index < len(pre_knapsacks) else {}
        post_item = post_knapsacks[index] if index < len(post_knapsacks) else {}
        for item, amount in (pre_item or {}).items():
            remaining = int((post_item or {}).get(item, 0) or 0)
            if int(amount or 0) > remaining:
                lost[item] += int(amount) - remaining
    return lost


def run_census(job):
    label, path, expected_sha, examiner_label, examiner_path, seed, seat = job
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    try:
        with (IsolatedFileAgent(path, reload_on_reset=True) as chassis,
              IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner):
            census = NoopCensusAgent(chassis, seat)
            pair = [census, examiner] if seat == 0 else [examiner, census]
            env = make("kaggriculture", configuration={"seed": int(seed)})
            env.run(pair)
        census.census.final_cash = float(env.steps[-1][seat].reward)
        census.census.opponent_cash = float(env.steps[-1][1 - seat].reward)
        result = census.census.as_dict()
        result.update({"chassis": label, "chassis_sha256": source_hash(path),
                       "examiner": examiner_label, "seed": seed, "seat": seat,
                       "statuses": [str(state.status) for state in env.steps[-1]],
                       "value_of_noop_at_quote": round(census.census.value_of_noop_at_quote, 1),
                       "status": "done"})
    except BaseException as exc:
        result = {"chassis": label, "examiner": examiner_label, "seed": seed, "seat": seat,
                  "status": "failed", "failure": repr(exc)}
    return result


def _by_op(noop_by_op_and_cause, count):
    """Per-verb totals from op:cause keys, largest first."""
    per_op = Counter()
    for key, total in noop_by_op_and_cause.items():
        per_op[key.split(":", 1)[0]] += total
    return {op: round(value / count, 2)
            for op, value in sorted(per_op.items(), key=lambda item: -item[1])}


def aggregate(rows):
    by_chassis = defaultdict(list)
    for row in rows:
        by_chassis[row["chassis"]].append(row)
    out = {}
    for label, items in by_chassis.items():
        count = len(items)
        orders = Counter()
        applied = Counter()
        noop = Counter()
        ambiguous = Counter()
        destroyed = Counter()
        destroyed_units = drop_orders = clamps = full_drops = cash = 0
        end_day_units = end_day_steps = 0
        end_day_products = Counter()
        for row in items:
            orders.update(row["orders_by_op"])
            applied.update(row["applied_by_op"])
            noop.update(row["noop_by_op_and_cause"])
            ambiguous.update(row.get("ambiguous_by_op") or {})
            destroyed.update(row["destroyed_products"])
            destroyed_units += row["destroyed_units"]
            drop_orders += row["drop_orders"]
            clamps += row["shed_clamp_events"]
            end_day_units += row["end_of_day_destroyed_units"]
            end_day_steps += row["end_of_day_clamp_steps"]
            end_day_products.update(row["end_of_day_destroyed_products"])
            full_drops += row["steps_shed_full_with_drop"]
            cash += row["final_cash"] or 0.0
        submitted = sum(orders.values()) - orders.get("PASS", 0)
        out[label] = {
            "episodes": count,
            "submitted_unit_orders_per_episode": round(submitted / count, 1),
            "applied_per_episode": round(sum(applied.values()) / count, 1),
            "ambiguous_per_episode": round(sum(ambiguous.values()) / count, 1),
            "noop_total_per_episode": round(sum(noop.values()) / count, 2),
            "noop_rate": round(sum(noop.values()) / submitted, 4) if submitted else 0.0,
            "destroyed_units_per_episode": round(destroyed_units / count, 2),
            "drop_orders_per_episode": round(drop_orders / count, 1),
            "shed_clamp_events_per_episode": round(clamps / count, 2),
            "steps_shed_full_with_drop_per_episode": round(full_drops / count, 2),
            "final_cash_mean": round(cash / count, 1),
            "end_of_day_clamp_steps_per_episode": round(end_day_steps / count, 2),
            "end_of_day_destroyed_units_per_episode": round(end_day_units / count, 2),
            "end_of_day_destroyed_by_product": dict(end_day_products),
            "destroyed_by_product": dict(destroyed),
            "destroyed_value_at_quote_per_episode": round(
                sum(row["value_of_noop_at_quote"] for row in items) / count, 1),
            "noop_by_op": _by_op(noop, count),
            "noop_by_op_and_cause_per_episode": {key: round(value / count, 2)
                                                 for key, value in sorted(
                                                     noop.items(), key=lambda kv: -kv[1])},
        }
    return out


def apply_selection_rule(census_by_chassis, production_label):
    """The rule frozen in the preregistration, applied mechanically."""
    reference = [label for label in census_by_chassis if label != production_label]
    candidates = []
    production = census_by_chassis[production_label]
    for key, per_episode in production["noop_by_op_and_cause_per_episode"].items():
        ratios = []
        for other in reference:
            base = census_by_chassis[other]["noop_by_op_and_cause_per_episode"].get(key, 0)
            ratios.append(per_episode / base if base else float("inf"))
        if per_episode >= 1.0 and min(ratios) >= 5.0:
            candidates.append({"class": key, "production_per_episode": per_episode,
                               "reference_min_per_episode": min(
                                   census_by_chassis[o]["noop_by_op_and_cause_per_episode"].get(key, 0)
                                   for o in reference)})
    candidates.sort(key=lambda item: -item["production_per_episode"])
    return candidates


def self_test():
    """The classifier must be right before its output is allowed to aim a candidate."""
    failures = []

    def check(name, condition):
        if not condition:
            failures.append(name)

    farm = {"farmer": [1, 1], "hands": [[2, 2]], "tiles": [[None] * 3 for _ in range(3)]}
    farm["tiles"][1][1] = {"kind": "PLANT", "watered_today": False, "yield_units": 0}
    private = {"inventories": [{}, {"WHEAT": 3}], "shed": {"WHEAT": 5}}
    observation = {"step": 10, "day": 0, "farms": [farm, {}], "private": private,
                   "market": {"prices": {"WHEAT": 40}}}
    agent = NoopCensusAgent(lambda obs, cfg=None: {"farmer": ["WATER"], "hands": [["PASS"]]}, 0)
    first = dict(observation)
    agent(first, None)
    after = json.loads(json.dumps(first))
    after["step"] = 11
    after["farms"][0]["tiles"][1][1]["watered_today"] = True
    agent(after, None)
    report = agent.census.as_dict()
    check("water_applied_counts_once", report["applied_by_op"].get("WATER") == 1)
    check("pass_is_not_an_order", report["noop_total"] == 0)

    agent = NoopCensusAgent(lambda obs, cfg=None: {"farmer": ["WATER"], "hands": [["WATER"]]}, 0)
    stagnant = json.loads(json.dumps(first))
    agent(stagnant, None)
    after = json.loads(json.dumps(stagnant))
    after["step"] = 11
    agent(after, None)
    report = agent.census.as_dict()
    check("both_water_orders_scored", report["orders_by_op"].get("WATER") == 2)
    check("nothing_changed_is_noop", report["noop_total"] == 2)
    check("cause_follows_each_unit_target",
          set(report["noop_by_op_and_cause"]) == {"WATER:tile_refused_water",
                                                  "WATER:target_not_a_crop_or_animal"})

    agent = NoopCensusAgent(lambda obs, cfg=None: {"farmer": ["DIG"], "hands": [["DIG"]]}, 0)
    with_two_hands = json.loads(json.dumps(first))
    with_two_hands["farms"][0]["hands"] = []
    agent(with_two_hands, None)
    after = json.loads(json.dumps(with_two_hands))
    after["step"] = 11
    agent(after, None)
    report = agent.census.as_dict()
    check("unhired_unit_order_is_a_noop",
          report["noop_by_op_and_cause"].get("DIG:order_for_unhired_unit") == 1)

    agent = NoopCensusAgent(lambda obs, cfg=None: {"farmer": ["DROP"], "hands": [["PASS"]]}, 0)
    dropping = json.loads(json.dumps(first))
    dropping["farms"][0]["farmer"] = [0, 1]
    dropping["private"]["inventories"] = [{"WHEAT": 9}, {}]
    dropping["private"]["shed"] = {"WHEAT": 98}
    agent(dropping, None)
    after = json.loads(json.dumps(dropping))
    after["step"] = 11
    after["private"]["shed"] = {"WHEAT": 100}
    after["private"]["inventories"] = [{}, {}]
    agent(after, None)
    report = agent.census.as_dict()
    check("destroyed_units_are_counted_exactly", report["destroyed_products"].get("WHEAT") == 7)
    check("clamp_is_counted_once", report["shed_clamp_events"] == 1
          and report["drop_orders"] == 1)
    check("destroyed_value_uses_the_quote_at_that_step",
          round(agent.census.value_of_noop_at_quote, 1) == 280)

    agent = NoopCensusAgent(lambda obs, cfg=None: {"farmer": ["WATER"], "hands": []}, 0)
    boundary = json.loads(json.dumps(first))
    boundary["step"] = 23
    agent(boundary, None)
    after = json.loads(json.dumps(boundary))
    after["step"] = 24
    agent(after, None)
    check("day_boundary_step_is_not_classified",
          agent.census.steps_skipped_boundary == 1 and agent.census.steps_classified == 0)

    print(json.dumps({"self_test_failures": failures}, indent=1))
    return 1 if failures else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--chassis", action="append", default=[],
                        help="label=path=expected-sha256, repeatable; first label is production")
    parser.add_argument("--examiner", action="append", default=[])
    parser.add_argument("--seeds")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--out")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()

    chassis = []
    for spec in arguments.chassis:
        label, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        require_hash(absolute, expected, label)
        chassis.append((label, absolute, expected))
    examiners = []
    for spec in arguments.examiner:
        label, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        require_hash(absolute, expected, label)
        examiners.append((label, absolute))
    low, high = (int(value) for value in (arguments.seeds or "0-0").split("-"))

    jobs = [(label, path, sha, examiner_label, examiner_path, seed, seat)
            for label, path, sha in chassis
            for examiner_label, examiner_path in examiners
            for seed in range(low, high + 1)
            for seat in (0, 1)]
    started = time.perf_counter()
    if arguments.workers <= 1:
        rows = [row for job in jobs for row in [run_census(job)]]
    else:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=arguments.workers,
                                 mp_context=mp.get_context("spawn")) as pool:
            rows = list(pool.map(run_census, jobs))
    elapsed = time.perf_counter() - started

    good = [row for row in rows if row["status"] == "done"]
    production_label = chassis[0][0]
    by_chassis = aggregate(good)
    payload = {
        "schema_version": 1, "kind": "tape_order_noop_census_stage_D",
        "card": "CARD-TAPE-ORDER-REPAIR-20260919",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "classification_rules": "see the module docstring",
        "chassis": [{"label": label, "path": path, "source_sha256": sha}
                    for label, path, sha in chassis],
        "examiners": [{"label": label, "path": path, "source_sha256": source_hash(path)}
                      for label, path in examiners],
        "seeds": [low, high], "episodes_expected": len(jobs), "episodes_done": len(good),
        "failed_episodes": [row for row in rows if row["status"] != "done"],
        "wall_seconds": elapsed,
        "by_chassis": by_chassis,
        "selection_rule_candidates": apply_selection_rule(by_chassis, production_label)
        if by_chassis else [],
        "episodes": good,
    }
    if arguments.out:
        os.makedirs(arguments.out, exist_ok=True)
        destination = os.path.join(arguments.out, "stage_D_census.json")
        with open(destination, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=1)
        print("wrote", destination)
    print(json.dumps({"episodes_done": len(good), "wall_seconds": round(elapsed, 1),
                      "by_chassis": {k: {kk: vv for kk, vv in v.items()
                                         if kk != "noop_by_op_and_cause_per_episode"}
                                     for k, v in by_chassis.items()},
                      "selected_class_candidates": payload["selection_rule_candidates"]},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
