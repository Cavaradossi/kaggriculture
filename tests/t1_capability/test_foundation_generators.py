"""Focused tests for foundation generators. No production policy import."""
from pathlib import Path

from tools.foundation_atlas import prove_distinct
from tools.foundation_generators import GENERATORS, get_agent


def test_generators_do_not_import_policy():
    text = Path("tools/foundation_generators.py").read_text(encoding="utf-8")
    assert "from src.agent.policy" not in text
    assert "import src.agent.policy" not in text


def test_named_generators_are_trace_distinct():
    proof = prove_distinct(2000)
    assert proof["distinct"], proof["collisions"]
    assert set(proof["rows"]) == set(GENERATORS)


def test_each_generator_returns_schema_keys():
    obs = {
        "player": 0, "day": 0, "hour": 0, "step": 3,
        "farms": [{"farmer": [4, 4], "money": 3000, "tiles": [[None] * 10 for _ in range(10)],
                   "unlocked_quadrants": ["NW"], "hands": []}],
        "private": {"shed": {}, "seeds": {"WHEAT": 1}, "inventories": [{}]},
    }
    for name in GENERATORS:
        act = get_agent(name)(obs, {})
        assert "farmer" in act and "hands" in act and "market" in act
