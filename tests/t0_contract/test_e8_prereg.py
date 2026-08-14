"""E8 prereg contracts (red-team, not oracle self-grade)."""
import json
from pathlib import Path

from src.agent.strategy import ALL_LAYERS, is_enabled


ROOT = Path(__file__).resolve().parents[2]
E7 = ROOT / "src" / "agent" / "experiments" / "prereg" / "e7_market_response.json"
E8 = ROOT / "src" / "agent" / "experiments" / "prereg" / "e8_shared_quote.json"
TEACHER_ONLY = {"future_opponent_actions", "future_prices", "hidden_seed"}


def _splits(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    return doc, {name: set(doc["splits"][name]) for name in ("train", "validation", "holdout")}


def test_e8_splits_are_disjoint_and_do_not_overlap_e7():
    e8, e8_splits = _splits(E8)
    e7, e7_splits = _splits(E7)
    train, val, hold = (e8_splits[k] for k in ("train", "validation", "holdout"))
    assert not (train & val)
    assert not (train & hold)
    assert not (val & hold)
    e7_all = set().union(*e7_splits.values())
    e8_all = train | val | hold
    assert not (e7_all & e8_all)
    assert set(e8["opponents"]) >= {
        "6ad08fe", "distilled-v1", "glut", "withhold", "reactive",
    }
    online = set(e8["oracle"]["online_features"])
    teacher = set(e8["oracle"]["teacher_only"])
    assert not (online & TEACHER_ONLY)
    assert "future_opponent_actions" in teacher
    assert set(e8["oracle"]["products"]) == {"STRAWBERRY", "WOOL"}


def test_e8_is_not_a_production_layer():
    for name in ALL_LAYERS:
        if name == "staged_cap2":
            continue
        assert is_enabled(name) is False
    strategy = json.loads((ROOT / "src" / "agent" / "params" / "strategy.json").read_text(
        encoding="utf-8"
    ))
    assert "shared_quote_sell" not in strategy.get("layers", {})
    assert strategy["layers"].get("e6_consumer") is False
    assert strategy["layers"].get("market_impact") is False
