"""Animal product ledger rows (E3 step 2).

Single source of truth for the pin-verified animal economy anchors
(MODELING.md 3.5, kaggriculture.py:783-811 / 482-490 / 390-415). Per
MODELING.md 311 every derived table must be generated from this ledger; the
pipeline (E3 step 3) MUST read from here and never hardcode these numbers.

Provenance is LEDGER (not GATED): MODELING.md 263 classifies the 3.5 table as
"ledger-derived / score_only / not-for-quota-search", and can_enter_param_grid
(CAP-004) rejects GATED outright, so GATED would be a dead branch. The
dependency-on-verified-cap expressed by MODELING.md 201 ("gated(...)") is encoded
via cap_id linkage, not the Provenance.GATED enum.
"""
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.consumption import LedgerValue, Provenance, Usage
from src.agent.constants import ANIMALS, ANIMAL_COST

# Per-animal anchors straight from MODELING.md 3.5 (pin-verified 2026-08-06).
# interval_days mirrors the official "Yield / tile / day" of 1.00/0.50/0.33
# = base 1 / interval (MODELING.md 273).
_ANIMAL_ROWS = {
    "goose": {
        "product": "EGG",
        "base_yield_per_event": 1,
        "interval_days": 1,
        "no_care_yield_per_interval": 1,            # 1 egg/day, no CARE
        "steady_with_care_yield_per_interval": 2,   # 2 egg/day, continuous CARE
        "product_base_value_per_tile_day": 100,
        "product_actions_per_day": 3.0,
        "gross_value_per_action": 33,
        "fertilizer_joint": True,
        "cap_id": "CAP_ANIMAL_ECONOMY",
    },
    "cow": {
        "product": "MILK",
        "base_yield_per_event": 1,
        "interval_days": 2,
        "first_yield_day": 8,
        "max_held": 6,
        "no_care_yield_per_interval": 1,            # 1 milk/2d
        "steady_with_care_yield_per_interval": 3,   # 3 milk/2d
        "product_base_value_per_tile_day": 240,
        "product_actions_per_day": 2.5,
        "gross_value_per_action": 96,
        "fertilizer_joint": True,
        "cap_id": "CAP_ANIMAL_ECONOMY",
    },
    "sheep": {
        "product": "WOOL",
        "base_yield_per_event": 1,
        "interval_days": 3,
        "first_yield_day": 6,
        "max_held": 6,
        "no_care_yield_per_interval": 1,            # 1 wool/3d
        "steady_with_care_yield_per_interval": 4,   # 4 wool/3d
        "product_base_value_per_tile_day": 267,
        "product_actions_per_day": 2.33,
        "gross_value_per_action": 114,
        "fertilizer_joint": True,
        "cap_id": "CAP_ANIMAL_ECONOMY",
    },
}


def _build_animal_rows():
    rows = {}
    for animal, d in _ANIMAL_ROWS.items():
        rows[animal] = LedgerValue(
            value=d,
            provenance=Provenance.LEDGER,
            usage=Usage.SCORE,
            cap_id=d["cap_id"],
            env_version=ENV_VERSION,
            source_hash=SOURCE_HASH,
        )
    return rows


# Fertilizer is a joint product of any alive animal (MODELING.md 263/275,
# ANM-011/012). Its value is a DYNAMIC marginal price, not a fixed ledger
# number, so the row stores the joint-product dynamics, not a price.
_FERTILIZER_ROW = LedgerValue(
    value={
        "joint_product": True,
        "daily_refresh": True,        # ANM-012: day-end sets True, non-cumulative
        "non_cumulative": True,
        "collect_per_day": 1,         # ANM-011: collect 1 then False
        "dynamic_price": True,        # priced via p_fertilizer(I_t) at collect time
    },
    provenance=Provenance.LEDGER,
    usage=Usage.SCORE,
    cap_id="CAP_ONGOING_FERT_CAP",
    env_version=ENV_VERSION,
    source_hash=SOURCE_HASH,
)


ANIMAL_LEDGER = _build_animal_rows()


def get_animal_row(animal):
    return ANIMAL_LEDGER.get(animal)


def get_fertilizer_row():
    return _FERTILIZER_ROW


def animal_quota_row(animal):
    """Verified animal row promoted for the unified E4 quota experiment."""
    key = str(animal).lower()
    row = ANIMAL_LEDGER.get(key)
    if row is None:
        return None
    value = dict(row.value)
    species = key.upper()
    value.update({"species": species, "cost": ANIMAL_COST[species],
                  "structure": ANIMALS[species]})
    return LedgerValue(value=value, provenance=Provenance.LEDGER,
                       usage=Usage.QUOTA, cap_id=row.cap_id,
                       env_version=row.env_version, source_hash=row.source_hash)


def fertilizer_quota_row():
    row = _FERTILIZER_ROW
    return LedgerValue(value=dict(row.value), provenance=Provenance.LEDGER,
                       usage=Usage.QUOTA, cap_id=row.cap_id,
                       env_version=row.env_version, source_hash=row.source_hash)


def steady_state_yield(base_yield_per_event, interval_days):
    """Reconstruct MODELING.md 255 / ANM-006/007: each fed+cared day banks +1;
    the next fed planned-yield day cashes the whole bank. Over `interval_days`
    the bank accumulates `interval_days` units, so steady = base + interval.
    """
    return base_yield_per_event + interval_days
