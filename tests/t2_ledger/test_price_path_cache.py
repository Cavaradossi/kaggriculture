"""Equivalence guard for the BLUEPRINT §7 price-path prefix cache.

`price_path` exists purely for speed (it took step 0 from 0.64s to 0.05s by not
recomputing the same ~300-element marginal price path ~800k times during the E4
grid search). Speed is worthless if the numbers moved, so every test here pins
the cached result against the naive expression it replaced:

    [price_for(item, I0 - k) for k in range(1, q + 1)]

The cache is a mutable module global, so the aliasing and bounding properties are
pinned too -- a caller mutating a returned path must not be able to poison the
next candidate's score.
"""
import pytest

from src.agent.lib import prices as prices_mod
from src.agent.lib.prices import _MARKET, _MAX_PREFIX, price_for, price_path
from src.agent.ledger.core import crop_price_path, wheat_price_path

ITEMS = sorted(_MARKET)


def _naive(item, q, I0=None):
    origin = _MARKET[item]["I0"] if I0 is None else I0
    return [price_for(item, origin - k) for k in range(1, max(0, int(q)) + 1)]


@pytest.fixture(autouse=True)
def _clean_cache():
    prices_mod.reset_path_cache()
    yield
    prices_mod.reset_path_cache()


@pytest.mark.parametrize("item", ITEMS)
@pytest.mark.parametrize("q", [0, 1, 2, 17, 300, 999])
def test_price_path_matches_the_naive_computation(item, q):
    assert price_path(item, q) == _naive(item, q)


@pytest.mark.parametrize("item", ITEMS)
def test_prefix_growth_order_does_not_change_the_numbers(item):
    """Ask small->large->small->larger. Every answer must still be exact."""
    for q in (5, 400, 3, 401, 0, 250):
        assert price_path(item, q) == _naive(item, q), q


def test_cached_and_uncached_agree_on_a_shifted_origin():
    """Shifted-I0 paths bypass the cache (opponent flow makes the key unbounded);
    they must still equal the naive form and must not pollute the cache."""
    shifted = _MARKET["WHEAT"]["I0"] - 137
    assert price_path("WHEAT", 40, I0=shifted) == _naive("WHEAT", 40, I0=shifted)
    assert prices_mod._PATH_CACHE == {}
    assert price_path("WHEAT", 40) == _naive("WHEAT", 40)


def test_explicit_default_origin_is_treated_as_the_default():
    i0 = _MARKET["CARROT"]["I0"]
    assert price_path("CARROT", 60, I0=i0) == price_path("CARROT", 60)


def test_returned_path_is_a_copy_and_cannot_poison_the_cache():
    first = price_path("WHEAT", 20)
    first[0] = -999
    first.append(-999)
    assert price_path("WHEAT", 20) == _naive("WHEAT", 20)


def test_requests_beyond_the_cap_are_exact_and_do_not_grow_the_cache():
    q = _MAX_PREFIX + 5
    assert price_path("WHEAT", q) == _naive("WHEAT", q)
    assert len(prices_mod._PATH_CACHE.get("WHEAT", [])) <= _MAX_PREFIX


def test_unknown_item_returns_none():
    assert price_path("NOT_A_PRODUCT", 10) is None
    assert price_for("NOT_A_PRODUCT", 10) is None


def test_negative_quantity_is_empty_not_an_error():
    assert price_path("WHEAT", -3) == []


@pytest.mark.parametrize("q", [0, 1, 25, 400])
def test_ledger_price_path_rows_are_unchanged(q):
    """The two QUOTA rows that consume the cache keep their exact field values."""
    naive = _naive("WHEAT", q)
    base = _MARKET["WHEAT"]["base"]
    expect_avg = (sum(naive) / len(naive)) if naive else base
    expect_marg = naive[-1] if naive else base

    for row in (wheat_price_path(q), crop_price_path("WHEAT", q)):
        assert row.value["path"] == naive
        assert row.value["avg_price"] == expect_avg
        assert row.value["marginal_price"] == expect_marg


def test_crop_price_path_covers_every_official_product():
    for item in _MARKET:
        assert crop_price_path(item, 5) is not None
