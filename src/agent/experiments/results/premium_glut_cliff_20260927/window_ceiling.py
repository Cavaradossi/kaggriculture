"""Gate G0 of CARD-PREMIUM-GLUT-CLIFF-20260927: what the recorded price curve leaves on the table.

No new season is played. Each recorded episode is re-run through the pinned engine so every sell
unit carries the turn it really committed on, the coins it really paid and the market inventory it
was quoted from; the instrument then asks what those same units would have fetched under other
sell schedules, holding production, the opponent's flow and the town's consumption fixed.

Everything is indexed by PHASE: one turn of the engine, the one whose field verbs and market
orders run on the observation a row exposes. The recorder in `tools/market_cash_recorder.py`
labels a commit with `observation.step + 1`, so its label is the row the phase PRODUCES, one ahead
of the row the phase read. Assuming the other alignment silently misprices most of a season, so
the rebasing here is proved twice before a single counterfactual is priced:

  curve     repricing every committed unit from the inventory the engine itself showed at the
            moment of the commit must return the coins it actually paid
  alignment the first event of a phase on an item must see exactly the board value of that phase

Then, for one seat's own flow,

    world[item][phase] = board[item][phase] - (that seat's earlier units which raised supply)

is what the market would have shown without that seat, and a plan prices its k-th unit of a phase
at `world + (units of the plan already committed in that phase)`, with the engine's own rule that
a unit quoted at the one-dollar floor adds no supply and a product purchase takes one away.

Five schedules are priced besides the recorded one:

  front      never hold: sell everything on hand the moment it exists
  back       hold everything and dump it on the last paying phase
  best row   the single phase that maximises revenue for one bulk dump
  guarded    the card's arm A plus arm B: clip each phase to the units that keep inventory short
             of the item's documented knee, then dump the remainder at the end
  gated      sell only while the projected inventory sits below the anchor, hold whatever the
             recorded shed can keep, and dump only what will not fit
  knee gate  the same storage-respecting release rule, with the threshold moved from the anchor to
             the documented knee, which is the card's own arm B and arm C shape
  gated in   the same gate with the shed limit removed, which is what deferring the HARVEST does,
             because an unharvested unit sits on its plant or animal and costs no shed slot
  held       arm A's clip with no end-of-season dump: the clipped units simply are not sold
  above base never sell a unit unless it lands below the anchor, unlimited storage, so the number
             is the whole value of the price band held for whoever stays out of the glut

The first four are ceilings: they ignore the storage a deferred unit needs. The last one respects
the recorded free shed slots, so a gain it clears is a plan that could actually be built. A
one-sided counterfactual holds the rival fixed, so no number here is promotion evidence.

Offline tooling. It reads the engine's private bookkeeping, so nothing here is a legal online input.

Usage:
  python window_ceiling.py EPISODE.json [...] > ceiling.json
"""
from __future__ import annotations

import contextlib
import json
import pathlib
import statistics
import sys

PLAN_NAMES = ("front", "back", "best_row", "guarded", "guarded_at_knee", "gated",
              "gated_in_field", "guarded_held", "above_base_only")
SHED_CAPACITY = 100


def _repository_root(start):
    for candidate in [start] + list(start.parents):
        if (candidate / "tools" / "market_cash_recorder.py").is_file():
            return candidate
    raise RuntimeError("no checkout root with tools/market_cash_recorder.py above %s" % start)


ROOT = _repository_root(pathlib.Path(__file__).resolve())
sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

from kaggle_environments.envs.kaggriculture import kaggriculture as engine  # noqa: E402
from tools.replay_agent import replay_agent_from_steps  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402

ITEMS = tuple(engine.PRODUCTS)
FLOOR = engine.PRICE_FLOOR


@contextlib.contextmanager
def inventory_recording():
    """Yield a list of (phase, seat, operation, item, coins, inventory before the commit).

    The market inventory is read inside the engine's own commit call, so no schedule modelling is
    needed to know the number a unit was actually quoted against.
    """
    events = []
    marker = {"phase": 0}
    seats = {}
    originals = {"commit": engine._commit_unit, "market": engine._process_market}

    def commit_unit(operation, item, unit_price, farm, private, market, shed_capacity=100):
        before = market["inventory"].get(item) if item in market["inventory"] else None
        farm_before = farm["money"]
        committed = originals["commit"](operation, item, unit_price, farm, private, market,
                                        shed_capacity)
        events.append((marker["phase"], seats.get(id(farm), -1), str(operation),
                       str(item) if item else None, farm["money"] - farm_before,
                       bool(committed), before))
        return committed

    def process_market(state, env):
        observation = state[0].observation
        marker["phase"] = int(observation.get("step") or 0)
        seats.clear()
        for seat, farm in enumerate(observation["farms"]):
            seats[id(farm)] = seat
        return originals["market"](state, env)

    engine._commit_unit = commit_unit
    engine._process_market = process_market
    try:
        yield events
    finally:
        engine._commit_unit = originals["commit"]
        engine._process_market = originals["market"]


