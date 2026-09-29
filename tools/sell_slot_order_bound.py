"""Bound the value of putting our sell orders ahead of the opponent's same-good orders.

Mechanism, read off real recorded rows rather than assumed. The market phase of a turn runs in
lockstep over both players' order queues (pinned `kaggle_environments` 1.32.7
`kaggriculture.py:560-612`): for each order slot it quotes ONE price from the inventory standing
at that instant, and both players commit a unit at that same quote before the next iteration. So

* splitting one big order into several orders inside the same turn cannot change any unit's
  price - the total injected per turn, and with it the inventory path, is unchanged;
* when both players sell the same good in overlapping slots they are paid the SAME falling
  prices, so nothing is gained by moving earlier while still overlapping;
* what is left is alignment against a queue position where the opponent has none of that good:
  our units then walk alone at +1 inventory per unit instead of +2, and collect the prices the
  opponent's units actually collected in the steps where we currently trail them.

Three numbers are reported because none of them alone is both achievable and computable from a
recording, and the funding-line decision is taken only where the two that bracket it agree:

* `position_swap_gain` - for every step and good, our i-th unit takes the price the opponent's
  i-th unit was paid, keeping only the positive differences. This is the value of the narrow move
  of swapping our tail unit for their head unit, so it reads as a diagnostic: it shows how often
  we are already quoted alongside the opponent rather than behind them.
* `union_top_gain` - our units are handed the best prices actually paid for that good in that
  step across both seats. It can hand us a price twice when the recording shows one shared
  quote, so it over-reaches; it is therefore the ceiling, and a ceiling under the funding line
  closes the axis.
* `solo_walk_gain` - the price curve walked at +1 per unit from the inventory our first quote
  actually saw, summed over the steps whose recorded prices are explained by a two-player walk.
  Steps where a shop moved the same good inside the phase are counted as refusals and dropped,
  so this total can run short but never long.
* `reachable_solo_walk_gain` - the part of that floor sitting in a slot we could have got ahead of.
  The engine only pays a shared walk for two orders in the SAME slot of the two queues, and no slot
  is in front of slot 0, so a collision at slot 0 is not a lever: it is what the queue can already
  do. This partition is the floor the funding line is tested against.

This is an offline instrument: it reads the engine's private bookkeeping through
`tools/market_cash_recorder.py`, so nothing derived from it is a legal online input.

Usage:
    .venv/Scripts/python.exe tools/sell_slot_order_bound.py \
        --episodes replay/submissions/56662072/episodes \
        --out src/agent/experiments/results/sales-alloc-slot-order/bound.json
"""
from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import statistics
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from kaggle_environments.envs.kaggriculture.kaggriculture import market_price
from tools.recorded_episode_ledger import is_our_team_name, load_episode, replay

INVERSION_WINDOW = 400


def ideal_sell_revenue(item, inventory_start, units, params=None):
    """Coins for `units` of `item` when our units walk the inventory alone, +1 per paid unit."""
    return float(sum(market_price(item, int(inventory_start) + offset, params)
                     for offset in range(int(units))))


def base_inventory_for_quote(item, quote, observed_inventory, params=None,
                             window=INVERSION_WINDOW):
    """The inventory whose engine price equals the quote the recording actually paid.

    The curve is monotone non-increasing but rounded to integers, so one quote can match a short
    run of inventories; the one nearest the observed inventory is taken and the distance is
    reported so a systematic shop effect stays visible.
    """
    observed = int(observed_inventory)
    candidates = [inventory for inventory in range(observed - window, observed + window + 1)
                  if market_price(item, inventory, params) == int(quote)]
    if not candidates:
        return None
    base = min(candidates, key=lambda inventory: abs(inventory - observed))
    return {"base": base, "offset": base - observed, "plateau": len(candidates)}


def recorded_walk_is_consistent(item, base, prices, params=None):
    """True when each unit advances that good's inventory by 1 or 2 and never pays more than the
    unit before it. Anything else means a shop moved this good inside the phase, so the walked
    ceiling for this step is not a two-player number and must be refused, not banked.
    """
    position = int(base)
    previous = None
    for index, price in enumerate(prices):
        target = int(price)
        if previous is not None and target > previous:
            return False
        previous = target
        if index == 0:
            continue
        for increment in (1, 2):
            if market_price(item, position + increment, params) == target:
                position += increment
                break
        else:
            return False
    return True


