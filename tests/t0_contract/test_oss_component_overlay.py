"""Contract tests for the livestock substitution overlay.

CARD-OSS-COMPONENT-INTEGRATION-ONTO-LADDER-BASE-20260923. These run the pure logic against a fake
base agent and a hand-built observation, so no engine episode and no band seed is spent here.
"""

import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
OVERLAY_DIR = ROOT / "src/agent/experiments/oss_component_overlay"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


logic = load("overlay_logic", OVERLAY_DIR / "livestock_substitution.py")

BOARD = 11
ACCESS = (4, 4)


def observation(*, step=100, seat=0, shed=None, inventories=None, tiles=None,
                farmer=(5, 5), hands=()):
    grid = [[None] * BOARD for _ in range(BOARD)]
    for y, row in enumerate((tiles or [])):
        for x, tile in enumerate(row):
            grid[y][x] = tile
    return {
        "step": step,
        "player": seat,
        "farms": [{"farmer": list(farmer), "hands": [list(h) for h in hands], "tiles": grid},
                  {"farmer": [0, 0], "hands": [], "tiles": grid}],
        "private": {"shed": shed if shed is not None else {},
                    "inventories": inventories if inventories is not None else [{}, {}]},
    }


def action(farmer=None, hands=None, market=None):
    return {"farmer": farmer or ["PASS"], "hands": hands or [], "market": market or []}


def overlay_for(base_actions):
    calls = iter(base_actions)
    overlay = logic.LivestockSubstitution(lambda obs, conf: copy.deepcopy(next(calls)))
    return overlay


def state(reserved=1, carrying=None, pending=None, sites=None):
    return {"reserved": reserved, "pending_buy": pending, "carrying": carrying or {},
            "pending_places": [], "sites": sites or {}, "last_step": -1}


def test_pickup_redirect_needs_every_guard():
    base = action(hands=[["PICKUP", "SHEEP", 1]])
    ready = observation(shed={"COW": 2}, farmer=ACCESS, hands=[ACCESS])
    bookkeeping = state()
    out = overlay_for([base]).redirect(bookkeeping, copy.deepcopy(base), ready)
    assert out["hands"][0] == ["PICKUP", "COW", 1]
    assert bookkeeping["reserved"] == 0 and bookkeeping["carrying"] == {1: 1}

    no_cow = observation(shed={"COW": 0}, farmer=ACCESS, hands=[ACCESS])
    off_tiles = observation(shed={"COW": 2}, farmer=ACCESS, hands=[(9, 9)])
    carrying_sheep = observation(shed={"COW": 2}, farmer=ACCESS, hands=[ACCESS],
                                 inventories=[{}, {"SHEEP": 1}])
    for label, book, obs in [
        ("no reservation", state(reserved=0), ready),
        ("no cow in the shed", state(), no_cow),
        ("not standing on a shed tile", state(), off_tiles),
        ("already carrying an animal", state(), carrying_sheep),
    ]:
        untouched = overlay_for([base]).redirect(book, copy.deepcopy(base), obs)
        assert untouched["hands"][0] == ["PICKUP", "SHEEP", 1], label
        assert book["reserved"] == (0 if label == "no reservation" else 1), label


def test_place_redirect_records_pending_and_confirms_next_day():
    expected = {"actor": 1, "site": (2, 2), "day": 4, "quantity": 1}
    pasture = [[None] * BOARD for _ in range(BOARD)]
    pasture[2][2] = {"kind": "PASTURE"}
    obs = observation(step=100, shed={"COW": 1}, inventories=[{}, {"COW": 1}],
                      farmer=(2, 2), hands=[(2, 2)], tiles=pasture)
    book = state(carrying={1: 1})
    base = action(hands=[["PLACE", "SHEEP"]])
    out = overlay_for([base]).redirect(book, copy.deepcopy(base), obs)
    assert out["hands"][0] == ["PLACE", "COW"]
    assert book["pending_places"] == [expected]

    placed_tiles = [[None] * BOARD for _ in range(BOARD)]
    placed_tiles[2][2] = {"kind": "PASTURE", "animal": "COW", "placed_day": 4}
    overlay_for([base]).confirm_placements(book, {"tiles": placed_tiles}, 4)
    assert book["sites"] == {(2, 2): 4}
    assert book["carrying"][1] == 0 and book["pending_places"] == []


def test_failed_placement_returns_the_carry_and_counts():
    state = {"reserved": 0, "pending_buy": None, "carrying": {1: 1},
             "pending_places": [{"actor": 1, "site": (2, 2), "day": 3, "quantity": 1}],
             "sites": {}, "last_step": -1}
    overlay = overlay_for([action()])
    overlay.confirm_placements(state, {"tiles": [[None] * BOARD for _ in range(BOARD)]}, 5)
    assert state["pending_places"] == [] and state["carrying"][1] == 0
    assert overlay.report["failed_placements"] == 1


def test_purchase_confirmation_counts_only_gained_units():
    state = {"reserved": 0, "pending_buy": None, "carrying": {}, "pending_places": [],
             "sites": {}, "last_step": -1}
    overlay = overlay_for([action(market=[["BUY_ANIMAL", "COW", 2]])])
    empty_shed = {"shed": {}}
    overlay.note_purchase(state, [["BUY_ANIMAL", "COW", 2]], empty_shed["shed"])
    assert state["pending_buy"] == {"quantity": 2, "before": 0}
    overlay.confirm_purchases(state, {"COW": 1})
    assert state["reserved"] == 1
    assert overlay.report["confirmed"] == 1 and overlay.report["failed_purchase_units"] == 1


def test_reservation_cap_holds_at_four():
    state = {"reserved": 3, "pending_buy": {"quantity": 3, "before": 0}, "carrying": {},
             "pending_places": [], "sites": {}, "last_step": -1}
    overlay_for([action()]).confirm_purchases(state, {"COW": 3})
    assert state["reserved"] == logic.SUBSTITUTION_CAP


def test_guarded_returns_the_base_action_when_the_state_shape_surprises_us(monkeypatch):
    monkeypatch.setenv("RERAISE", "0")
    broken = observation()
    del broken["private"]["shed"]
    base_value = action(hands=[["PICKUP", "SHEEP", 1]])
    overlay = logic.LivestockSubstitution(lambda obs, conf: copy.deepcopy(base_value))
    agent = logic.guarded(overlay)
    assert agent(broken, None) == base_value
    assert overlay.report["errors"] == 1


def test_base_loader_refuses_a_package_that_no_longer_carries_the_frozen_bytes(tmp_path, monkeypatch):
    import io
    import tarfile
    loader = load("overlay_base_loader", OVERLAY_DIR / "base_loader.py")
    monkeypatch.setattr(loader, "CACHE", tmp_path / "not_extracted_yet" / "main.py")
    archive = tmp_path / "pipe18.tar.gz"
    with tarfile.open(archive, "w:gz") as bundle:
        info = tarfile.TarInfo("main.py")
        payload = b"print('not the frozen base')\n"
        info.size = len(payload)
        bundle.addfile(info, io.BytesIO(payload))
    monkeypatch.setattr(loader, "PACKAGE", archive)
    with pytest.raises(RuntimeError, match="no longer carries the frozen base"):
        loader.base_source()
