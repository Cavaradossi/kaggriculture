"""Special action extension (operator request 2026-09-20): random-neighbourhood jitter probe.

Question: is the inherited day6-9 schedule locally optimal in the random sense, not only along
the 22 named directions? Sample 40 arms, each applying one to three legal micro-moves inside the
window - shift an existing market order by one or two steps within the same constraints, change a
wheat purchase by plus/minus three, a seed purchase upward only, a sale quantity by plus/minus
three to six, or delete one animal purchase - every candidate must pass the same fail-closed
validator, and every arm is played against the control on fresh paired cells. Land moves stay a
separate class because they resample the shared random stream.

Rule frozen before any game: an arm is "locally alive" if it has at least four live paired cells
with mean shift above zero and beyond two standard errors; zero locally-alive arms certifies
local optimality of the schedule up to the demonstrated resolution, which is reported per arm.
"""
from __future__ import annotations

import json
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import method_suite_arms as arms_module  # noqa: E402
import method_suite_run as runner  # noqa: E402

SEEDS = list(range(35072, 35080))
ARM_COUNT = 40
RNG_SEED = 20260920
JITTER_SPLIT = "jitter"


def _shift_order(tape, rng, meta):
    """Move one market order one or two steps within the same day, inside the window."""
    step = rng.randrange(146, 238)
    orders = [o for o in (tape[step].get("market") or []) if o]
    if not orders:
        return False
    order = rng.choice(orders)
    kind = order[0]
    if kind == "HIRE":
        return False  # hire timing is a crew-ledger change, not a jitter
    delta = rng.choice((-2, -1, 1, 2))
    target = step + delta
    if not (144 <= target <= 239 and (target // 24) == (step // 24)):
        return False
    if kind == "BUY_LAND" and target < 150:
        return False
    rest = list(orders)
    rest.remove(order)
    tape[step]["market"] = rest
    arms_module._touch(meta, step)
    target_orders = list(tape[target].get("market") or [])
    insert_at = rng.randrange(0, len(target_orders) + 1)
    target_orders.insert(insert_at, order)
    tape[target]["market"] = target_orders
    arms_module._touch(meta, target)
    return True


def _quantity_move(tape, rng, meta):
    step = rng.randrange(144, 240)
    orders = tape[step].get("market") or []
    candidates = [(i, o) for i, o in enumerate(orders)
                  if o and o[0] in ("BUY_PRODUCT", "BUY_SEED", "SELL", "BUY_ANIMAL") and len(o) >= 3]
    if not candidates:
        return False
    index, order = rng.choice(candidates)
    kind, item, qty = order[0], order[1], int(order[2])
    if kind == "BUY_PRODUCT" and item == "WHEAT":
        delta = rng.choice((-3, 3, -6, 6))
    elif kind == "BUY_SEED":
        delta = rng.choice((1, 2))  # upward only: extra cost, no seed shortfall
    elif kind == "SELL":
        delta = rng.choice((-3, 3, -6, 6))
    elif kind == "BUY_ANIMAL":
        delta = -1 if qty > 1 and rng.random() < 0.5 else 0
        if delta == 0:
            return False
    else:
        return False
    new_qty = qty + delta
    if new_qty < 1:
        return False
    orders[index] = [kind, item, new_qty]
    tape[step]["market"] = orders
    arms_module._touch(meta, step)
    return True


def make_jitter_arm(tape, rng, meta):
    applied = 0
    for attempt in range(8):
        mover = rng.choice((_shift_order, _shift_order, _quantity_move))
        if mover(tape, rng, meta):
            applied += 1
        if applied >= rng.choice((1, 2, 3)):
            break
    return applied > 0


def register_jitter_arms():
    import copy
    rng = random.Random(RNG_SEED)
    parent = arms_module.base_tapes()
    specs = {}
    attempts = 0
    while len(specs) < ARM_COUNT and attempts < ARM_COUNT * 30:
        attempts += 1
        name = "jitter%02d" % (len(specs) + 1)
        tape = copy.deepcopy(parent[0])
        meta = {"steps": set()}
        if not make_jitter_arm(tape, rng, meta):
            continue
        candidate = list(parent)
        candidate[0] = tape
        problems = arms_module.validate_variant(name, parent, candidate)
        if problems:
            continue
        land_steps_parent = {s for s in range(144, 240)
                             for o in parent[0][s].get("market") or [] if o and o[0] == "BUY_LAND"}
        land_steps_variant = {s for s in range(144, 240)
                              for o in tape[s].get("market") or [] if o and o[0] == "BUY_LAND"}
        rng_class = "rng-breaking" if land_steps_parent != land_steps_variant else "neutral"
        SPECS[name] = {"tape": tape, "steps": sorted(meta["steps"]), "rng": rng_class}
        specs[name] = (lambda t, m, _n=name: _replay(_n)(t, m), rng_class)
    return specs


SPECS = {}


def _replay(name):
    def apply(tape, meta):
        built = SPECS[name]["tape"]
        for step in SPECS[name]["steps"]:
            tape[step] = built[step]
            meta.setdefault("steps", set()).add(step)
        return True
    return apply


def command_jitter(workers):
    specs = register_jitter_arms()
    for name, (apply, rng_class) in specs.items():
        arms_module.ARMS[name] = (apply, rng_class)
    built = {}
    for name in specs:
        folder = os.path.join(runner.VARIANTS, name)
        report = arms_module.write_package(name, folder)
        built[name] = report
        if report["problems"]:
            raise SystemExit("jitter arm %s failed its own validator: %s" % (name, report["problems"]))
    jobs = []
    for seed in SEEDS:
        for examiner in runner.EXAMINERS:
            for seat in (0, 1):
                for arm in list(specs) + ["control"]:
                    jobs.append((arm, examiner, seed, seat))
    ran = runner.run_jobs(JITTER_SPLIT, jobs, workers)
    print("jitter: %d new games" % ran)
    return summarize_jitter()


def summarize_jitter():
    import statistics
    _done, rows = runner.load_done(JITTER_SPLIT)
    shop_plans = runner.parent_shop_plans()
    live = [r for r in rows if runner.is_plan0_live(r, shop_plans)]
    summary = runner.summarize_split(live)
    alive = []
    for arm, entry in summary.items():
        if arm in ("control",) or arm not in SPECS and not arm.startswith("jitter"):
            continue
        t = entry["mean_shift"] / entry["standard_error"] if entry["standard_error"] else 0
        if arm.startswith("jitter") and entry["seeds"] >= 4 and entry["mean_shift"] > 0 and entry["mean_shift"] > 2 * entry["standard_error"]:
            alive.append(arm)
    jitter_means = [e["mean_shift"] for a, e in summary.items() if a.startswith("jitter")]
    document = {"captured_at": runner.datetime.now(runner.timezone.utc).isoformat(),
                "kind": "jitter_local_optimality", "arms": len(jitter_means),
                "live_cells": len({(r["examiner"], r["seed"]) for r in live if True}),
                "per_arm": {a: e for a, e in summary.items() if a != "control"},
                "distribution_of_mean_shift": {
                    "min": min(jitter_means) if jitter_means else None,
                    "median": statistics.median(jitter_means) if jitter_means else None,
                    "max": max(jitter_means) if jitter_means else None,
                    "positive_arms": sum(1 for m in jitter_means if m > 0)},
                "locally_alive_arms": alive,
                "verdict": ("SOME_MICRO_MOVE_ALIVE_follow_up_warranted" if alive
                            else "NO_MICRO_MOVE_ALIVE_schedule_locally_optimal_up_to_resolution")}
    out = os.path.join(runner.RESULTS, "jitter_verdict.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"arms": len(jitter_means), "distribution": document["distribution_of_mean_shift"],
                      "alive": alive, "verdict": document["verdict"]}, indent=1))
    return 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("jitter", "summarize"))
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()
    raise SystemExit(command_jitter(args.workers) if args.command == "jitter" else summarize_jitter())
