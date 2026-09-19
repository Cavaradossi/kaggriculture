#!/usr/bin/env python3
"""CARD-TAPE-COMPILER-LAYER-20260919, stage S3 mechanism test: does our own selling move the quote?

The overlay this stage would add is only worth writing if the mechanism exists. The claim is narrow:
FERTILIZER has no town sink and is listed by no shop, so the only flow that moves its quote is
participants' own orders; if that is true, halving our sell quantity must leave our own quote higher
in the affected window. If the price path does not respond, the impact term is fiction here and the
overlay must not be added.

What this measures is the price path, not realised revenue. The engine books a partially filled order
into the same ledger bucket as a purchase, so revenue per unit sold is not separable in a trace
(documented boundary in docs/MODELING.md and docs/PROBLEM_MAP.md); the price path is observable, and
it is the quantity an impact-aware seller actually controls.

Arms are paired by seed, which is the only comparison the seed cluster supports.

Offline research instrument. It never patches the engine and never edits the entry point on disk.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from collections import defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-TAPE-COMPILER-LAYER-20260919"
ENTRY_POINT = os.path.join(ROOT, "main.py")
TAPES_FILE = os.path.join(ROOT, "actions.json")
CALL_ANCHOR = '        action["market"] = action["market"][:MAX_ORDERS]\n'
MECHANISM_PRESENT_PRICE_SHIFT = 0.01  # one percent of the quoted price, in our favour when we hold back


THROTTLE_HELPER = '''

def throttle_sell(action, item, keep_numerator, keep_denominator):
    """Shrink our own sell orders for one item; leave every other order untouched."""
    scaled = []
    for order in action.get("market") or []:
        if len(order) >= 3 and order[0] == "SELL" and order[1] == item:
            quantity = max(1, int(order[2]) * keep_numerator // keep_denominator)
            scaled.append([order[0], order[1], quantity] + list(order[3:]))
        else:
            scaled.append(list(order))
    action["market"] = scaled
'''


def throttled_entry_source(item, keep_numerator, keep_denominator, source=None):
    if source is None:
        with open(ENTRY_POINT, encoding="utf-8") as handle:
            source = handle.read()
    if CALL_ANCHOR not in source:
        raise ValueError("entry point no longer trims its order list where this probe expects")
    patched = source.replace(CALL_ANCHOR, CALL_ANCHOR + "        throttle_sell(action, %r, %d, %d)\n"
                              % (item, keep_numerator, keep_denominator))
    return patched + THROTTLE_HELPER


def price_path(steps, seat, item, window):
    start, end = window
    values = []
    for index in range(start, min(end, len(steps))):
        record = steps[index][seat]
        view = (record or {}).get("observation") if isinstance(record, dict) \
            else getattr(record, "observation", None)
        market = (view or {}).get("market") if isinstance(view, dict) else getattr(view, "market", None)
        prices = (market or {}).get("prices") if isinstance(market, dict) else getattr(market, "prices", None)
        if prices and item in prices:
            values.append(float(prices[item]))
    return values


def run_arm(entry_path, opponent_path, our_seat, seed, item, window):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    ours = IsolatedFileAgent(entry_path, reload_on_reset=True)
    opponent = IsolatedFileAgent(opponent_path, reload_on_reset=True)
    with ours, opponent:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, opponent] if our_seat == 0 else [opponent, ours])
    steps = environment.steps
    last = steps[-1][our_seat]
    view = (last or {}).get("observation") if isinstance(last, dict) else getattr(last, "observation", None)
    farms = (view or {}).get("farms") if isinstance(view, dict) else getattr(view, "farms", None)
    money = float((farms[our_seat] or {}).get("money") or 0.0) if farms and len(farms) > our_seat else 0.0
    return {"seed": int(seed), "our_seat": our_seat, "cash": round(money, 1),
            "mean_price_in_window": round(sum(price_path(steps, our_seat, item, window))
                                          / max(1, len(price_path(steps, our_seat, item, window))), 3),
            "price_samples": len(price_path(steps, our_seat, item, window))}


def build_variants(folder, item, keep_numerator, keep_denominator):
    with open(ENTRY_POINT, encoding="utf-8") as handle:
        source = handle.read()
    tape_target = os.path.join(folder, "actions.json")
    with open(TAPES_FILE, "rb") as source_tapes, open(tape_target, "wb") as sink:
        sink.write(source_tapes.read())
    control = os.path.join(folder, "entry_control.py")
    with open(control, "w", encoding="utf-8") as handle:
        handle.write(source)
    held = os.path.join(folder, "entry_held_back.py")
    with open(held, "w", encoding="utf-8") as handle:
        handle.write(throttled_entry_source(item, keep_numerator, keep_denominator, source))
    return control, held


def decide(pairs):
    """Paired price shift: holding our own selling back should leave our quote higher."""
    shifts = []
    cashes = []
    for row in pairs:
        control, held = row["control"], row["held"]
        if control["mean_price_in_window"] <= 0:
            continue
        shifts.append(held["mean_price_in_window"] / control["mean_price_in_window"] - 1.0)
        cashes.append(held["cash"] - control["cash"])
    if not shifts:
        return {"verdict": "NO_PRICE_SAMPLES", "clusters": 0}
    mean_shift = sum(shifts) / len(shifts)
    variance = sum((value - mean_shift) ** 2 for value in shifts) / max(1, len(shifts) - 1)
    sd = variance ** 0.5
    standard_error = sd / max(1, len(shifts)) ** 0.5
    return {"verdict": "OWN_FLOW_MOVES_THE_QUOTE" if mean_shift >= MECHANISM_PRESENT_PRICE_SHIFT
            and mean_shift > 2 * standard_error else "NO_MEASURABLE_SELF_IMPACT_overlay_must_not_be_added",
            "clusters": len(shifts),
            "mean_price_shift_when_we_hold_back": round(mean_shift, 5),
            "sd": round(sd, 5), "standard_error": round(standard_error, 5),
            "threshold": MECHANISM_PRESENT_PRICE_SHIFT,
            "mean_cash_change_when_we_hold_back": round(sum(cashes) / len(cashes), 1)}


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    source = open(ENTRY_POINT, encoding="utf-8").read()
    patched = throttled_entry_source("FERTILIZER", 1, 2, source)
    record("the held-back arm adds one call site and one helper and changes nothing else",
           "throttle_sell(action, 'FERTILIZER', 1, 2)" in patched
           and patched.count("\n") > source.count("\n")
           and "def throttle_sell" in patched
           and patched[:patched.index("def throttle_sell")].count("def ") == source.count("def "))
    action = {"market": [["SELL", "FERTILIZER", 40], ["BUY_SEED", "WHEAT", 3], ["SELL", "WHEAT", 8]]}
    namespace = {"MAX_ORDERS": 10}
    exec(compile(THROTTLE_HELPER.strip(), "<probe>", "exec"), namespace)
    namespace["throttle_sell"](action, "FERTILIZER", 1, 2)
    record("only the named item's sell orders shrink, and by the stated fraction",
           action["market"] == [["SELL", "FERTILIZER", 20], ["BUY_SEED", "WHEAT", 3], ["SELL", "WHEAT", 8]])
    record("a never-filled order is not silently dropped, so the two arms differ only in size",
           all(len(order) == 3 for order in action["market"]))
    try:
        throttled_entry_source("WHEAT", 1, 2, "no anchor here")
        record("a moved anchor fails loudly instead of comparing two identical arms", False)
    except ValueError:
        record("a moved anchor fails loudly instead of comparing two identical arms", True)
    responsive = decide([{"control": {"mean_price_in_window": 100.0, "cash": 90000.0},
                          "held": {"mean_price_in_window": 104.0, "cash": 92000.0}} for _ in range(4)])
    record("a consistent one percent-plus shift names the mechanism present",
           responsive["verdict"] == "OWN_FLOW_MOVES_THE_QUOTE")
    flat = decide([{"control": {"mean_price_in_window": 100.0, "cash": 90000.0},
                    "held": {"mean_price_in_window": 100.05, "cash": 90000.0}} for _ in range(4)])
    record("a shift inside noise closes the overlay before it is written",
           flat["verdict"] == "NO_MEASURABLE_SELF_IMPACT_overlay_must_not_be_added")
    empty = decide([{"control": {"mean_price_in_window": 0.0, "cash": 0.0},
                     "held": {"mean_price_in_window": 0.0, "cash": 0.0}}])
    record("no price samples is reported as no data, not as no mechanism",
           empty["verdict"] == "NO_PRICE_SAMPLES")
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--opponent", default="")
    parser.add_argument("--seeds", default="")
    parser.add_argument("--item", default="FERTILIZER")
    parser.add_argument("--window-start", type=int, default=168)
    parser.add_argument("--window-end", type=int, default=336)
    parser.add_argument("--keep", default="1/2", help="fraction of our sell quantity the held-back arm keeps")
    parser.add_argument("--out", default="")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not (arguments.opponent and arguments.seeds and arguments.out):
        raise SystemExit("--opponent, --seeds and --out are required")
    numerator, denominator = (int(value) for value in arguments.keep.split("/"))
    seeds = [int(value) for value in arguments.seeds.split(",") if value.strip()]
    window = (arguments.window_start, arguments.window_end)
    started = datetime.now(timezone.utc)
    pairs = []
    with tempfile.TemporaryDirectory(prefix="impact_probe_") as folder:
        control_path, held_path = build_variants(folder, arguments.item, numerator, denominator)
        for index, seed in enumerate(seeds):
            seat = index % 2
            pairs.append({"seed": seed,
                          "control": run_arm(control_path, arguments.opponent, seat, seed,
                                             arguments.item, window),
                          "held": run_arm(held_path, arguments.opponent, seat, seed,
                                          arguments.item, window)})
            print("seed %d control price %.2f held price %.2f" % (
                seed, pairs[-1]["control"]["mean_price_in_window"],
                pairs[-1]["held"]["mean_price_in_window"]), flush=True)
    document = {"schema_version": 1, "kind": "own_price_impact_probe", "card": CARD,
                "captured_at": started.isoformat(), "source": " ".join(sys.argv),
                "entry_point_sha256": hashlib.sha256(open(ENTRY_POINT, "rb").read()).hexdigest(),
                "item": arguments.item, "window": list(window), "keep_fraction": arguments.keep,
                "fills_are_not_observable": "revenue per unit sold cannot be separated from purchases "
                                            "in a trace, so the price path is the measured quantity",
                "per_game": pairs, "decision": decide(pairs)}
    os.makedirs(os.path.dirname(arguments.out), exist_ok=True)
    with open(arguments.out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": document["decision"]["verdict"],
                      "mean_shift": document["decision"].get("mean_price_shift_when_we_hold_back"),
                      "threshold": document["decision"].get("threshold"),
                      "clusters": document["decision"].get("clusters")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
