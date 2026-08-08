from src.agent.constants import SHED_CAPACITY
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.ledger.absorption import daily_absorption
from src.agent.consumption import LedgerValue, Provenance, Usage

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


def check_shed_inequality(projected_shed, inbound, feed_reserve, buffer):
    """INV-004: projected_shed + inbound + feed_reserve <= capacity - buffer."""
    return (projected_shed + inbound + feed_reserve) <= (SHED_CAPACITY - buffer)

def absorption_row(product, day, unlocked_shops):
    return LedgerValue(
        value={"daily_absorption": daily_absorption(product, day, unlocked_shops)},
        provenance=Provenance.LEDGER,
        usage=Usage.SCORE,               # screening anchor only; never enters param_grid
        cap_id="CAP_TOWN_BOUNDARY",
        env_version=ENV_VERSION, source_hash=SOURCE_HASH,
    )