def sells_by_step_from_rows(rows, seat=None):
    """Commit-only sells, keyed by (step, item), for one seat or for both combined.

    `seat=None` pools both seats, which is what the union ceiling needs. `prices` keeps the order
    the engine paid them, because the walk shape is the evidence for the two-player check.
    """
    grouped = {}
    for step, row_seat, operation, item, coins, committed in rows:
        if not committed or str(operation) != "SELL":
            continue
        if seat is not None and row_seat != seat:
            continue
        hit = grouped.setdefault((int(step), str(item)), {"units": 0, "coins": 0.0, "prices": []})
        hit["units"] += 1
        hit["coins"] += float(coins)
        hit["prices"].append(float(coins))
    return grouped


def opponent_flow_by_step_from_rows(rows, seat):
    """Net per-step, per-item inventory the opponent moved: +sell, -buy.

    A buy lowers the shared inventory and raises the next quote, so counting only sells would
    overstate how far ahead of us they pushed prices.
    """
    flows = {}
    for step, row_seat, operation, item, _coins, committed in rows:
        if row_seat == seat or not committed:
            continue
        op = str(operation)
        if op == "SELL":
            flows[(int(step), str(item))] = flows.get((int(step), str(item)), 0) + 1
        elif op == "BUY_PRODUCT" and str(item) in ("WHEAT", "FERTILIZER"):
            flows[(int(step), str(item))] = flows.get((int(step), str(item)), 0) - 1
    return flows


MAX_MARKET_ORDERS = 10


def sell_order_slots(market_actions, max_orders=MAX_MARKET_ORDERS):
    """{item: [slot, ...]} of every live SELL of each good in one seat's queue for one turn.

    A seat may list the same good twice, and the engine iterates the two orders in two different
    slots, so all positions are kept: a collision sits at whichever slot both seats stand in.

    Mirrors the pinned engine: the queue is truncated to `maxMarketOrdersPerTurn` before it is
    iterated, and an order whose quantity is missing or not positive is dropped by `_parse_order`
    yet still holds its slot, pushing everything behind it to a later index.
    """
    out = {}
    if not isinstance(market_actions, list):
        return out
    for index, order in enumerate(market_actions[:max_orders]):
        if not isinstance(order, list) or len(order) < 3 or str(order[0]) != "SELL":
            continue
        try:
            quantity = int(order[2])
        except (TypeError, ValueError):
            continue
        if quantity <= 0:
            continue
        out.setdefault(str(order[1]), []).append(index)
    return out


def queue_geometry(replay_dict, seat):
    """{(recorder label, item): {"ours", "theirs"}} from both seats' recorded action arrays.

    The label t is driven by replay row t, read off this corpus rather than assumed: across three
    episodes every filled (label, item) had its SELL order on row t and none had it only on row
    t-1. `order_array_alignment` re-checks that mapping on every run.
    """
    out = {}
    for label, row in enumerate(replay_dict["steps"]):
        ours = sell_order_slots(((row[seat] or {}).get("action") or {}).get("market"))
        theirs = sell_order_slots(((row[1 - seat] or {}).get("action") or {}).get("market"))
        for item in set(ours) | set(theirs):
            out[(label, item)] = {"ours": ours.get(item, []), "theirs": theirs.get(item, [])}
    return out


def order_array_alignment(ours, geometry):
    """Count our filled labels against the row the geometry reads, so a lag shows up as a failure.

    A filled (label, item) with no SELL order for that good on its mapped row means the two halves
    of the instrument are looking at different turns, which would silently scramble the reachability
    partition, so the run reports it as a control instead of pricing it.
    """
    missing = sum(1 for key in ours if not (geometry.get(key) or {}).get("ours"))
    return {"labels": len(ours), "labels_without_our_order": missing}


