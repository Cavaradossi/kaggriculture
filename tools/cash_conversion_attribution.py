"""Stage D of CARD-CASH-CONVERSION-ATTRIBUTION-20260919: account for every cash unit in an episode.

The pinned engine changes a farm's money at exactly six places: the SELL credit and the BUY_PRODUCT,
BUY_SEED and BUY_ANIMAL debits inside `_commit_unit`, plus the hire cost and the land price. All six
are reachable only from `_process_market`, so wrapping that one function and the commit function turns
final cash into an exhaustive sum instead of a guess about which mechanism might matter:

    final cash = opening + market revenue - purchases - hire spend - land spend

The identity must close with a residual of exactly zero on every episode. A nonzero residual means an
unwrapped money site exists and every share in the report is then untrustworthy, so the run fails
closed rather than reporting a percentage.

Offline research instrument. It patches the installed engine inside this process only and restores it
on exit; it never runs online and never touches production.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import kaggle_environments.envs.kaggriculture.kaggriculture as engine  # noqa: E402
from kaggle_environments import make  # noqa: E402

CARD = "CARD-CASH-CONVERSION-ATTRIBUTION-20260919"
CATEGORIES = ("market_revenue", "purchases", "hire_spend", "land_spend")
PURCHASE_OPS = ("BUY_PRODUCT", "BUY_SEED", "BUY_ANIMAL")


def source_hash(path):
    raw = open(path, "rb").read().replace(b"\r\n", b"\n")
    return hashlib.sha256(raw).hexdigest()


def require_hash(path, expected, label):
    if not os.path.exists(path):
        raise SystemExit("missing %s: %s" % (label, path))
    actual = source_hash(path)
    if actual != expected:
        raise SystemExit("%s identity mismatch: sha256=%s registered=%s" % (label, actual, expected))
    return actual


def hire_cost(hires_already_today, multiplier):
    """The engine's own curve: multiplier times the Fibonacci number indexed from one."""
    value, following = 1, 1
    for _ in range(hires_already_today):
        value, following = following, value + following
    return multiplier * value


def land_cost(unlocked_quadrants_before_purchase):
    """North-west is free and always present, so the first paid quadrant is index zero."""
    return engine.LAND_PRICES[unlocked_quadrants_before_purchase - 1]


@contextlib.contextmanager
def recording_cash_ledger():
    """Yield (fills, snapshots, settings) collecting the engine's own cash movements."""
    fills = []
    snapshots = []
    settings = {"step": None, "seat_of_farm": {}, "hire_multiplier": engine.FARM_HAND_COST_MULT}
    original_commit = engine._commit_unit
    original_market = engine._process_market

    def wrapped_commit(op, item, price, farm, private, market, shed_capacity=100):
        accepted = original_commit(op, item, price, farm, private, market, shed_capacity)
        if accepted:
            fills.append({"step": settings["step"],
                          "seat": settings["seat_of_farm"].get(id(farm)),
                          "op": op, "item": item, "price": int(price)})
        return accepted

    def wrapped_market(state, env):
        observation = state[0].observation
        settings["step"] = int(observation.get("step", 0) or 0)
        settings["seat_of_farm"] = {id(farm): index
                                    for index, farm in enumerate(observation.get("farms") or [])}
        settings["hire_multiplier"] = int((env.configuration or {})
                                          .get("farmHandCostMult", engine.FARM_HAND_COST_MULT))
        before = [{"money": int(farm["money"]),
                   "hires_today": int(farm.get("hires_today", 0) or 0),
                   "quadrants": len(farm.get("unlocked_quadrants") or [])}
                  for farm in observation.get("farms") or []]
        result = original_market(state, env)
        for seat, farm in enumerate(observation.get("farms") or []):
            snapshots.append({
                "step": settings["step"], "seat": seat,
                "money_before": before[seat]["money"], "money_after": int(farm["money"]),
                "hires_before": before[seat]["hires_today"],
                "hires_after": int(farm.get("hires_today", 0) or 0),
                "quadrants_before": before[seat]["quadrants"],
                "quadrants_after": len(farm.get("unlocked_quadrants") or []),
            })
        return result

    engine._commit_unit = wrapped_commit
    engine._process_market = wrapped_market
    try:
        yield fills, snapshots, settings
    finally:
        engine._commit_unit = original_commit
        engine._process_market = original_market


