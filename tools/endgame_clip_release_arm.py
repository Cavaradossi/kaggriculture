#!/usr/bin/env python3
"""Build and price the clip-release layer, the candidate of CARD-ENDGAME-CLIP-RELEASE-20260921.

The ceiling and the impact check were both computed on whole clips moved to a chosen day, which no
deployed rule can do: online, the entry sees one price at a time. This builds the rule the exported
table actually supports and prices it end to end.

The layer is an overlay on the shipped package, copied into a temporary directory, so nothing in the
repository's production entry is touched. It reads only what the agent is already shown - the public
price, its own shed, the day counter - and its whole decision is two numbers per product: a price at
which to start offering, and a maximum number of units per turn. Anything else in the action comes
from the parent unchanged.

Stages:
  fit     read the parent's own seasons, report for each product the best price the engine showed
          while the good existed, and set the offer price at a fraction of it.
  paired  run the layer and the parent on the same seeds in both seat orders and read terminal cash.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make  # noqa: E402

STEPS_PER_DAY = 24
LAST_DAY = 27
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")
SCOPE = ("WOOL", "MILK")

LAYER = '''

# --- CARD-ENDGAME-CLIP-RELEASE-20260921 overlay -----------------------------------------------
# Two numbers per product, fit offline from recorded own-season price paths: start offering above
# this price, and never more than this many units in one turn. Legal inputs only: the public price
# the agent is already shown, its own shed, and the day counter.
#
# kaggle_environments picks the agent with `[v for v in namespace.values() if callable(v)][-1]`, and
# a dict key keeps the position of its first insertion. So the base must be captured in a
# non-callable container and the wrapper must get a name the parent never used, or the last callable
# inserted is the parent's own function and this layer silently never runs.
RELEASE_OFFER_PRICE = __OFFER__
RELEASE_UNITS_PER_TURN = __CAP__
RELEASE_FIRST_DAY = __FIRST__
RELEASE_BASE_AGENT = [agent]


def release_clip_agent(observation, configuration=None):
    action = RELEASE_BASE_AGENT[0](observation, configuration)
    try:
        if not isinstance(observation, dict) or not isinstance(action, dict):
            return action
        market = observation.get("market") or {}
        prices = market.get("prices") or {}
        shed = (observation.get("private") or {}).get("shed") or {}
        orders = action.get("market")
        if not isinstance(orders, list):
            return action
        day = int(observation.get("day", 0) or 0)
        for product in RELEASE_UNITS_PER_TURN:
            offer = RELEASE_OFFER_PRICE.get(product, 0)
            available = int(shed.get(product, 0) or 0)
            if available <= 0 or day < RELEASE_FIRST_DAY.get(product, 0):
                continue
            if int(prices.get(product, 0) or 0) < offer:
                continue
            room = 10 - len(orders)
            quantity = min(available, RELEASE_UNITS_PER_TURN[product], room)
            if quantity <= 0:
                continue
            orders.append(["SELL", product, quantity])
    except Exception:
        return action
    return action


agent = release_clip_agent
'''


def scope_sells(steps, seat):
    """How many units of the in-scope goods this seat actually put in a market row, step by step.

    Counted from what the engine recorded, not from what the layer thinks it appended: a layer the
    loader never reaches produces a row of zeroes here.
    """
    units = {product: 0 for product in SCOPE}
    for step in steps[1:]:
        orders = (step[seat].get("action") or {}).get("market") or []
        for order in orders:
            if isinstance(order, list) and len(order) >= 3 and order[0] == "SELL" and order[1] in units:
                units[order[1]] += int(order[2])
    return units


def play(entry, opponent, seed):
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
    env.run([str(entry), str(opponent)])
    steps = env.steps
    if len(steps) < 720 or {steps[-1][0].status, steps[-1][1].status} != {"DONE"}:
        raise RuntimeError("seed %d ended after %d steps as %s/%s, so the layer raised"
                           % (seed, len(steps), steps[-1][0].status, steps[-1][1].status))
    return {"terminal_cash": float(steps[-1][0].reward),
            "opponent_cash": float(steps[-1][1].reward),
            "units_offered": scope_sells(steps, 0),
            "price_path": {step: {item: int(price) for item, price in
                                  steps[step][0]["observation"]["market"]["prices"].items()
                                  if item in SCOPE}
                           for step in range(1, len(steps))},
            "day_path": {step: int(steps[step][0]["observation"].get("day", 0) or 0)
                         for step in range(1, len(steps))}}


def build_layer(parent_entry, table, workspace):
    package = pathlib.Path(workspace) / "pkg"
    package.mkdir(parents=True, exist_ok=True)
    source = pathlib.Path(parent_entry).resolve().parent
    layer_text = LAYER
    for token, key in (("__OFFER__", "offer"), ("__CAP__", "cap"), ("__FIRST__", "first")):
        layer_text = layer_text.replace(token, repr(table[key]))
    text = pathlib.Path(parent_entry).read_text(encoding="utf-8") + layer_text
    (package / "main.py").write_text(text, encoding="utf-8")
    shutil.copy(source / "actions.json", package / "actions.json")
    shutil.copy(source / "LICENSE.txt", package / "LICENSE.txt")
    return package / "main.py"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--fraction", type=float, default=0.5)
    parser.add_argument("--cap", type=int, default=4)
    parser.add_argument("--stage", choices=("fit", "paired"), default="paired")
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()

    first_day = {"WOOL": 6, "MILK": 10}
    parents = {seed: play(args.entry, args.opponent, seed) for seed in args.seeds}
    best = {product: 0 for product in SCOPE}
    for seed, recorded in parents.items():
        for step, prices in recorded["price_path"].items():
            day = (step - 1) // STEPS_PER_DAY
            if day > LAST_DAY:
                continue
            for product in SCOPE:
                if day >= first_day[product]:
                    best[product] = max(best[product], prices.get(product, 0))
    table = {"offer": {product: round(best[product] * args.fraction) for product in SCOPE},
             "cap": {product: args.cap for product in SCOPE},
             "first": first_day}
    print("best price the engine showed while the good existed: %s" % best)
    print("offer prices at fraction %.2f: %s, cap %d units a turn" % (args.fraction, table["offer"], args.cap))
    if args.stage == "fit":
        return 0

    workspace = pathlib.Path(tempfile.mkdtemp(prefix="clip_release_"))
    rows = []
    try:
        layer = build_layer(args.entry, table, workspace)
        for seed in args.seeds:
            # Four cells, not three: the layer is only compared against the parent in the same seat
            # order, so a seat effect in the world cannot be read as the rule's gain.
            parent = parents[seed]["terminal_cash"]
            parent_mirrored_env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
            parent_mirrored_env.run([str(args.opponent), str(args.entry)])
            if len(parent_mirrored_env.steps) < 720:
                raise RuntimeError("the mirrored parent run stopped early")
            parent_seat1 = float(parent_mirrored_env.steps[-1][1].reward)
            flipped = play(layer, args.opponent, seed)
            if sum(flipped["units_offered"].values()) == 0:
                raise RuntimeError(
                    "seed %d: the layer offered not one unit of %s over 719 steps, so this run "
                    "cannot say anything about the rule. Either the loader never reached the overlay "
                    "or the rule never held; settle which before reading any cash figure."
                    % (seed, "/".join(SCOPE)))
            ours_as_seat1 = make("kaggriculture", configuration={"seed": seed, "episodeSteps": 720})
            ours_as_seat1.run([str(args.opponent), str(layer)])
            if len(ours_as_seat1.steps) < 720:
                raise RuntimeError("the mirrored run stopped early")
            mirrored = float(ours_as_seat1.steps[-1][1].reward)
            rows.append({"seed": seed,
                         "parent_seat0": parent, "parent_seat1": parent_seat1,
                         "layer_seat0": flipped["terminal_cash"],
                         "layer_seat1": mirrored,
                         "units_offered_by_the_layer": flipped["units_offered"],
                         "units_offered_by_the_parent": parents[seed]["units_offered"],
                         "gain_seat0": round(flipped["terminal_cash"] - parent, 1),
                         "gain_seat1": round(mirrored - parent_seat1, 1),
                         "seat_effect_on_the_parent": round(parent_seat1 - parent, 1)})
            print("seed %d: parent %.0f / %.0f as seat 0 / 1 | layer %+.0f, %+.0f | offered %s"
                  % (seed, parent, parent_seat1, rows[-1]["gain_seat0"], rows[-1]["gain_seat1"],
                     flipped["units_offered"]))
    finally:
        shutil.rmtree(workspace, ignore_errors=True)

    gains = [value for row in rows for value in (row["gain_seat0"], row["gain_seat1"])]
    report = {"kind": "endgame_clip_release_arm", "card_id": "CARD-ENDGAME-CLIP-RELEASE-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/endgame_clip_release_arm.py --opponent %s --seeds %s --fraction %s --cap %s"
                        % (args.opponent, " ".join(str(seed) for seed in args.seeds), args.fraction, args.cap),
              "exported_table": table,
              "best_price_while_it_existed": best,
              "episodes": rows,
              "paired_gain_per_observation": gains,
              "mean_gain": round(sum(gains) / len(gains), 1) if gains else None,
              "positive_observations": "%d of %d" % (sum(1 for gain in gains if gain > 0), len(gains)),
              "note": "consumed seeds, exploratory; a closed-loop arm priced against the same-seed parent, "
                      "not a promotion gate"}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"mean_gain": report["mean_gain"], "positive": report["positive_observations"],
                      "gains": gains}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
