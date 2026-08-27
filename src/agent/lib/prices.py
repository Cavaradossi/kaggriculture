"""Single source of truth for pinned market prices (BLUEPRINT E6 / layer 0).

Extracted from ledger/core.py so both ledger.core (layer 2) and
opponent_tracker (layer 2) can import pricing without violating the same-layer
import ban (BLUEPRINT §4). Only this module computes economic price numbers.
"""
import math

_PRICE_FLOOR = 1
# Pinned market params (kaggle-environments 1.32.7 kaggriculture.py).
# Keep the complete official table here.  The previous partial table forced the
# ledger to value six products at a flat base-price proxy, which made shallow
# markets look much deeper than they are and prevented differential testing of
# the products used by the live strategy.
_MARKET = {
    "WHEAT":  {"base": 25, "I0": 10000, "T": 400, "below": ("sqrt", 0.80), "above": ("log", 0.20)},
    "CARROT": {"base": 35, "I0": 10000, "T": 450, "below": ("hinge", 1.00), "above": ("sqrt", 0.70)},
    "TOMATO": {"base": 60, "I0": 10000, "T": 200, "below": ("hinge", 0.40), "above": ("sqrt", 0.60)},
    "STRAWBERRY": {"base": 120, "I0": 10000, "T": 100, "below": ("sqrt", 0.70), "above": ("linear", 1.60)},
    "MELON": {"base": 250, "I0": 10000, "T": 300, "below": ("log", 0.20), "above": ("sq", 3.60)},
    "EGG": {"base": 50, "I0": 10000, "T": 332, "below": ("hinge", 0.40), "above": ("log", 0.20)},
    "MILK": {"base": 160, "I0": 10000, "T": 122, "below": ("sqrt", 0.60), "above": ("linear", 1.60)},
    "WOOL": {"base": 200, "I0": 10000, "T": 105, "below": ("log", 0.20), "above": ("sq", 3.20)},
    "FERTILIZER": {"base": 100, "I0": 10000, "T": 200, "below": ("linear", 0.40), "above": ("linear", 0.40)},
}
_HINGE_GAIN = 8.0


def _shape(name, x, T=None):
    x = max(0.0, x)
    if name == "linear":
        return x
    if name == "sq":
        return x * x
    if name == "sqrt":
        return x ** 0.5
    if name == "log":
        return math.log1p(x)
    if name == "log10":
        return math.log10(1 + x)
    if name == "hinge":
        if not T or T <= 0:
            return x
        u = x / T
        return u + _HINGE_GAIN * max(0.0, u - 1.0) ** 2
    return x


def market_i0(item):
    """Reference inventory at which a product's price equals its base (BLUEPRINT E6).

    Used by the L2 market-impact layer to detect a glutted shared book.
    """
    p = _MARKET.get(item)
    return p["I0"] if p else None


def price_for(item, inventory):
    """LED-001/002: replicate kaggriculture.py market_price (anchor P(I0-400)=45 for WHEAT)."""
    p = _MARKET.get(item)
    if p is None:
        return None
    I0, base, T = p["I0"], p["base"], p["T"]
    if inventory < I0:
        fn, tgt = p["below"]
        amp = tgt * base / _shape(fn, T, T)
        price = base + amp * _shape(fn, I0 - inventory, T)
    else:
        fn, tgt = p["above"]
        amp = tgt * base / _shape(fn, T, T)
        price = base - amp * _shape(fn, inventory - I0, T)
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
_SALE_PATH_CACHE = {}


def price_path(item, q, I0=None):
    """Marginal BUY quotes for inventories I0-1 .. I0-q.

    The official interpreter quotes a BUY_PRODUCT at the post-buy inventory
    (``market_inventory - 1``) before committing each unit.  Keeping that
    direction explicit prevents a one-unit optimistic cash error at every buy.
    Returns a fresh list (callers may mutate it), or None if `item` has no pinned
    formula. Identical output to ``[price_for(item, I0 - k) for k in 1..q]``.
    """
    p = _MARKET.get(item)
    if p is None:
        return None
    q = max(0, int(q))
    base_i0 = p["I0"]
    if (I0 is not None and I0 != base_i0) or q > _MAX_PREFIX:
        origin = base_i0 if I0 is None else I0
        return [price_for(item, origin - k) for k in range(1, q + 1)]
    cache = _PATH_CACHE.setdefault(item, [])
    if len(cache) < q:
        cache.extend(price_for(item, base_i0 - k) for k in range(len(cache) + 1, q + 1))
    return cache[:q]


def sale_price_path(item, q, I0=None):
    """Marginal SELL quotes at inventories ``I0, I0+1, ...``.

    This direction must remain distinct from :func:`price_path`, whose
    ``I0-k`` sequence is a procurement path.  Reusing the buy path for revenue
    made additional supply appear to raise its own sale price.
    """
    p = _MARKET.get(item)
    if p is None:
        return None
    q = max(0, int(q))
    base_i0 = p["I0"]
    if (I0 is not None and I0 != base_i0) or q > _MAX_PREFIX:
        origin = base_i0 if I0 is None else I0
        return [price_for(item, origin + k) for k in range(q)]
    cache = _SALE_PATH_CACHE.setdefault(item, [])
    if len(cache) < q:
        cache.extend(price_for(item, base_i0 + k) for k in range(len(cache), q))
    return cache[:q]


def reset_path_cache():
    """Test hook: drop the prefix cache so cold-start cost can be measured."""
    _PATH_CACHE.clear()
    _SALE_PATH_CACHE.clear()
