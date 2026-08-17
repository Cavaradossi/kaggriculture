"""CHAMP-P3-CONFIRM decision function. No 720 games."""
from tools.championship_p3_confirm import decide_p3_confirm


def _a(wins, losses, mean, ci_low, crashes=0, n=None):
    n = n if n is not None else wins + losses
    return {
        "wins": wins, "losses": losses, "draws": 0, "n_clusters": n,
        "mean_cluster_margin": mean, "ci_low": ci_low, "crashes": crashes,
    }


def _b(cvar_c, cvar_k, n_matched, dis_c=0.0, dis_k=0.0):
    return {
        "cvar10_own_cand": cvar_c, "cvar10_own_ctrl": cvar_k,
        "n_matched": n_matched, "disaster_rate_cand": dis_c,
        "disaster_rate_ctrl": dis_k,
    }


def test_eight_cluster_wilson_window_has_no_045_05():
    # 6W/2L ~0.409; 7W/1L ~0.529. The discarded (0.45,0.5] trigger is empty.
    six = decide_p3_confirm(
        _a(6, 2, 10.0, 0.409), _b(1, 1, 16), split="confirm_min",
    )
    seven = decide_p3_confirm(
        _a(7, 1, 10.0, 0.529), _b(5, 4, 16), split="confirm_min",
    )
    assert six["verdict"] == "POWER_ADDENDUM"
    assert seven["verdict"] == "CONFIRM_PASS"


def test_below_6w2l_fails_without_expansion():
    rec = decide_p3_confirm(
        _a(5, 3, 10.0, 0.3), _b(9, 1, 16), split="confirm_min",
    )
    assert rec["verdict"] == "CONFIRMATION_FAILED"
    assert rec["next"] == "stop"


def test_nonpositive_mean_fails():
    rec = decide_p3_confirm(
        _a(8, 0, 0.0, 0.67), _b(9, 1, 16), split="confirm_min",
    )
    assert rec["verdict"] == "CONFIRMATION_FAILED"


def test_cvar_worse_than_control_fails_even_if_wilson_passes():
    rec = decide_p3_confirm(
        _a(8, 0, 100.0, 0.67), _b(1, 10, 16), split="confirm_min",
    )
    assert rec["verdict"] == "CONFIRMATION_FAILED"
    assert rec["reason"] == "cvar10_cand_worse_than_ctrl"


def test_does_not_use_strictly_better_token():
    rec = decide_p3_confirm(
        _a(8, 0, 100.0, 0.67), _b(10, 10, 16), split="holdout",
    )
    assert rec["verdict"] == "CONFIRM_PASS"
    assert "STRICTLY_BETTER" not in rec["verdict"]


def test_power_not_repeated_after_merge():
    rec = decide_p3_confirm(
        _a(12, 4, 10.0, 0.45, n=16), _b(3, 3, 32),
        split="confirm_merged", power_used=True, expected_clusters=16,
    )
    assert rec["verdict"] == "CONFIRMATION_FAILED"
    assert rec["next"] == "stop"
