"""Single source of truth for pinned market prices (BLUEPRINT E6 / layer 0).

Extracted from ledger/core.py so both ledger.core (layer 2) and
opponent_tracker (layer 2) can import pricing without violating the same-layer
import ban (BLUEPRINT §4). Only this module computes economic price numbers.
"""
import math

_PRICE_FLOOR = 1
# Pinned market params (kaggriculture.py MARKET_PARAMS, lines 41-51).
# WHEAT/CARROT are the L1 crop scope; FERTILIZER is pinned because E6 tracks
# opponent fertilizer flow and the ledger shared path prices it. Products still
# absent here (TOMATO/STRAWBERRY/MELON/EGG/MILK/WOOL) are deliberately out of
# scope: `crop_price_path` uses membership in this dict as the scope gate.
_MARKET = {
    "WHEAT":  {"base": 25, "I0": 10000, "T": 400, "below": ("sqrt", 0.80), "above": ("log", 0.20)},
    "CARROT": {"base": 35, "I0": 10000, "T": 450, "below": ("log", 0.20), "above": ("sqrt", 0.70)},
    # FERTILIZER IS market-priced (kaggriculture.py:50); it is merely excluded
    # from TOWN_CENTER_PRODUCTS (line 101), which is a demand-side exclusion,
    # not a pricing one. base=100 matches the fert unit-cost proxy in ledger.core.
    "FERTILIZER": {"base": 100, "I0": 10000, "T": 200, "below": ("linear", 0.40), "above": ("linear", 0.40)},
}
_SHAPE = {
    "linear": lambda x: x,
    "sq": lambda x: x * x,
    "sqrt": lambda x: x ** 0.5,
    "log": math.log1p,
    "log10": lambda x: math.log10(1 + x),
}


def price_for(item, inventory):
    """LED-001/002: replicate kaggriculture.py market_price (anchor P(I0-400)=45 for WHEAT)."""
    p = _MARKET.get(item)
    if p is None:
        return None
    I0, base, T = p["I0"], p["base"], p["T"]
    if inventory < I0:
        fn, tgt = p["below"]
        amp = tgt * base / _SHAPE[fn](T)
        price = base + amp * _SHAPE[fn](I0 - inventory)
    else:
        fn, tgt = p["above"]
        amp = tgt * base / _SHAPE[fn](T)
        price = base - amp * _SHAPE[fn](inventory - I0)
    return max(_PRICE_FLOOR, int(round(price)))


# --- small-integer prefix cache (BLUEPRINT §7) --------------------------------
# The only expensive object in the ledger is the marginal price path
# [P(I0), P(I0-1), ..., P(I0-q+1)]. It is a pure function of (item, I0) and it is
# a PREFIX: the path for q=300 contains the path for q=200. E4's 486-candidate
# grid search asks for it ~2.6k times, so without this the same few hundred
# elements are recomputed ~800k times and step 0 blows the perf budget.
#
# Deliberately bounded on both axes:
#   * only the DEFAULT I0 is memoised. Shifted-I0 paths (ledger/core.py:179/189/192)
#     are keyed off live opponent net flow, so caching them would grow without bound.
#   * never grows past _MAX_PREFIX entries per item.
# §7's serialized `ledger.pack` (schema version + content hash + size cap) remains
# deferred; this is the in-memory form of exactly the object it would carry.
_MAX_PREFIX = 4096
_PATH_CACHE = {}


def price_path(item, q, I0=None):
    """Marginal prices for inventories I0-0 .. I0-(q-1).

    Returns a fresh list (callers may mutate it), or None if `item` has no pinned
    formula. Identical output to [price_for(item, I0 - k) for k in range(q)].
    """
    p = _MARKET.get(item)
    if p is None:
        return None
    q = max(0, int(q))
    base_i0 = p["I0"]
    if (I0 is not None and I0 != base_i0) or q > _MAX_PREFIX:
        origin = base_i0 if I0 is None else I0
        return [price_for(item, origin - k) for k in range(q)]
    cache = _PATH_CACHE.setdefault(item, [])
    if len(cache) < q:
        cache.extend(price_for(item, base_i0 - k) for k in range(len(cache), q))
    return cache[:q]


def reset_path_cache():
    """Test hook: drop the prefix cache so cold-start cost can be measured."""
    _PATH_CACHE.clear()