def account_seat(seat, fills, snapshots, opening_money, hire_multiplier):
    """Turn one seat's raw ledger into the four exhaustive categories plus a residual."""
    revenue_by_product = {}
    purchase_by_item = {}
    explained_by_step = {}
    for row in fills:
        if row["seat"] != seat:
            continue
        if row["op"] == "SELL":
            statistics = revenue_by_product.setdefault(row["item"], {"units": 0, "cash": 0})
            signed = row["price"]
        elif row["op"] in PURCHASE_OPS:
            statistics = purchase_by_item.setdefault(row["item"], {"units": 0, "cash": 0})
            signed = -row["price"]
        else:
            raise AssertionError("unexpected money op %r" % row["op"])
        statistics["units"] += 1
        statistics["cash"] += row["price"]
        explained_by_step[row["step"]] = explained_by_step.get(row["step"], 0) + signed

    market_revenue = sum(row["cash"] for row in revenue_by_product.values())
    purchases = sum(row["cash"] for row in purchase_by_item.values())
    hire_spend = land_spend = residual = hires = land_purchases = 0
    for snapshot in snapshots:
        if snapshot["seat"] != seat:
            continue
        movement = snapshot["money_after"] - snapshot["money_before"]
        step_residual = movement - explained_by_step.get(snapshot["step"], 0)
        new_hires = snapshot["hires_after"] - snapshot["hires_before"]
        new_quadrants = snapshot["quadrants_after"] - snapshot["quadrants_before"]
        expected_hire = sum(hire_cost(snapshot["hires_before"] + index, hire_multiplier)
                            for index in range(max(0, new_hires)))
        expected_land = sum(land_cost(snapshot["quadrants_before"] + index)
                            for index in range(max(0, new_quadrants)))
        # hiring and land both take money out, so an unexplained movement is their negative sum
        residual += step_residual + expected_hire + expected_land
        hire_spend += expected_hire
        land_spend += expected_land
        hires += max(0, new_hires)
        land_purchases += max(0, new_quadrants)

    return {
        "market_revenue": market_revenue,
        "purchases": purchases,
        "hire_spend": hire_spend,
        "land_spend": land_spend,
        "revenue_by_product": {item: dict(stats) for item, stats in revenue_by_product.items()},
        "purchase_by_item": {item: dict(stats) for item, stats in purchase_by_item.items()},
        "hires": hires,
        "land_purchases": land_purchases,
        "identity_residual": residual,
        "closing_cash_from_identity": (opening_money + market_revenue - purchases
                                       - hire_spend - land_spend),
    }


def run_episode(chassis_path, examiner_path, seed, seat, opening_money):
    os.environ["PYTHONHASHSEED"] = "0"
    from tools.isolated_file_agent import IsolatedFileAgent

    with (IsolatedFileAgent(chassis_path, reload_on_reset=True) as ours,
          IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner,
          recording_cash_ledger() as (fills, snapshots, settings)):
        pair = [ours, examiner] if seat == 0 else [examiner, ours]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(pair)
        statuses = [str(state.status) for state in env.steps[-1]]
        rewards = [float(state.reward) for state in env.steps[-1]]
        observed_opening = int(env.steps[0][seat].observation["farms"][seat]["money"])
        hire_multiplier = settings["hire_multiplier"]

    account = account_seat(seat, fills, snapshots, observed_opening or opening_money, hire_multiplier)
    account.update({
        "seed": seed, "seat": seat, "statuses": statuses,
        "final_cash": rewards[seat], "opponent_cash": rewards[1 - seat],
        "opening_money": observed_opening, "hire_multiplier": hire_multiplier,
        "fills_recorded": len([row for row in fills if row["seat"] == seat]),
        "identity_closes": (account["identity_residual"] == 0
                            and account["closing_cash_from_identity"] == rewards[seat]),
    })
    account.pop("closing_cash_from_identity")
    return account


def category_gap(reference, other):
    """Per-cluster difference of the four exhaustive categories, signed so they sum to the cash gap."""
    gaps = {
        "market_revenue": other["market_revenue"] - reference["market_revenue"],
        "purchases": reference["purchases"] - other["purchases"],
        "hire_spend": reference["hire_spend"] - other["hire_spend"],
        "land_spend": reference["land_spend"] - other["land_spend"],
    }
    gaps["total"] = sum(gaps[category] for category in CATEGORIES)
    gaps["cash_difference"] = other["final_cash"] - reference["final_cash"]
    gaps["unaccounted"] = gaps["cash_difference"] - gaps["total"]
    return gaps


