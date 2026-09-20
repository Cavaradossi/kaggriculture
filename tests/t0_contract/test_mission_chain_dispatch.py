"""Discriminating tests for the card-17 chain dispatch carry accounting (offline layer)."""
from src.agent.experiments.mission_chain_executor import chain_dispatch


def _view(position, shed_cow=0):
    return {"tiles": [[None] * 12 for _ in range(12)],
            "positions": [position], "inventories": [{}],
            "shed": {"COW": shed_cow}, "seeds": {}, "prices": {}}


def test_carried_animal_product_is_unload_bound_not_errand_exempted():
    view = _view((0, 0))
    view["inventories"][0] = {"MILK": 3}
    held = chain_dispatch.carrying(view["inventories"][0])
    load = chain_dispatch._unload_bound_load(view, 0, [], held)
    assert load == 3, "milk in a bag far from any animal must head to the shed"


def test_feed_wheat_only_exempt_at_the_feeding_tile():
    view = _view((0, 0))
    view["inventories"][0] = {"WHEAT": 2}
    held = chain_dispatch.carrying(view["inventories"][0])
    unfed_elsewhere = [{"verb": "FEED", "args": [], "at": (6, 6), "priority": 0}]
    assert chain_dispatch._unload_bound_load(view, 0, unfed_elsewhere, held) == 2
    unfed_here = [{"verb": "FEED", "args": [], "at": (0, 0), "priority": 0}]
    # one animal feeds from the bag here; the second wheat is stock and unload-bound
    assert chain_dispatch._unload_bound_load(view, 0, unfed_here, held) == 1
    view["inventories"][0] = {"WHEAT": 1}
    held = chain_dispatch.carrying(view["inventories"][0])
    assert chain_dispatch._unload_bound_load(view, 0, unfed_here, held) == 0


def test_worker_with_stock_starts_unloading_toward_shed():
    view = _view((0, 0))
    view["inventories"][0] = {"WHEAT": 4}
    state = {}
    budget = {"WATER": 5}
    needs = [{"verb": "WATER", "args": [], "at": (1, 1), "priority": 1}]
    action = chain_dispatch.choose_action(view, 0, state, needs, budget, {})
    assert action[0] in ("EAST", "SOUTH"), "stock outranks a fresh claim; head for the shed"
    assert state[0]["kind"] == "unloading"
