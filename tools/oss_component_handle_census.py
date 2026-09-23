"""Handle census: can the three registered arms touch anything on the frozen base?

CARD-OSS-COMPONENT-INTEGRATION-ONTO-LADDER-BASE-20260923, gate G1 first half. An arm whose action
surface the base never emits would burn 64 games to read 0.0, so each candidate handle is counted
on real episodes before any port is written. Seeds here are outside the registered band; nothing
in this file is an outcome measurement.

    python tools/oss_component_handle_census.py --seeds 7100-7105
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import random
import sys
import tarfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "dist/oss-refresh-20260922/pipe18.tar.gz"
MEMBER_SHA256 = "a4a563c66ea84746cdb5b18341e78d97677ba5a8cef67e9a157afdaf1d6207d7"
CACHE = ROOT / ".panel/pipe18/main.py"
IDLE_STRING_VERBS = {None, "", "PASS"}
TRACKED_WORKER_VERBS = {"PICKUP", "PLACE", "HARVEST", "PLANT", "FEED", "DIG", "WATER"}


def is_idle(verb) -> bool:
    if isinstance(verb, (list, tuple, dict)):
        return not verb
    return verb in IDLE_STRING_VERBS


def base_source() -> Path:
    """Extract the frozen base from the tracked package, or reuse a cache that still matches it."""
    if CACHE.exists() and hashlib.sha256(CACHE.read_bytes()).hexdigest() == MEMBER_SHA256:
        return CACHE
    with tarfile.open(PACKAGE, "r:gz") as bundle:
        member = next(info for info in bundle.getmembers() if Path(info.name).name == "main.py")
        handle = bundle.extractfile(member)
        assert handle is not None
        payload = handle.read()
    if hashlib.sha256(payload).hexdigest() != MEMBER_SHA256:
        raise SystemExit(f"{PACKAGE.name} no longer carries the frozen base bytes")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_bytes(payload)
    return CACHE


def load_base():
    path = base_source()
    spec = importlib.util.spec_from_file_location("oss_component_base", str(path))
    assert spec is None or spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["oss_component_base"] = module
    spec.loader.exec_module(module)
    return module


def parse_seeds(text):
    if "-" in text:
        low, high = (int(part) for part in text.split("-", 1))
        return list(range(low, high + 1))
    return [int(part) for part in text.split(",") if part]


def market_prices(observation):
    """{item: (price, visible inventory)}; this build publishes market as {prices, inventory}."""
    table = observation.get("market") or {}
    prices = table.get("prices") if isinstance(table, dict) else None
    stock = table.get("inventory") if isinstance(table, dict) else None
    if not isinstance(prices, dict):
        return {}
    stock = stock if isinstance(stock, dict) else {}
    return {item: (price, stock.get(item)) for item, price in prices.items()}


def shop_offers(observation):
    shops = observation.get("town", {}).get("unlocked_shops") or []
    offers = []
    for shop in shops:
        if isinstance(shop, dict):
            offers.append(shop.get("item") or shop.get("name"))
        elif isinstance(shop, (list, tuple)) and shop:
            offers.append(shop[0])
        else:
            offers.append(shop)
    return [offer for offer in offers if offer]


def examiner(spec: str):
    """`pass`, or an opponent file. A directory is resolved to its main.py and a seat that never
    acted is treated as a broken run, not as a cheap control: an examiner fed as a directory used
    to play as a silent no-op and every reading looked plausible."""
    if spec == "pass":
        return "pass", spec
    path = Path(spec)
    if path.is_dir():
        path = path / "main.py"
    if not path.exists():
        raise SystemExit(f"no opponent agent at {spec}")
    return str(path), path.as_posix()


def census_episode(base, seed, opponent="pass"):
    from kaggle_environments import make

    seen = Counter()
    order_items = Counter()
    animal_orders = Counter()
    worker_verbs = Counter()
    idle_slots = Counter()
    shock_windows = []
    shop_days = Counter()
    schema = {}

    def agent(observation, configuration):
        step = int(observation["step"])
        if step in (0, 24):
            schema.setdefault(str(step), sorted(observation))
        action = base.agent(observation, configuration)
        for order in action.get("market") or []:
            parts = order if isinstance(order, (list, tuple)) else [order]
            kind = parts[0] if parts and parts[0] else None
            item = parts[1] if len(parts) > 1 else None
            seen["market_orders"] += 1
            if kind is None:
                seen["orders_without_a_verb"] += 1
                continue
            order_items[str(kind)] += 1
            if "ANIMAL" in str(kind):
                animal_orders[str(item)] += 1
            if "PRODUCT" in str(kind) and item:
                order_items[f"{kind}:{item}"] += 1
        hands = action.get("hands") or []
        farmer = (action.get("farmer") or [None])[0]
        for hand in hands:
            verb = hand[0] if isinstance(hand, (list, tuple)) and hand else hand
            if is_idle(verb) and not is_idle(farmer):
                idle_slots["hand_idle_while_farmer_works"] += 1
        for slot in [farmer, *(action.get("hands") or [])]:
            verb = slot[0] if isinstance(slot, (list, tuple)) and slot else slot
            if isinstance(verb, str) and verb in TRACKED_WORKER_VERBS:
                subject = slot[1] if isinstance(slot, (list, tuple)) and len(slot) > 1 else "-"
                worker_verbs[f"{verb}:{subject}"] += 1
        idle_slots["hand_slots_seen"] += len(hands)
        prices = market_prices(observation)
        if prices:
            shed = (observation.get("private") or {}).get("shed") or {}
            market_stock = (observation.get("market") or {}).get("inventory") or {}
            wheat = prices.get("WHEAT")
            if wheat and wheat[0] is not None:
                shock_windows.append((step, round(float(wheat[0]), 3),
                                      int(shed.get("WHEAT", 0) or 0),
                                      int(market_stock.get("WHEAT", 0) or 0)))
        if step % 24 == 0:
            offers = shop_offers(observation)
            for offer in offers:
                shop_days[str(offer)] += 1
        return action
    environment = make("kaggriculture", configuration={"seed": seed})
    seat, used = examiner(opponent)
    environment.run([agent, seat])
    states = environment.state
    if seat != "pass" and not states[1].reward:
        raise SystemExit(f"the opponent seat earned nothing ({used}): refusing to read a no-op "
                         "seat as an examiner")
    steps = len(environment.steps) - 1
    # The shock handle is measured against this episode's own median wheat price: an absolute
    # threshold would just be a constant sitting above or below every step of every season.
    prices_seen = sorted(row[1] for row in shock_windows)
    median = prices_seen[len(prices_seen) // 2] if prices_seen else 0.0
    stocks_seen = sorted(row[3] for row in shock_windows)
    thin_stock = stocks_seen[len(stocks_seen) // 4] if stocks_seen else 0
    high = [row for row in shock_windows if median and row[1] >= 1.3 * median]
    return {
        "seed": seed,
        "steps": steps,
        "statuses": [str(state.status) for state in states],
        "our_money": states[0].reward,
        "opponent_money": states[1].reward,
        "opponent_agent": used,
        "market_orders_emitted": seen["market_orders"],
        "orders_without_a_verb": seen["orders_without_a_verb"],
        "orders_by_kind": dict(order_items),
        "animal_buy_orders_by_item": dict(animal_orders),
        "worker_verbs_emitted": dict(worker_verbs),
        "hand_slots_seen": idle_slots["hand_slots_seen"],
        "hand_idle_while_farmer_works": idle_slots["hand_idle_while_farmer_works"],
        "shop_items_seen_on_day_starts": dict(shop_days),
        "wheat_price_samples_step_price_our_stock_market_stock": shock_windows[:10],
        "wheat_price_min": prices_seen[0] if prices_seen else None,
        "wheat_price_max": prices_seen[-1] if prices_seen else None,
        "wheat_median_price": median,
        "wheat_market_inventory_quarterile": thin_stock,
        "wheat_steps_price_ge_1_3x_median": len(high),
        "wheat_steps_price_high_and_our_shed_ge_8": sum(1 for row in high if row[2] >= 8),
        "wheat_steps_price_high_and_market_thin": sum(1 for row in high if row[3] <= thin_stock),
        "observation_keys": schema,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seeds", default="7100-7105")
    parser.add_argument("--opponent", default="pass",
                        help="'pass' or a directory holding main.py; a price handle measured "
                             "against a passive seat is not the handle seen in a real panel")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    base = load_base()
    episodes = [census_episode(base, seed, args.opponent) for seed in parse_seeds(args.seeds)]
    document = {
        "kind": "handle_census",
        "card_id": "CARD-OSS-COMPONENT-INTEGRATION-ONTO-LADDER-BASE-20260923",
        "base_member_sha256": MEMBER_SHA256,
        "opponent": args.opponent,
        "seeds_note": "outside the registered band 2400600-2400663; diagnostics only",
        "episodes": episodes,
    }
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text[:6000])


if __name__ == "__main__":
    random.seed(0)
    main()
