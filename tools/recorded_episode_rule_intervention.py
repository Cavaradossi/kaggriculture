#!/usr/bin/env python3
"""Change ONE rule on ONE seat inside a recorded public episode and read the coin difference.

`tools/recorded_episode_ledger.py` proved that a recorded episode replays inside the pinned
engine to the coin for both seats (169 of 169 for submission 56445007, with a corrupted-row
control that gets caught). That makes a single-world counterfactual available: replay the
recording, edit one decision of one seat, leave the recorded opponent stream untouched, and
the difference in end cash is the causal effect of that decision in that world. No price
model, no fill model, no simulator -- the interpreter does the accounting.

The limit is stated once and applies to every number this tool prints: the recorded opponent
keeps playing its own tape after the first divergent step, so it is off-policy. These are
attribution and ceiling numbers. They are not win rates and they cannot promote a candidate;
promotion still goes through the frozen-band paired gate against a live opponent.

What an arm may touch:
  * a market-list arm appends or deletes entries in the seat's own `market` list;
  * a field arm replaces a step the recording spent as PASS with the verb the tile under
    that same actor accepts. No movement command is added, removed, or reordered, so the
    route stays exactly the recorded one and the arm costs the episode nothing but the
    action it was already spending on standing still.

Offline tooling. It reads the per-seat private bookkeeping, so nothing here is a legal
online input; a candidate built from a number in this file re-derives it from the
observation an online agent is actually given.

Usage:
  python tools/recorded_episode_rule_intervention.py --self-proof
  python tools/recorded_episode_rule_intervention.py --from-census CENSUS.json \
      --loss-n 7 --win-n 3 --out interventions.json
  python tools/recorded_episode_rule_intervention.py --episode EP.json --arms control,harvest_on_pass
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402
# The shed adjacency rule is taken from the pinned engine itself rather than restated here, so a
# PLACE arm cannot silently do nothing because this file guessed the walkable tiles wrong.
from kaggle_environments.envs.kaggriculture.kaggriculture import _is_shed_adjacent  # noqa: E402

from tools.market_cash_recorder import recording  # noqa: E402
from tools.operator_identity import is_our_team_name  # noqa: E402
from tools.replay_agent import action_for_step  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402

PRODUCTS_SELLABLE = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER"]


# ---------------------------------------------------------------- tile reading

def tile_under(farm, position):
    """The tile an actor stands on: positions are [x, y], tiles are indexed [y][x]."""
    if not position or not isinstance(farm, dict):
        return None
    x, y = int(position[0]), int(position[1])
    rows = farm.get("tiles") or []
    if not (0 <= y < len(rows)) or not (0 <= x < len(rows[y])):
        return None
    return rows[y][x]


def harvest_ready(tile):
    """Collect whatever the tile is holding.

    On a crop tile this is destructive as well as productive: a non-ongoing crop sets its
    tile to None when it is harvested, so collecting early forfeits the units the tile would
    still have accumulated. That is why an animal-only variant exists next to this one.
    """
    if not isinstance(tile, dict) or int(tile.get("yield_units") or 0) <= 0:
        return False
    if "animal" in tile:
        return True
    return tile.get("kind") == "PLANT"


def harvest_animal_ready(tile):
    """An animal's held product caps at max_held and does not grow by waiting, so collecting
    it cannot forfeit anything. A crop tile is deliberately excluded here."""
    return (isinstance(tile, dict) and "animal" in tile
            and int(tile.get("yield_units") or 0) > 0)


def care_ready(tile):
    return isinstance(tile, dict) and "animal" in tile and not tile.get("cared_today")


def feed_ready(tile, backpack):
    return (isinstance(tile, dict) and "animal" in tile and not tile.get("fed_today")
            and int((backpack or {}).get("WHEAT") or 0) > 0)


def fertilizer_ready(tile):
    return isinstance(tile, dict) and "animal" in tile and bool(tile.get("fertilizer_available"))


def water_ready(tile):
    return isinstance(tile, dict) and tile.get("kind") == "PLANT" and not tile.get("watered_today")


# name -> (command the engine accepts, tile test). HARVEST_ANIMAL emits a plain HARVEST;
# it differs only in which tiles the rule is allowed to spend an idle step on.
VERB_TESTS = [
    ("HARVEST", ["HARVEST"], harvest_ready),
    ("HARVEST_ANIMAL", ["HARVEST"], harvest_animal_ready),
    ("CARE", ["CARE"], care_ready),
    ("FEED", ["FEED"], feed_ready),
    ("COLLECT_FERTILIZER", ["COLLECT_FERTILIZER"], fertilizer_ready),
    ("WATER", ["WATER"], water_ready),
]


# ---------------------------------------------------------------- the edits

class IdlePassConverter:
    """Replace a PASS with the first verb, in arm order, the standing tile accepts.

    Counts its own conversions so a reported cash delta can be tied back to how many
    actions the rule actually fired. FEED is the only verb that consumes something the
    actor has to be carrying, so it also needs that actor's backpack.
    """

    def __init__(self, verbs):
        table = {name: (command, test) for name, command, test in VERB_TESTS}
        self.verbs = [(name, table[name][0], table[name][1]) for name in verbs]
        self.conversions = {name: 0 for name, _command, _test in self.verbs}
        self.passes_seen = 0

    def __call__(self, observation, action):
        seat = int(observation.get("player") or 0)
        farm = (observation.get("farms") or [None, None])[seat]
        private = observation.get("private") or {}
        packs = private.get("inventories") or []
        if not isinstance(farm, dict):
            return action
        positions = [farm.get("farmer")] + list(farm.get("hands") or [])

        def convert(command, actor_index):
            if not isinstance(command, list) or not command or command[0] != "PASS":
                return command
            self.passes_seen += 1
            tile = tile_under(farm, positions[actor_index] if actor_index < len(positions) else None)
            # private["inventories"] is [main_farmer, *hands], indexed by the same actor index
            # the engine hands to _farmer_inventory, so actor 0 is the farmer's own backpack.
            backpack = packs[actor_index] if actor_index < len(packs) else {}
            for name, replacement, test in self.verbs:
                accepted = test(tile, backpack) if name == "FEED" else test(tile)
                if accepted:
                    self.conversions[name] += 1
                    return list(replacement)
            return command

        edited = copy.deepcopy(action) if isinstance(action, dict) else {}
        edited["farmer"] = convert(edited.get("farmer"), 0)
        hands = edited.get("hands")
        if isinstance(hands, list):
            edited["hands"] = [convert(h, index + 1) for index, h in enumerate(hands)]
        return edited


class SellWholeShed:
    """Append one SELL per item the shed is holding, after any other edit.

    The engine truncates each seat's market list to maxMarketOrdersPerTurn, so added orders
    go after the recorded ones and the ones that do not fit are dropped; the drop is counted
    rather than hidden. The item list is scoped on purpose: an unscoped "sell everything"
    arm also empties WHEAT, and WHEAT in the shed is the feed stock the recorded PICKUP
    commands load into a backpack to feed animals, so the unscoped arm measures a collapsed
    herd rather than a selling rule.
    """

    def __init__(self, items=None, per_turn_cap=10):
        self.items = items or PRODUCTS_SELLABLE
        self.per_turn_cap = int(per_turn_cap or 10)
        self.added_orders = 0
        self.added_orders_beyond_cap = 0

    def __call__(self, observation, action):
        private = observation.get("private") or {}
        shed = private.get("shed") or {}
        edited = copy.deepcopy(action) if isinstance(action, dict) else {}
        market = edited.get("market")
        rows = list(market) if isinstance(market, list) else []
        for item in self.items:
            count = int(shed.get(item) or 0)
            if count > 0:
                if len(rows) >= self.per_turn_cap:
                    self.added_orders_beyond_cap += 1
                    continue
                rows.append(["SELL", item, count])
                self.added_orders += 1
        edited["market"] = rows
        return edited


class DropSellOrders:
    """Delete SELL orders for the named items; the known-answer half of a pair."""

    def __init__(self, items=None):
        self.items = items
        self.dropped_orders = 0

    def __call__(self, observation, action):
        edited = copy.deepcopy(action) if isinstance(action, dict) else {}
        market = edited.get("market")
        rows = list(market) if isinstance(market, list) else []
        wanted = set(self.items or PRODUCTS_SELLABLE)

        def is_targeted(row):
            return isinstance(row, list) and row and row[0] == "SELL" and (len(row) < 2 or row[1] in wanted)

        kept = [row for row in rows if not is_targeted(row)]
        self.dropped_orders += len(rows) - len(kept)
        edited["market"] = kept
        return edited


class PlaceBackpackToShed:
    """Turn an idle PASS into a PLACE that empties the carried stack into the shed.

    The engine accepts a shed drop only while the actor stands orthogonally adjacent to the
    shed, moves one unit unless the action names a count, and stops at shedCapacity, so the
    adjacency and capacity tests are imported from the pinned engine instead of being
    re-derived here: a predicate that is wrong in this direction reports a silent zero and
    would read as "the handle is worth nothing".
    """

    def __init__(self, items=None, shed_capacity=100):
        self.items = items or PRODUCTS_SELLABLE
        self.shed_capacity = int(shed_capacity or 100)
        self.conversions = {"PLACE": 0}
        self.place_orders = 0
        self.place_units = 0
        self.blocked_not_adjacent = 0
        self.blocked_no_shed_room = 0

    def __call__(self, observation, action):
        seat = int(observation.get("player") or 0)
        farm = (observation.get("farms") or [None, None])[seat]
        private = observation.get("private") or {}
        packs = private.get("inventories") or []
        shed = private.get("shed") or {}
        if not isinstance(farm, dict):
            return action
        board_size = len(farm.get("tiles") or [])
        positions = [farm.get("farmer")] + list(farm.get("hands") or [])
        room = self.shed_capacity - sum(int(count or 0) for count in shed.values())
        placed_items = set()

        def convert(command, actor_index):
            if not isinstance(command, list) or not command or command[0] != "PASS":
                return command
            position = positions[actor_index] if actor_index < len(positions) else None
            if not isinstance(position, (list, tuple)) or len(position) != 2:
                return command
            if not _is_shed_adjacent(position, board_size):
                self.blocked_not_adjacent += 1
                return command
            if room <= 0:
                self.blocked_no_shed_room += 1
                return command
            backpack = packs[actor_index] if actor_index < len(packs) else {}
            for item in self.items:
                carried = int((backpack or {}).get(item) or 0)
                if carried > 0 and item not in placed_items:
                    placed_items.add(item)
                    units = min(carried, room)
                    self.conversions["PLACE"] += 1
                    self.place_orders += 1
                    self.place_units += units
                    return ["PLACE", item, units]
            return command

        edited = copy.deepcopy(action) if isinstance(action, dict) else {}
        edited["farmer"] = convert(edited.get("farmer"), 0)
        hands = edited.get("hands")
        if isinstance(hands, list):
            edited["hands"] = [convert(h, index + 1) for index, h in enumerate(hands)]
        return edited


def build_arms(names, per_turn_cap=10):
    """Arm name -> a factory that returns a fresh edit each episode, so counters stay clean."""
    catalogue = {
        "control": lambda: None,
        "sell_shed_every_step": lambda: SellWholeShed(per_turn_cap=per_turn_cap),
        "hold_milk_back": lambda: DropSellOrders(["MILK"]),
        "hold_milk_back_then_sell_it": lambda: _then(DropSellOrders(["MILK"]),
                                                    SellWholeShed(["MILK"], per_turn_cap)),
        "no_sell": lambda: DropSellOrders(),
        "harvest_on_pass": lambda: IdlePassConverter(["HARVEST"]),
        "harvest_animals_on_pass": lambda: IdlePassConverter(["HARVEST_ANIMAL"]),
        "care_on_pass": lambda: IdlePassConverter(["CARE"]),
        "field_verb_on_pass": lambda: IdlePassConverter(
            ["HARVEST_ANIMAL", "CARE", "FEED", "COLLECT_FERTILIZER", "WATER"]),
        "place_backpack_to_shed": PlaceBackpackToShed,
    }
    return [(name, catalogue[name]) for name in names]


class _then:
    """Apply two edits in order; used only for the known-answer pair."""

    def __init__(self, first, second):
        self.first = first
        self.second = second

    def __call__(self, observation, action):
        return self.second(observation, self.first(observation, action))

    @property
    def conversions(self):
        return getattr(self.first, "conversions", {})


# ---------------------------------------------------------------- one arm, one episode

def run_arm(replay_dict, seat, edit):
    steps = replay_dict["steps"]
    configuration = dict(replay_dict.get("configuration") or {})
    seed = (replay_dict.get("info") or {}).get("seed")

    def edited_agent(observation, _configuration):
        observation = observation if isinstance(observation, dict) else {}
        recorded = action_for_step(steps, seat, observation.get("step", 0))
        return edit(observation, recorded) if edit is not None else recorded

    agents = []
    for index in (0, 1):
        if index == seat:
            agents.append(edited_agent)
        else:
            def faithful(observation, _configuration, frozen=steps, which=index):
                observation = observation if isinstance(observation, dict) else {}
                return action_for_step(frozen, which, observation.get("step", 0))
            agents.append(faithful)

    started = time.perf_counter()
    with recording() as rows:
        environment = make("kaggriculture", configuration=configuration,
                           info=({"seed": seed} if seed is not None else None))
        environment.run(agents)
    seconds = time.perf_counter() - started

    rewards = [float(state.reward or 0.0) for state in environment.steps[-1]]
    final = (environment.steps[-1][seat].observation.get("private") or {}) if len(environment.steps) > 1 else {}
    sold = {}
    for _step, row_seat, operation, item, coins, committed in rows:
        if row_seat == seat and committed and str(operation) == "SELL":
            hit = sold.setdefault(str(item), {"units": 0, "coins": 0.0})
            hit["units"] += 1
            hit["coins"] += float(coins)
    shed = {k: int(v) for k, v in (final.get("shed") or {}).items() if int(v or 0)}
    pack = {}
    for box in (final.get("inventories") or []):
        if isinstance(box, dict):
            for item, count in box.items():
                pack[item] = pack.get(item, 0) + int(count or 0)
    return {
        "rewards": rewards,
        "margin": round(rewards[seat] - rewards[1 - seat], 1),
        "sold": {item: {"units": value["units"], "coins": round(value["coins"]),
                        "coins_per_unit": round(value["coins"] / value["units"], 1)}
                 for item, value in sorted(sold.items())},
        "held_at_end": {"shed": shed, "backpack": {k: v for k, v in sorted(pack.items()) if v}},
        "held_units_at_end": sum(shed.values()) + sum(int(v or 0) for v in pack.values()),
        "seconds": round(seconds, 2),
    }


def our_seat_of(replay_dict):
    names = (replay_dict.get("info") or {}).get("TeamNames") or []
    for index, name in enumerate(names):
        if is_our_team_name(name):
            return index
    return None


def price_of_episode(replay_dict):
    """The episode's own reward pair, used to state a delta against the recording."""
    return [float(x) for x in replay_dict["rewards"]]


