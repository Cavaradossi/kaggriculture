"""Debug: log day / money / quadrant count for the staged path on seed 0."""
import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from kaggle_environments import make
from src.agent import strategy as _strategy
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import agent as our_agent, reset_sessions

set_run_mode(RunMode.SIM_EVAL)


def main(seed=0):
    reset_sessions()
    _strategy.reset_cache()
    with _strategy.temporary_overrides(layers={"staged_cap2": True}):
        env = make("kaggriculture", configuration={"seed": seed})
        # Run by stepping so we can inspect each day boundary.
        env.run([our_agent, "pass"])
    # Re-step using the recorded steps to extract day-0/hour-0 snapshots.
    # env.steps[-1] is final; walk all steps for player 0 hour==0.
    seen = set()
    print(f"{'day':>4} {'money':>9} {'quads':>5}")
    for step_state in env.steps:
        obs = step_state[0].observation
        day = obs["day"]
        hour = obs["hour"]
        if hour == 0 and day not in seen:
            seen.add(day)
            money = int(obs["farms"][0]["money"])
            quads = len(obs["farms"][0].get("unlocked_quadrants", []))
            print(f"{day:>4} {money:>9} {quads:>5}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
