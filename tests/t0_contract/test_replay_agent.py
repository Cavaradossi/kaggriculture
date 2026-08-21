from src.agent.contracts import empty_action
from tools.replay_agent import action_for_step, replay_agent_from_steps


def _action(label):
    return {"farmer": [label], "hands": [], "market": []}


def test_replay_row_zero_is_initial_state_not_first_action():
    steps = [
        [{"action": _action("WRONG0")}, {"action": _action("WRONG1")}],
        [{"action": _action("NORTH")}, {"action": _action("SOUTH")}],
        [{"action": _action("EAST")}, {"action": _action("WEST")}],
    ]
    assert action_for_step(steps, 0, 0) == _action("NORTH")
    assert action_for_step(steps, 1, 0) == _action("SOUTH")
    assert replay_agent_from_steps(steps, 0)({"step": 1, "player": 1}, {}) == _action("EAST")


def test_replay_agent_fails_closed_for_bad_or_exhausted_rows():
    steps = [[{}, {}], [None, {"action": "bad"}]]
    assert action_for_step(steps, 0, 0) == empty_action()
    assert action_for_step(steps, 1, 99) == empty_action()
    assert replay_agent_from_steps(steps, 0)(None, {}) == empty_action()
