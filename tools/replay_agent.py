"""Canonical open-loop replay agent for offline pressure tests.

Episode row 0 contains the initialized observation. The action taken from
observation step ``s`` is recorded on episode row ``s + 1``.
"""
from src.agent.contracts import empty_action
from tools.replay_io import load_episode


def action_for_step(steps, seat, step):
    try:
        row_index = int(step) + 1
        seat_index = int(seat)
    except (TypeError, ValueError, OverflowError):
        return empty_action()
    if row_index < 1 or row_index >= len(steps):
        return empty_action()
    row = steps[row_index]
    if not isinstance(row, list) or not 0 <= seat_index < len(row):
        return empty_action()
    item = row[seat_index]
    action = item.get("action") if isinstance(item, dict) else None
    return action if isinstance(action, dict) else empty_action()


def replay_agent_from_steps(steps, seat):
    frozen_steps = tuple(steps or ())

    def agent(observation, _configuration):
        observation = observation if isinstance(observation, dict) else {}
        return action_for_step(frozen_steps, seat, observation.get("step", 0))

    return agent


def file_replay_agent(path, seat):
    return replay_agent_from_steps(load_episode(path).get("steps") or [], seat)
