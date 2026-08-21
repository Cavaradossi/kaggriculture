from src.agent.ledger.animal import (
    ANIMAL_LEDGER, get_fertilizer_row, steady_state_yield,
)
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.consumption import Provenance, Usage


def test_animal_rows_present_and_ledger_derived():
    for animal in ("goose", "cow", "sheep"):
        assert animal in ANIMAL_LEDGER, f"{animal} row missing"
        v = ANIMAL_LEDGER[animal]
        assert v.provenance == Provenance.LEDGER
        assert v.usage == Usage.SCORE
        assert v.env_version == ENV_VERSION and v.source_hash == SOURCE_HASH
        assert v.cap_id == "CAP_ANIMAL_ECONOMY"
        d = v.value
        assert d["base_yield_per_event"] == 1            # MODELING.md 255
        assert d["interval_days"] in (1, 2, 3)           # 1.00/0.50/0.33 = 1/interval
        assert d["fertilizer_joint"] is True


def test_steady_state_yield_matches_table():
    # MODELING.md 257-261 steady-state column, reconstructed via ANM-006/007.
    expected = {"goose": 2, "cow": 3, "sheep": 4}
    for animal, v in ANIMAL_LEDGER.items():
        d = v.value
        assert steady_state_yield(d["base_yield_per_event"], d["interval_days"]) \
            == d["steady_with_care_yield_per_interval"] == expected[animal]


def test_fertilizer_row_joint_and_ongoing_fert_cap():
    f = get_fertilizer_row()
    assert f.provenance == Provenance.LEDGER
    assert f.usage == Usage.SCORE
    assert f.cap_id == "CAP_ONGOING_FERT_CAP"
    assert f.value["joint_product"] is True
    assert f.value["daily_refresh"] is True
    assert f.value["non_cumulative"] is True
