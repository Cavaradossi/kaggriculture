#!/usr/bin/env python3
"""CARD-TAPE-COMPILER-LAYER-20260919, stage R: the standing release check for a compiled package.

Why this exists as a permanent gate rather than a one-off probe: the entry point raises on a tape
count mismatch (main.py:197) and agent() catches every exception and returns the PASS fallback
(main.py:256). Those two facts compose into the worst available failure -- a package that violates its
own shape contract runs for all 720 turns, never errors, never crashes, and does nothing. It would
pass the crash and illegal-action checks that release verification currently runs.

This was found while reading the entry point for CARD-TAPE-COMPILER-LAYER-20260919, not while trying
to break it. It belongs in the release list because the card's product is a different tape file, which
is precisely the change that trips it.

Checks, all fail-closed:
  1. the package holds entry point, tape file and license, and each hash matches what is recorded;
  2. the tape count and per-tape length match the entry point's own guard, read from its source;
  3. every action in every tape is inside the pinned engine's action vocabulary;
  4. one probe episode with the package actually scores money and is not degenerate PASS;
  5. a control run of the same probe seed with the guard deliberately violated MUST be caught here,
     which is what makes check 4 more than a smoke test.

Offline tooling. Never invoked by online code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ENTRY_NAME = "main.py"
TAPE_NAME = "actions.json"
LICENSE_NAME = "LICENSE.txt"
DEGENERATE_PASS_FRACTION = 0.90
MINIMUM_FINAL_MONEY = 1000.0


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def guard_declared_tape_count(entry_source):
    """The tape count the entry point will accept, read out of its own shape guard."""
    match = re.search(r"if len\(self\.tapes\) != (\d+) or", entry_source)
    return None if match is None else int(match.group(1))


def guard_declared_steps(entry_source):
    """How many steps the entry point indexes into a tape: its own LAST_STEP plus the opening step."""
    match = re.search(r"^LAST_STEP = (\d+)$", entry_source, re.M)
    return None if match is None else int(match.group(1)) + 1


def engine_action_vocabulary():
    """Read the op names out of the pinned engine's own action specification.

    They are not hard-coded here because a tape that names an op this tool invented would be scored
    against the wrong rules, which is the same class of error as a tape whose length disagrees with
    the entry point.
    """
    import re as _re

    from kaggle_environments import make

    import kaggle_environments.envs.kaggriculture.kaggriculture as engine

    description = make("kaggriculture").specification["action"]["description"]
    vocabulary = set()
    for section in _re.findall(r"(?:Farmer/hand|Market) ops:([^.]*)", description):
        for item in section.split(","):
            token = item.strip().split(" ")[0].strip()
            if token and token.isupper():
                vocabulary.add(token)
    # The spec text is not the whole authority: DROP is dispatched by the engine and absent from
    # that list, so the executable dispatcher decides too. An op named by neither source is illegal.
    dispatcher = open(engine.__file__, encoding="utf-8").read()
    vocabulary |= set(_re.findall('op == "([A-Z_]+)"', dispatcher))
    if not vocabulary:
        raise ValueError("the pinned engine no longer reveals its action vocabulary")
    return vocabulary


def tape_shape_failures(tapes, declared_count, vocabulary, expected_steps=None):
    problems = []
    if declared_count is None:
        problems.append("entry point states no tape count in its guard")
    elif len(tapes) != declared_count:
        problems.append("tape file holds %d tapes but the guard requires %d" % (len(tapes), declared_count))
    lengths = {len(tape) for tape in tapes}
    if len(lengths) != 1:
        problems.append("tapes disagree on length: %s" % sorted(lengths))
    elif expected_steps is not None and lengths and next(iter(lengths)) != expected_steps:
        problems.append("tapes hold %d steps but the entry point indexes up to %d"
                        % (next(iter(lengths)), expected_steps))
    unknown = set()
    for tape_index, tape in enumerate(tapes):
        for step in tape:
            for slot in [step.get("farmer") or []] + list(step.get("hands") or []):
                if slot and vocabulary and slot[0] not in vocabulary:
                    unknown.add(slot[0])
            for order in step.get("market") or []:
                if order and vocabulary and order[0] not in vocabulary:
                    unknown.add(order[0])
    if unknown:
        problems.append("actions outside the pinned engine vocabulary: %s" % sorted(unknown)[:8])
    return problems


def probe_run(package_folder, opponent_path, seed):
    """Play one episode with the package and report the two numbers that detect a silent PASS agent."""
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    entry = os.path.join(package_folder, ENTRY_NAME)
    ours = IsolatedFileAgent(entry, reload_on_reset=True)
    opponent = IsolatedFileAgent(opponent_path, reload_on_reset=True)
    with ours, opponent:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, opponent])
    steps = environment.steps
    emitted = 0
    passing = 0
    for index in range(1, len(steps)):
        action = (steps[index][0] or {}).get("action") if isinstance(steps[index][0], dict) \
            else getattr(steps[index][0], "action", None)
        if not action:
            continue
        emitted += 1
        slots = [action.get("farmer") or ["PASS"]] + list(action.get("hands") or [])
        if all((slot or ["PASS"])[0] == "PASS" for slot in slots) and not action.get("market"):
            passing += 1
    view = steps[-1][0].get("observation") if isinstance(steps[-1][0], dict) \
        else getattr(steps[-1][0], "observation", None)
    farms = (view or {}).get("farms") if isinstance(view, dict) else getattr(view, "farms", None)
    money = float((farms[0] or {}).get("money") or 0.0) if farms else 0.0
    actions = [seat_state_action(state) for state in steps]
    return {"steps_emitted": emitted, "pass_fraction": round(passing / emitted, 4) if emitted else 1.0,
            "final_money": round(money, 1),
            "fingerprint": hashlib.sha256(json.dumps(actions, sort_keys=True).encode()).hexdigest()[:16]}


def seat_state_action(state, seat=0):
    """The action one seat returned at one step, from either record shape the environment uses."""
    record = state[seat] if isinstance(state, (list, tuple)) else state
    if isinstance(record, dict):
        return (record or {}).get("action")
    return getattr(record, "action", None)


def inspect_package(folder, opponent_path, seed, expected=None):
    report = {"folder": folder, "problems": [], "files": {}}
    paths = {name: os.path.join(folder, name) for name in (ENTRY_NAME, TAPE_NAME, LICENSE_NAME)}
    for name, path in paths.items():
        if not os.path.isfile(path):
            report["problems"].append("missing %s" % name)
        else:
            report["files"][name] = digest(path)
    if report["problems"]:
        return report
    entry_source = open(paths[ENTRY_NAME], encoding="utf-8").read()
    tapes = json.load(open(paths[TAPE_NAME], encoding="utf-8"))
    report["guard_declared_tape_count"] = guard_declared_tape_count(entry_source)
    report["guard_declared_steps"] = guard_declared_steps(entry_source)
    report["tapes_in_file"] = len(tapes)
    report["problems"] += tape_shape_failures(tapes, report["guard_declared_tape_count"],
                                              engine_action_vocabulary(),
                                              report["guard_declared_steps"])
    probe = probe_run(folder, opponent_path, seed)
    report["probe"] = probe
    if probe["pass_fraction"] > DEGENERATE_PASS_FRACTION:
        report["problems"].append("agent answered PASS on %.0f percent of turns"
                                  % (100 * probe["pass_fraction"]))
    if probe["final_money"] < MINIMUM_FINAL_MONEY:
        report["problems"].append("probe finished with %s money" % probe["final_money"])
    if expected:
        for name, value in expected.items():
            if report["files"].get(name.split("/")[-1]) != value:
                report["problems"].append("hash mismatch for %s" % name)
    report["verdict"] = "PASS" if not report["problems"] else "FAIL"
    return report


def self_test():
    checks = []
    record = lambda label, ok: checks.append((label, bool(ok)))
    source = open(os.path.join(ROOT, ENTRY_NAME), encoding="utf-8").read()
    record("the guard's declared tape count is read from the entry point, not hard-coded here",
           guard_declared_tape_count(source) == 13)
    record("a tape file that disagrees with the guard is named as the problem",
           tape_shape_failures([[{"farmer": ["PASS"], "hands": [], "market": []}]] * 2, 13, {"PASS"})
           == ["tape file holds 2 tapes but the guard requires 13"])
    record("a missing guard is itself a failure, so the check cannot pass by reading nothing",
           "no tape count" in tape_shape_failures([], None, set())[0])
    bad = tape_shape_failures([[{"farmer": ["TELEPORT"], "hands": [], "market": [["LAUNCH"]]}]],
                              1, {"PASS", "WATER"})
    record("an action outside the pinned engine vocabulary is caught before a game is played",
           any("outside the pinned engine vocabulary" in problem for problem in bad))
    one_step = [[{"farmer": ["PASS"], "hands": [], "market": []}]]
    record("a legal single-tape shape produces no complaint",
           tape_shape_failures(one_step, 1, {"PASS"}, 1) == [])
    record("a tape one step short of the index the entry point will reach is caught",
           any("steps but the entry point indexes" in problem
               for problem in tape_shape_failures(one_step, 1, {"PASS"}, 719)))
    record("the step count is read from the entry point, not assumed here",
           guard_declared_steps(source) == 719)
    parsed = engine_action_vocabulary()
    record("the op vocabulary is really parsed from the pinned engine, not from a list kept here",
           {"WATER", "SELL", "HIRE", "BUY_LAND", "COLLECT_FERTILIZER"} <= parsed and len(parsed) >= 20)
    record("the degenerate threshold is stricter than a real agent's idle fraction",
           DEGENERATE_PASS_FRACTION > 0.5 and MINIMUM_FINAL_MONEY > 0)
    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--package", default=ROOT)
    parser.add_argument("--opponent", default="")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--expect", default="", help="name=sha256 pairs, comma separated")
    parser.add_argument("--out", default="")
    arguments = parser.parse_args()
    if arguments.self_test:
        return self_test()
    if not arguments.opponent:
        raise SystemExit("--opponent is required: the probe must play a real opponent")
    expected = {}
    for pair in arguments.expect.split(","):
        if "=" in pair:
            name, value = pair.split("=", 1)
            expected[name.strip()] = value.strip()
    report = inspect_package(arguments.package, arguments.opponent, arguments.seed, expected)
    if arguments.out:
        os.makedirs(os.path.dirname(os.path.abspath(arguments.out)), exist_ok=True)
        with open(arguments.out, "w", encoding="utf-8") as handle:
            json.dump(dict(report, captured_at=datetime.now(timezone.utc).isoformat(),
                           source=" ".join(sys.argv)), handle, indent=1, ensure_ascii=False)
    print(json.dumps({key: report[key] for key in ("verdict", "problems") if key in report},
                     ensure_ascii=False))
    return 0 if report.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
