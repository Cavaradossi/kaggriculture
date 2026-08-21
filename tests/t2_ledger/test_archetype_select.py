from src.agent.archetypes import ANIMAL_ARCHETYPES, select_archetype, PREREG

def test_archetypes_from_ledger():
    assert set(ANIMAL_ARCHETYPES) >= {"GOOSE", "COW", "SHEEP"}
    assert ANIMAL_ARCHETYPES["GOOSE"]["steady_yield"] == 2   # base1 + interval1
    assert ANIMAL_ARCHETYPES["COW"]["steady_yield"] == 3
    assert ANIMAL_ARCHETYPES["SHEEP"]["steady_yield"] == 4

def test_select_disabled_returns_none():
    assert select_archetype(False) is None
    assert select_archetype(True)["species"] == "GOOSE"

def test_prereg_boundary_present():
    assert PREREG["goose_pen"]["min_reward"] >= 3500
