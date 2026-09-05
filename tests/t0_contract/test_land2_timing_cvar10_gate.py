from tools.land2_timing_cvar10_gate import (
    _day9_stratum,
    _strawberry_shop_count,
    _summarize,
)
from tools.winrate_gate import cvar10


def test_land2_gate_stratifies_strawberry_shops():
    assert _strawberry_shop_count(["BRUNCH_SPOT", "YARN_STORE"]) == 1
    assert _strawberry_shop_count(["BAKERY", "PIZZA_SHOP"]) == 0
    assert _day9_stratum(1) == "high"
    assert _day9_stratum(0) == "low"
    assert _day9_stratum(None) == "unknown"


def test_land2_gate_summary_flags_mechanism_miss_when_timing_does_not_move():
    rows = []
    for seed in range(1200, 1232):
        for seat in range(2):
            rows.append({
                "seed": seed,
                "candidate_reward": 100.0 + seed + seat,
                "control_reward": 90.0 + seed + seat,
                "candidate_status": "DONE",
                "control_status": "DONE",
                "candidate_metrics": {
                    "land2_day": 8,
                    "land2_hour": 7 + seat,
                    "first_buy_land_hour": 7,
                    "hour0_wool_sell_count": 0,
                    "day9_strawberry_stratum": "high" if seed % 2 else "low",
                },
                "control_metrics": {
                    "land2_day": 8,
                    "land2_hour": 8 + seat,
                    "first_buy_land_hour": None,
                    "hour0_wool_sell_count": 0,
                    "day9_strawberry_stratum": "high" if seed % 2 else "low",
                },
                "status": "DONE",
            })

    report = _summarize(rows, "train")

    assert report["paired"]["wins"] == 32
    assert report["paired"]["losses"] == 0
    assert report["paired"]["ci_low"] > 0.5
    assert report["decision"] == "MECHANISM_MISS"


def test_land2_gate_cvar10_uses_worst_ceiling_decile():
    assert cvar10([]) == 0.0
    assert cvar10([42]) == 42
    assert cvar10(list(range(1, 10))) == 1
    assert cvar10(list(range(1, 11))) == 1
    assert cvar10(list(range(1, 12))) == 1.5
    assert cvar10(list(range(1, 65))) == 4
    assert cvar10(list(range(1, 129))) == 7
