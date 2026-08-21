"""E5-OPTION-002 quick local check (NOT the promotion gate).

Runs our agent vs `pass` on a few seeds, with staged_cap2 OFF (proven cap1
path) and ON (staged land bundle), and reports reward + final quadrant count.
This only verifies (a) no crash and (b) the staged path actually buys extra
land and does not regress the vs-PASS anchor badly. The real promotion
criterion is the strict paired win-rate gate (tools/winrate_gate.py).
"""
import os
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)

from kaggle_environments import make
from src.agent import strategy as _strategy
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import agent as our_agent, reset_sessions

set_run_mode(RunMode.SIM_EVAL)  # surface exceptions instead of masking


def run(seed, staged):
    reset_sessions()
    _strategy.reset_cache()
    if staged:
        cm = _strategy.temporary_overrides(layers={"staged_cap2": True})
    else:
        cm = _strategy.temporary_overrides(layers={"staged_cap2": False})
    with cm:
        env = make("kaggriculture", configuration={"seed": seed})
        # our agent as p0 (callable), builtin `pass` as p1
        env.run([our_agent, "pass"])
    st = env.state
    reward = [s.reward for s in st]
    # pull final quadrant count from the last observation of player 0
    obs = env.steps[-1][0].observation
    quads = len(obs["farms"][0].get("unlocked_quadrants", []))
    return reward[0], quads


def main():
    seeds = [0, 1, 2]
    print(f"{'seed':>4} | {'cap1 reward':>11} {'cap1 q':>5} | {'staged reward':>13} {'stg q':>5} | delta")
    print("-" * 70)
    for seed in seeds:
        r_off, q_off = run(seed, False)
        r_on, q_on = run(seed, True)
        print(f"{seed:>4} | {r_off:>11.0f} {q_off:>5} | {r_on:>13.0f} {q_on:>5} | {r_on - r_off:>+8.0f}")
    print("\nNote: vs-PASS is an upper-bound anchor, not the live win-rate gate.")


if __name__ == "__main__":
    t0 = time.perf_counter()
    main()
    print(f"(elapsed {time.perf_counter() - t0:.1f}s)")