def replay_recorded(replay_dict):
    """Re-run a recorded episode through the pinned engine, collecting per-unit rows."""
    steps = replay_dict["steps"]
    configuration = dict(replay_dict.get("configuration") or {})
    seed = (replay_dict.get("info") or {}).get("seed")
    agents = [replay_agent_from_steps(steps, 0), replay_agent_from_steps(steps, 1)]
    with inventory_recording() as events:
        environment = make("kaggriculture", configuration=configuration,
                           info=({"seed": seed} if seed is not None else None))
        environment.run(agents)
    return environment, list(events)


def reproduction_proof(replay_dict, environment):
    """Both seats' engine cash must equal the recorded reward and both statuses must be DONE."""
    recorded = [float(x) for x in replay_dict["rewards"]]
    rewards = [float(state.reward or 0.0) for state in environment.state]
    steps = environment.steps
    statuses = [steps[-1][0].status, steps[-1][1].status] if len(steps) else []
    return bool(all(abs(recorded[i] - rewards[i]) < 0.5 for i in range(2))
                and len(steps) == len(replay_dict["steps"])
                and set(statuses) == {"DONE"})


def price(item, inventory):
    return engine.market_price(item, inventory, engine._resolve_market_params(None))


def anchor(item):
    return engine.MARKET_PARAMS[item]["I0"]


def knee_inventory(item):
    """Highest inventory that still pays more than the floor, found by searching the curve."""
    excess = 0
    while excess < 100000 and price(item, anchor(item) + excess) > FLOOR:
        excess += 1
    return anchor(item) + max(0, excess - 1)


def batch(item, start_inventory, count):
    """Coins and the inventory left behind when `count` units go out back to back in one phase."""
    inventory = start_inventory
    coins = 0
    for _ in range(count):
        quoted = price(item, inventory)
        coins += quoted
        if quoted > FLOOR:
            inventory += 1
    return coins, inventory


def board_path(replay_dict):
    """Market inventory per item per phase, read off the board that phase's agents were shown."""
    steps = replay_dict["steps"]
    path = {}
    for item in ITEMS:
        values = []
        for phase in range(len(steps)):
            observation = (steps[phase][0].get("observation") or {})
            values.append(int(((observation.get("market") or {}).get("inventory") or {})
                              .get(item) or 0))
        path[item] = values
    return path


def storage_path(replay_dict, seat):
    """Per phase: units of each item on hand, free shed slots, from that phase's own observation."""
    steps = replay_dict["steps"]
    held = {item: [] for item in ITEMS}
    free_slots = []
    for phase in range(len(steps)):
        private = (steps[phase][seat].get("observation") or {}).get("private") or {}
        shed = private.get("shed") or {}
        bags = [bag for bag in (private.get("inventories") or []) if isinstance(bag, dict)]
        for item in ITEMS:
            held[item].append(int(shed.get(item) or 0)
                              + sum(int(bag.get(item) or 0) for bag in bags))
        free_slots.append(SHED_CAPACITY - int(sum(shed.values())))
    return held, free_slots


def self_proofs(events, board):
    """Prove the curve and the phase alignment; a failure here voids every number downstream.

    The engine quotes both seats from the SAME pre-commit inventory of a lockstep round and then
    commits them one after another, so the inventory readable at the second seat's commit call can
    sit one unit above the inventory its own quote used. The proof therefore accepts a one-unit
    shift and counts how often it is needed; a unit no integer inventory explains is a real failure.
    """
    exact = shifted = unexplained = 0
    examples = []
    first_event = {}
    for index, (phase, _seat, operation, item, coins, committed, before) in enumerate(events):
        if not committed or item not in ITEMS:
            continue
        if operation == "SELL":
            quoted = price(item, before)
            if quoted == coins:
                exact += 1
            elif any(price(item, candidate) == coins
                     for candidate in (before - 1, before + 1)):
                shifted += 1
            else:
                unexplained += 1
                if len(examples) < 4:
                    examples.append({"phase": phase, "item": item, "paid": coins,
                                     "quoted": quoted, "inventory": before})
        first_event.setdefault((phase, item), index)
    alignment_bad = []
    for (phase, item), index in sorted(first_event.items()):
        seen = events[index][6]
        if seen is not None and seen != board[item][phase]:
            alignment_bad.append({"phase": phase, "item": item, "seen": seen,
                                  "board": board[item][phase]})
    return {"sell_units_checked": exact + shifted + unexplained, "curve_exact": exact,
            "curve_shifted_one_inventory": shifted, "curve_unexplained": unexplained,
            "curve_examples": examples, "phase_item_checks": len(first_event),
            "alignment_mismatched": len(alignment_bad), "alignment_examples": alignment_bad[:4]}


