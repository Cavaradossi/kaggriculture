"""Turn latency probe for core-planner layers. Not a win-rate oracle."""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make
from main import agent
from src.agent.policy import reset_sessions
from src.agent.strategy import temporary_overrides
from tools.core_planner_v2.metrics import percentile


def probe(layers, seed=204, out_name="latency.json"):
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    samples = []
    day_boundary = []
    crashes = 0
    with temporary_overrides(layers=layers):
        while not env.done:
            obs = env.state[0].observation
            hour = int(obs.get("hour", 0) or 0)
            t0 = time.perf_counter()
            try:
                act = agent(obs, env.configuration)
            except Exception:
                crashes += 1
                act = {"farmer": ["PASS"], "hands": [], "market": []}
            dt = (time.perf_counter() - t0) * 1000.0
            samples.append(dt)
            if hour == 0:
                day_boundary.append(dt)
            env.step([act, {"farmer": ["PASS"], "hands": [], "market": []}])
    report = {
        "layers": layers,
        "seed": seed,
        "n_turns": len(samples),
        "crashes": crashes,
        "normal_p50_ms": percentile(samples, 0.5),
        "normal_p99_ms": percentile(samples, 0.99),
        "day_boundary_p50_ms": percentile(day_boundary, 0.5),
        "day_boundary_p99_ms": percentile(day_boundary, 0.99),
        "max_ms": max(samples) if samples else 0.0,
    }
    path = os.path.join(ROOT, "src", "agent", "experiments", "results",
                        "windows_core_planner_v2", out_name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2)
        fh.write("\n")
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    probe({"capital_planner_v2": True, "deadline_scheduler_v2": False},
          out_name="latency_capital.json")
    probe({"capital_planner_v2": False, "deadline_scheduler_v2": True},
          out_name="latency_scheduler.json")
