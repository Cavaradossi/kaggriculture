import json

from tools.package_candidate import apply_spec


def test_package_candidate_accepts_nested_candidate_spec():
    production = {
        "routing_mode": "hungarian",
        "layers": {
            "intraday_buy_land": False,
            "terminal_sweep": True,
        },
        "params": {"intraday_buy_land": {"unused": 1}},
        "_note": "production",
    }
    spec = {
        "candidate": {
            "layers": {"intraday_buy_land": True},
            "params_by_layer": {"intraday_buy_land": {"unused": 2}},
        },
        "control": {"layers": {}},
    }

    candidate = apply_spec(production, spec)

    assert candidate["layers"]["intraday_buy_land"] is True
    assert candidate["layers"]["terminal_sweep"] is True
    assert candidate["params"]["intraday_buy_land"]["unused"] == 2
    assert candidate["_note"] == "production"