def reachable_partition(gain, geometry):
    """Split one episode's `solo_walk_gain` by whether a slot in front of the collision exists.

    A positive walk gain means both seats were quoted at the same falling walk, which the engine
    only does for orders sitting in the SAME slot of the two queues. So the collision is what a
    reorder can act on, and the only move it has is putting our order in a strictly earlier slot:
    slot 0 has nothing in front of it, so a collision whose earliest shared slot is 0 is
    unreachable however we reorder, while one at slot i>=1 has i slots we could take instead. A
    banked gain whose two orders share no slot is not a collision at all - reading the five worked
    examples, those coins come from our own BUY orders sitting in earlier slots of the same turn,
    which lift the base our later sell walks from - so it is reported as its own bucket and its size
    bounds how much of the reachable figure the partition could have missed. A banked gain whose
    opponent placed no order for that good is a mapping error and stays a control failure.
    """
    reachable = blocked = unshared_gain = 0.0
    no_order = unshared = 0
    for row in gain["rows"]:
        if float(row["solo_walk_gain"]) <= 0.0:
            continue
        place = geometry.get((int(row["step"]), str(row["item"]))) or {}
        ours, theirs = place.get("ours") or [], place.get("theirs") or []
        shared = sorted(set(ours) & set(theirs))
        if not theirs:
            no_order += 1
        elif not shared:
            unshared += 1
            unshared_gain += float(row["solo_walk_gain"])
        elif shared[0] == 0:
            blocked += float(row["solo_walk_gain"])
        else:
            reachable += float(row["solo_walk_gain"])
    return {"reachable_gain": round(reachable, 2),
            "blocked_no_earlier_slot_gain": round(blocked, 2),
            "unshared_slot_gain": round(unshared_gain, 2),
            "gain_without_opponent_order_rows": no_order,
            "gain_without_a_shared_slot_rows": unshared}


def slot_order_gain(ours, theirs, pooled, inventories):
    """One season's three bounds plus the counters that say which of them can be trusted.

    `ours` maps (step, item) to our filled units, coins and ordered per-unit prices; `theirs`
    maps the same keys to the opponent's units and prices; `pooled` is both seats combined per
    (step, item); `inventories` is the inventory visible before each step's market phase.
    """
    rows = []
    swap_gain = union_gain = walk_gain = 0.0
    contested = refusals = unresolved = 0
    for (step, item), our_row in sorted(ours.items()):
        observed = inventories.get((step, item))
        if observed is None:
            raise KeyError(f"no inventory reading for step {step} item {item}")
        units = int(our_row["units"])
        our_prices = [float(price) for price in our_row["prices"]]
        recorded = float(our_row["coins"])
        their_row = theirs.get((step, item)) or {"units": 0, "coins": 0.0, "prices": []}
        their_prices = sorted((float(price) for price in their_row["prices"]), reverse=True)
        if int(their_row["units"]) > 0:
            contested += 1
        step_swap = sum(max(0.0, their_prices[index] - our_prices[index])
                        for index in range(min(units, len(their_prices))))
        pool_row = pooled.get((step, item)) or {}
        best_pool = sorted([float(price) for price in pool_row.get("prices") or our_prices],
                           reverse=True)
        step_union = max(0.0, sum(best_pool[:units]) - recorded)
        pinned = base_inventory_for_quote(item, our_prices[0], observed)
        step_walk = 0.0
        if pinned is None:
            unresolved += 1
        elif not recorded_walk_is_consistent(item, pinned["base"], our_prices):
            refusals += 1
        else:
            step_walk = max(0.0, ideal_sell_revenue(item, pinned["base"], units) - recorded)
        swap_gain += step_swap
        union_gain += step_union
        walk_gain += step_walk
        if step_swap > 0.0 or step_union > 0.0 or step_walk > 0.0:
            rows.append({"step": step, "item": item, "units": units,
                         "opponent_units": int(their_row["units"]),
                         "observed_inventory": int(observed),
                         "quoted_base_inventory": (pinned or {}).get("base"),
                         "base_offset": (pinned or {}).get("offset"),
                         "recorded_coins": round(recorded, 2),
                         "position_swap_gain": round(step_swap, 2),
                         "union_top_gain": round(step_union, 2),
                         "solo_walk_gain": round(step_walk, 2)})
    return {"rows": rows, "gain": round(swap_gain, 2),
            "position_swap_gain": round(swap_gain, 2), "union_top_gain": round(union_gain, 2),
            "solo_walk_gain": round(walk_gain, 2), "contested_steps": contested,
            "walk_model_refusals": refusals, "unresolved_steps": unresolved}


