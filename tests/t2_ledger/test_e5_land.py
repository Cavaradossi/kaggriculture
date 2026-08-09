import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from src.agent.ledger.param_grid import build_param_grid
from src.agent.ledger.core import LAND_PRICES

def _best(pred):
    res = build_param_grid()
    cands = [c for c in res["feasible"] if pred(c["params"])]
    return max(cands, key=lambda c: c["score"]["terminal_value"]) if cands else None

def test_land_candidates_enumerated_and_gated():
    has_land = [c for c in build_param_grid()["feasible"]
                if c["params"].get("buy_land", 0) > 0]
    assert has_land, "expected gated buy_land candidates"

def test_e5_exit_marginal_profit_exceeds_land_cost():
    best_no_land = _best(lambda p: p.get("buy_land", 0) == 0)
    best_land = _best(lambda p: p.get("buy_land", 0) > 0)
    if best_land is None:
        return  # honest: proxy shows land not worth it this round
    n = best_land["params"]["buy_land"]
    land_cost = sum(LAND_PRICES[:n])
    delta = best_land["score"]["terminal_value"] - best_no_land["score"]["terminal_value"]
    assert delta > land_cost, f"E5 exit violated: delta={delta} <= land_cost={land_cost}"
