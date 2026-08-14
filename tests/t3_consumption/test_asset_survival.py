"""T3 corner-case tests for asset survival (the "stop-loss" question).

The user asked whether we guard against crops withering and animals escaping,
and -- more sharply -- whether we should ever *deliberately* let an asset die
to cut losses when output prices crash (the 1920s "dump the milk" analogy).

The engine rule itself is engine-internal and covered by the engine's own
lifecycle (a plant unwatered 2 days -> WEED; an animal unfed 2 days -> escapes,
unrecoverable). What this file locks down is *our* side of the contract:

  - we FEED an unfed animal whenever WHEAT is on hand (so it never reaches the
    2-unfed-day escape), and
  - we do NOT feed when no WHEAT is available (honest: the animal is then at the
    engine's mercy -- the real stop-loss is *not acquiring* the animal / not
    overproducing into a crashed market, which absorption-aware caps already do).

See MODELING.md §8 for the decision rule and why deliberate asset destruction
is almost never optimal here.
"""
from src.agent import scheduler_turn


class _StubState:
    """Minimal state surface that `_animal_in_place` actually touches."""

    def __init__(self, tile, wheat_in_pack, wheat_in_shed=0, shed_access=False):
        self._tile = tile
        self._wheat_pack = wheat_in_pack
        self._wheat_shed = wheat_in_shed
        self._shed_access = shed_access

    def tile(self, x, y):
        return self._tile

    def farmer_inventory(self, idx=0):
        return {"WHEAT": self._wheat_pack}

    def animals_in_backpack(self, species, idx=0):
        return 0

    def shed(self):
        return {"WHEAT": self._wheat_shed}

    def is_shed_access(self, x, y):
        return self._shed_access


def _pasture(fed_today=False, consecutive_unfed=1, yield_units=0):
    return {
        "kind": "PASTURE", "animal": "COW", "fed_today": fed_today,
        "cared_today": False, "consecutive_unfed": consecutive_unfed,
        "yield_units": yield_units, "fertilizer_available": False,
    }


def test_scheduler_feeds_unfed_animal_when_wheat_available():
    """ASSET-001. An unfed animal with WHEAT on hand must be FED -- this is the
    guard that stops it reaching the 2-unfed-day escape."""
    st = _StubState(_pasture(fed_today=False, consecutive_unfed=1), wheat_in_pack=1)
    act = scheduler_turn._animal_in_place((0, 0), st, {"enable_animals": True})
    assert act == ["FEED"], act


def test_sch005_feeds_animal_on_shed_access_tile_before_generic_pickup():
    st = _StubState(
        _pasture(fed_today=False, consecutive_unfed=1),
        wheat_in_pack=1,
        wheat_in_shed=5,
        shed_access=True,
    )
    act = scheduler_turn._animal_in_place((4, 4), st, {"enable_animals": True})
    assert act == ["FEED"], act


def test_scheduler_does_not_feed_without_wheat():
    """ASSET-002. Without WHEAT we cannot feed; the function must not pretend to.
    The animal is then at the engine's escape rule -- the honest statement of
    the risk, and the reason the stop-loss lives in *not over-acquiring* the
    asset (absorption-aware caps), not in killing a live one."""
    st = _StubState(_pasture(fed_today=False, consecutive_unfed=1), wheat_in_pack=0)
    act = scheduler_turn._animal_in_place((0, 0), st, {"enable_animals": True})
    assert act is None, act


def test_scheduler_harvests_before_feeding_when_product_ready():
    """ASSET-003. A ready product is harvested before re-feeding (priority order
    in `_animal_in_place`), so we never skip a sale to tend."""
    st = _StubState(_pasture(fed_today=False, consecutive_unfed=1, yield_units=3),
                    wheat_in_pack=1)
    act = scheduler_turn._animal_in_place((0, 0), st, {"enable_animals": True})
    assert act == ["HARVEST"], act
