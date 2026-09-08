import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from kaggle_environments import make

from src.agent.contracts import RunMode, set_run_mode
from src.agent.starter_policy import agent as l0_agent


def _run(agent_a, agent_b, seed=0):
    set_run_mode(RunMode.LOCAL_DEV)
    env = make("kaggriculture", configuration={"seed": seed})
    env.run([agent_a, agent_b])
    assert [s.status for s in env.state] == ["DONE", "DONE"]
    return env.state[0].reward


def test_l0_runs_full_vs_pass():
    reward = _run(l0_agent, "pass")
    assert reward != 3000, "L0 starter idled (false green)"


def test_l0_runs_full_vs_starter():
    # L0 is a re-implementation of the official starter; both must run to
    # completion and be non-idle. Exact reward parity is not asserted (harness
    # seed/ordering differences).
    reward = _run(l0_agent, "starter")
    assert reward != 3000, "L0 starter idled vs official starter"


def test_l0_player_swap_symmetry():
    # Mirror test (T5 E2E-003): swapping player order must not self-destruct.
    set_run_mode(RunMode.LOCAL_DEV)
    env = make("kaggriculture", configuration={"seed": 0})
    env.run([l0_agent, "pass"])
    assert [s.status for s in env.state] == ["DONE", "DONE"]
    env2 = make("kaggriculture", configuration={"seed": 0})
    env2.run(["pass", l0_agent])
    assert [s.status for s in env2.state] == ["DONE", "DONE"]
