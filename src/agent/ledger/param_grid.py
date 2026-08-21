"""E4 L2b param_grid (BLUEPRINT E4 / MODELING C.3 step 5).

Offline joint search over integer crop counts, wheat make-or-buy, hired hands and
fertilizer purchase, plus the fixed live cow/sheep financing archetype.

Every candidate's ledger-derived numeric inputs MUST pass can_enter_param_grid
before entering the grid (red line 2). Only QUOTA rows (absorption_grid_row,
crop_price_path, wheat_price_path) are produced here; the score_only screening
absorption_row is never used.
"""
from itertools import product

from src.agent.consumption import can_enter_param_grid
from src.agent.ledger.core import (
    absorption_grid_row, wheat_price_path, crop_price_path, score_candidate,
)
from src.agent.constants import CROPS, SHOPS
from src.agent.ledger.animal import animal_quota_row, fertilizer_quota_row


# Crops in E4 scope: only those with a pinned ledger price formula (WHEAT, CARROT).
# TOMATO/STRAWBERRY/MELON need their MARKET_PARAMS added to core._MARKET first.
_E4_CROPS = [c for c in CROPS if c in ("WHEAT", "CARROT")]
# Mean-field shop composition at MAX_SHOP_INSTANCES; see ledger.core
# _EXPECTED_SHOPS_AT_CAP for why one copy of each shop is the EXPECTED (not
# guaranteed) multiset under 1.32.6 with-replacement unlocking. Used here only to
# produce a well-formed QUOTA row for the gate, never as a number.
_EXPECTED_SHOPS_AT_CAP = list(SHOPS.keys())
_DETAILED_CACHE = None


def grid_ranges():
    return {
        "WHEAT": [16, 20, 24],
        "CARROT": [4, 8],
        "hands": [4, 6, 8],
        "wheat_buy": [0, 20, 40],
        "fert_buy": [0, 10, 20],
        "animals": [0, 1],
        "buy_land": [0, 1, 2],   # E5: 0/1/2 extra quadrants (cost 1000/3000)
    }



def _point_to_params(pt):
    crops = {c: pt[c] for c in _E4_CROPS if pt[c] > 0}
    params = {
        "crops": crops,
        "hands": pt["hands"],
        "wheat_buy": pt["wheat_buy"],
        "fert_buy": pt["fert_buy"],
        "seed_cost": sum(CROPS[c]["seed"] * n for c, n in crops.items()),
        "latest_commitment_day": 1,
        "buy_land": pt.get("buy_land", 0),   # E5: extra quadrants (0/1/2)
    }
    if pt.get("animals", 0) > 0:
        params["animals"] = {"COW": 1, "SHEEP": 4}
    return params


def _ledger_inputs(params):
    """Ledger-derived QUOTA inputs that must clear the gate. No score_only rows."""
    inputs = []
    for crop, quantity in params["crops"].items():
        inputs.append(absorption_grid_row(crop, _EXPECTED_SHOPS_AT_CAP, day=20))
        inputs.append(crop_price_path(crop, quantity))
    if params["wheat_buy"] > 0:
        inputs.append(wheat_price_path(params["wheat_buy"]))
    for species in params.get("animals", {}):
        inputs.append(animal_quota_row(species))
    if params.get("animals"):
        inputs.append(fertilizer_quota_row())
    return inputs


class _Candidate:
    def __init__(self, params):
        self.params = params


def build_param_grid(detailed=True):
    """Enumerate candidates, gate every ledger input, score, select winner.

    Returns a dict with: candidates (all, with gated flag + prune_reason),
    feasible (gated & scored), winner (max terminal_value among feasible),
    baseline_terminal_value (E2 L1 scaffold).
    """
    global _DETAILED_CACHE
    if not detailed:
        # ONLINE only needs a deterministic land target.  The complete
        # day-indexed E4/E5 timeline is intentionally an offline experiment.
        params = _point_to_params({"WHEAT": 16, "CARROT": 4, "hands": 0,
                                   "wheat_buy": 0, "fert_buy": 0,
                                   "animals": 0, "buy_land": 1})
        score = score_candidate(_Candidate(params), detailed=False)
        return {"candidates": [{"params": params, "gated": True,
                                 "prune_reason": "online-proxy", "score": score}],
                "feasible": [{"params": params, "gated": True,
                               "prune_reason": "online-proxy", "score": score}],
                "winner": {"params": params, "gated": True,
                           "prune_reason": "online-proxy", "score": score},
                "baseline_terminal_value": score["terminal_value"]}
    if _DETAILED_CACHE is not None:
        return _DETAILED_CACHE
    ranges = grid_ranges()
    keys = _E4_CROPS + ["hands", "wheat_buy", "fert_buy", "animals", "buy_land"]
    candidates = []
    for combo in product(*[ranges[k] for k in keys]):
        pt = dict(zip(keys, combo))
        params = _point_to_params(pt)
        # The live animal archetype has one canonical crop/cash opening. Avoid
        # counting duplicate axis combinations as independent evidence.
        if params.get("animals") and not (
                pt["WHEAT"] == 16 and pt["CARROT"] == 4
                and pt["wheat_buy"] == 0 and pt["fert_buy"] == 0
                and pt["buy_land"] == 0):
            candidates.append({"params": params, "gated": False,
                               "prune_reason": "noncanonical animal opening",
                               "score": None})
            continue
        if params.get("animals"):
            params["crops"] = {"WHEAT": 5, "MELON": 5}
            params["seed_cost"] = (5 * CROPS["WHEAT"]["seed"]
                                   + 5 * CROPS["MELON"]["seed"])
        inputs = _ledger_inputs(params)
        gated = all(can_enter_param_grid(v) for v in inputs)
        score = score_candidate(_Candidate(params)) if gated else None
        candidates.append({"params": params, "gated": gated,
                           "prune_reason": ("" if gated and score and score.get("feasible")
                                            else "timeline infeasible" if gated
                                            else "gate rejected input"),
                           "score": score})
    feasible = [c for c in candidates if c["gated"] and c["score"] is not None
                and c["score"].get("feasible", False)]
    winner = max(feasible, key=lambda c: c["score"]["terminal_value"]) if feasible else None
    baseline = score_candidate(_Candidate(_baseline_params()))
    _DETAILED_CACHE = {"candidates": candidates, "feasible": feasible,
                       "winner": winner,
                       "baseline_terminal_value": baseline["terminal_value"]}
    return _DETAILED_CACHE


def _baseline_params():
    """E2 L1 baseline: 16 WHEAT + 4 CARROT (BLUEPRINT A.1 / §10)."""
    return {"crops": {"WHEAT": 16, "CARROT": 4}, "hands": 0,
            "wheat_buy": 0, "fert_buy": 0,
            "seed_cost": 16 * CROPS["WHEAT"]["seed"] + 4 * CROPS["CARROT"]["seed"],
            "latest_commitment_day": 1}
