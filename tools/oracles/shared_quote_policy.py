"""Narrow STRAWBERRY/WOOL sell/hold from online-observable features only.

Not a production layer. Oracle wrappers monkeypatch market_planner with
``advise_quantity``. Opponent interval midpoints are experiment_only reads of
the public conservation tracker; they must not enter param_grid.
"""
from src.agent.lib.prices import market_i0

PRODUCTS = ("STRAWBERRY", "WOOL")
HIGH_RATIO = 0.95
SOFT_RATIO = 0.70
FLOOR_RATIO = 0.50
GLUT_OVER_I0 = 20
OPP_DUMP_MID = 4
BATCH_LOT = 4
DRIP_LOT = 1


def opponent_net_sell(opp_intervals, item):
    """Midpoint of public Q_sell_opp - Q_buy_opp. 0 if the product is untracked."""
    if not opp_intervals:
        return 0.0
    try:
        lv = opp_intervals.get(item)
        value = getattr(lv, "value", None) or lv or {}
        buys = value.get("Q_buy_opp", (0, 0))
        sells = value.get("Q_sell_opp", (0, 0))
        return (float(sells[0]) + float(sells[1])
                - float(buys[0]) - float(buys[1])) / 2.0
    except (AttributeError, TypeError, ValueError, IndexError):
        return 0.0


def glut_over_i0(state, item):
    inventory = (getattr(state, "market", None) or {}).get("inventory") or {}
    shared = inventory.get(item)
    i0 = market_i0(item)
    if not isinstance(shared, (int, float)) or not i0:
        return 0
    return int(shared) - int(i0)


def advise_quantity(state, item, quantity, opp_intervals=None, liquidate=False):
    """Return units to sell this turn for ``item``.

    High quote: keep the caller's cadence (champion SELL_CAP). Mid quote: batch
    small lots. Soft + glutted shared book: withhold. Below FLOOR_RATIO:
    withhold. Day-28 liquidation is a no-op so unsold goods still clear.
    """
    quantity = int(quantity)
    if liquidate or item not in PRODUCTS or quantity <= 0:
        return quantity
    ratio = float(state.price_ratio(item))
    glut = glut_over_i0(state, item)
    dump = opponent_net_sell(opp_intervals, item)
    if dump <= 0 and glut > 0:
        dump = float(glut)
    if ratio < FLOOR_RATIO:
        return 0
    if glut >= GLUT_OVER_I0 and ratio < SOFT_RATIO and dump > 0:
        return 0
    if dump >= OPP_DUMP_MID and ratio < SOFT_RATIO:
        return 0
    if ratio >= HIGH_RATIO:
        return quantity
    if ratio >= SOFT_RATIO:
        return min(quantity, BATCH_LOT)
    return min(quantity, DRIP_LOT)
