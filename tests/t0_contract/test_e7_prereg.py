"""E7 prereg and production-default contracts (red-team, not oracle self-grade)."""
import json
from pathlib import Path

from src.agent.strategy import ALL_LAYERS, is_enabled


ROOT = Path(__file__).resolve().parents[2]
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "e7_market_response.json"


def test_e7_splits_are_disjoint_and_matrix_is_complete():
    doc = json.loads(PREREG.read_text(encoding="utf-8"))
    train, val, hold = (set(doc["splits"][k]) for k in ("train", "validation", "holdout"))
    assert not (train & val)
    assert not (train & hold)
    assert not (val & hold)
    assert set(doc["opponents"]) >= {
        "6ad08fe", "distilled-v1", "glut", "withhold", "reactive",
    }
    assert "future_opponent_actions" not in doc["oracle_a"]["online_features"]
    assert "future_opponent_actions" not in doc["oracle_b"]["online_features"]
    assert "future_opponent_actions" in doc["oracle_b"]["teacher_only"]


def test_e7_new_oracles_are_not_production_layers():
    for name in ALL_LAYERS:
        if name == "staged_cap2":
            continue
        assert is_enabled(name) is False
    strategy = json.loads((ROOT / "src" / "agent" / "params" / "strategy.json").read_text(
        encoding="utf-8"
    ))
    assert "animal_mix_oracle" not in strategy.get("layers", {})
    assert "sell_hold_oracle" not in strategy.get("layers", {})
