"""CARD-TOWN-DRAIN-PRICE-PATH-20260921: what the town drinks, and what that pays a seller.

The sell-timing family has been priced flat on our own games eight times over. This
instrument asks the field instead. On a recorded episode, a step where neither seat
issues a positive market order is a clean read on the town's withdrawal: nothing else
touches market inventory there, so the observed inventory drop *is* the drain and the
observed price move *is* the drain's price effect. Two numbers fall out - the rate the
town consumes at, and the carry a deferred sale can earn from it.

Four quantities are written down as formulas before any episode is read, and none is
fitted: the pinned engine curve at the visible inventory (a sufficiency check, not a
forecast), price persistence from the earlier observation, a forecast that subtracts the
town units the *visible* shop list implies before the target step, and the legacy
base x 0.6 season-plan booking. Forecast errors are measured on every step, which is the
consumer's real condition; the drain and carry tables are restricted to order-free steps,
which is the only place the identity holds.

Offline tooling. Never imported by online code, and it writes no engine state.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.replay_io import ReplayError, load_episode  # noqa: E402
from tools.sell_price_calibration import load_engine_module  # noqa: E402

CARD = "CARD-TOWN-DRAIN-PRICE-PATH-20260921"
ORDER_VERBS = ("BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL")
SHOP_INTERVAL = 4
CENTRE_INTERVAL = 24
TURNS_PER_DAY = 24
DAY_BUCKETS = ((0, 4), (5, 9), (10, 14), (15, 19), (20, 24), (25, 29))
STEP_AHEAD, DAY_AHEAD = "step_ahead", "day_ahead"
HORIZONS = (STEP_AHEAD, DAY_AHEAD)
PREDICTORS = ("persist", "drain_forecast", "book")
ENGINE_VERSION = "1.32.7"
COHORTS_ROOT = os.path.join(ROOT, "replay", "reference")
MIN_EPISODES = 40
G1_TOP3_COVERAGE = 0.90
G1_PASS_ITEMS = 7
G2_PASS_ITEMS = 7
G2_RATIO = 0.5
H2_STANDS_BELOW = 0.02
REOPENS_AT = 0.05

_engine = None


def engine():
    global _engine
    if _engine is None:
        _engine, _ = load_engine_module()
    return _engine


def child(table, key):
    node = table.get(key)
    if node is None:
        node = table[key] = {}
    return node


def increase(table, key):
    table[key] = table.get(key, 0) + 1


def merge(target, source):
    for key, value in source.items():
        if isinstance(value, dict):
            merge(child(target, key), value)
        else:
            target[key] = target.get(key, 0) + value
    return target


def merge_bounds(target, source):
    for item, bounds in source.items():
        node = child(target, item)
        node["min"] = min(node.get("min", bounds["min"]), bounds["min"])
        node["max"] = max(node.get("max", bounds["max"]), bounds["max"])
    return target


def median_of(counts):
    total = sum(counts.values())
    if not total:
        return None
    wanted, running = total / 2.0, 0
    for key in sorted(counts, key=int):
        running += counts[key]
        if running >= wanted:
            return int(key)
    return None


def top_coverage(counts, keep):
    total = sum(counts.values())
    if not total:
        return 0.0
    return sum(sorted(counts.values(), reverse=True)[:keep]) / total


def ticks_in(start, span, interval):
    """How many of the steps start .. start+span-1 land on a town withdrawal tick."""
    return (start + span - 1) // interval - (start - 1) // interval


def episode_id_from_name(name):
    match = re.search(r"episode-(\d+)", name)
    return int(match.group(1)) if match else None


def split_of(episode_id):
    bucket = hashlib.sha256(str(int(episode_id)).encode("utf-8")).digest()[0] % 4
    return {0: "holdout", 1: "validation"}.get(bucket, "train")


def discover_cohorts():
    """Every reference cohort with its episode files, lowest episode id first."""
    cohorts = {}
    if not os.path.isdir(COHORTS_ROOT):
        return cohorts
    for name in sorted(os.listdir(COHORTS_ROOT)):
        folder = os.path.join(COHORTS_ROOT, name, "episodes")
        if not os.path.isdir(folder):
            continue
        found = [(episode_id_from_name(entry), os.path.join(folder, entry))
                 for entry in sorted(os.listdir(folder))
                 if entry.endswith(".json") or entry.endswith(".json.gz")]
        found = [row for row in found if row[0] is not None]
        if found:
            cohorts[name] = sorted(found)
    return cohorts


def select_episodes(cap_total, cap_per_cohort, cohorts):
    """A per-cohort cap keeps the reading field-wide instead of one large pool."""
    live = {name: rows for name, rows in cohorts.items() if rows}
    per_cohort = max(1, min(cap_per_cohort, cap_total // max(1, len(live))))
    selected, inventory = [], {}
    for name, rows in sorted(live.items()):
        inventory[name] = {"episodes_stored": len(rows), "selected": min(len(rows), per_cohort),
                           "module_versions": None}
        selected.extend((name, episode_id, path) for episode_id, path in rows[:per_cohort])
    return sorted(selected)[:cap_total], inventory


def market_view(seat):
    if not isinstance(seat, dict):
        return None
    obs = seat.get("observation")
    market = obs.get("market") if isinstance(obs, dict) else None
    if not isinstance(market, dict):
        return None
    inventory, prices = market.get("inventory"), market.get("prices")
    if not isinstance(inventory, dict) or not isinstance(prices, dict):
        return None
    town = obs.get("town") if isinstance(obs.get("town"), dict) else {}
    return {"step": obs.get("step"), "inventory": inventory, "prices": prices,
            "shops": town.get("unlocked_shops") or []}


def seat_market_lists(row):
    """Per-seat market lists; a seat with no action counts as issuing nothing."""
    lists, missing = [], 0
    for seat in row[:2]:
        action = seat.get("action") if isinstance(seat, dict) else None
        if not isinstance(action, dict):
            missing += 1
            lists.append([])
        else:
            market = action.get("market")
            lists.append(market if isinstance(market, list) else [])
    return lists, missing


def order_free(lists):
    for market in lists:
        for order in market:
            if not isinstance(order, list) or len(order) < 3 or order[0] not in ORDER_VERBS:
                continue
            try:
                quantity = int(order[2])
            except (TypeError, ValueError):
                continue
            if quantity > 0:
                return False
    return True


def shop_rate_per_tick(shops):
    """Units per product per shop tick, from the shop list an agent can actually see."""
    rate = {}
    for shop in shops:
        products = engine().SHOPS.get(shop)
        if not products:
            continue
        for item in products:
            rate[item] = rate.get(item, 0) + (2 if len(products) == 1 else 1)
    return rate


def forecast_inventory(view, item, span):
    """Inventory the visible shop list implies at the target step, assuming no orders."""
    rate = shop_rate_per_tick(view["shops"])
    start = int(view["step"])
    withdrawn = rate.get(item, 0) * ticks_in(start, span, SHOP_INTERVAL)
    if item in engine().TOWN_CENTER_PRODUCTS:
        withdrawn += ticks_in(start, span, CENTRE_INTERVAL)
    return int(view["inventory"][item]) - withdrawn


def new_error_slot():
    return {"n": 0, "abs_sum": 0, "signed_sum": 0, "exact": 0}


def error_slot(parent, predictor):
    slot = child(parent, predictor)
    if "n" not in slot:
        slot.update(new_error_slot())
    return slot


def record_error(slot, predicted, actual):
    error = int(predicted) - int(actual)
    slot["n"] += 1
    slot["abs_sum"] += abs(error)
    slot["signed_sum"] += error
    slot["exact"] += 1 if error == 0 else 0


def day_bucket(step):
    day = int(step) // TURNS_PER_DAY
    for (lo, hi), label in zip(DAY_BUCKETS, ["day_%02d_%02d" % pair for pair in DAY_BUCKETS]):
        if lo <= day <= hi:
            return label
    return "beyond"


def census_episode(path, cohort):
    pinned = engine()
    products = tuple(sorted(pinned.PRODUCTS))
    replay = load_episode(path)
    out = {
        "episode_id": int(replay["info"]["EpisodeId"]), "cohort": cohort,
        "module_version": replay.get("module_version"),
        "team_names": list(replay["info"]["TeamNames"][:2]),
        "observations": 0, "step_index_mismatches": 0, "seat_view_mismatches": 0,
        "order_free_steps": 0, "order_free_steps_with_missing_action": 0,
        "market_active_steps": 0, "order_free_supply_rises": 0,
        "residue_same_step": {}, "errors": {}, "drain_order_free": {},
        "carry_by_day_bucket": {}, "inventory_bounds": {}, "price_floor_rows": {},
    }
    views, free_at, missing_at = [], [], []
    for row in replay["steps"]:
        left = market_view(row[0])
        right = market_view(row[1]) if len(row) > 1 else None
        lists, missing = seat_market_lists(row)
        if left is None:
            views.append(None)
        else:
            if right is not None and right["inventory"] != left["inventory"]:
                out["seat_view_mismatches"] += 1
            views.append(left)
        free_at.append(left is not None and order_free(lists))
        missing_at.append(missing > 0)

    # Recorded layout, verified on stored episodes (t0 contract test): the action in row i was
    # decided on the observation in row i-1 and its effects appear in the observation in row i.
    # So row i drives the transition views[i-1] -> views[i], and the engine step whose town tick
    # fires inside that transition is i-1. Under the opposite pairing the inventory identity
    # breaks: 58-91 order-free rows per episode gain supply, which no engine path allows.
    for index, view in enumerate(views):
        if view is None or view["step"] is None:
            continue
        if int(view["step"]) != index:
            out["step_index_mismatches"] += 1
            continue
        out["observations"] += 1
        out["order_free_steps"] += 1 if free_at[index] else 0
        out["market_active_steps"] += 0 if free_at[index] else 1
        if free_at[index] and missing_at[index]:
            out["order_free_steps_with_missing_action"] += 1
        for item in products:
            if item not in view["inventory"] or item not in view["prices"]:
                continue
            inventory, price = int(view["inventory"][item]), int(view["prices"][item])
            bounds = child(out["inventory_bounds"], item)
            bounds["min"] = min(bounds.get("min", inventory), inventory)
            bounds["max"] = max(bounds.get("max", inventory), inventory)
            if price <= pinned.PRICE_FLOOR:
                increase(out["price_floor_rows"], item)
            increase(child(out["residue_same_step"], item),
                     str(price - pinned.market_price(item, inventory)))

    for decision in range(len(views) - 1):
        view, later, outcome = views[decision], views[decision + 1], decision + 1
        if view is None or later is None:
            continue
        for item in products:
            if item not in view["prices"] or item not in later["prices"]:
                continue
            if item not in view["inventory"] or item not in later["inventory"]:
                continue
            observed = int(view["prices"][item])
            actual = int(later["prices"][item])
            item_errors = child(child(out["errors"], STEP_AHEAD), item)
            record_error(error_slot(item_errors, "persist"), observed, actual)
            record_error(error_slot(item_errors, "drain_forecast"),
                         pinned.market_price(item, forecast_inventory(view, item, 1)), actual)
            record_error(error_slot(item_errors, "book"),
                         round(pinned.MARKET_PARAMS[item]["base"] * 0.6), actual)
            if not free_at[outcome]:
                continue
            tick = ("shop_and_centre" if decision % CENTRE_INTERVAL == 0
                    else "shop_only" if decision % SHOP_INTERVAL == 0 else "none")
            consumed = int(view["inventory"][item]) - int(later["inventory"][item])
            if consumed < 0:
                # Only a committed sale can add supply, so this canary means the action and
                # observation rows are paired wrongly again.
                out["order_free_supply_rises"] += 1
            increase(child(child(child(out["drain_order_free"], item), tick), "units_consumed"),
                     str(consumed))
            increase(child(child(child(out["drain_order_free"], item), tick),
                           "price_delta"), str(actual - observed))
            if tick != "none":
                increase(child(child(out["carry_by_day_bucket"], item), day_bucket(decision)),
                         str(actual - observed))

    for decision in range(len(views) - TURNS_PER_DAY):
        view, later = views[decision], views[decision + TURNS_PER_DAY]
        if view is None or later is None:
            continue
        for item in products:
            if item not in view["prices"] or item not in later["prices"]:
                continue
            actual = int(later["prices"][item])
            item_errors = child(child(out["errors"], DAY_AHEAD), item)
            record_error(error_slot(item_errors, "persist"), int(view["prices"][item]), actual)
            record_error(error_slot(item_errors, "drain_forecast"),
                         pinned.market_price(item, forecast_inventory(view, item, TURNS_PER_DAY)),
                         actual)
            record_error(error_slot(item_errors, "book"),
                         round(pinned.MARKET_PARAMS[item]["base"] * 0.6), actual)
    return out


def aggregate(records):
    total = {"by_split": {}}
    for record in records:
        bucket = child(child(total, "by_split"), split_of(record["episode_id"]))
        bucket["episodes"] = bucket.get("episodes", 0) + 1
        for field in ("observations", "order_free_steps", "market_active_steps",
                      "order_free_steps_with_missing_action", "seat_view_mismatches",
                      "step_index_mismatches", "order_free_supply_rises"):
            bucket[field] = bucket.get(field, 0) + record[field]
        for table in ("residue_same_step", "drain_order_free", "carry_by_day_bucket",
                      "price_floor_rows", "errors"):
            merge(child(bucket, table), record[table])
        merge_bounds(child(bucket, "inventory_bounds"), record["inventory_bounds"])
    return total


def error_stats(slot):
    n = slot["n"]
    return {"rows": n,
            "mean_abs": round(slot["abs_sum"] / n, 2) if n else None,
            "mean_bias": round(slot["signed_sum"] / n, 2) if n else None,
            "exact_share": round(slot["exact"] / n, 4) if n else None}


def gate_read(bucket, products):
    reading = {}
    ticks_per_day = TURNS_PER_DAY // SHOP_INTERVAL
    for item in products:
        residue = bucket["residue_same_step"].get(item, {})
        row = {"residue_rows": sum(residue.values()),
               "residue_top3_coverage": round(top_coverage(residue, 3), 4),
               "residue_median": median_of(residue),
               "residue_mode_share": round(top_coverage(residue, 1), 4)}
        row["g1_sufficient"] = row["residue_top3_coverage"] >= G1_TOP3_COVERAGE
        for horizon in HORIZONS:
            items = bucket["errors"].get(horizon, {})
            for predictor in PREDICTORS:
                for key, value in error_stats(items.get(item, {}).get(
                        predictor, new_error_slot())).items():
                    row["%s_%s_%s" % (horizon, predictor, key)] = value
            persist = row["%s_persist_mean_abs" % horizon]
            forecast = row["%s_drain_forecast_mean_abs" % horizon]
            row["%s_forecast_advantage" % horizon] = (
                round(forecast / persist, 4) if persist and forecast is not None else None)
        row["g2_beats_persistence"] = bool(
            row["day_ahead_forecast_advantage"] is not None
            and row["day_ahead_forecast_advantage"] <= G2_RATIO)
        carry = {}
        for label, counts in bucket["carry_by_day_bucket"].get(item, {}).items():
            per_tick = median_of(counts)
            carry[label] = {"median_price_delta_per_tick": per_tick,
                            "median_price_points_per_day": (per_tick or 0) * ticks_per_day,
                            "percent_of_base_per_day": round(
                                100.0 * (per_tick or 0) * ticks_per_day
                                / engine().MARKET_PARAMS[item]["base"], 3)}
        row["carry_by_day_bucket"] = carry
        season = [value["percent_of_base_per_day"] for value in carry.values()]
        row["carry_percent_of_base_per_day"] = max(season) if season else None
        row["h2_no_carry"] = bool(row["carry_percent_of_base_per_day"] is not None
                                  and row["carry_percent_of_base_per_day"]
                                  < 100.0 * H2_STANDS_BELOW)
        row["reopens_family"] = bool(row["carry_percent_of_base_per_day"] is not None
                                     and row["carry_percent_of_base_per_day"]
                                     >= 100.0 * REOPENS_AT)
        reading[item] = row
    return reading


def drain_read(bucket, products):
    out = {}
    for item in products:
        ticks = {}
        for tick, tables in bucket["drain_order_free"].get(item, {}).items():
            consumed = tables.get("units_consumed", {})
            rows = sum(consumed.values())
            ticks[tick] = {
                "rows": rows,
                "median_units_consumed": median_of(consumed),
                "mean_units_consumed": round(sum(int(k) * v for k, v in consumed.items()) / rows, 3)
                if rows else None,
                "max_units_consumed": max(int(k) for k in consumed) if consumed else None,
                "median_price_delta": median_of(tables.get("price_delta", {})),
            }
        out[item] = ticks
    return out


def decide(counts, g1_items, g2_items, reopening):
    if counts["expected"] != counts["parsed"] + counts["failed"]:
        return "TOOL_STOPPED_INCOMPLETE_COVERAGE"
    if counts["parsed_on_pinned_version"] < MIN_EPISODES:
        return "INSUFFICIENT_1_32_7_COVERAGE"
    if len(g1_items) < G1_PASS_ITEMS:
        return "DECIDED_PRIOR_NOT_USABLE_DIFFUSE_RESIDUE"
    if len(g2_items) < G2_PASS_ITEMS:
        return "DECIDED_PRIOR_NOT_USABLE_NO_GAIN_OVER_PERSISTENCE"
    return "DECIDED_PRIOR_USABLE_CARRY_OPEN" if reopening else "DECIDED_PRIOR_USABLE_CARRY_CLOSED"


def scan_versions(rows, workers):
    def one(row):
        try:
            return str(load_episode(row[1]).get("module_version"))
        except (ReplayError, ValueError, KeyError, OSError):
            return "unreadable"
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        counts = {}
        for version in pool.map(one, rows):
            counts[version] = counts.get(version, 0) + 1
    return counts


def load_cache(cache_dir, selected):
    cached, pending = {}, []
    for cohort, episode_id, path in selected:
        cache = os.path.join(cache_dir, "%d.json" % episode_id)
        if os.path.isfile(cache):
            with open(cache, encoding="utf-8") as handle:
                cached[episode_id] = json.load(handle)
        else:
            pending.append((cohort, episode_id, path))
    return cached, pending


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=os.path.join(
        ROOT, "src", "agent", "experiments", "results", "town_drain_price_path_20260921"))
    parser.add_argument("--cap-total", type=int, default=200)
    parser.add_argument("--cap-per-cohort", type=int, default=40)
    parser.add_argument("--limit", type=int, default=0, help="dry run: only this many episodes")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--scan-versions", action="store_true",
                        help="load every stored episode once to record its engine version")
    args = parser.parse_args()

    print("repository root:", ROOT)
    pinned, module_path = load_engine_module()
    print("engine module:", module_path)
    if not os.path.isfile(os.path.join(ROOT, "docs", "PROBLEM_MAP.md")):
        raise SystemExit("root probe failed: docs/PROBLEM_MAP.md unreachable from %s" % ROOT)
    products = tuple(sorted(pinned.PRODUCTS))
    if len(products) != 9:
        raise SystemExit("engine exposes %d products, expected 9" % len(products))

    cohorts = discover_cohorts()
    selected, inventory = select_episodes(args.cap_total, args.cap_per_cohort, cohorts)
    if args.limit:
        selected = selected[:args.limit]
    print("cohorts:", json.dumps({name: row["episodes_stored"] for name, row in inventory.items()}))
    print("selected episodes:", len(selected))
    if args.scan_versions:
        for name, rows in sorted(cohorts.items()):
            inventory[name]["module_versions"] = scan_versions(rows, args.workers)
            print("versions", name, inventory[name]["module_versions"])

    cache_dir = os.path.join(args.out, "per_episode")
    os.makedirs(cache_dir, exist_ok=True)
    cached, pending = load_cache(cache_dir, selected)

    def run(job):
        cohort, episode_id, path = job
        try:
            record = census_episode(path, cohort)
        except Exception as error:
            return episode_id, None, "%s: %s" % (type(error).__name__, error)
        with open(os.path.join(cache_dir, "%d.json" % record["episode_id"]),
                  "w", encoding="utf-8") as handle:
            json.dump(record, handle, ensure_ascii=False)
        return record["episode_id"], record, None

    failed = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for episode_id, record, error in pool.map(run, pending):
            if error is not None:
                failed.append({"episode_id": episode_id, "error": error})
                print("FAILED", episode_id, error)
            else:
                cached[episode_id] = record
    selected_ids = {episode_id for _, episode_id, _ in selected}
    for episode_id in cached:
        if episode_id not in selected_ids:
            failed.append({"episode_id": episode_id, "error": "cached episode outside selection"})

    counts = {
        "expected": len(selected), "parsed": len(cached), "failed": len(failed),
        "parsed_on_pinned_version": sum(1 for row in cached.values()
                                        if row.get("module_version") == ENGINE_VERSION),
    }
    totals = aggregate([cached[key] for key in sorted(cached)])
    empty = {"episodes": 0, "observations": 0, "order_free_steps": 0, "market_active_steps": 0,
             "order_free_steps_with_missing_action": 0, "seat_view_mismatches": 0,
             "step_index_mismatches": 0, "order_free_supply_rises": 0,
             "residue_same_step": {}, "drain_order_free": {},
             "carry_by_day_bucket": {}, "price_floor_rows": {}, "errors": {},
             "inventory_bounds": {}}
    splits = {name: dict(empty, **block) for name, block in totals["by_split"].items()}
    reads = {name: gate_read(block, products) for name, block in splits.items()}
    train, holdout = reads.get("train", {}), reads.get("holdout", {})
    g1_items = sorted(item for item, row in train.items() if row["g1_sufficient"])
    g2_items = sorted(item for item, row in holdout.items() if row["g2_beats_persistence"])
    reopening = sorted(item for item, row in holdout.items() if row["reopens_family"])
    decision = decide(counts, g1_items, g2_items, reopening)
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()

    census = {
        "schema_version": 1, "kind": "town_drain_price_path_census", "card": CARD,
        "captured_at": now,
        "source": "python tools/town_drain_price_census.py --scan-versions",
        "engine_pin": ENGINE_VERSION, "engine_module_path": module_path,
        "counts": counts, "cohort_inventory": inventory,
        "split_rule": "sha256(EpisodeId)[0] mod 4: 0 holdout, 1 validation, 2-3 train",
        "failed": failed,
        "integrity": {name: {field: block[field] for field in
                             ("episodes", "observations", "order_free_steps",
                              "market_active_steps", "order_free_steps_with_missing_action",
                              "seat_view_mismatches", "step_index_mismatches",
                              "order_free_supply_rises", "inventory_bounds",
                              "price_floor_rows")}
                      for name, block in splits.items()},
        "drain_order_free_on_train": {name: drain_read(block, products)
                                      for name, block in splits.items()},
        "gates": {
            "G0_coverage_pass": counts["expected"] == counts["parsed"] + counts["failed"]
            and counts["parsed_on_pinned_version"] >= MIN_EPISODES,
            "G1_products_sufficient_on_train": g1_items,
            "G2_products_forecast_beats_persistence_on_holdout": g2_items,
            "G3_carry_percent_of_base_per_day_on_holdout": {
                item: row["carry_percent_of_base_per_day"] for item, row in holdout.items()},
            "G3_reopening_products": reopening,
            "G3_h2_stands_for_every_product": bool(holdout) and all(
                row["h2_no_carry"] for row in holdout.values()),
        },
        "read_train": train, "read_validation": reads.get("validation", {}),
        "read_holdout": holdout,
        "decision": decision,
    }
    with open(os.path.join(args.out, "census.json"), "w", encoding="utf-8") as handle:
        json.dump(census, handle, indent=1, ensure_ascii=False)
    with open(os.path.join(args.out, "decision.json"), "w", encoding="utf-8") as handle:
        json.dump({"card": CARD, "captured_at": now, "decision": decision, "counts": counts,
                   "g1_products": g1_items, "g2_products": g2_items,
                   "reopening_products": reopening,
                   "carry_percent_of_base_per_day": census["gates"][
                       "G3_carry_percent_of_base_per_day_on_holdout"]},
                  handle, indent=1, ensure_ascii=False)

    print(json.dumps({"counts": counts, "decision": decision, "g1": g1_items, "g2": g2_items,
                      "reopening": reopening,
                      "carry_percent_of_base_per_day": census["gates"][
                          "G3_carry_percent_of_base_per_day_on_holdout"],
                      "forecast_advantage_day_ahead": {
                          item: row["day_ahead_forecast_advantage"]
                          for item, row in holdout.items()}},
                     indent=1, ensure_ascii=False))
    rises = sum(block["order_free_supply_rises"] for block in splits.values())
    print("order-free supply rises (must be 0):", rises)
    if counts["expected"] != counts["parsed"] + counts["failed"] or rises:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
