"""T2 ledger correctness for the E4 L2b param_grid (BLUEPRINT E4).

Verifies: (1) every candidate that ENTERS the grid passes can_enter_param_grid;
(2) score_only screening rows are rejected by the gate (BLUEPRINT 13 red line 2);
(3) the scoring table carries the required 3.6 fields; (4) the winner is the
max-terminal-value feasible candidate; (5) the winner meets the preregistered
non-regression boundary vs the E2 baseline.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.agent.ledger.param_grid import build_param_grid
from src.agent.ledger.core import absorption_row, crop_sale_price_path, score_candidate
from src.agent.consumption import can_enter_param_grid, can_score

_PREREG = os.path.join(os.path.dirname(__file__),
    "..", "..", "src", "agent", "experiments", "prereg", "e4_l2b.json")
with open(_PREREG) as f:
    PREREG = json.load(f)


def test_every_grid_candidate_passes_gate():
    res = build_param_grid()
    for c in res["feasible"]:
        assert c["gated"] is True
        assert c["score"] is not None
    # Noncanonical animal axis combinations are explicitly pruned rather than
    # counted as repeated evidence for the same fixed opening.
    pruned = [c for c in res["candidates"] if not c["gated"]]
    assert pruned


def test_live_cow_sheep_archetype_enters_the_same_feasible_timeline():
    res = build_param_grid()
    animals = [c for c in res["feasible"] if c["params"].get("animals")]
    assert animals
    assert res["winner"]["params"]["animals"] == {"COW": 1, "SHEEP": 4}
    score = res["winner"]["score"]
    assert score["min_cash_balance"] >= 0
    assert score["shed_overflow"] == 0
    assert score["route_violation_days"] == []


def test_score_only_rejected_by_gate():
    # absorption_row is score_only -> must be rejected from param_grid (red line 2).
    row = absorption_row("WHEAT", 5, ["BAKERY"])
    assert can_score(row) is True
    assert can_enter_param_grid(row) is False


def test_scoring_table_has_required_fields():
    res = build_param_grid()
    assert res["winner"] is not None
    s = res["winner"]["score"]
    for field in ("binding_constraint", "clearable_revenue",
                  "clearable_revenue_per_tile", "clearable_revenue_per_action",
                  "shared_procurement_cost_path", "terminal_value",
                  "shed_peak", "latest_commitment_day", "min_cash_balance",
                  "cash_path", "sale_timing_value_gap", "route_days",
                  "constraint_slack", "feasible", "ledger_schema_version"):
        assert field in s
    assert s["feasible"] is True
    assert s["shed_overflow"] == 0
    assert not s["route_violation_days"]


def test_winner_is_max_terminal_value():
    res = build_param_grid()
    best = max(res["feasible"], key=lambda c: c["score"]["terminal_value"])
    assert res["winner"]["params"] == best["params"]


def test_winner_meets_preregistered_boundary():
    res = build_param_grid()
    boundary = PREREG["uplift_boundary_pct"]
    required = res["baseline_terminal_value"] * (1 + boundary)
    assert res["winner"]["score"]["terminal_value"] >= required


def test_led007_sale_timing_gap_uses_same_quantity_concentrated_baseline():
    class Candidate:
        params = {
            "crops": {"WHEAT": 1},
            "hands": 1,
            "wheat_buy": 0,
            "fert_buy": 0,
            "seed_cost": 10,
            "latest_commitment_day": 1,
            "buy_land": 0,
        }

    score = score_candidate(Candidate())
    concentrated = sum(
        crop_sale_price_path("WHEAT", score["lifetime_production"]).value["path"]
    )

    assert score["lifetime_production"] > 0
    assert score["daily_sales"] == score["clearable_revenue"]
    assert score["sale_timing_value_gap"] == score["clearable_revenue"] - concentrated
