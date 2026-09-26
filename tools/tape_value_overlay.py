"""Build and prove the step-143 selector overlay for CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926.

The card registers exactly one behavioural change: at step 143 the shipped entry asks a frozen
decision table which of the thirteen continuation tapes to run, and at step 144 it uses that answer
instead of its own shop-pair table. This tool writes that overlay as a submission-shaped folder
(main.py plus actions.json plus LICENSE.txt, no extra runtime files, standard library only) and
then proves the two things the unique-change claim needs:

* guard-off parity: with a margin no prediction can clear, the overlay emits the parent's action
  stream byte for byte, so "the selector stayed silent" and "the parent" are the same object;
* a mutant in the opposite direction: with a margin that always clears, the overlay must actually
  deviate. A one-sided identity test would also pass on an overlay whose hook never runs.

The feature extractor is not re-typed here. It is lifted out of the capture tool's source with the
abstract syntax tree, renamed so it cannot collide with the entry's own module-level names, and
checked against the capture tool on a live engine observation, which is what keeps training and
deployment reading the same fields.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.continuation_ceiling import ROUTING_BLOCK                          # noqa: E402
from tools.tape_value_forest import compile_pure_python                       # noqa: E402
from tools.tape_value_label_capture import LABEL_BAND, worker_peak_rss        # noqa: E402
from tools.world_conditional_feature_capture import CAPTURE_STEPS, extract    # noqa: E402

CARD = "CARD-LARGE-LABEL-TAPE-VALUE-MODEL-20260926"
ENTRY = ROOT / "main.py"
TAPES = ROOT / "actions.json"
LICENSE = ROOT / "LICENSE.txt"
FEATURE_LIBRARY = ROOT / "tools" / "world_conditional_feature_capture.py"
EXAMINER = ROOT / "tests" / "fixtures" / "submissions" / "tschinkel" / "main.py"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "large_label_tape_value_model_20260926"

# The overlay's own names, prefixed so nothing shadows the entry.
FEATURE_NODES = ("PRODUCTS", "ANIMALS", "CROPS", "SHOPS", "tile_stats", "extract")
RENAMES = {"PRODUCTS": "_tape_PRODUCTS", "ANIMALS": "_tape_ANIMALS", "CROPS": "_tape_CROPS",
           "SHOPS": "_tape_SHOPS", "tile_stats": "_tape_tile_stats", "extract": "_tape_extract",
           "INIT": "_tape_INIT", "MARGIN": "_tape_MARGIN",
           "DEFAULT_ARM": "_tape_DEFAULT_ARM", "decide": "_tape_decide"}
# A margin above every plausible prediction silences the selector; below every prediction forces it.
GUARD_OFF_MARGIN = 1.0e18
ALWAYS_FIRE_MARGIN = -1.0e18
# The label band comes from tools/tape_value_label_capture.py; these two are declared once, here,
# because the wiring proof needs to say where its seeds live instead of asserting it in prose.
UNCLAIMED_BAND = tuple(range(960144, 960208))
STAGE2_BAND = tuple(range(960208, 960272))

OVERRIDE_BLOCK = """        if step == ROUTE_STEP - 1:
            state.selector_plan = selected_plan(observation, step)
        if step == ROUTE_STEP:
            shops = observation["town"]["unlocked_shops"]
            state.plan = SHOP_PLANS.get(tuple(shops[:2]), 0)
            chosen = getattr(state, "selector_plan", None)
            if chosen is not None:
                state.plan = chosen
                state.selector_plan = None