def season_summary(gains, funding_line=700.0):
    """Shape around the funding line: a mean alone would hide how few games carry the gain."""
    values = [float(gain) for gain in gains]
    n = len(values)
    if n == 0:
        return {"episodes": 0}
    sd = statistics.stdev(values) if n > 1 else 0.0
    over = sum(1 for value in values if value > funding_line)
    return {"episodes": n,
            "mean": round(statistics.fmean(values), 2),
            "median": round(statistics.median(values), 2),
            "sd": round(sd, 2),
            "se": round(sd / (n ** 0.5), 2),
            "two_se": round(2.0 * sd / (n ** 0.5), 2),
            "max": round(max(values), 2),
            "funding_line": funding_line,
            "episodes_over_line": over,
            "share_over_line": round(over / n, 4)}


def inventories_before_phase(replay_dict, seat):
    """The inventory a turn's market phase starts from, keyed by (recorder step, item).

    `market_cash_recorder` labels a fill with `observation.step + 1`, because the market phase
    that produces the next row is driven by the row labelled one lower, so the pre-phase
    inventory for a row labelled t is the market block of replay row t-1.
    """
    steps = replay_dict["steps"]
    out = {}
    for index in range(1, len(steps)):
        block = ((steps[index - 1][seat] or {}).get("observation") or {}).get("market") or {}
        for item, value in (block.get("inventory") or {}).items():
            out[(index, str(item))] = int(value or 0)
    return out


def run_episode(path):
    replay_dict = load_episode(path)
    names = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
    ours = next((i for i, name in enumerate(names) if is_our_team_name(name)), 0)
    environment, rows, _seconds = replay(replay_dict)
    recorded = [float(x) for x in replay_dict["rewards"]]
    engine = [float(s.reward or 0.0) for s in environment.state]
    our_sells = sells_by_step_from_rows(rows, ours)
    out = slot_order_gain(our_sells,
                          sells_by_step_from_rows(rows, 1 - ours),
                          sells_by_step_from_rows(rows),
                          inventories_before_phase(replay_dict, ours))
    geometry = queue_geometry(replay_dict, ours)
    out.update(reachable_partition(out, geometry))
    out.update(order_array_alignment(our_sells, geometry))
    return {"episode": str(path), "episode_id": (replay_dict.get("info") or {}).get("EpisodeId"),
            "seed": (replay_dict.get("info") or {}).get("seed"), "our_seat": ours,
            "teams": names, "reproduces": bool(all(abs(recorded[i] - engine[i]) < 0.5
                                                   for i in range(2))),
            "margin": round(recorded[ours] - recorded[1 - ours], 2),
            **out}


