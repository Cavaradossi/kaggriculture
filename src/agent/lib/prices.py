"""Single source of truth for pinned market prices (BLUEPRINT E6 / layer 0).

Extracted from ledger/core.py so both ledger.core (layer 2) and
opponent_tracker (layer 2) can import pricing without violating the same-layer
import ban (BLUEPRINT §4). Only this module computes economic price numbers.
"""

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
    "log": lambda x: __import__("math").log1p(x),
    "log10": lambda x: __import__("math").log10(1 + x),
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