def seat_events(events, seat):
    """{item: {phase: [coins per unit]}} for this seat's committed sells, plus our own units."""
    commits = {}
    supplied = {}
    for _index, (phase, row_seat, operation, item, coins, committed, _before) in enumerate(events):
        if not committed or row_seat != seat or item not in ITEMS:
            continue
        if operation == "SELL":
            commits.setdefault(item, {}).setdefault(phase, []).append(float(coins))
            if float(coins) > FLOOR:
                supplied.setdefault(item, {})
                supplied[item][phase] = supplied[item].get(phase, 0) + 1
        elif operation == "BUY_PRODUCT":
            supplied.setdefault(item, {})
            supplied[item][phase] = supplied[item].get(phase, 0) - 1
    return commits, supplied


def build_plan(item, world, commits, capacity, held, free_slots, last_phase):
    total_units = sum(len(coins) for coins in commits.values())
    recorded_coins = sum(sum(coins) for coins in commits.values())
    phases = range(len(world))

    front = {}
    sold = 0
    for phase in phases:
        room = min(capacity[phase], total_units) - sold
        if room > 0:
            front[phase] = room
            sold += room

    guarded = {}
    sold = 0
    for phase in phases:
        if phase == last_phase:
            continue
        room = min(capacity[phase], total_units) - sold
        if room <= 0:
            continue
        take = min(room, max(0, knee_inventory(item) - world[phase] - sold))
        if take > 0:
            guarded[phase] = take
            sold += take
    if total_units - sold > 0:
        guarded[last_phase] = guarded.get(last_phase, 0) + total_units - sold

    gated = {}
    sold = 0
    for phase in phases:
        room = min(capacity[phase], total_units) - sold
        if room <= 0:
            continue
        take = min(room, max(0, anchor(item) - world[phase] - sold))
        storage_room = held[phase] + max(free_slots[phase], 0)
        must_release = min(room, max(0, min(capacity[phase], total_units) - sold - storage_room))
        take = max(take, must_release)
        if phase == last_phase:
            take = room
        if take > 0:
            gated[phase] = take
            sold += take

    # Arm A on its own: clip each phase to the units that keep inventory short of the knee, and
    # let the clipped remainder stay where it is instead of dumping it at the end. This is the
    # restraint reading of the registered quantity rule, and the unsold count is its cost.
    guarded_held = {}
    sold = 0
    for phase in phases:
        room = min(capacity[phase], total_units) - sold
        if room <= 0:
            continue
        take = min(room, max(0, knee_inventory(item) - world[phase] - sold))
        if take > 0:
            guarded_held[phase] = take
            sold += take

    # Restraint taken to its limit: never sell a unit at all unless it lands below the anchor,
    # with no storage limit, so the gain reported is the whole value of the price band the town
    # keeps for whoever does not sell into a glut.
    above_base_only = {}
    sold = 0
    for phase in phases:
        room = min(capacity[phase], total_units) - sold
        if room <= 0:
            continue
        take = min(room, max(0, anchor(item) - world[phase] - sold))
        if take > 0:
            above_base_only[phase] = take
            sold += take

    # The registered arm B threshold for threshold: identical release rule to `gated`, but the
    # knee is the documented floor-crossing inventory instead of the anchor.
    guarded_at_knee = {}
    sold = 0
    for phase in phases:
        room = min(capacity[phase], total_units) - sold
        if room <= 0:
            continue
        take = min(room, max(0, knee_inventory(item) - world[phase] - sold))
        storage_room = held[phase] + max(free_slots[phase], 0)
        must_release = min(room, max(0, min(capacity[phase], total_units) - sold - storage_room))
        take = max(take, must_release)
        if phase == last_phase:
            take = room
        if take > 0:
            guarded_at_knee[phase] = take
            sold += take

    # The same gate with the shed removed as a limit. Deferring a harvest keeps the unit on the
    # plant or the animal instead of in a shed slot, so this is the price-gate the field can
    # actually run; peak_extra_slots then reads as how many units would sit unharvested.
    gated_in_field = {}
    sold = 0
    for phase in phases:
        room = min(capacity[phase], total_units) - sold
        if room <= 0:
            continue
        take = min(room, max(0, anchor(item) - world[phase] - sold))
        if phase == last_phase:
            take = room
        if take > 0:
            gated_in_field[phase] = take
            sold += take

    best_plan = {}
    best_coins = None
    for phase in phases:
        if capacity[phase] < total_units:
            continue
        coins, _left = batch(item, world[phase], total_units)
        if best_coins is None or coins > best_coins:
            best_coins = coins
            best_plan = {phase: total_units}

    out = {"recorded": {"units": total_units, "coins": recorded_coins, "gain": 0,
                        "peak_extra_slots": 0, "unsold_units": 0,
                        "mean_price": round(recorded_coins / total_units, 1)}}
    for name, plan in (("front", front), ("back", {last_phase: total_units}),
                       ("best_row", best_plan), ("guarded", guarded),
                       ("guarded_at_knee", guarded_at_knee), ("gated", gated),
                       ("gated_in_field", gated_in_field), ("guarded_held", guarded_held),
                       ("above_base_only", above_base_only)):
        coins = 0
        sold = 0
        peak_extra = 0
        for phase in phases:
            peak_extra = max(peak_extra, (min(capacity[phase], total_units) - sold) - held[phase])
            count = plan.get(phase, 0)
            if count <= 0:
                continue
            phase_coins, _left = batch(item, world[phase] + sold, count)
            coins += phase_coins
            sold += count
        out[name] = {"units": sold, "coins": coins, "gain": coins - recorded_coins,
                     "peak_extra_slots": peak_extra, "unsold_units": total_units - sold,
                     "mean_price": round(coins / max(1, sold), 1)}
    out["knee"] = knee_inventory(item)
    out["anchor"] = anchor(item)
    return out


