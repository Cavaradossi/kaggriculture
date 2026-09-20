#!/usr/bin/env python3
"""CARD-MISSION-CHAIN-EXECUTOR-20260920: attribute every idle worker-turn to a named cause.

The card 16 census says the B4 control tape idles 74 percent of worker turns while the registered
budget promises 92 verbs per day. Before any chain machinery is built, the build must know which
failure owns those turns: (needless) the live need list is empty while budget remains, (blocked)
needs exist and budget remains but no need is performable for this worker, (budget-exhausted) the
day's verbs ran out, (walking) the worker is mid-route to a claimed task. Each class points at a
different repair, and building chains against the wrong class is how the tenth card spent three
fix iterations.

Offline tooling: runs the recording pipeline in-process on dev seeds only.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.experiments.season_plan_generation import dispatch  # noqa: E402


def trace_episode(plan, seed, examiner_path, chain_entry_flag=True):
    global CHAIN_ENTRY
    CHAIN_ENTRY = chain_entry_flag
    """Play one season with an instrumented act() and return per-cause turn counts."""
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent
    from src.agent.experiments.season_plan_generation import plan_entry
    from src.agent.experiments.mission_chain_executor import chain_entry

    policy = (chain_entry.ChainPlanPolicy(plan) if CHAIN_ENTRY
                                             else plan_entry.PlanPolicy(plan))
    stats = collections.Counter()
    realized_verbs = collections.Counter()
    end_of_day = {}
    samples = collections.defaultdict(list)
    budget_end_of_day = {}

    original_act = policy.act

    def instrumented(observation):
        step = int(observation["step"])
        day = dispatch.day_of(step)
        memory = policy.players.get(int(observation["player"]))
        action = original_act(observation)
        if memory is None:
            return action
        # Re-derive the world exactly as the dispatcher saw it this turn, before claims mutated it.
        view = policy._view(observation)
        needs = dispatch.live_needs(view, day, dict(memory["budget"]), view["seeds"],
                                    observation.get("configuration") or {})
        streams = [action["farmer"], *action.get("hands", [])]
        for worker, stream in enumerate(streams):
            verb = stream[0] if stream else "PASS"
            budget_left = sum(max(0, int(v)) for v in memory["budget"].values())
            if verb in ("NORTH", "SOUTH", "EAST", "WEST"):
                stats["walking"] += 1
            elif verb != "PASS":
                stats["work"] += 1
            else:
                if budget_left <= 0:
                    stats["idle_budget_exhausted"] += 1
                elif not needs:
                    stats["idle_needless"] += 1
                else:
                    performable = [need for need in needs
                                   if dispatch._can_perform(view, worker, need,
                                                            dispatch.carrying(view["inventories"][worker]
                                                                               if worker < len(view["inventories"]) else {}))]
                    funded = [need for need in performable
                              if memory["budget"].get(dispatch.cost_of(need), 0) > 0]
                    if funded:
                        stats["idle_claim_failure"] += 1
                        if len(samples["idle_claim_failure"]) < 6:
                            samples["idle_claim_failure"].append(
                                [step, worker, [n["verb"] for n in funded[:5]], dict(memory["budget"])])
                    elif performable:
                        stats["idle_verb_budget_spent"] += 1
                        if len(samples["idle_verb_budget_spent"]) < 6:
                            samples["idle_verb_budget_spent"].append(
                                [step, worker, [n["verb"] for n in performable[:5]], dict(memory["budget"])])
                    else:
                        stats["idle_blocked"] += 1
                        if len(samples["idle_blocked"]) < 6:
                            samples["idle_blocked"].append(
                                [step, worker, [n["verb"] for n in needs[:5]], dict(memory["budget"])])
        if step % 24 == 23:
            budget_end_of_day[day] = {k: int(v) for k, v in memory["budget"].items() if v}
            # End-of-day carried stock is destroyed when the crew disbands, so anything still in a
            # bag at this tick is income the model counted and the engine will never see.
            carried = sum(sum(dispatch.carrying(bag).values()) for bag in view["inventories"])
            shed_total = sum(view["shed"].values())
            end_of_day[str(day)] = {"carried": carried, "shed": shed_total,
                                    "money": float(observation["farms"][observation["player"]]["money"])}
        verb_seen = sum(stream[0] == "HARVEST" for stream in
                        [action["farmer"], *action.get("hands", [])])
        realized_verbs["HARVEST"] += verb_seen
        return action

    policy.act = instrumented

    def ours(observation, configuration=None):
        return policy.act(observation)

    with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(seed)})
        environment.run([ours, examiner])
    final = environment.steps[-1][0]
    observation = final.get("observation") if isinstance(final, dict) else final.observation
    return stats, dict(budget_end_of_day), samples, float(observation["farms"][0]["money"]), \
        dict(end_of_day), dict(realized_verbs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--plan", default="B4_control_day_zero_herd")
    parser.add_argument("--seeds", default="3,7")
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "submissions", "tschinkel", "main.py"))
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    manifest = json.load(open(args.manifest, encoding="utf-8"))
    entry = next(item for item in manifest["plans"] if item["plan_id"] == args.plan)
    plan = {key: entry[key] for key in ("orders_by_step", "work_budget_by_day")
            if key in entry}
    plan.update({key: entry[key] for key in ("crew", "crops", "herd", "land_days", "fertiliser")
                 if key in entry})

    total = collections.Counter()
    all_samples = {}
    days_seen = {}
    carry_seen = {}
    cashes = {}
    for seed in [int(s) for s in args.seeds.split(",") if s.strip()]:
        stats, budget_end, samples, cash, end_of_day, realized = trace_episode(
            plan, seed, args.examiner)
        total.update(stats)
        for key, rows in samples.items():
            all_samples.setdefault(key, []).extend(rows[:3])
        days_seen[str(seed)] = {d: remaining for d, remaining in budget_end.items() if remaining}
        carry_seen[str(seed)] = {d: snap for d, snap in sorted(end_of_day.items(), key=lambda kv: int(kv[0]))[:14]}
        cashes[str(seed)] = cash
        print("seed %d: %s cash %.0f" % (seed, dict(stats), cash), flush=True)

    turns = sum(total.values())
    record = {
        "kind": "idle_attribution_trace", "card": "CARD-MISSION-CHAIN-EXECUTOR-20260920",
        "plan": args.plan, "seeds": cashes, "worker_turns": turns,
        "shares": {key: round(value / turns, 4) for key, value in sorted(total.items())},
        "counts": dict(total),
        "budget_left_by_day_sample": {seed: {str(day): budget for day, budget in
                                             list(days_seen[seed].items())[:8]}
                                      for seed in days_seen},
        "end_of_day_snapshots": carry_seen,
        "examples": all_samples,
        "reading_hint": "idle_needless dominates => the crop base died or was never big enough, "
                        "chains cannot fix it; idle_claim_failure dominates => dispatch lost work "
                        "that was there and funded, the dispatcher is the wall; "
                        "idle_verb_budget_spent dominates => the plan under-budgeted the live verbs "
                        "while other budget lines idled, the budget table is the wall",
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    json.dump(record, open(args.out, "w", encoding="utf-8"), indent=1)
    print(json.dumps(record["shares"], indent=1))


if __name__ == "__main__":
    sys.exit(main())
