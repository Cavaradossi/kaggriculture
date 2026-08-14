"""E9 prereg contracts (red-team, not oracle self-grade)."""
import json
from pathlib import Path

from src.agent.strategy import ALL_LAYERS, is_enabled


ROOT = Path(__file__).resolve().parents[2]
E7 = ROOT / "src" / "agent" / "experiments" / "prereg" / "e7_market_response.json"
E8 = ROOT / "src" / "agent" / "experiments" / "prereg" / "e8_shared_quote.json"
E9 = ROOT / "src" / "agent" / "experiments" / "prereg" / "e9_prod_mix.json"
TEACHER_ONLY = {"future_opponent_actions", "future_prices", "hidden_seed"}


def _splits(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    return doc, {name: set(doc["splits"][name]) for name in ("train", "validation", "holdout")}


def test_e9_splits_are_disjoint_and_do_not_overlap_e7_e8():
    e9, e9_splits = _splits(E9)
    train, val, hold = (e9_splits[k] for k in ("train", "validation", "holdout"))
    assert not (train & val)
    assert not (train & hold)
    assert not (val & hold)
    prior = set()
    for path in (E7, E8):
        _doc, splits = _splits(path)
        prior |= set().union(*splits.values())
    e9_all = train | val | hold
    assert not (prior & e9_all)
    assert set(e9["opponents"]) >= {
        "6ad08fe", "distilled-v1", "glut", "withhold", "reactive",
    }
    online = set(e9["oracle"]["online_features"])
    teacher = set(e9["oracle"]["teacher_only"])
    assert not (online & TEACHER_ONLY)
    assert "future_opponent_actions" in teacher
    assert set(e9["oracle"]["treatments"]) == {
        "straw-more", "straw-less", "wool-more", "wool-less",
    }


def test_e9_is_not_a_production_layer():
    for name in ALL_LAYERS:
        if name == "staged_cap2":
            continue
        assert is_enabled(name) is False
    strategy = json.loads((ROOT / "src" / "agent" / "params" / "strategy.json").read_text(
        encoding="utf-8"
    ))
    assert "prod_mix_oracle" not in strategy.get("layers", {})
    staged = strategy["params"]["staged_cap2"]
    assert staged["strawberry_full_cap"] == 34
    assert staged["yarn_branch_animals"] == 18
    assert staged.get("cohort_control") is False
