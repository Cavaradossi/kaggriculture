#!/usr/bin/env python3
"""CARD-SEASON-PLAN-GENERATION-20260920: self-record generated macro plans into 719-step tapes.

Gates on this stage are mechanical, not statistical: every episode must finish DONE with zero
crashes and zero exception-fallback turns, the recorded stream must be exactly 719 entries, the
recording world must be a default_plan_0 shop world (otherwise the router would switch to a tape
this card never generated), and replaying the spliced package at the same seed and examiner must
return byte-equal submitted actions and equal final cash. Verb census is reported per plan; no
cash number here is a claim, only the harness's own soundness record.

Dev seeds only. The registered 500000-band is never touched here.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("PYTHONHASHSEED", "0")

LAST_STEP = 718
BUILTIN_WORK_VERBS = ("PLANT", "WATER", "FERTILIZE", "HARVEST", "FEED", "CARE",
                      "COLLECT_FERTILIZER", "BUILD_PASTURE", "BUILD_COOP", "PLACE", "DIG")
MOVEMENT = ("NORTH", "SOUTH", "EAST", "WEST")


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


USE_CHAIN_ENTRY = False


def record_plan(plan, seed, seat, examiner_path):
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    from src.agent.experiments.season_plan_generation import plan_entry
    from src.agent.experiments.mission_chain_executor import chain_entry
    from main import ROUTE_STEP

    policy = (chain_entry.ChainPlanPolicy(plan) if USE_CHAIN_ENTRY
            else plan_entry.PlanPolicy(plan))
    stats = {"exception_turns": [], "all_pass_steps": 0}
    raw_stream, submitted_stream = [], []

    def ours(observation, configuration=None):
        try:
            action = policy.act(observation)
            raw_stream.append(copy.deepcopy(policy.last_raw))
        except Exception as error:
            stats["exception_turns"].append([int(observation["step"]), type(error).__name__])
            action = {"farmer": ["PASS"],
                      "hands": [["PASS"] for _ in observation["farms"][observation["player"]]["hands"]],
                      "market": []}
            raw_stream.append(copy.deepcopy(action))
        if _is_all_pass(observation, action):
            stats["all_pass_steps"] += 1
        submitted_stream.append(copy.deepcopy(action))
        return action

    with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, examiner] if seat == 0 else [examiner, ours])
    route_state = environment.steps[ROUTE_STEP][seat]
    route_obs = getattr(route_state, "observation", None) or (
        route_state.get("observation") if isinstance(route_state, dict) else None)
    shops_at_route = list(route_obs["town"]["unlocked_shops"])
    final = environment.steps[-1]
    final_state = final[seat]
    final_obs = getattr(final_state, "observation", None) or (
        final_state.get("observation") if isinstance(final_state, dict) else None)
    cash = float(final_obs["farms"][seat]["money"])
    if isinstance(final[0], dict):
        done = [final[0]["status"], final[1]["status"]]
    else:
        done = [final[0].status, final[1].status]
    return {"tape": raw_stream, "submitted": submitted_stream, "cash": cash, "done": done,
            "shops_at_route_step": shops_at_route, "all_pass_steps": stats["all_pass_steps"],
            "exception_turns": stats["exception_turns"]}


def _is_all_pass(observation, action):
    """The emergency answer is a full crew of PASS with an empty market; only step 718 liquidates."""
    if action.get("market"):
        return False
    workers = [action.get("farmer") or ["PASS"], *(action.get("hands") or [])]
    return all(worker == ["PASS"] for worker in workers)


def splice(base_actions_path, tape):
    tapes = json.loads(open(base_actions_path, encoding="utf-8").read())
    tapes = copy.deepcopy(tapes)
    tapes[0] = tape
    return tapes


def replay_matches(tape, expected_submitted, recorded_cash, seed, seat, examiner_path,
                   base_actions_path, package_root):
    """Replay the spliced package through the shipped entry point and require byte-equality."""
    import importlib.util
    import shutil

    folder = os.path.join(package_root, "replay_%s_%s" % (seed, seat))
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "main.py"), os.path.join(folder, "main.py"))
    with open(os.path.join(folder, "actions.json"), "w", encoding="utf-8") as handle:
        json.dump(splice(base_actions_path, tape), handle)
    spec = importlib.util.spec_from_file_location("spliced_entry_%s_%s" % (os.getpid(), seed),
                                                  os.path.join(folder, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(folder)

    def ours(observation, configuration=None):
        return policy.act(observation)

    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, examiner] if seat == 0 else [examiner, ours])
    actions = []
    for i in range(1, len(environment.steps)):
        state = environment.steps[i][seat]
        actions.append(getattr(state, "action", None) or
                       (state.get("action") if isinstance(state, dict) else None))
    cash = float(environment.steps[-1][seat].observation["farms"][seat]["money"])
    equal = len(actions) == len(expected_submitted) and all(
        json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
        for a, b in zip(actions, expected_submitted))
    return {"equal_actions": equal, "steps_compared": min(len(actions), len(tape)),
            "cash_replay": cash, "cash_recorded": recorded_cash,
            "cash_equal": abs(cash - recorded_cash) < 1e-6}


def census(tape):
    counts = {}
    idle = walking = working = 0
    for entry in tape:
        workers = [entry.get("farmer") or ["PASS"], *(entry.get("hands") or [])]
        for worker in workers:
            verb = worker[0] if worker else "PASS"
            counts[verb] = counts.get(verb, 0) + 1
            if verb in BUILTIN_WORK_VERBS:
                working += 1
            elif verb in MOVEMENT:
                walking += 1
            elif verb == "PASS":
                idle += 1
    total = sum(counts.values())
    return {"worker_turns": total,
            "work_share": round(working / total, 4) if total else 0,
            "walk_share": round(walking / total, 4) if total else 0,
            "idle_share": round(idle / total, 4) if total else 0,
            "verbs": counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--seeds", default="1,2,3", help="dev seeds only, never a registered band")
    parser.add_argument("--examiner", required=True)
    parser.add_argument("--entry", choices=("frozen", "chain"), default="frozen")
    parser.add_argument("--plans", default="", help="comma separated plan_ids, default all feasible")
    args = parser.parse_args()
    global USE_CHAIN_ENTRY
    USE_CHAIN_ENTRY = args.entry == "chain"

    manifest = json.load(open(args.manifest, encoding="utf-8"))
    base_actions = os.path.join(ROOT, "actions.json")
    out_dir = os.path.join(args.out_dir, "tapes")
    package_root = os.path.join(args.out_dir, "replays")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(package_root, exist_ok=True)
    wanted = set(p.strip() for p in args.plans.split(",") if p.strip())
    band_check = [s for s in map(int, args.seeds.split(",")) if 500000 <= s < 500048]
    if band_check:
        raise SystemExit("refusing to record on a registered evaluation seed: %s" % band_check)

    record = {"schema_version": 1, "kind": "season_plan_g0_record",
              "card": "CARD-SEASON-PLAN-GENERATION-20260920",
              "run_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "examiner": {"path": args.examiner, "sha256": digest(args.examiner)},
              "dev_seeds": [int(s) for s in args.seeds.split(",")],
              "plans": {}}
    from main import SHOP_PLANS
    for plan in manifest["plans"]:
        plan_id = plan["plan_id"]
        if wanted and plan_id not in wanted:
            continue
        if not plan["feasible"]:
            record["plans"][plan_id] = {"status": "rejected_infeasible",
                                        "cash_walk": plan["cash_walk"]}
            continue
        outcomes = []
        saved_tape = None
        skipped_worlds = []
        for seed in record["dev_seeds"]:
            run = record_plan(plan, seed, seat=0, examiner_path=args.examiner)
            shape_ok = len(run["tape"]) == LAST_STEP + 1
            in_support = tuple(run["shops_at_route_step"][:2]) not in SHOP_PLANS
            if not in_support:
                skipped_worlds.append({"seed": seed,
                                       "shops_at_route_step": run["shops_at_route_step"][:2]})
                continue
            replay = replay_matches(run["tape"], run["submitted"], run["cash"], seed, 0,
                                    args.examiner, base_actions,
                                    package_root) if shape_ok else None
            sound_episode = (shape_ok and in_support and replay is not None
                             and replay["equal_actions"] and replay["cash_equal"]
                             and run["done"] == ["DONE", "DONE"]
                             and not run["exception_turns"])
            outcomes.append({"seed": seed, "cash": run["cash"], "done": run["done"],
                             "shape_ok": shape_ok, "default_plan0_world": in_support,
                             "shops_at_route_step": run["shops_at_route_step"][:2],
                             "all_pass_steps": run["all_pass_steps"],
                             "exception_turns": run["exception_turns"][:5],
                             "replay_equal": None if replay is None else replay["equal_actions"],
                             "replay_cash": None if replay is None else replay["cash_replay"],
                             "sound": sound_episode})
            if saved_tape is None and shape_ok and in_support:
                saved_tape = run["tape"]
        sound = len(outcomes) >= 2 and all(o["sound"] for o in outcomes)
        entry = {"status": "sound" if sound else "unsound", "episodes": outcomes,
                 "skipped_out_of_support_worlds": skipped_worlds}
        if saved_tape is not None:
            tape_path = os.path.join(out_dir, "%s.json" % plan_id)
            with open(tape_path, "w", encoding="utf-8") as handle:
                json.dump(saved_tape, handle)
            entry["census"] = census(saved_tape)
            entry["tape_sha256"] = digest(tape_path)
            for previous_id, previous in record["plans"].items():
                if previous.get("tape_sha256") == entry["tape_sha256"]:
                    entry["duplicate_tape_of"] = previous_id
            if entry.get("duplicate_tape_of"):
                os.remove(tape_path)
        record["plans"][plan_id] = entry
        print("%-36s %s cash %s fallbacks %s"
              % (plan_id, entry["status"], [o["cash"] for o in outcomes],
                 [len(o["exception_turns"]) for o in outcomes]))
    out_file = os.path.join(ROOT, args.out_dir if not os.path.isabs(args.out_dir) else args.out_dir,
                            "g0_record.json")
    with open(out_file, "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=1)
    print("wrote %s" % out_file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