# ---------------------------------------------------------------- the panel

def run_episode(path, arm_names):
    replay_dict = load_episode(path)
    seat = our_seat_of(replay_dict)
    episode_id = (replay_dict.get("info") or {}).get("EpisodeId")
    if seat is None:
        print(f"episode {episode_id}: neither seat is ours, skipped")
        return []
    cap = int((replay_dict.get("configuration") or {}).get("maxMarketOrdersPerTurn") or 10)
    arms = build_arms(arm_names, cap)
    recorded = price_of_episode(replay_dict)
    results = []
    control = None
    for name, factory in arms:
        edit = factory()
        result = run_arm(replay_dict, seat, edit)
        row = {
            "episode": str(path),
            "episode_id": episode_id,
            "seat": seat,
            "arm": name,
            "recorded_rewards": recorded,
            "conversions": getattr(edit, "conversions", None),
            "passes_seen": getattr(edit, "passes_seen", None),
            "added_sell_orders": getattr(edit, "added_orders", None),
            "dropped_sell_orders": getattr(edit, "dropped_orders", None),
        }
        row.update(result)
        if name == "control":
            row["reproduces"] = _reproduces(row)
            if not row["reproduces"]:
                print(f"episode {episode_id}: control does not reproduce the recording, "
                      f"stopping this episode")
                results.append(row)
                return results
            control = row
        row["reproduces"] = row.get("reproduces")
        row["delta_margin"] = round(row["margin"] - control["margin"], 1)
        row["delta_our_cash"] = round(row["rewards"][seat] - control["rewards"][seat], 1)
        results.append(row)
    return results


