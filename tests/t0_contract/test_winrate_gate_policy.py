from tools.winrate_gate import classify_verdict, wilson_ci


def test_inconclusive_never_promotes_champion():
    lo, hi = wilson_ci(12, 24)
    assert lo < 0.5 < hi
    assert classify_verdict(lo, hi, 65000, 45000, 0) == "INCONCLUSIVE"


def test_lower_tail_regression_blocks_promotion():
    assert classify_verdict(
        0.55, 0.80, 70000, 30000, 0,
        {"mean_reward": 65000, "min_reward": 40000},
    ) == "WORSE (min regressed)"


def test_significant_non_regressing_candidate_promotes():
    assert classify_verdict(
        0.55, 0.80, 70000, 45000, 0,
        {"mean_reward": 65000, "min_reward": 40000},
    ) == "STRICTLY_BETTER"


def test_crash_always_blocks_promotion():
    assert classify_verdict(0.70, 0.90, 90000, 80000, 1) == "WORSE (crash)"
