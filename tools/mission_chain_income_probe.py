#!/usr/bin/env python3
"""One-episode income probe for the chains candidate: where does the money go if it goes nowhere.

CARD-MISSION-CHAIN-EXECUTOR-20260920 fix-iteration diagnostic (not a gate): replays the B4 chains
episode with the money trace beside each step that carries a SELL block, and reports the final shed.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("PYTHONHASHSEED", "0")

from src.agent.experiments.mission_chain_executor import chain_entry  # noqa: E402


def main():
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    manifest_path = os.path.join(ROOT, "src", "agent", "experiments", "results",
                                 "season_plan_funding_bridge_20260920",
                                 "candidate_plan_manifest_bridge.json")
    entry = next(e for e in json.load(open(manifest_path, encoding="utf-8"))["plans"]
                 if e["plan_id"] == (sys.argv[1] if len(sys.argv) > 1 else "B4_control_day_zero_herd"))
    plan = {k: entry[k] for k in ("orders_by_step", "work_budget_by_day", "crew",
                                  "crops", "herd", "land_days", "fertiliser")}
    policy = chain_entry.ChainPlanPolicy(plan)
    orders = {int(s): block for s, block in entry["orders_by_step"].items()}
    events = []

    def ours(observation, configuration=None):
        action = policy.act(observation)
        step = int(observation["step"])
        money = float(observation["farms"][observation["player"]]["money"])
        sells = [o for o in orders.get(step, []) if o[0] == "SELL"]
        events.append((step, money, sells))
        return action

    with IsolatedFileAgent(os.path.join(ROOT, "tests", "fixtures", "submissions",
                                        "tschinkel", "main.py"), reload_on_reset=True) as examiner:
        environment = make("kaggriculture", configuration={"seed": int(sys.argv[2]) if len(sys.argv) > 2 else 3})
        environment.run([ours, examiner])

    final = environment.steps[-1][0]
    observation = final.get("observation") if isinstance(final, dict) else final.observation
    shed = {k: v for k, v in observation["private"]["shed"].items() if v}
    previous = 3000.0
    income_events = []
    for step, money, sells in events:
        delta = money - previous
        if sells or abs(delta) > 20:
            income_events.append({"step": step, "delta": round(delta, 1), "sells": sells})
        previous = money
    print(json.dumps({"final_money": events[-1][1], "shed": shed,
                      "events_first30": income_events[:30]}, indent=1))


if __name__ == "__main__":
    main()
