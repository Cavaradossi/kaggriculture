#!/usr/bin/env python3
"""Census CARD-TAPE-ROUTING-COVERAGE-20260921: how much of the season plays an untuned continuation.

The shipped entry chooses its tape once, at step 144, with a fifteen-key table. Every key in that table
names YARN_STORE as one of the first two unlocked shops, so a world whose first two shops are anything
else falls through to plan 0 - the general-purpose continuation - and earlier readings put that
fall-through near 63% of episodes. Two stages, both offline, both on already-consumed seeds:

  coverage    the first two shops and the plan they select, episode by episode, with the fall-through
              share reported so the table's blind spot is a number rather than a guess.
  substitute  for the worlds that fell through, does any of the other twelve continuations finish with
              more cash than the default? The candidate's rows are written into the slot the entry
              actually reads, so the routing decision is untouched and the only change is which
              continuation occupies the default slot. The same-seed parent is the control.

The engine is the only oracle for both stages. Fail-closed guards: the shipped package shape is
required, an episode that does not reach the full step count is an agent exception the engine
swallowed, and anything other than DONE on both seats is reported as a crash rather than a number.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import importlib.util
import json
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

LAST_STEP = 718
ROUTE_STEP = 144


def load_entry_module(entry):
    spec = importlib.util.spec_from_file_location("tape_routing_entry", entry)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def require_shipped_shape(entry):
    package = pathlib.Path(entry).resolve().parent
    if not (package / "actions.json").exists():
        raise RuntimeError("%s has no actions.json beside it, so it is not the shipped package and its "
                           "cost must not be read as the entry's" % entry)
    tapes = json.loads((package / "actions.json").read_text(encoding="utf-8"))
    if len(tapes) != 13 or any(len(tape) != LAST_STEP + 1 for tape in tapes):
        raise RuntimeError("expected 13 tapes of %d rows, found %s" % (LAST_STEP + 1, len(tapes)))
    return tapes


def build_package(entry, tapes, workspace):
    package = pathlib.Path(workspace) / "pkg"
    package.mkdir(parents=True, exist_ok=True)
    source = pathlib.Path(entry).resolve().parent
    shutil.copy(entry, package / "main.py")
    shutil.copy(source / "LICENSE.txt", package / "LICENSE.txt")
    (package / "actions.json").write_text(json.dumps(tapes), encoding="utf-8")
    return package / "main.py"


def play(entry, opponent, seed):
    """One pinned-engine episode, reported only when the engine itself says both seats finished."""
    from kaggle_environments import make
    environment = make("kaggriculture", configuration={"seed": seed, "episodeSteps": LAST_STEP + 2})
    environment.run([str(entry), str(opponent)])
    steps = environment.steps
    if len(steps) < LAST_STEP + 2:
        raise RuntimeError("the run issued %d of %d steps, so an agent raised and the engine swallowed it"
                           % (len(steps), LAST_STEP + 2))
    statuses = [steps[-1][0].status, steps[-1][1].status]
    if set(statuses) != {"DONE"}:
        raise RuntimeError("the episode ended %s, which is a crash to report, not a cash number" % statuses)
    shops = (steps[ROUTE_STEP][0]["observation"].get("town") or {}).get("unlocked_shops") or []
    return {"terminal_cash": float(steps[-1][0].observation["farms"][0]["money"]),
            "first_two_shops": list(shops[:2]), "statuses": statuses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("coverage", "substitute"), required=True)
    parser.add_argument("--entry", type=pathlib.Path, default=ROOT / "main.py")
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args()
    tapes = require_shipped_shape(args.entry)
    plans = load_entry_module(args.entry).SHOP_PLANS

    if args.stage == "coverage":
        routes = []
        for seed in args.seeds:
            episode = play(args.entry, args.opponent, seed)
            pair = tuple(episode["first_two_shops"])
            routes.append({"seed": seed, "first_two_shops": list(pair),
                           "plan": plans.get(pair, 0), "terminal_cash": episode["terminal_cash"]})
            print("seed %d routes from %s to plan %2d, terminal %.0f"
                  % (seed, pair, routes[-1]["plan"], episode["terminal_cash"]))
        fell = sum(1 for row in routes if row["plan"] == 0)
        result = {"fell_through_to_default": "%d of %d" % (fell, len(routes)), "routes": routes}
    else:
        workspace = pathlib.Path(tempfile.mkdtemp(prefix="tape_routing_"))
        rows = []
        try:
            for seed in args.seeds:
                parent = play(args.entry, args.opponent, seed)
                pair = tuple(parent["first_two_shops"])
                if plans.get(pair, 0) != 0:
                    print("seed %d routes to plan %d, skipped: this stage prices default-slot worlds only"
                          % (seed, plans[pair]))
                    continue
                print("seed %d default slot parent terminal %.0f" % (seed, parent["terminal_cash"]))
                for candidate in range(1, len(tapes)):
                    swapped = copy.deepcopy(tapes)
                    swapped[0] = copy.deepcopy(tapes[candidate])
                    package = str(build_package(args.entry, swapped,
                                               workspace / ("s%d_%d" % (seed, candidate))))
                    episode = play(package, args.opponent, seed)
                    rows.append({"seed": seed, "default_shops": list(pair), "tape": candidate,
                                 "terminal_cash": episode["terminal_cash"],
                                 "against_parent": round(episode["terminal_cash"]
                                                         - parent["terminal_cash"], 1)})
                    print("  seed %d tape %2d in the default slot: %.0f (%+.0f)"
                          % (seed, candidate, episode["terminal_cash"], rows[-1]["against_parent"]))
        finally:
            shutil.rmtree(workspace, ignore_errors=True)
        best = {}
        for row in rows:
            if row["against_parent"] > best.get(row["seed"], (None, -1e18))[1]:
                best[row["seed"]] = (row["tape"], row["against_parent"])
        result = {"substitutions": rows, "best_tape_per_seed": {str(k): {"tape": v[0],
                                                                       "against_parent": v[1]}
                                                              for k, v in best.items()},
                  "any_positive_beyond_noise": [str(k) for k, v in best.items() if v[1] > 5000]}

    report = {"kind": "tape_routing_coverage_census", "stage": args.stage,
              "card_id": "CARD-TAPE-ROUTING-COVERAGE-20260921",
              "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
              "source": "python tools/tape_routing_coverage_probe.py --stage %s --opponent %s --seeds %s"
                        % (args.stage, args.opponent, " ".join(str(seed) for seed in args.seeds)),
              "seed_note": "already-consumed seeds; this census claims no unseen data",
              "routing_table": {"keys": len(plans),
                                "keys_naming_yarn_store": sum(1 for pair in plans if "YARN_STORE" in pair)},
              **{k: v for k, v in result.items()}}
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("wrote", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