def price_quantity_split(reference, other, side):
    """Split a category difference into paying a different price versus trading a different number.

    delta = sum over items of (unitsOther * priceOther - unitsReference * priceReference)
          = sum of (unitsOther - unitsReference) * priceReference   the quantity term
          + sum of unitsOther * (priceOther - priceReference)        the price term
    This is an accounting split, not an achievable counterfactual, and is never used as a prize size.
    """
    field = "revenue_by_product" if side == "revenue" else "purchase_by_item"
    reference_stats, other_stats = reference[field], other[field]
    quantity_term = price_term = 0.0
    for item in sorted(set(reference_stats) | set(other_stats)):
        ref = reference_stats.get(item, {"units": 0, "cash": 0})
        oth = other_stats.get(item, {"units": 0, "cash": 0})
        ref_price = ref["cash"] / ref["units"] if ref["units"] else 0.0
        oth_price = oth["cash"] / oth["units"] if oth["units"] else 0.0
        quantity_term += (oth["units"] - ref["units"]) * ref_price
        price_term += oth["units"] * (oth_price - ref_price)
    return {"quantity_term": quantity_term, "price_term": price_term}


def mean(values):
    return sum(values) / len(values) if values else 0


def summarise(accounts_by_chassis, reference, compared):
    seeds = sorted(set(accounts_by_chassis[reference]) & set(accounts_by_chassis[compared]))
    gaps = [category_gap(accounts_by_chassis[reference][seed], accounts_by_chassis[compared][seed])
            for seed in seeds]
    means = {key: round(mean([gap[key] for gap in gaps]), 1)
             for key in list(CATEGORIES) + ["total", "cash_difference", "unaccounted"]}
    reference_cash = mean([accounts_by_chassis[reference][seed]["final_cash"] for seed in seeds])
    total = means["total"] or 1.0
    return {
        "pairing": "%s_minus_%s" % (compared, reference),
        "clusters": len(seeds),
        "mean_cash_reference": round(reference_cash, 1),
        "mean_category_gap_cash": means,
        "gap_as_pct_of_reference_cash": {key: round(100.0 * means[key] / reference_cash, 3)
                                         for key in list(CATEGORIES) + ["cash_difference"]},
        "share_of_total_gap": {key: round(means[key] / total, 3) for key in CATEGORIES},
        "price_and_quantity_split_mean": {
            "revenue": {term: round(mean([price_quantity_split(
                accounts_by_chassis[reference][seed], accounts_by_chassis[compared][seed],
                "revenue")[term] for seed in seeds]), 1) for term in ("quantity_term", "price_term")},
            "purchases": {term: round(mean([price_quantity_split(
                accounts_by_chassis[reference][seed], accounts_by_chassis[compared][seed],
                "purchases")[term] for seed in seeds]), 1) for term in ("quantity_term", "price_term")},
        },
    }


def per_chassis_means(accounts_by_chassis):
    return {
        name: {
            "final_cash": round(mean([a["final_cash"] for a in by_seed.values()]), 1),
            "market_revenue": round(mean([a["market_revenue"] for a in by_seed.values()]), 1),
            "purchases": round(mean([a["purchases"] for a in by_seed.values()]), 1),
            "hire_spend": round(mean([a["hire_spend"] for a in by_seed.values()]), 1),
            "land_spend": round(mean([a["land_spend"] for a in by_seed.values()]), 1),
            "sell_units": round(mean([sum(stats["units"] for stats in a["revenue_by_product"].values())
                                      for a in by_seed.values()]), 1),
            "buy_units": round(mean([sum(stats["units"] for stats in a["purchase_by_item"].values())
                                     for a in by_seed.values()]), 1),
            "hires": round(mean([a["hires"] for a in by_seed.values()]), 1),
            "land_purchases": round(mean([a["land_purchases"] for a in by_seed.values()]), 2),
            "revenue_by_product_mean_cash": {
                item: round(mean([a["revenue_by_product"].get(item, {"cash": 0})["cash"]
                                  for a in by_seed.values()]), 1)
                for item in sorted({item for a in by_seed.values()
                                    for item in a["revenue_by_product"]})},
            "purchase_by_item_mean_cash": {
                item: round(mean([a["purchase_by_item"].get(item, {"cash": 0})["cash"]
                                  for a in by_seed.values()]), 1)
                for item in sorted({item for a in by_seed.values()
                                    for item in a["purchase_by_item"]})},
        } for name, by_seed in accounts_by_chassis.items()}


