"""Engine probe: actual shops at the route step, not the seed id."""
from pathlib import Path

from tools.tape_ood import probe_episode

ROOT = Path(__file__).resolve().parents[2]


def test_probe_records_actual_shops_not_seed_identity():
    game = probe_episode(
        str(ROOT / "main.py"),
        "pass",
        seed=0,
        opponent_id="pass",
        until_step=150,
    )
    assert game["examiner_class"] == "builtin_not_eval01"
    assert game["wdl"] is None
    assert game["truncated"] is True
    shops = game["shops_at_route"]
    assert shops is not None and len(shops) >= 2
    route = game["route"]
    assert route["shop_key_ood"] is False
    assert route["in_support"] is True
    assert route["route_kind"] in ("named_yarn", "default_plan_0")
    assert game["unit_execution_noops"] >= 0