"""

HOOK_SOURCE = '''

FORCED_CONTINUATION_COUNT = %(count)d
TABLE_FIELDS = %(fields)r


def selected_plan(observation, step):
    """Ask the frozen table which continuation to run, or answer nothing.

    An unanswered question means the parent's own routing, so the online fallback is shipped
    behaviour rather than an invented one. Every field the table reads must be a real number:
    a half-empty observation is off the distribution the table was fitted on, and answering it
    would be the one way this overlay could cost a season.
    """
    try:
        features = _tape_extract(observation, step)
        for field in TABLE_FIELDS:
            value = features.get(field)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return None
        choice = _tape_decide(features)
    except Exception:
        return None
    if choice == _tape_DEFAULT_ARM:
        return None
    try:
        index = int(str(choice)[len("plan"):])
    except ValueError:
        return None
    return index if 0 <= index < FORCED_CONTINUATION_COUNT else None
'''


def digest(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _defined_names(node) -> set:
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return {node.name}
    if isinstance(node, ast.Assign):
        return {t.id for t in node.targets if isinstance(t, ast.Name)}
    return set()


def _module_level_names(source: str) -> set:
    return {name for node in ast.parse(source).body for name in _defined_names(node)}


def _entry_constant(name: str):
    for node in ast.parse(ENTRY.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == name:
                    return ast.literal_eval(node.value)
    raise SystemExit("fail closed: %s is gone from the entry" % name)


class _Rename(ast.NodeTransformer):
    def visit_Name(self, node):                        # noqa: N802
        if node.id in RENAMES:
            node.id = RENAMES[node.id]
        return node

    def visit_FunctionDef(self, node):                 # noqa: N802
        if node.name in RENAMES:
            node.name = RENAMES[node.name]
        self.generic_visit(node)
        return node


def generated_block(model: dict, margin: float) -> str:
    """Feature extractor plus decision table, namespaced, as one standard-library block."""
    route_step = _entry_constant("ROUTE_STEP")
    if route_step - 1 not in CAPTURE_STEPS:
        raise SystemExit("fail closed: step %d was never captured, so it cannot be a cut point"
                         % (route_step - 1))
    library = ast.parse(FEATURE_LIBRARY.read_text(encoding="utf-8"))
    kept, seen = [], set()
    for node in library.body:
        names = _defined_names(node) & set(FEATURE_NODES)
        if names:
            kept.append(node)
            seen |= names
    if seen != set(FEATURE_NODES):
        raise SystemExit("fail closed: the capture library no longer defines %s"
                         % sorted(set(FEATURE_NODES) - seen))
    selector = ast.parse(compile_pure_python(model, model["keys"], margin))
    while isinstance(selector.body[0], ast.Expr) \
            and isinstance(getattr(selector.body[0].value, "value", None), str):
        selector.body.pop(0)           # the generator's docstring would be a stray expression
    block = ast.Module(body=kept + selector.body, type_ignores=[])
    _Rename().visit(block)
    ast.fix_missing_locations(block)
    text = ast.unparse(block)
    added = _module_level_names(text)
    if not {"_tape_extract", "_tape_decide"} <= added:
        raise SystemExit("fail closed: the renamed block lost its entry points")
    clash = added & _module_level_names(ENTRY.read_text(encoding="utf-8"))
    if clash:
        raise SystemExit("fail closed: the overlay would shadow entry names %s" % sorted(clash))
    plan_count = len(json.loads(TAPES.read_text(encoding="utf-8")))
    hook = HOOK_SOURCE % {"count": plan_count, "fields": tuple(model["keys"])}
    return text + hook + "\n"


def build_package(folder, model: dict, margin: float, name: str) -> dict:
    """Write one submission-shaped candidate: patched entry, parent's tapes, licence, manifest."""
    source = ENTRY.read_text(encoding="utf-8")
    if source.count(ROUTING_BLOCK) != 1:
        raise SystemExit("the step-144 routing block is not unique in main.py; re-audit before build")
    patched = source.replace(ROUTING_BLOCK, OVERRIDE_BLOCK, 1) + generated_block(model, margin)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(folder / "__pycache__", ignore_errors=True)   # a byproduct of running, never of shipping
    compile(patched, str(folder / "main.py"), "exec")     # never write a file that cannot load
    (folder / "main.py").write_text(patched, encoding="utf-8", newline="\n")
    shutil.copyfile(TAPES, folder / "actions.json")
    shutil.copyfile(LICENSE, folder / "LICENSE.txt")
    manifest = {
        "card": CARD, "arm": name,
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "margin": margin,
        "tape_library_count": len(json.loads(TAPES.read_text(encoding="utf-8"))),
        "entry_source_sha256": digest(ENTRY),
        "candidate_main_sha256": digest(folder / "main.py"),
        "tapes_sha256_parent": digest(TAPES),
        "tapes_sha256_candidate": digest(folder / "actions.json"),
        "feature_library_sha256": digest(FEATURE_LIBRARY),
        "model_keys": len(model["keys"]), "model_arms": sorted(model["arms"]),
        "added_module_names": sorted(_module_level_names(patched) - _module_level_names(source)),
        "files": sorted(p.name for p in folder.iterdir() if p.name != "overlay_manifest.json"),
    }
    if manifest["tapes_sha256_parent"] != manifest["tapes_sha256_candidate"]:
        raise SystemExit("fail closed: the candidate tape is not the parent's bytes")
    if len(manifest["files"]) != 3:
        raise SystemExit("fail closed: the candidate folder holds %s" % manifest["files"])
    (folder / "overlay_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return manifest


def synthetic_model(arms, keys, step: str = "143") -> dict:
    """A zero-information model with the shape of a fitted one, for the hook proof only.

    Each continuation predicts its own index, so argmax always answers the highest-numbered plan,
    and any positive margin always answers nothing.
    """
    return {"keys": list(keys), "step": step, "default_arm": "base",
            "arms": {arm: {"init": (-1.0e9 if arm == "base" else float(arm[4:])),
                           "trees": [{"leaf": 0.0}]} for arm in arms}}


def load_entry(folder, tag):
    spec = importlib.util.spec_from_file_location("overlay_entry_%s_%s" % (tag, os.getpid()),
                                                  str(Path(folder) / "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    return entry


def run_cell(folder, seed: int, seat: int, tag: str, examiner=EXAMINER, catch: bool = False,
             probe: bool = False) -> dict:
    """One season of one arm, recording the hash of every action the entry emitted.

    ``catch`` keeps the pre-fork observation and the shop pair, which is what the parity proof and
    the cost measurement read; ``probe`` additionally records which continuation the season actually
    ran and what the table answered, which is what a funding read needs to show it fired.
    """
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    entry = load_entry(folder, tag)
    policy = entry.Policy(str(folder))
    stream = hashlib.sha256()
    caught = []
    shops = []
    routing = {"selector_answer": None, "applied_plan": None, "parent_plan": None}
    feature_parity = "not-observed"
    started = time.time()
    cash, statuses, note = 0.0, [], ""
    fork_step = int(getattr(entry, "ROUTE_STEP", 144)) - 1
    ask = getattr(entry, "selected_plan", None)
    routes = getattr(entry, "SHOP_PLANS", None)
    try:
        with IsolatedFileAgent(str(Path(examiner)), reload_on_reset=True) as rival:
            def ours(observation, configuration=None):
                nonlocal feature_parity
                step = int(observation["step"])
                if (catch or probe) and step == fork_step and not caught:
                    caught.append(copy.deepcopy(observation))
                    if probe and ask is not None:
                        routing["selector_answer"] = ask(observation, step)
                action = policy.act(observation)
                stream.update(json.dumps(action, sort_keys=True).encode("utf-8"))
                if probe and step == fork_step + 1:
                    pair = ((observation.get("town") or {}).get("unlocked_shops") or [])[:2]
                    shops.extend(pair)
                    state = policy.players.get(int(observation["player"]))
                    routing["applied_plan"] = None if state is None else int(state.plan)
                    if routes is not None:
                        routing["parent_plan"] = int(routes.get(tuple(pair), 0))
                return action
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            environment.run([ours, rival] if seat == 0 else [rival, ours])
            last = environment.steps[-1]
            cash = float(last[seat]["observation"]["farms"][seat]["money"])
            statuses = [str(last[index].get("status", "unknown")) for index in (0, 1)]
            if statuses != ["DONE", "DONE"]:
                note = "non-DONE statuses: %s" % statuses
            if caught:
                shipped = entry._tape_extract(caught[0], fork_step)
                feature_parity = "exact" if shipped == extract(caught[0], fork_step) else "DIFFERS"
    except Exception as error:                      # a crash is a result, not a retry
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    row = {"arm": tag, "seed": int(seed), "seat": int(seat),
           "action_stream_sha256": stream.hexdigest(), "cash": cash, "statuses": statuses,
           "feature_parity": feature_parity, "seconds": round(time.time() - started, 2),
           "worker_peak_rss": worker_peak_rss(), "pythonhashseed": os.environ.get("PYTHONHASHSEED"),
           "crash": note}
    if catch or probe:
        row["shops_at_route"] = list(shops)
        if probe:
            row.update(routing)
    if catch:
        row["observation"] = caught[0] if caught else None
    return row


def band_class(seeds) -> str:
    """Where these seeds sit, derived rather than asserted, so the note cannot misdescribe itself."""
    seeds = set(int(seed) for seed in seeds)
    classes = []
    if seeds & set(LABEL_BAND):
        classes.append("the label band this card is already spending")
    if seeds & set(UNCLAIMED_BAND):
        classes.append("the band this card's preregistration promises never to read")
    if seeds & set(STAGE2_BAND):
        classes.append("the fresh gate 2 band")
    if seeds - (set(LABEL_BAND) | set(UNCLAIMED_BAND) | set(STAGE2_BAND)):
        classes.append("seeds outside every registered band")
    return ", ".join(classes) if classes else "no seeds"


def verify(model: dict, seeds, out: Path, examiner=EXAMINER, log=print) -> dict:
    """Build both mutants, run them beside the parent, and read the two claims off the hashes.

    The forced mutant answers the same plan every season, so the cells where it *should* look
    different are exactly the worlds whose shop pair the parent's own table does not already route
    to that plan. Requiring the observed deviation set to equal that expected set is what makes the
    mutant a test of the hook rather than a test of luck.
    """
    out.mkdir(parents=True, exist_ok=True)
    forced = max((arm for arm in model["arms"] if arm != "base"),
                 key=lambda arm: model["arms"][arm]["init"])
    forced_index = int(forced[len("plan"):])
    parent_routes = load_entry(ROOT, "parent_routes").SHOP_PLANS
    # Built folders live under packages/ so the repository rule that already ignores regenerable
    # candidate packages covers them; the reports beside them stay tracked.
    folders = {"parent": ROOT, "guard_off": out / "packages" / "guard_off",
               "always_fire": out / "packages" / "always_fire"}
    manifests = {"guard_off": build_package(folders["guard_off"], model, GUARD_OFF_MARGIN, "guard_off"),
                 "always_fire": build_package(folders["always_fire"], model, ALWAYS_FIRE_MARGIN,
                                              "always_fire")}
    rows = []
    for tag in ("parent", "guard_off", "always_fire"):
        for seed in seeds:
            for seat in (0, 1):
                row = run_cell(folders[tag], seed, seat, tag, examiner,
                               catch=(tag != "parent"))
                row.pop("observation", None)
                rows.append(row)
                log("%-12s seed %d seat %d stream %s cash %.1f parity %s %s"
                    % (tag, seed, seat, row["action_stream_sha256"][:12], row["cash"],
                       row["feature_parity"], row["crash"]))
    (out / "overlay_parity.jsonl").write_text(
        "\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    by = {(row["arm"], row["seed"], row["seat"]): row for row in rows}
    cells = [(seed, seat) for seed in seeds for seat in (0, 1)]
    silent = [c for c in cells if by[("parent",) + c]["action_stream_sha256"]
              == by[("guard_off",) + c]["action_stream_sha256"]]
    deviating = {c for c in cells if by[("parent",) + c]["action_stream_sha256"]
                 != by[("always_fire",) + c]["action_stream_sha256"]}
    expected = {c for c in cells
                if parent_routes.get(tuple(by[("always_fire",) + c]["shops_at_route"]), 0)
                != forced_index}
    if not expected:
        raise SystemExit("fail closed: the parent already routes to %s on every cell, so the mutant "
                         "proves nothing here; widen the seeds" % forced)
    parity = sorted({row["feature_parity"] for row in rows if row["arm"] == "guard_off"})
    report = {
        "card": CARD, "verified_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "seeds": list(seeds), "seeds_are_in": band_class(seeds), "cells": len(cells),
        "forced_answer": forced,
        "guard_off_matches_parent_byte_for_byte": {
            "count": len(silent), "of": len(cells),
            "verdict": "PASS" if len(silent) == len(cells) else "FAIL"},
        "always_fire_deviates_exactly_where_the_parent_routed_elsewhere": {
            "observed": sorted("%d/%d" % c for c in deviating),
            "expected": sorted("%d/%d" % c for c in expected),
            "count": len(deviating), "of": len(expected),
            "verdict": "PASS" if deviating == expected else "FAIL"},
        "shipped_features_match_capture_tool": {
            "observed": parity, "verdict": "PASS" if parity == ["exact"] else "FAIL"},
        "crashed_or_non_done": [row["crash"] for row in rows if row["crash"]],
        "median_seconds_per_season": sorted(row["seconds"] for row in rows)[len(rows) // 2],
        "median_seconds_note": "measured while the label grid held the other workers; this is not a "
                               "throughput claim, stage 0 of this card is",
        "decision_table_calls_per_season": 1,
        "manifests": manifests,
        "note": "a wiring check with a constant synthetic decision table: it reads no win, loss, or "
                "funding quantity, and the seeds it spent are named above so whoever owns those bands "
                "can see they were touched",
    }
    (out / "overlay_parity.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return report


def decision_cost(model: dict, out: Path, seed: int, repeats: int, log=print) -> dict:
    """Time the one extra thing the overlay does per season, on a real pre-fork observation."""
    folder = out / "packages" / "guard_off"
    if not (folder / "main.py").exists():
        build_package(folder, model, GUARD_OFF_MARGIN, "guard_off")
    probe = run_cell(folder, seed, 0, "cost", catch=True)
    observation = probe.pop("observation")
    if observation is None:
        raise SystemExit("fail closed: never saw the pre-fork observation to time")
    entry = load_entry(folder, "cost")
    features = entry._tape_extract(observation, int(entry.ROUTE_STEP) - 1)
    started = time.perf_counter()
    for _ in range(repeats):
        entry._tape_decide(features)
    decide_ms = (time.perf_counter() - started) * 1000.0 / repeats
    started = time.perf_counter()
    for _ in range(repeats):
        entry._tape_extract(observation, int(entry.ROUTE_STEP) - 1)
    extract_ms = (time.perf_counter() - started) * 1000.0 / repeats
    report = {"card": CARD,
              "measured_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "seed": int(seed), "repeats": repeats,
              "table_scored": {"arms": len(model["arms"]),
                               "trees": sum(len(fitted["trees"]) for fitted in model["arms"].values()),
                               "fields": len(model["keys"])},
              "decision_table_ms_per_call": round(decide_ms, 4),
              "feature_build_ms_per_call": round(extract_ms, 4),
              "one_season_added_ms": round(decide_ms + extract_ms, 4),
              "calls_per_season": 1, "per_turn_timeout_ms": 1000.0,
              "season_seconds_under_overlay": probe["seconds"],
              "crash": probe["crash"]}
    (out / "overlay_cost.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    log(json.dumps(report, indent=1))
    return report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", choices=("verify", "cost"), default="verify")
    parser.add_argument("--seeds", default="960144-960147")
    parser.add_argument("--model", default="", help="fitted model json; synthetic when absent")
    parser.add_argument("--out-dir", default=str(RESULTS / "overlay"))
    parser.add_argument("--repeats", type=int, default=200)
    args = parser.parse_args(argv)
    lo, hi = args.seeds.split("-")
    seeds = list(range(int(lo), int(hi) + 1))
    out = Path(args.out_dir)
    if args.model:
        model = json.loads(Path(args.model).read_text(encoding="utf-8"))
    else:
        keys = ["day", "hour", "own_money", "own_empty", "own_weeds", "opp_money", "opp_weeds",
                "price_WHEAT", "price_MELON", "shop_total"]
        model = synthetic_model(["base"] + ["plan%d" % i for i in range(13)], keys)
    report = (verify(model, seeds, out) if args.stage == "verify"
              else decision_cost(model, out, seeds[0], args.repeats))
    print(json.dumps({key: value for key, value in report.items() if key != "manifests"}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