def _reproduces(row):
    recorded = row["recorded_rewards"]
    engine = row["rewards"]
    return bool(abs(recorded[0] - engine[0]) < 0.5 and abs(recorded[1] - engine[1]) < 0.5)


def episodes_from_census(census_path, loss_n, win_n):
    rows = json.loads(pathlib.Path(census_path).read_text(encoding="utf-8"))["episodes"]
    losses = sorted((r for r in rows if r["margin"] <= -5000), key=lambda r: r["margin"])[:loss_n]
    wins = sorted((r for r in rows if r["margin"] >= 5000), key=lambda r: -r["margin"])[:win_n]
    return ([("loss", pathlib.Path(r["episode"])) for r in losses]
            + [("win", pathlib.Path(r["episode"])) for r in wins])


def _control_reproduced(rows):
    control = next((row for row in rows if row["arm"] == "control"), None)
    return bool(control and control.get("reproduces"))


def summarise(results):
    """One line per arm, split by tail: an arm that only works in losses is a tail effect."""
    control_units = {row["episode_id"]: sum(v["units"] for v in (row.get("sold") or {}).values())
                     for row in results if row["arm"] == "control"}
    grouped = {}
    for row in results:
        if row["arm"] == "control":
            continue
        grouped.setdefault((row["arm"], row["tail"]), []).append(row)
    print(f"\n{'arm':<28}{'tail':<6}{'n':>3}{'median dMargin':>16}{'sd':>10}{'min':>10}"
          f"{'>=+2000':>9}{'>0':>4}{'extra units sold':>18}")
    lines = []
    for (arm, tail), rows in sorted(grouped.items()):
        deltas = [row["delta_margin"] for row in rows]
        extra_units = sum(sum(v["units"] for v in (row.get("sold") or {}).values())
                          - control_units.get(row["episode_id"], 0) for row in rows)
        line = {
            "arm": arm, "tail": tail, "episodes": len(rows),
            "median_delta_margin": statistics.median(deltas),
            "sd_delta_margin": statistics.stdev(deltas) if len(deltas) > 1 else 0.0,
            "min_delta_margin": min(deltas),
            "episodes_at_or_above_2000": sum(1 for d in deltas if d >= 2000),
            "episodes_positive": sum(1 for d in deltas if d > 0),
            "extra_units_sold_vs_control": extra_units,
        }
        print(f"{arm:<28}{tail:<6}{line['episodes']:>3}{line['median_delta_margin']:>16,.0f}"
              f"{line['sd_delta_margin']:>10,.0f}{line['min_delta_margin']:>10,.0f}"
              f"{line['episodes_at_or_above_2000']:>9}{line['episodes_positive']:>4}"
              f"{extra_units:>18}")
        lines.append(line)
    return lines


