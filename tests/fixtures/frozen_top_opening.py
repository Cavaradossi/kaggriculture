"""Frozen public-replay opponent used by mirror tests.

The action table is verified by an immutable SHA-256 in the test suite against
episode 91600096.  After the observed opening it deliberately passes, so tests
exercise market collision without pretending to reproduce private late-game
logic.
"""

from src.agent.opening_book import _DAY0
from src.agent.policy import agent as live_agent


def agent(observation, configuration):
    step = int(observation.get("step", 0))
    if 0 <= step < len(_DAY0):
        action = _DAY0[step]
        return {"farmer": list(action["farmer"]),
                "hands": [list(a) for a in action["hands"]],
                "market": [list(o) for o in action["market"]]}
    return {"farmer": ["PASS"], "hands": [], "market": []}


def perturbed_agent(observation, configuration):
    """Live policy with one fewer opening melon seed (a small archetype perturbation)."""
    action = live_agent(observation, configuration)
    if int(observation.get("step", 0)) == 0:
        action = {"farmer": list(action.get("farmer", ["PASS"])),
                  "hands": [list(a) for a in action.get("hands", [])],
                  "market": [list(o) for o in action.get("market", [])]}
        for order in action["market"]:
            if order[:2] == ["BUY_SEED", "MELON"]:
                order[2] = max(1, int(order[2]) - 1)
    return action
