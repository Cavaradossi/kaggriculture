"""Check the budget harness before it claims a measurement.

The harness is only useful if the wrapper it times cannot change behaviour, so every case here is
about that: the same underlying action must come back out of each shape, the digest must move when
the stream moves, and the quantile must be a real order statistic.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.decision_budget_measure import (build_table, corrupt_observations, digest, quantile,
                                           wrap)  # noqa: E402


def base_action(observation):
    return {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 3]]}


def test_every_measured_shape_returns_the_underlying_action_unchanged():
    for variant in ("none", "copy", "table", "edit"):
        assert wrap(base_action, variant)({"day": 3}) == base_action(None)


def test_the_digest_follows_the_stream_and_not_the_object_identity():
    first = digest([[{"farmer": ["PASS"]}]] * 3)
    assert first == digest([[{"farmer": ["PASS"]}]] * 3)
    assert first != digest([[{"farmer": ["PASS"]}]] * 2 + [[{"farmer": ["WATER"]}]])


def test_the_quantile_is_an_order_statistic_and_survives_empty_input():
    values = [float(value) for value in range(101)]
    assert quantile(values, 0.50) == 50.0
    assert quantile(values, 0.99) == 99.0
    assert quantile([], 0.95) == 0.0


def test_the_lookup_shape_is_keyed_by_product_and_day_as_a_compiled_rule_would_be():
    table = build_table(days=30)
    assert len(table) == 9 * 30
    assert ("WHEAT", 0) in table and ("WOOL", 29) in table


def test_the_fallback_cases_are_the_shapes_the_online_runner_could_hand_us():
    cases = corrupt_observations()
    assert len(cases) == 4
    assert all(isinstance(case, dict) for case in cases)
    assert any("market" not in case for case in cases)


def test_a_wrapper_prepares_its_layer_once_and_not_inside_the_timed_call(monkeypatch):
    """A first version rebuilt the lookup table on every turn, inflating the measured entry cost.

    The harness has to price the layer shape, not its own construction, so anything a real layer
    would compile once must be built once here too.
    """
    from tools import decision_budget_measure as module

    builds = []
    monkeypatch.setattr(module, "build_table", lambda *args, **kwargs: builds.append(1) or {})

    def underlying(observation, configuration):
        return {"farmer": ["PASS"], "hands": [], "market": []}

    wrapped = module.wrap(underlying, "table")
    for _ in range(200):
        assert wrapped({"day": 4}, {}) == underlying({"day": 4}, {})
    assert len(builds) == 1


def test_the_loader_refuses_an_entry_that_is_not_the_shipped_package_shape(tmp_path):
    """The default entry is this branch's root main.py, which is not the deployed agent on every line.

    The first reading of the card timed the legacy policy standing at that path on one integration
    line and reported it as the deployed entry's cost. The production package carries actions.json beside
    main.py; the submitted file-agent archives of the current lineage carry main.py alone, so that file
    can no longer be the only discriminator - an unknown shape is still refused, and the caller has to
    name the shape it is measuring.
    """
    from tools.decision_budget_measure import load_entry

    stub = tmp_path / "main.py"
    stub.write_text("def agent(observation, configuration):\n    return {}\n", encoding="utf-8")
    try:
        load_entry(stub)
    except RuntimeError as error:
        assert "actions.json" in str(error)
    else:
        raise AssertionError("an entry with no tape beside it must not be measured")

    (tmp_path / "actions.json").write_text("{}", encoding="utf-8")
    module, chosen, cold_start_ms, shape, name = load_entry(stub)
    assert callable(module.agent) and cold_start_ms >= 0.0
    assert (name, shape) == ("agent", "root-with-actions")
    # get_last_callable compiles its own copy of the source, so identity with the module attribute is the
    # wrong claim; the claim that matters is that the same named entry is bound and it produces the action.
    assert chosen.__name__ == module.agent.__name__ == "agent"
    assert chosen({}, {}) == {}
