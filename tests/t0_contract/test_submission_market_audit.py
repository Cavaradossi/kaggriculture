import json

from tools.submission_market_audit import audit_episode


def _observation(shed, price, money):
    return {
        "day": 0,
        "hour": 0,
        "private": {"shed": shed},
        "market": {"prices": {"WHEAT": price}},
        "farms": [{"money": money}, {"money": 3000}],
    }


def test_market_audit_uses_preceding_observation_for_sell(tmp_path):
    replay = {
        "info": {"EpisodeId": 7, "TeamNames": ["Hoo Woo", "opponent"]},
        "rewards": [3025, 3000],
        "statuses": ["DONE", "DONE"],
        "steps": [
            [
                {"observation": _observation({"WHEAT": 3}, 25, 3000), "action": None},
                {"observation": _observation({}, 25, 3000), "action": None},
            ],
            [
                {
                    "observation": _observation({"WHEAT": 2}, 24, 3025),
                    "action": {"farmer": ["PASS"], "hands": [],
                               "market": [["SELL", "WHEAT", 1]]},
                },
                {"observation": _observation({}, 24, 3000), "action": None},
            ],
        ],
    }
    path = tmp_path / "episode.json"
    path.write_text(json.dumps(replay), encoding="utf-8")

    result = audit_episode(path, "Hoo Woo")

    assert result["fulfilled_lower_bound"] == {"WHEAT": 1}
    assert result["initial_quote_weighted"] == {"WHEAT": 25.0}
    assert result["pre_market_shortfall"] == 0
    assert result["final_sellable_units"] == 2