def self_proof():
    """The instrument must close its own identity before any number from it is read.

    Known-answer pair, scoped to one product on purpose: hold the milk back (delete our MILK
    sell orders), then hold it back and sell the shed's milk every step. Two things must
    follow. The committed MILK unit count must go to about zero in the first arm and must
    come back to at least the control's count in the second -- that is an identity, it does
    not depend on prices. And the margin must move down then most of the way back up.

    The cash recovery is NOT required to be complete, and the gap is a finding rather than a
    fault: selling a unit raises the shared market inventory, so emptying the shed the
    instant milk lands sells the same units at worse prices than the tape's schedule did.
    That residual is printed as the price-impact cost of immediate liquidation.

    The unscoped version of the same pair is printed too but is NOT a gate: selling the whole
    shed also empties the wheat the recorded PICKUP commands load to feed animals, so it
    measures a collapsing herd, not a selling rule.
    """
    census = ROOT / "src/agent/experiments/results/episode_coin_ledger_20260926/census.jsonl.json"
    picks = [path for _kind, path in episodes_from_census(census, 1, 1)][:1]
    names = ["control", "hold_milk_back", "hold_milk_back_then_sell_it",
             "no_sell", "sell_shed_every_step", "field_verb_on_pass"]
    rows = []
    for path in picks:
        rows.extend(run_episode(path, names))
    by = {row["arm"]: row for row in rows}

    def milk(arm_name, key):
        return (by.get(arm_name, {}).get("sold") or {}).get("MILK", {}).get(key, 0)

    control_units = milk("control", "units")
    held_units = milk("hold_milk_back", "units")
    restored_units = milk("hold_milk_back_then_sell_it", "units")
    held = by.get("hold_milk_back", {}).get("delta_margin", 0.0)
    restored = by.get("hold_milk_back_then_sell_it", {}).get("delta_margin", 0.0)
    recovered = restored - held
    control_price = milk("control", "coins_per_unit")
    restored_price = milk("hold_milk_back_then_sell_it", "coins_per_unit")
    conversions = sum((by.get("field_verb_on_pass", {}).get("conversions") or {}).values())

    checks = [
        ("control reproduces the recording", by.get("control", {}).get("reproduces") is True),
        (f"holding the milk back commits almost none of it ({held_units} of {control_units} units) "
         f"and costs margin ({held:,.0f})", held_units < 0.1 * control_units and held < -500),
        (f"selling it back commits at least the control's units ({restored_units} vs {control_units}) "
         f"and gives at least 70% of the margin back (recovered {recovered:,.0f} of {-held:,.0f})",
         restored_units >= control_units and recovered >= 0.7 * -held),
        (f"the idle-pass converter fires ({conversions} conversions)", conversions > 0),
    ]
    print("\nSELF PROOF")
    for label, ok in checks:
        print(f"  [{'ok' if ok else 'FAIL'}] {label}")
    print(f"\nprice impact of immediate liquidation: MILK realised {control_price:,.1f} coins/unit "
          f"on the tape's schedule against {restored_price:,.1f} sold the moment it reached the shed")
    print(f"context, not gates: every sell deleted "
          f"{by.get('no_sell', {}).get('delta_margin', 0.0):,.0f} | whole shed dumped every step "
          f"{by.get('sell_shed_every_step', {}).get('delta_margin', 0.0):,.0f}")
    return 0 if all(ok for _label, ok in checks) else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episode", action="append", default=[], type=pathlib.Path)
    parser.add_argument("--from-census", type=pathlib.Path)
    parser.add_argument("--loss-n", type=int, default=7)
    parser.add_argument("--win-n", type=int, default=3)
    parser.add_argument("--arms", default=",".join([
        "control", "sell_shed_every_step", "harvest_on_pass", "care_on_pass", "field_verb_on_pass"]))
    parser.add_argument("--out", type=pathlib.Path)
    parser.add_argument("--self-proof", action="store_true")
    arguments = parser.parse_args()

    if arguments.self_proof:
        sys.exit(self_proof())

    arm_names = arguments.arms.split(",")
    if "control" != arm_names[0]:
        parser.error("the first arm must be control; every other arm is a difference against it")
    paths = list(arguments.episode)
    tails = {str(p): "given" for p in paths}
    if arguments.from_census:
        for kind, path in episodes_from_census(arguments.from_census, arguments.loss_n, arguments.win_n):
            paths.append(path)
            tails[str(path)] = kind

    results = []
    for path in paths:
        rows = run_episode(path, arm_names)
        for row in rows:
            row["tail"] = tails[str(path)]
            print(f"{row['episode_id']} {row['tail']:<5}{row['arm']:<24}margin {row['margin']:>10,.0f} "
                  f"delta {row['delta_margin']:>10,.0f}  held {row['held_units_at_end']:>4} "
                  f"conv {sum((row['conversions'] or {}).values()):>4}  {row['seconds']}s")
        if not _control_reproduced(rows):
            continue
        results.extend(rows)
    summary = summarise(results)
    if arguments.out:
        arguments.out.parent.mkdir(parents=True, exist_ok=True)
        arguments.out.write_text(json.dumps({"rows": results, "summary": summary}, indent=1,
                                            ensure_ascii=False), encoding="utf-8")
        print(f"\nwrote {arguments.out}")


if __name__ == "__main__":
    main()
