from tools.evaluate_conservative_intent_eval import _summarize


def _rows(label, losing=0, loss_margin=-1000):
    rows = []
    for seed in range(32):
        margin = loss_margin if seed < losing else 1000
        for seat in (0, 1):
            rows.append({
                "seed": seed,
                "candidate_seat": seat,
                "candidate_reward": 100000 + margin / 2,
                "control_reward": 100000 - margin / 2,
                "game_margin": margin,
                "candidate_status": "DONE",
                "status_failure": False,
                "candidate_turns": 720,
                "intent_triggers": 360,
                "action_changes": 72 if label == "production" else 0,
                "inference_ms": [0.2],
                "rss_mib": 100.0,
            })
    return rows


def test_strict_summary_uses_seed_clusters_and_all_health_gates():
    summary = _summarize("production", _rows("production", losing=8))
    assert summary["wins"] == 24 and summary["losses"] == 8
    assert summary["verdict"] == "STRICTLY_BETTER"
    assert summary["verdict_pass"] and summary["risk_pass"] and summary["health_pass"]
    assert summary["action_change_rate"] == 0.1
    assert summary["fallback_coverage"] == 0.5


def test_non_worse_control_accepts_strict_result_but_risk_remains_independent():
    summary = _summarize("repaired_yarn14", _rows("repaired_yarn14", losing=8))
    assert summary["required_verdict"] == "NON_WORSE"
    assert summary["verdict"] == "STRICTLY_BETTER" and summary["verdict_pass"]

    risky = _summarize(
        "repaired_yarn14",
        _rows("repaired_yarn14", losing=2, loss_margin=-25000),
    )
    assert not risky["risk_pass"]


def test_zero_reward_control_seat_is_a_health_failure():
    rows = _rows("incumbent")
    for row in rows:
        if row["candidate_seat"] == 0:
            row["control_reward"] = 0
            row["game_margin"] = row["candidate_reward"]
    summary = _summarize("incumbent", rows)
    assert summary["control_2999_by_seat"]["1"] == 32
    assert not summary["health_pass"]