def decide(bounds, controls, funding_line):
    """The two brackets must agree before anything is called closed or funded.

    The floor is `reachable_solo_walk_gain`: the walk ceiling of a step is only ours if some slot
    ahead of the opponent's same-good order exists, because slot 0 has nothing in front of it.
    `solo_walk_gain` is kept beside it so the partition is auditable, and `union_top_gain` is the
    ceiling because it can hand us a price the recording shows was shared. `position_swap_gain` is
    a diagnostic: the value of the much narrower move of swapping our tail unit for the opponent's
    head unit at the same step, showing how often we are already paired rather than behind.
    """
    floor = bounds["reachable_solo_walk_gain"]["mean"]
    ceiling = bounds["union_top_gain"]["mean"]
    if any(controls[name] for name in ("unresolved_steps_total", "labels_without_our_order",
                                       "gain_without_opponent_order_rows")):
        return "CONTROLS_FAILED_INSTRUMENT_NOT_TRUSTWORTHY"
    if ceiling < funding_line:
        return "BOTH_BOUNDS_BELOW_FUNDING_LINE_CLOSE_AXIS"
    if floor >= funding_line:
        return "AT_OR_ABOVE_FUNDING_LINE_CARD_ALLOWED"
    return "BRACKETS_STRADDLE_THE_LINE_UNRESOLVED"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episodes", type=pathlib.Path, required=True,
                        help="directory of recorded episodes of one of our submissions")
    parser.add_argument("--out", type=pathlib.Path, required=True)
    parser.add_argument("--funding-line", type=float, default=700.0)
    parser.add_argument("--max-episodes", type=int, default=0)
    args = parser.parse_args(argv)

    files = sorted(p for p in args.episodes.rglob("*") if p.suffix in (".json", ".gz"))
    if args.max_episodes:
        files = files[:args.max_episodes]
    results, failures = [], []
    for position, path in enumerate(files, start=1):
        try:
            results.append(run_episode(path))
        except Exception as error:  # a replay that will not re-run is a finding, not a crash
            failures.append({"episode": str(path), "error": f"{type(error).__name__}: {error}"})
        print(f"[{position}/{len(files)}] {path.name}", flush=True)

    usable = [item for item in results if item["reproduces"]]
    bounds = {name: season_summary([item[name] for item in usable], args.funding_line)
              for name in ("position_swap_gain", "union_top_gain", "solo_walk_gain")}
    bounds["reachable_solo_walk_gain"] = season_summary(
        [item["reachable_gain"] for item in usable], args.funding_line)
    bounds["blocked_solo_walk_gain"] = season_summary(
        [item["blocked_no_earlier_slot_gain"] for item in usable], args.funding_line)
    bounds["unshared_slot_gain"] = season_summary(
        [item["unshared_slot_gain"] for item in usable], args.funding_line)
    controls = {
        "episodes_read": len(results), "usable": len(usable), "failures": len(failures),
        "contested_steps_total": sum(item["contested_steps"] for item in results),
        "walk_model_refusals_total": sum(item["walk_model_refusals"] for item in results),
        "unresolved_steps_total": sum(item["unresolved_steps"] for item in results),
        "labels_without_our_order": sum(item["labels_without_our_order"] for item in usable),
        "our_filled_sell_labels_total": sum(item["labels"] for item in usable),
        "gain_without_opponent_order_rows": sum(item["gain_without_opponent_order_rows"]
                                                for item in usable),
        "gain_without_a_shared_slot_rows": sum(item["gain_without_a_shared_slot_rows"]
                                                  for item in usable),
        "units_in_gain_rows_total": sum(row["units"] for item in results for row in item["rows"])}
    verdict = decide(bounds, controls, args.funding_line) if usable else "NO_USABLE_EPISODES"
    payload = {
        "kind": "sell_slot_order_bound",
        "card": "CARD-SALES-ALLOC-SLOT-ORDER-20260929",
        "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": " ".join([sys.executable, "tools/sell_slot_order_bound.py", *(argv or [])]),
        "funding_line": args.funding_line, "verdict": verdict,
        "controls": controls, "bounds": bounds,
        "sign_convention": ("gains are coins OUR seat could have collected for the units it "
                            "actually sold; worked_example is one step-row, and its recorded_coins "
                            "come from the engine's own bookkeeping"),
        "worked_example": max((row for item in results for row in item["rows"]),
                              key=lambda row: row["position_swap_gain"], default=None),
        "caveats": [
            "position_swap_gain is achievable but only for the rounds the opponent actually "
            "contested; it ignores that a step where nobody contests is already ours alone",
            "union_top_gain can hand us a price twice where the recording shows one shared "
            "quote, so it over-reaches and is used only as the closing test",
            "solo_walk_gain is summed over steps whose price walk is explained by the two players "
            "alone; the refused steps are counted, so that total is known to be partial",
            "all three hold the opponent and the town at their recorded values and ignore that "
            "moving an order up displaces one of our own orders downward, so none is a forecast",
            "a gain here moves coins between the two sellers; season totals and final inventory "
            "are unchanged, and the score counts wins not coin margins",
            "episodes are our own live slot's public games against the matched pool, not a "
            "preregistered examiner set",
        ],
        "episodes": results,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"verdict": verdict, "controls": controls}, ensure_ascii=False))
    print(json.dumps(bounds, ensure_ascii=False))
    return 0 if verdict != "CONTROLS_FAILED_INSTRUMENT_NOT_TRUSTWORTHY" else 1


if __name__ == "__main__":
    sys.exit(main())