def self_test():
    """Synthetic ledgers, because an instrument that cannot fail cannot be trusted."""
    checks = []

    def ledger(movements):
        """movements: list of (step, seat, [(op, item, price)], extra_money, hire_delta, land_delta)."""
        fills, snapshots = [], []
        for step, seat, units, extra_money, hire_delta, land_delta in movements:
            for op, item, price in units:
                fills.append({"step": step, "seat": seat, "op": op, "item": item, "price": price})
            signed = sum(price if op == "SELL" else -price for op, item, price in units)
            before = {"money": 5000, "hires_today": 0, "quadrants": 1}
            snapshots.append({"step": step, "seat": seat,
                              "money_before": before["money"],
                              "money_after": before["money"] + signed + extra_money,
                              "hires_before": before["hires_today"],
                              "hires_after": before["hires_today"] + hire_delta,
                              "quadrants_before": before["quadrants"],
                              "quadrants_after": before["quadrants"] + land_delta})
        return fills, snapshots

    fills, snapshots = ledger([
        (10, 0, [("SELL", "WHEAT", 100), ("SELL", "WHEAT", 90)], 0, 0, 0),
        (11, 0, [("BUY_SEED", "WHEAT", 5), ("BUY_PRODUCT", "FERTILIZER", 20)], 0, 0, 0)])
    account = account_seat(0, fills, snapshots, 3000, 1)
    checks.append(("revenue and purchases are separated",
                   account["market_revenue"] == 190 and account["purchases"] == 25))
    checks.append(("identity closes on a clean ledger", account["identity_residual"] == 0))
    checks.append(("the identity reproduces the closing cash",
                   account["closing_cash_from_identity"]
                   == 3000 + 190 - 25))

    fills, snapshots = ledger([(10, 0, [("SELL", "WHEAT", 100)], 7, 0, 0)])
    account = account_seat(0, fills, snapshots, 3000, 1)
    checks.append(("an unwrapped money movement is caught, not absorbed",
                   account["identity_residual"] == 7))

    fills, snapshots = ledger([(10, 0, [], 0, 0, 0)])
    account = account_seat(0, fills, snapshots, 3000, 1)
    checks.append(("an empty episode accounts to zero",
                   account["market_revenue"] == 0 and account["identity_residual"] == 0))

    fills, snapshots = ledger([(10, 0, [("SELL", "WHEAT", 100)], -hire_cost(0, 1), 1, 0)])
    account = account_seat(0, fills, snapshots, 3000, 1)
    checks.append(("a sale and a hire in one step are told apart",
                   account["hire_spend"] == 1 and account["identity_residual"] == 0
                   and account["market_revenue"] == 100))

    step = [(20, 0, [], -(hire_cost(0, 1) + hire_cost(1, 1) + hire_cost(2, 1)) - land_cost(1),
             3, 1)]
    fills, snapshots = ledger(step)
    account = account_seat(0, fills, snapshots, 5000, 1)
    checks.append(("three successive hires cost 1+1+2", account["hire_spend"] == 4))
    checks.append(("the first paid quadrant costs 1000", account["land_spend"] == 1000))
    checks.append(("hire plus land explains the step exactly", account["identity_residual"] == 0))

    second_quadrant = {"step": 20, "seat": 0, "money_before": 5000, "money_after": 5000 - 2000,
                       "hires_before": 0, "hires_after": 0, "quadrants_before": 2,
                       "quadrants_after": 3}
    account = account_seat(0, [], [second_quadrant], 5000, 1)
    checks.append(("the second paid quadrant costs 2000",
                   account["land_spend"] == 2000 and account["identity_residual"] == 0))

    three_hires_at_five = -(hire_cost(0, 5) + hire_cost(1, 5) + hire_cost(2, 5))
    fills, snapshots = ledger([(20, 0, [], three_hires_at_five, 3, 0)])
    checks.append(("the configured hire multiplier is used, not the default",
                   account_seat(0, fills, snapshots, 5000, 5)["hire_spend"] == 20
                   and account_seat(0, fills, snapshots, 5000, 5)["identity_residual"] == 0))

    checks.append(("the identity refuses a fills row with an unknown op",
                   raises_assertion(account_seat_fills_with_unknown_op)))

    reference = {"final_cash": 100000, "market_revenue": 90000, "purchases": 20000,
                 "hire_spend": 5000, "land_spend": 15000,
                 "revenue_by_product": {"WHEAT": {"units": 900, "cash": 90000}},
                 "purchase_by_item": {"WHEAT": {"units": 200, "cash": 20000}}}
    price_only = {"final_cash": 106000, "market_revenue": 96000, "purchases": 20000,
                  "hire_spend": 5000, "land_spend": 15000,
                  "revenue_by_product": {"WHEAT": {"units": 900, "cash": 96000}},
                  "purchase_by_item": {"WHEAT": {"units": 200, "cash": 20000}}}
    gap = category_gap(reference, price_only)
    checks.append(("a pure price gain appears as revenue and closes",
                   gap["market_revenue"] == 6000 and gap["unaccounted"] == 0))
    split = price_quantity_split(reference, price_only, "revenue")
    checks.append(("a price-only change has no quantity term",
                   abs(split["quantity_term"]) < 1e-6 and abs(split["price_term"] - 6000) < 1e-6))
    volume_only = dict(price_only, revenue_by_product={"WHEAT": {"units": 960, "cash": 96000}})
    split = price_quantity_split(reference, volume_only, "revenue")
    checks.append(("a volume-only change has no price term",
                   abs(split["price_term"]) < 1e-6 and abs(split["quantity_term"] - 6000) < 1e-6))

    failed = [name for name, passed in checks if not passed]
    for name, passed in checks:
        print("%-4s %s" % ("ok" if passed else "FAIL", name))
    if failed:
        raise SystemExit("self-test failed: %s" % ", ".join(failed))
    print("%d identity checks passed" % len(checks))
    return 0


