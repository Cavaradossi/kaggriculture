"""Independent Bellman backups: residual 0; shared expected continuation is wrong."""
from __future__ import annotations

from tools.market_bellman import residual_max, solve_operator, solve_wheat, _model
from tools.market_bellman_common import RESIDUAL_TOL, load_prereg


def test_tiny_grid_residuals_are_zero():
    prereg = load_prereg()
    model = _model(prereg, horizon=2, sheds=[0, 4], n_buckets=3, orders=[10])
    for op in ("expected", "robust", "cvar"):
        values, _policy = solve_operator(model, op)
        worst, _where = residual_max(model, values, op)
        assert worst <= RESIDUAL_TOL, (op, worst)


def test_shared_expected_continuation_is_not_robust():
    prereg = load_prereg()
    model = _model(prereg, horizon=2, sheds=[0, 4, 8], n_buckets=3, orders=[10])
    v_e, _p_e = solve_operator(model, "expected")
    v_r, _p_r = solve_operator(model, "robust")
    v_wrong, _p_wrong = solve_operator(model, "robust", values_next_override=v_e)
    gap = max(abs(v_wrong[k] - v_r[k]) for k in v_r)
    assert gap > RESIDUAL_TOL


def test_smoke_solve_reports_independent_tables():
    solved = solve_wheat(horizon=2, smoke=True)
    report = solved["report"]
    assert report["residual_pass"] is True
    assert report["shared_continuation_is_wrong"] is True
    assert report["n_states"] > 0
