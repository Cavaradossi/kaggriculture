#!/usr/bin/env python3
"""CARD-TAPE-COMPILER-LAYER-20260919, stage S0: how much does a recorded tape depend on the crew it
was recorded under?

The Git entry point plays one of 13 recorded 719-turn action tapes. Each tape step carries a fixed
number of `hands` entries, so the tape silently asserts how many hired workers exist at that step.
If the live observation disagrees, the tape's action list is addressed to workers who are not there,
which is the failure the upstream entry point avoids by never switching tapes on the fly.

This census measures that disagreement from recorded episodes, because it sets the price of two later
stages: a state-conditioned selector may only enter a tape where the crew matches, and a tape
compiler must emit crew-matched segments. It also reports the S1/S2 noise band: the spread of final
cash per tape route, which any later effect must beat.

Offline research instrument. Runs the engine, never patches it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.wheat_output_source import field, positions_of  # audited helpers

CARD = "CARD-TAPE-COMPILER-LAYER-20260919"
TURNS_PER_DAY = 24
TAPE_STEPS = 719
ENTRY_POINT = os.path.join(ROOT, "main.py")
TAPES_FILE = os.path.join(ROOT, "actions.json")


def load_tapes(path=TAPES_FILE):
    with open(path, encoding="utf-8") as handle:
        tapes = json.load(handle)
    if len(tapes) != 13 or any(len(tape) != TAPE_STEPS for tape in tapes):
        raise ValueError("expected 13 tapes of %d steps, got %s" % (len(tapes), [len(t) for t in tapes]))
    return tapes


def crew_implied_by_tape(tape):
    """How many workers the tape addresses at each step: the farmer plus its hand entries."""
    return [1 + len(step.get("hands") or []) for step in tape]


def route_plan(view, carried):
    """Which tape the entry point would read for this view, following main.py's own rule exactly.

    Plan 0 until the route step, then the shop-pair lookup, then plan 2 from the final step. There is
    one DayState per player for the whole episode, so routing happens once, not daily.
    """
    from main import FINAL_PLAN_STEP, ROUTE_STEP, SHOP_PLANS  # the entry point's own constants

    step = int(field(view, "step", 0) or 0)
    if step >= FINAL_PLAN_STEP:
        return 2
    if step >= ROUTE_STEP:
        if carried["plan"] is None:
            shops = tuple((field(field(view, "town"), "unlocked_shops") or [])[:2])
            carried["plan"] = SHOP_PLANS.get(shops, 0)
        return carried["plan"]
    return 0


def census_episode(steps, our_seat, crew_by_tape):
    """Per step: the crew the live world has versus the crew the routed tape addresses."""
    rows = []
    carried = {"plan": None}
    for index in range(1, len(steps)):
        view = field(steps[index - 1][our_seat], "observation")
        farms = field(view, "farms") or []
        if len(farms) <= our_seat:
            continue
        farm = farms[our_seat]
        step = int(field(view, "step", index - 1) or 0)
        plan = route_plan(view, carried)
        tape_crew = crew_by_tape[plan][step] if step < TAPE_STEPS else None
        observed_positions = positions_of(farm)
        if tape_crew is None:
            continue
        rows.append({"step": step, "day": step // TURNS_PER_DAY, "plan": plan,
                     "observed_crew": len(observed_positions), "tape_crew": tape_crew,
                     "hands_present": len(field(farm, "hands") or [])})
    return rows


def summarise_rows(rows):
    """Agreement between the crew the world has and the crew the routed tape addresses."""
    agreed = [row for row in rows if row["observed_crew"] == row["tape_crew"]]
    by_day = defaultdict(lambda: [0, 0])
    for row in rows:
        bucket = by_day[row["day"]]
        bucket[1] += 1
        if row["observed_crew"] == row["tape_crew"]:
            bucket[0] += 1
    return {
        "steps": len(rows),
        "crew_match_fraction": round(len(agreed) / len(rows), 4) if rows else None,
        "steps_where_tape_addresses_more_workers_than_exist":
            sum(1 for row in rows if row["tape_crew"] > row["observed_crew"]),
        "steps_where_tape_ignores_a_worker_we_have":
            sum(1 for row in rows if row["tape_crew"] < row["observed_crew"]),
        "observed_crew_histogram": {str(key): value
                                    for key, value in sorted(Counter(row["observed_crew"] for row in rows).items())},
        "plans_read": sorted({row["plan"] for row in rows}),
        "days_where_crew_matches_every_step": sum(1 for day, (match, total) in by_day.items()
                                                  if total and match == total),
        "days_observed": len(by_day),
        "crew_match_by_day": {str(day): round(match / total, 4)
                              for day, (match, total) in sorted(by_day.items()) if total},
    }


def final_cash(steps, our_seat):
    view = field(steps[-1][our_seat], "observation")
    farms = field(view, "farms") or []
    if len(farms) <= our_seat:
        return None
    money = field(farms[our_seat], "money")
    return None if money is None else round(float(money), 1)


def cross_tape_crew_match(rows, crew_by_tape):
    """Could each genuinely different tape have been entered at all, given the crew this episode had?

    Two exclusions matter. The tape the episode actually routed to is self-consistent by construction
    (our agent hires the crew that tape asks for), so it proves nothing. And a tape that shares the
    routed tape's whole crew profile is a twin, not an alternative: counting it as a compatible foreign
    tape is what once made this statistic report 1.0 and name switching cheap when the twelve tapes
    that differ actually agree with our crew only about half the time.
    """
    if not rows:
        return {}
    routed = {row["plan"] for row in rows}
    profiles = {}
    for index, crew in enumerate(crew_by_tape):
        profiles.setdefault(tuple(crew), []).append(index)
    measured = {}
    for tape_index, crew in enumerate(crew_by_tape):
        if any(tape_index in profiles[profile] for profile in
               [tuple(crew_by_tape[index]) for index in routed]):
            continue
        agree = sum(1 for row in rows if crew[row["step"]] == row["observed_crew"])
        measured[str(tape_index)] = round(agree / len(rows), 4)
    return measured


def run_episode(opponent_path, our_seat, seed, crew_by_tape):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    opponent = IsolatedFileAgent(opponent_path, reload_on_reset=True)
    ours = IsolatedFileAgent(ENTRY_POINT, reload_on_reset=True)
    with opponent, ours:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, opponent] if our_seat == 0 else [opponent, ours])
    steps = environment.steps
    rows = census_episode(steps, our_seat, crew_by_tape)
    return {"seed": int(seed), "our_seat": our_seat, "final_cash": final_cash(steps, our_seat),
            "statuses": sorted({str(field(state, "status")) for state in steps[-1]}),
            "foreign_tape_crew_match": cross_tape_crew_match(rows, crew_by_tape),
            "census": summarise_rows(rows)}


def decide(runs):
    """The decision-relevant number is how well a FOREIGN tape's crew assumption fits our episodes.

    The routed tape's own agreement is reported for completeness only: our agent hires the crew its
    tape asks for, so that figure is a self-consistency check, not evidence about switchability.
    """
    cashes = [run["final_cash"] for run in runs if run["final_cash"] is not None]
    mean = sum(cashes) / len(cashes) if cashes else None
    variance = (sum((value - mean) ** 2 for value in cashes) / (len(cashes) - 1)
                if mean is not None and len(cashes) > 1 else None)
    standard_deviation = variance ** 0.5 if variance is not None else None
    per_tape = defaultdict(list)
    for run in runs:
        for tape_index, fraction in run.get("foreign_tape_crew_match", {}).items():
            per_tape[tape_index].append(fraction)
    foreign = {index: round(sum(values) / len(values), 4) for index, values in sorted(per_tape.items())}
    routed = round(sum(run["census"]["crew_match_fraction"] for run in runs) / len(runs), 4)
    # The mean over genuinely different tapes decides, not the maximum: one twin with a compatible
    # profile must not be able to declare the whole switching idea cheap.
    typical = round(sum(foreign.values()) / len(foreign), 4) if foreign else None
    best_foreign = max(foreign.values()) if foreign else None
    if typical is None:
        finding = "NO_FOREIGN_TAPE_DATA"
    elif typical >= 0.98:
        finding = "FOREIGN_TAPES_CREW_COMPATIBLE_switching_is_cheap"
    elif typical <= 0.50:
        finding = "FOREIGN_TAPES_CREW_INCOMPATIBLE_selector_must_guard_hard"
    else:
        finding = "FOREIGN_TAPES_PARTIALLY_COMPATIBLE_entry_restricted_to_matching_steps"
    return {"verdict": finding,
            "routed_tape_self_consistency": routed,
            "foreign_tape_crew_match_by_tape": foreign,
            "typical_foreign_tape_crew_match": typical,
            "best_foreign_tape_crew_match": best_foreign,
            "clusters": len(runs),
            "noise_band": {"final_cash_mean": None if mean is None else round(mean, 1),
                           "final_cash_sd": None if standard_deviation is None else round(standard_deviation, 1),
                           "s1_effect_must_beat_this": None if standard_deviation is None else
                           round(1.0 * standard_deviation / max(1, len(cashes)) ** 0.5, 1)}}


def self_test():
    from main import FINAL_PLAN_STEP, ROUTE_STEP

    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    tapes = load_tapes()
    record("the tape file is 13 routes of 719 steps with the farmer/hands/market step schema",
           len(tapes) == 13 and all(len(t) == TAPE_STEPS for t in tapes)
           and all(set(tapes[0][index]) == {"farmer", "hands", "market"} for index in (0, 300, 718)))
    crew = crew_implied_by_tape(tapes[0])
    record("a tape step addresses exactly one action per worker it assumes exists",
           crew[0] == 1 + len(tapes[0][0]["hands"]))
    varied = {len(step["hands"]) for step in tapes[0]}
    record("the crew a tape assumes really varies inside one tape, so the guard cannot be constant",
           len(varied) > 1)
    rows = [{"step": i, "day": i // TURNS_PER_DAY, "plan": 0, "observed_crew": 3, "tape_crew": 3,
             "hands_present": 2} for i in range(1, 49)]
    rows.append({"step": 50, "day": 2, "plan": 0, "observed_crew": 4, "tape_crew": 3, "hands_present": 3})
    summary = summarise_rows(rows)
    record("one mismatched step is reported as a mismatch, not averaged away",
           summary["crew_match_fraction"] == round(48 / 49, 4)
           and summary["steps_where_tape_ignores_a_worker_we_have"] == 1)
    record("a day containing one mismatch is not counted as a clean entry day, its neighbours still are",
           summary["days_where_crew_matches_every_step"] == 2 and summary["days_observed"] == 3)
    record("the route rule reads the entry point's own constants and never invents a plan",
           route_plan({"step": 100, "town": {"unlocked_shops": ["BAKERY", "YARN_STORE"]}},
                      {"plan": None}) == 0
           and route_plan({"step": ROUTE_STEP, "town": {"unlocked_shops": ["BAKERY", "YARN_STORE"]}},
                          {"plan": None}) == 3
           and route_plan({"step": FINAL_PLAN_STEP, "town": {"unlocked_shops": []}},
                          {"plan": None}) == 2)
    record("a tape an episode routed to, and any twin sharing its whole crew profile, are both excluded",
           cross_tape_crew_match([{"step": 0, "plan": 0, "observed_crew": 3},
                                  {"step": 1, "plan": 0, "observed_crew": 3}],
                                 [[3, 3], [3, 3], [4, 4]]) == {"2": 0.0})
    routed_only = decide([{"census": {"crew_match_fraction": 1.0}, "final_cash": cash,
                           "foreign_tape_crew_match": {"1": 0.6, "2": 0.7}}
                          for cash in (100000.0, 101000.0, 99000.0)])
    record("a perfect self-match on the routed tape does not clear the selector: different tapes decide",
           routed_only["routed_tape_self_consistency"] == 1.0
           and routed_only["verdict"] == "FOREIGN_TAPES_PARTIALLY_COMPATIBLE_entry_restricted_to_matching_steps"
           and routed_only["typical_foreign_tape_crew_match"] == 0.65)
    one_compatible_twin = decide([{"census": {"crew_match_fraction": 1.0}, "final_cash": 100000.0,
                                   "foreign_tape_crew_match": {"1": 1.0, "2": 0.1, "3": 0.1}}])
    record("one compatible tape cannot outvote the incompatible ones into calling switching cheap",
           one_compatible_twin["verdict"] != "FOREIGN_TAPES_CREW_COMPATIBLE_switching_is_cheap"
           and one_compatible_twin["best_foreign_tape_crew_match"] == 1.0)
    incompatible = decide([{"census": {"crew_match_fraction": 1.0}, "final_cash": 100000.0,
                            "foreign_tape_crew_match": {"1": 0.2, "2": 0.4}}])
    record("an incompatible crew profile stops free switching by name",
           incompatible["verdict"] == "FOREIGN_TAPES_CREW_INCOMPATIBLE_selector_must_guard_hard")
    compatible = decide([{"census": {"crew_match_fraction": 1.0}, "final_cash": 100000.0,
                          "foreign_tape_crew_match": {"1": 0.99, "2": 1.0}}])
    record("a compatible crew profile is what would make S1 cheap",
           compatible["verdict"] == "FOREIGN_TAPES_CREW_COMPATIBLE_switching_is_cheap")
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--opponent", default="")
    parser.add_argument("--seeds", default="")
    parser.add_argument("--out")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not arguments.opponent or not arguments.seeds or not arguments.out:
        raise SystemExit("--opponent, --seeds and --out are required")
    tapes = load_tapes()
    crew_by_tape = [crew_implied_by_tape(tape) for tape in tapes]
    tape_sha256 = hashlib.sha256(open(TAPES_FILE, "rb").read()).hexdigest()
    entry_sha256 = hashlib.sha256(open(ENTRY_POINT, "rb").read()).hexdigest()
    started = datetime.now(timezone.utc)
    seeds = [int(value) for value in arguments.seeds.split(",") if value.strip()]
    runs = [run_episode(arguments.opponent, our_seat=index % 2, seed=seed, crew_by_tape=crew_by_tape)
            for index, seed in enumerate(seeds)]
    document = {"schema_version": 1, "kind": "tape_validity_census", "card": CARD,
                "captured_at": started.isoformat(), "source": " ".join(sys.argv),
                "engine_pin": "kaggle-environments 1.32.7",
                "entry_point": ENTRY_POINT, "entry_point_sha256": entry_sha256,
                "tapes_file": TAPES_FILE, "tapes_sha256": tape_sha256,
                "per_game": runs, "decision": decide(runs)}
    os.makedirs(os.path.dirname(arguments.out), exist_ok=True)
    with open(arguments.out, "w", encoding="utf-8") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
    print(json.dumps({"verdict": document["decision"]["verdict"],
                      "self_consistency": document["decision"]["routed_tape_self_consistency"],
                      "best_foreign_tape_match": document["decision"]["best_foreign_tape_crew_match"],
                      "noise_band": document["decision"]["noise_band"],
                      "clusters": len(runs)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
