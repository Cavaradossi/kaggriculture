"""A deployment-sized terminal exit layer: sell what the shed actually holds, keep the rest.

The engine commits market orders unit by unit and drops the rest of a player's order list
for that turn as soon as one unit cannot be committed. A request to sell more of a product
than the shed holds is therefore not a harmless over-request: it takes every later order in
the same turn down with it, and in the last steps of a season there is no later turn.

The parent entry keeps its own ordering and its own quantities, and in the terminal window
can ask for goods it does not hold. This layer changes only that: each ``SELL`` is clamped
to what is actually available in our own shed at the moment we are asked to decide, and the
clamped remainder is remembered so it can be offered again on a following turn instead of
evaporating.

Deliberately small and deliberately honest about what it cannot know. The observation we are
given is taken before this turn's field work, so goods harvested or dropped to the shed
later in the same step are not visible to us; clamping may therefore hold back a unit that
would have filled. That costs an order slot, not the goods: the remembered remainder is
offered again next turn.
"""
from __future__ import annotations

import copy

TERMINAL_WINDOW_START = 624
LAST_STEP = 718
MAX_ORDERS = 10
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")


class TerminalExitState:
    """Per-player memory of what we could not sell yet."""

    def __init__(self):
        self.unsold = {}
        self.last_step = -1

    def restart_episode(self, step):
        """Clear carried-over unsold goods when a new episode starts.

        Kaggle calls the agent with step zero first, and a step that does not advance means
        the runner has restarted rather than continued.
        """
        if step == 0 or step <= self.last_step:
            self.unsold = {}
        self.last_step = step


def shed_available(observation):
    """Our own shed contents as the engine reports them to us right now."""
    private = observation.get("private") or {}
    shed = private.get("shed") or {}
    return {item: max(0, int(quantity or 0)) for item, quantity in shed.items()}


def _is_sell(order):
    return bool(order) and order[0] == "SELL" and len(order) >= 3


def clamp_market_orders(market, available, state):
    """Rewrite one turn's market orders so no ``SELL`` asks for goods we do not hold.

    Returns the new order list plus the units still unsold after this turn. Orders that are
    not sells pass through untouched and in their original position, so buying feed or
    hiring stays exactly as the parent decided.
    """
    remaining = dict(available)
    held_back = {item: quantity for item, quantity in state.unsold.items() if quantity > 0}
    orders = list(market or [])

    fixed = []
    for order in orders:
        if not _is_sell(order):
            fixed.append(order)
            continue
        item = order[1]
        wanted = max(0, int(order[2]))
        if item not in PRODUCTS:
            fixed.append(order)
            continue
        can_fill = min(wanted, remaining.get(item, 0))
        remaining[item] = remaining.get(item, 0) - can_fill
        carry = held_back.pop(item, 0) + (wanted - can_fill)
        if carry > 0:
            held_back[item] = carry
        if can_fill > 0:
            fixed.append(["SELL", item, can_fill])

    for item in sorted(held_back):
        if len(fixed) >= MAX_ORDERS:
            break
        can_fill = min(held_back[item], remaining.get(item, 0))
        if can_fill > 0:
            fixed.append(["SELL", item, can_fill])
            remaining[item] = remaining.get(item, 0) - can_fill
            held_back[item] -= can_fill
        if held_back[item] <= 0:
            del held_back[item]
    state.unsold = held_back
    return fixed[:MAX_ORDERS], dict(held_back)


def decide(observation, parent_action, state):
    """Apply the layer to one turn, returning a schema-valid action dict.

    Outside the terminal window the parent action is returned unchanged, which is what the
    non-trigger equivalence check in ``tests/t0_contract/test_terminal_exit_clamp.py`` pins.
    """
    action = copy.deepcopy(parent_action)
    step = int(observation.get("step") or 0)
    state.restart_episode(step)
    if step < TERMINAL_WINDOW_START or step > LAST_STEP:
        return action
    market = action.get("market")
    if not isinstance(market, list):
        return action
    action["market"], _ = clamp_market_orders(market, shed_available(observation), state)
    return action