def account_seat_fills_with_unknown_op():
    fills = [{"step": 1, "seat": 0, "op": "DROP", "item": "WHEAT", "price": 1}]
    account_seat(0, fills, [], 3000, 1)


def raises_assertion(function):
    try:
        function()
    except AssertionError:
        return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--chassis", action="append", default=[],
                        help="name=absolute-path=expected-sha256, repeatable")
    parser.add_argument("--examiner", help="label=absolute-path=expected-sha256")
    parser.add_argument("--reference", default="production",
                        help="chassis every other chassis is differenced against")
    parser.add_argument("--clusters", default="0-0", help="inclusive seed lo-hi, seat zero")
    parser.add_argument("--out", default="")
    parser.add_argument("--opening-money", type=int, default=3000)
    parser.add_argument("--self-test", action="store_true")
    arguments = parser.parse_args()

    if arguments.self_test:
        return self_test()

    chassis = {}
    for spec in arguments.chassis:
        name, path, expected = spec.split("=", 2)
        absolute = os.path.abspath(path)
        chassis[name] = (absolute, require_hash(absolute, expected, name))
    examiner_label, examiner_path, examiner_sha = arguments.examiner.split("=", 2)
    examiner_path = os.path.abspath(examiner_path)
    require_hash(examiner_path, examiner_sha, examiner_label)

    low, high = (int(value) for value in arguments.clusters.split("-"))
    started = time.perf_counter()
    accounts_by_chassis = {}
    for name, (path, _) in chassis.items():
        by_seed = accounts_by_chassis.setdefault(name, {})
        for seed in range(low, high + 1):
            by_seed[seed] = run_episode(path, examiner_path, seed, 0, arguments.opening_money)
    elapsed = time.perf_counter() - started

    episodes = [account for by_seed in accounts_by_chassis.values() for account in by_seed.values()]
    broken = [account for account in episodes if not account["identity_closes"]]
    non_done = [account for account in episodes if account["statuses"] != ["DONE", "DONE"]]
    pairings = [summarise(accounts_by_chassis, arguments.reference, name)
                for name in chassis if name != arguments.reference]

    payload = {
        "schema_version": 1, "kind": "cash_conversion_attribution", "card": CARD,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(sys.argv),
        "engine_pin": "kaggle-environments==1.32.7",
        "engine_source_sha256": source_hash(os.path.join(os.path.dirname(engine.__file__),
                                                         "kaggriculture.py")),
        "examiner": {"label": examiner_label, "path": examiner_path, "source_sha256": examiner_sha},
        "chassis": {name: {"path": path, "source_sha256": sha} for name, (path, sha) in chassis.items()},
        "clusters": list(range(low, high + 1)),
        "protocol_seat": 0,
        "wall_seconds": elapsed,
        "episodes": len(episodes),
        "identity": {"episodes": len(episodes), "episodes_that_do_not_close": len(broken),
                     "closes": not broken, "non_done": len(non_done),
                     "examples": broken[:4]},
        "per_chassis_means": per_chassis_means(accounts_by_chassis),
        "pairings": pairings,
        "episodes_detail": {name: [by_seed[seed] for seed in sorted(by_seed)]
                            for name, by_seed in accounts_by_chassis.items()},
    }
    print(json.dumps({"identity": {key: value for key, value in payload["identity"].items()
                                   if key != "examples"},
                      "per_chassis_means": payload["per_chassis_means"],
                      "pairings": pairings}, indent=1, ensure_ascii=False))
    if arguments.out:
        os.makedirs(arguments.out, exist_ok=True)
        destination = os.path.join(arguments.out, "attribution.json")
        with open(destination, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=1)
        print("wrote", destination)
    if broken:
        raise SystemExit("identity did not close on %d of %d episodes, so no share here is trustworthy"
                         % (len(broken), len(episodes)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
