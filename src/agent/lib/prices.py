"""Single source of truth for pinned market prices (BLUEPRINT E6 / layer 0).

Extracted from ledger/core.py so both ledger.core (layer 2) and
opponent_tracker (layer 2) can import pricing without violating the same-layer
import ban (BLUEPRINT §4). Only this module computes economic price numbers.
"""

_PRICE_FLOOR = 1
# Pinned market params (kaggriculture.py MARKET_PARAMS). Only WHEAT/CARROT needed for L1.
_MARKET = {
    "WHEAT":  {"base": 25, "I0": 10000, "T": 400, "below": ("sqrt", 0.80), "above": ("log", 0.20)},
    "CARROT": {"base": 35, "I0": 10000, "T": 450, "below": ("log", 0.20), "above": ("sqrt", 0.70)},
}
_SHAPE = {
    "linear": lambda x: x,
    "sq": lambda x: x * x,
    "sqrt": lambda x: x ** 0.5,
    "log": lambda x: __import__("math").log1p(x),
    "log10": lambda x: __import__("math").log10(1 + x),
}

# Fixed-price goods (not market-priced). Used by opponent_tracker for FERTILIZER,
# which has no market inventory and a constant unit buy price.
_FIXED_PRICE = {"FERTILIZER": 50}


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