def plan_total(seat_report, plan_name, field):
    return sum(plans[plan_name][field] for plans in seat_report["items"].values()
               if plan_name in plans)


def main(paths):
    reports = []
    for path in paths:
        try:
            replay_dict = load_episode(pathlib.Path(path))
        except Exception as error:
            print("SKIP %s: %s: %s" % (path, type(error).__name__, error), file=sys.stderr)
            continue
        reports.append(analyse(path, replay_dict))
        print(json.dumps(reports[-1], sort_keys=True), flush=True)
    usable = [seat for report in reports
              if report["reproduces"]
              and report["proofs"]["curve_unexplained"] == 0
              and report["proofs"]["alignment_mismatched"] == 0
              for seat in report["seats"]]
    print("\n=== coins per season a schedule would have added, one-sided, production fixed ===",
          file=sys.stderr)
    for plan_name in PLAN_NAMES:
        gains = [plan_total(seat, plan_name, "gain") for seat in usable]
        slots = [plan_total(seat, plan_name, "peak_extra_slots") for seat in usable]
        unsold = [plan_total(seat, plan_name, "unsold_units") for seat in usable]
        if not gains:
            print("%-9s no seat passed both self-proofs" % plan_name, file=sys.stderr)
            continue
        ordered = sorted(gains)
        print("%-9s seats %3d  median %+8.0f  mean %+8.0f  p75 %+8.0f  best %+8.0f  "
              "seats over +2000 %3d  median peak extra shed %5.0f  median units left unsold %4.0f"
              % (plan_name, len(gains), statistics.median(gains), statistics.mean(gains),
                 ordered[int(0.75 * (len(ordered) - 1))], max(gains),
                 sum(1 for gain in gains if gain > 2000), statistics.median(slots),
                 statistics.median(unsold)), file=sys.stderr)
    print("seats usable %d of %d played here; funding line +2000 coins per season"
          % (len(usable), sum(len(report["seats"]) for report in reports)), file=sys.stderr)
    return reports


def analyse(path, replay_dict):
    environment, events = replay_recorded(replay_dict)
    board = board_path(replay_dict)
    proofs = self_proofs(events, board)
    paying = [phase for phase, _seat, operation, item, _coins, committed, _before in events
              if committed and operation == "SELL" and item in ITEMS]
    last_phase = max(paying) if paying else len(replay_dict["steps"]) - 1
    names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
    seats_out = []
    for seat in (0, 1):
        commits, supplied = seat_events(events, seat)
        held, free_slots = storage_path(replay_dict, seat)
        per_item = {}
        for item, item_commits in sorted(commits.items()):
            world = []
            running = 0
            for phase in range(len(board[item])):
                world.append(board[item][phase] - running)
                running += supplied[item].get(phase, 0)
            cumulative_sold = []
            sold = 0
            for phase in range(len(board[item])):
                sold += len(item_commits.get(phase, []))
                cumulative_sold.append(sold)
            capacity = [held[item][phase] + cumulative_sold[phase]
                        for phase in range(len(board[item]))]
            per_item[item] = build_plan(item, world, item_commits, capacity, held[item],
                                        free_slots, last_phase)
        seats_out.append({"seat": seat, "team": names[seat] if seat < len(names) else "",
                          "reward": float(replay_dict["rewards"][seat]), "items": per_item})
    return {"episode": str(path), "seed": (replay_dict.get("info") or {}).get("seed"),
            "teams": names, "reproduces": reproduction_proof(replay_dict, environment),
            "last_paying_phase": last_phase, "proofs": proofs, "seats": seats_out}


if __name__ == "__main__":
    main(sys.argv[1:])
