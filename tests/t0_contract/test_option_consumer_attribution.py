import pytest

from tools.option_consumer_attribution import build_attribution

pytestmark = pytest.mark.archive


def test_option_consumer_attribution_finds_tail_cluster_and_worst_row():
    data = {
        "id": "matrix",
        "status": "FOUNDATION_COMPLETE",
        "candidate_vs_control": {
            "rows": [
                {
                    "opponent": "a", "seed": 1, "candidate_first": True,
                    "candidate_reward": 10, "control_reward": 8,
                    "delta_margin": 3,
                },
                {
                    "opponent": "a", "seed": 1, "candidate_first": False,
                    "candidate_reward": 9, "control_reward": 7,
                    "delta_margin": 2,
                },
                {
                    "opponent": "b", "seed": 2, "candidate_first": True,
                    "candidate_reward": 4, "control_reward": 12,
                    "delta_margin": -6,
                },
            ]
        },
    }

    result = build_attribution(data)

    assert result["summary"]["rows"] == 3
    assert result["summary"]["negative_reward_rows"] == 1
    assert result["negative_clusters"] == [
        {
            "opponent": "b",
            "seed": 2,
            "games": 1,
            "mean_reward_delta": -8.0,
            "min_reward_delta": -8.0,
            "mean_margin_delta": -6.0,
            "margin_delta_sum": -6.0,
            "negative_reward_rows": 1,
            "negative_margin_rows": 1,
        }
    ]
    assert result["worst_reward_row"]["opponent"] == "b"
    assert result["worst_reward_row"]["reward_delta"] == -8.0
