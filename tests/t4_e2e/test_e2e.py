import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from kaggle_environments import make

# Load through main.py so the import path matches the real Kaggle submission
# (BLUEPRINT §191: "only invoked via main.py"). This removes the exec()-based
# __file__ NameError that was the root cause of the [3000, 3000] false green.
from src.agent.policy import agent
from src.agent.contracts import RunMode, set_run_mode


def test_e2e_full_run():
    # Surface agent exceptions loudly during tests instead of masking them as a
    # silent empty action. The default RunMode is ONLINE, which would swallow
    # exceptions on submission; LOCAL_DEV makes regressions fail the test hard.
    set_run_mode(RunMode.LOCAL_DEV)

    env = make("kaggriculture", configuration={"seed": 0})
    env.run([agent, "pass"])
    status = [s.status for s in env.state]
    assert status == ["DONE", "DONE"]              # T4: 720 turns, 0 errors

    # False-green guard: player 0 (our agent) must not idle at the 3000 starting
    # money. The "pass" opponent legitimately stays at 3000, so assert only on P0.
    reward_p0 = env.state[0].reward
    assert reward_p0 != 3000, f"agent idle (reward={reward_p0}) - false green not fixed"

    # Stronger gate: L1 economy must be net positive once harvest is wired.
    # Validated ~4030-4176 across seeds after the _is_mature fix; 3500 leaves
    # headroom for seed variance while still catching economic regressions.
    assert reward_p0 > 3500, f"L1 reference not profitable (reward={reward_p0})"
