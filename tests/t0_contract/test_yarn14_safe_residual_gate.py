from tools.evaluate_yarn14_safe_residual_student import (
    _action_valid,
    _schema_valid,
    _summarize,
)


def _row(seed, seat, candidate=11000, control=10000):
    return {
        "seed": seed,
        "candidate_seat": seat,
        "candidate_reward": candidate,
        "control_reward": control,
        "game_margin": candidate - control,
        "candidate_status": "DONE",
        "control_status": "DONE",
        "status_failure": False,
        "schema_failures": 0,
        "illegal_actions": 0,
        "candidate_turns": 100,
        "intent_triggers": 20,
        "action_changes": 10,
        "inference_ms": [0.1],
        "intent_counts": {
            "product_dump": {"turns": 20, "action_changes": 10},
            "production_continuation": {"turns": 80, "action_changes": 0},
        },
        "rss_mib": 120.0,
    }


def test_schema_guard_does_not_mask_missing_channels():
    assert _schema_valid({"farmer": ["PASS"], "hands": [], "market": []})
    assert not _schema_valid({"farmer": ["PASS"], "hands": []})
    assert not _schema_valid(None)


def test_action_guard_uses_the_online_safety_contract():
    observation = {
        "player": 0,
        "day": 0,
        "hour": 0,
        "step": 0,
        "farms": [{"farmer": {"x": 0, "y": 0}, "hands": []}, {}],
        "private": {"money": 3000, "shed": {}, "seeds": {}},
        "market": {},
        "town": {},
    }
    assert _action_valid(
        {"farmer": ["PASS"], "hands": [], "market": []}, observation
    )
    assert not _action_valid(
        {"farmer": ["UNKNOWN"], "hands": [], "market": []}, observation
    )


def test_complete_strict_seed_cluster_gate_passes():
    rows = [_row(seed, seat) for seed in range(23616, 23632) for seat in (0, 1)]
    summary = _summarize(rows, expected_clusters=16)
    assert summary["verdict"] == "STRICTLY_BETTER"
    assert summary["seat_health"] is True
    assert summary["action_change_rate"] == 0.1
    assert summary["fallback_coverage"] == 0.8
    assert summary["intent_counts"]["product_dump"]["turns"] == 640


def test_gate_rejects_incomplete_or_unhealthy_mirror():
    rows = [_row(seed, seat) for seed in range(23616, 23632) for seat in (0, 1)]
    rows.pop()
    rows[0]["candidate_reward"] = 3000
    rows[1]["schema_failures"] = 1
    rows[2]["illegal_actions"] = 1
    summary = _summarize(rows, expected_clusters=16)
    assert summary["verdict"] == "FAIL_STRICT_GATE"
    assert summary["seat_health"] is False
    assert summary["candidate_floor_by_seat"]["0"] == 1
    assert summary["schema_failures"] == 1
    assert summary["illegal_actions"] == 1


def test_smoke_completeness_uses_requested_cluster_count():
    rows = [_row(23600, seat) for seat in (0, 1)]
    summary = _summarize(rows, expected_clusters=1)
    assert summary["seat_health"] is True


def test_calibration_eligibility_requires_positive_cluster_majority():
    rows = [_row(seed, seat) for seed in range(23600, 23616) for seat in (0, 1)]
    summary = _summarize(rows, expected_clusters=16, calibration=True)
    assert summary["verdict"] == "CALIBRATION_ELIGIBLE"

    for row in rows[:16]:
        row["candidate_reward"] = 9000
        row["game_margin"] = -1000
    summary = _summarize(rows, expected_clusters=16, calibration=True)
    assert summary["verdict"] == "CALIBRATION_REJECT"
