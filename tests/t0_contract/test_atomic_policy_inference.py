"""Contract tests for the deployable atomic policy: keys, shapes, information boundary, torch-free.

These exist because the first latency probe recorded zero rows for a whole episode: the forward pass
looked up order-head weights under one name and the initialiser wrote them under another, and
nothing until a real episode run checked the two agree. A key that is missing at turn 1 is a crash
on the live board, so the check belongs here rather than in an experiment's printout.
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy, atomic_random_weights  # noqa: E402


def required_weight_keys():
    keys = ["trunk_w", "trunk_b", "slot_w"]
    for head in atomic_policy.UNIT_HEADS:
        keys += [head + "_w", head + "_b"]
    for head in atomic_policy.ORDER_HEADS:
        keys += ["order_%s_w" % head, "order_%s_b" % head]
    return keys


def observation_fixture():
    """The smallest observation the builder accepts, plus one rich enough to exercise every branch."""
    tiles = [[{"locked": True}, {"weed": True}, {"crop": {"name": "WHEAT", "growth": 2,
                                                           "watered": True, "fertilized": True}},
              {"structure": "coop"}] for _ in range(4)]
    return {
        "step": 121, "day": 6, "hour": 1, "player": 0,
        "farms": [
            {"money": 4200.0, "farmer": [2, 3], "hands": [[1, 1], [3, 2]], "hires_today": 1,
             "tiles": tiles, "unlocked_quadrants": ["NW", "NE"],
             "animals": [{"type": "COW"}]},
            {"money": 3100.0, "farmer": [1, 1], "hands": [], "tiles": tiles,
             "unlocked_quadrants": ["NW"]},
        ],
        "private": {"shed": {name: 3 for name in atomic_policy.PRODUCTS},
                    "seeds": {name: 2 for name in atomic_policy.CROPS},
                    "inventories": [{}, {"WHEAT": 2}, {}]},
        "market": {"prices": {name: 120 for name in atomic_policy.PRODUCTS},
                   "inventory": {name: 9600 for name in atomic_policy.PRODUCTS}},
        "town": {"unlocked_shops": ["BAKERY", "BAKERY", "PET_CAFE"]},
    }


def test_the_forward_and_the_initialiser_agree_on_every_weight_name():
    weights = atomic_random_weights.random_weights(7)
    assert sorted(required_weight_keys()) == sorted(weights)


def test_weight_matrices_have_the_rows_and_columns_the_forward_reads():
    weights = atomic_random_weights.random_weights(7)
    width = atomic_policy.GLOBAL_WIDTH
    assert len(weights["trunk_w"]) == len(weights["trunk_b"]) * width
    assert len(weights["slot_w"]) == atomic_policy.TRUNK * atomic_policy.SLOT_WIDTH
    for head, size in atomic_policy.UNIT_HEADS.items():
        assert len(weights[head + "_b"]) == size
        assert len(weights[head + "_w"]) == size * atomic_policy.TRUNK
    for head, size in atomic_policy.ORDER_HEADS.items():
        rows = size * atomic_policy.ORDER_SLOTS
        assert len(weights["order_%s_b" % head]) == rows
        assert len(weights["order_%s_w" % head]) == rows * atomic_policy.TRUNK


def test_the_declared_parameter_count_is_the_one_initialisation_builds():
    weights = atomic_random_weights.random_weights(7)
    laid_out = sum(len(values) for values in weights.values())
    assert laid_out == atomic_policy.PARAMETERS
    report = atomic_policy.shape_report()
    assert report["parameters"] == laid_out
    assert report["fits_parameter_cap"] is True


def test_initialisation_is_deterministic_in_the_seed():
    assert atomic_random_weights.random_weights(11) == atomic_random_weights.random_weights(11)
    assert atomic_random_weights.random_weights(11) != atomic_random_weights.random_weights(12)


def test_the_state_builder_covers_a_bare_observation_without_raising():
    for observation in ({}, {"farms": []}, observation_fixture()):
        mine, theirs, features = atomic_policy.turn_state(observation)
        assert len(features) == atomic_policy.GLOBAL_WIDTH
        assert mine["worker_count"] >= 1
        assert theirs["cash"] >= 0.0


def test_the_forward_produces_one_score_block_per_worker_slot():
    unit_scores, order_scores = atomic_policy.forward_turn(
        observation_fixture(), atomic_random_weights.random_weights(3))
    assert len(unit_scores) == 3
    for scores in unit_scores:
        assert set(scores) == set(atomic_policy.UNIT_HEADS)
        for head, size in atomic_policy.UNIT_HEADS.items():
            assert len(scores[head]) == size
    for head, size in atomic_policy.ORDER_HEADS.items():
        assert len(order_scores[head]) == size * atomic_policy.ORDER_SLOTS


def test_the_gated_decoder_and_the_full_decoder_emit_the_same_action():
    """Skipping heads the chosen verbs do not read must not change a single emitted decision."""
    for seed in (1, 2, 3, 4, 5):
        weights = atomic_random_weights.random_weights(seed)
        gated, gated_orders = atomic_policy.forward_turn(observation_fixture(), weights, gate=True)
        full, full_orders = atomic_policy.forward_turn(observation_fixture(), weights, gate=False)
        assert [atomic_policy.decode_unit(scores) for scores in gated] == \
            [atomic_policy.decode_unit(scores) for scores in full]
        assert atomic_policy.decode_orders(gated_orders) == atomic_policy.decode_orders(full_orders)


def test_the_emitted_action_uses_only_vocabulary_the_engine_accepts():
    action = atomic_policy.act(observation_fixture(), atomic_random_weights.random_weights(5))
    assert set(action) == {"farmer", "hands", "market"}
    units = [action["farmer"]] + list(action["hands"])
    assert 1 <= len(units) <= atomic_policy.MAX_WORKERS
    for unit in units:
        assert unit[0] in atomic_policy.UNIT_VERBS
        if unit[0] in ("PICKUP", "DROP", "PLACE", "PLANT"):
            assert unit[1] in atomic_policy.ITEMS
            assert unit[2] in atomic_policy.UNIT_COUNT_BUCKETS
        else:
            assert len(unit) == 1
    assert len(action["market"]) <= atomic_policy.ORDER_SLOTS
    for order in action["market"]:
        assert order[0] in atomic_policy.ORDER_VERBS[1:]
        if order[0] not in ("HIRE", "BUY_LAND"):
            assert order[1] in atomic_policy.ITEMS
            assert order[2] in atomic_policy.ORDER_QUANTITY_BUCKETS


def test_decoding_never_emits_an_empty_order_slot():
    zero = {"verb": [0.0] * len(atomic_policy.ORDER_VERBS) * atomic_policy.ORDER_SLOTS,
            "item": [0.0] * len(atomic_policy.ITEMS) * atomic_policy.ORDER_SLOTS,
            "quantity": [0.0] * len(atomic_policy.ORDER_QUANTITY_BUCKETS) * atomic_policy.ORDER_SLOTS}
    zero["verb"][0] = 1.0
    assert atomic_policy.decode_orders(zero) == []


def test_the_decoder_skips_slots_marked_none_and_keeps_the_rest():
    scores = {"verb": [], "item": [], "quantity": []}
    for slot in range(atomic_policy.ORDER_SLOTS):
        scores["verb"].extend([0.0] * len(atomic_policy.ORDER_VERBS))
        scores["item"].extend([0.0] * len(atomic_policy.ITEMS))
        scores["quantity"].extend([0.0] * len(atomic_policy.ORDER_QUANTITY_BUCKETS))
        if slot in (1, 3):
            scores["verb"][slot * len(atomic_policy.ORDER_VERBS)] = 9.0
            continue
        scores["verb"][slot * len(atomic_policy.ORDER_VERBS)
                       + atomic_policy.ORDER_VERBS.index("SELL")] = 9.0
        scores["item"][slot * len(atomic_policy.ITEMS)
                       + atomic_policy.ITEMS.index("MILK")] = 9.0
    orders = atomic_policy.decode_orders(scores)
    assert len(orders) == atomic_policy.ORDER_SLOTS - 2
    assert all(order == ["SELL", "MILK", atomic_policy.ORDER_QUANTITY_BUCKETS[0]]
               for order in orders)


def test_the_deployable_module_never_imports_a_training_framework():
    with open(os.path.join(ROOT, "tools", "atomic_policy.py"), encoding="utf-8") as handle:
        source = handle.read()
    for framework in ("torch", "tensorflow", "numpy", "stable_baselines"):
        assert "import %s" % framework not in source


def test_forward_features_matches_the_observation_path():
    """The seam the trained weights are checked against must be the shipped forward, not a twin."""
    weights = atomic_random_weights.random_weights(9)
    observation = observation_fixture()
    mine, _, base = atomic_policy.turn_state(observation)
    slots = max(1, min(mine["worker_count"], atomic_policy.MAX_WORKERS))
    from_features = atomic_policy.forward_features(
        base, [atomic_policy.slot_features(mine, slot) for slot in range(slots)], weights)
    from_observation = atomic_policy.forward_turn(observation, weights)
    assert from_features[0] == from_observation[0]
    assert from_features[1] == from_observation[1]


def test_the_same_weights_and_observation_always_emit_the_same_action():
    weights = atomic_random_weights.random_weights(4)
    observation = observation_fixture()
    first = atomic_policy.act(observation, weights)
    for _ in range(3):
        assert atomic_policy.act(observation, weights) == first


def test_the_generated_candidate_falls_back_and_the_forward_stays_torch_free(tmp_path):
    """A broken observation must still buy a schema-valid action, and the counter must see it."""
    from tools import atomic_policy_export

    weights = atomic_random_weights.random_weights(6)
    path = atomic_policy_export.write_candidate(weights, "test-digest",
                                                str(tmp_path / "candidate_under_test.py"))
    candidate = atomic_policy_export.load_candidate(path)
    assert candidate.agent({"farms": [{}, {}], "player": 0, "step": 3}) is not None
    broken = candidate.agent({"farms": [{"hands": 5}], "player": 0, "step": 7})
    assert broken["farmer"] == ["PASS"] and broken["market"] == []
    assert candidate.FALLBACK_TURNS == 1
    with open(os.path.join(ROOT, "tools", "atomic_policy.py"), encoding="utf-8") as handle:
        assert "import torch" not in handle.read()


@pytest.mark.parametrize("slot", [0, 1, 7, 40])
def test_a_slot_beyond_the_observed_workers_still_builds_features(slot):
    mine, _, _ = atomic_policy.turn_state(observation_fixture())
    built = atomic_policy.slot_features(mine, slot)
    assert len(built) == atomic_policy.SLOT_WIDTH
    assert all(0.0 <= value <= 2.0 for value in built)
