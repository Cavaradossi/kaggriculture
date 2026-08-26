"""MARKET-03 interval-belief robust/CVaR sell snap.

Default OFF. Does not reuse ``e6_consumer``. When the layer is off, or when
train-only residual quantiles have not been fitted, this module is a no-op and
must not change production SELL quantities.

Online backup is one-step only: independent robust and CVaR(alpha=0.4) scores
over integer net-sell atoms of a 3-day-mean residual interval. Continuation is
zero (no expected-value table, no synthetic HMM types).
"""
from src.agent.lib.prices import price_for
from src.agent.strategy import (
    L_INTERVAL_CVAR_CONSUMER,
    is_enabled as strategy_is_enabled,
    params as strategy_params,
)

_PRODUCTS = ("WHEAT", "MELON")
_HISTORY = {name: [] for name in _PRODUCTS}
_CURRENT = {name: {"day": None, "net": 0.0} for name in _PRODUCTS}


def is_enabled():
    return strategy_is_enabled(L_INTERVAL_CVAR_CONSUMER)


def reset_history():
    for name in _PRODUCTS:
        _HISTORY[name] = []
        _CURRENT[name] = {"day": None, "net": 0.0}


def legal_qtys(own):
    try:
        own = max(0, int(own))
    except (TypeError, ValueError):
        return [0]
    raw = [0, 1, 2, 4, own]
    return sorted({max(0, min(int(q), own)) for q in raw})


def _cvar(payoffs, weights, alpha):
    pairs = sorted(zip(payoffs, weights), key=lambda x: x[0])
    remain = float(alpha)
    acc = 0.0
    mass = 0.0
    for payoff, weight in pairs:
        if remain <= 0:
            break
        take = min(weight, remain)
        acc += payoff * take
        mass += take
        remain -= take
    if mass <= 0:
        return min(payoffs) if payoffs else 0.0
    return acc / mass


def _settle_cash(q_own, q_opp, inv, product):
    cash = 0.0
    o, p = int(q_own), int(q_opp)
    try:
        inv = int(inv)
    except (TypeError, ValueError):
        inv = 10000
    while o or p:
        px = float(price_for(product, inv) or 1)
        if o:
            cash += px
            if px > 1:
                inv += 1
            o -= 1
        if p:
            if px > 1:
                inv += 1
            p -= 1
    return cash


def _signed_midpoint(ledger_value, key):
    if ledger_value is None:
        return 0.0
    value = getattr(ledger_value, "value", None)
    if not isinstance(value, dict):
        return 0.0
    iv = value.get(key)
    if not isinstance(iv, (list, tuple)) or len(iv) < 2:
        return 0.0
    try:
        lo, hi = float(iv[0]), float(iv[1])
    except (TypeError, ValueError):
        return 0.0
    return (lo + hi) / 2.0


def _turn_net(opp_intervals, product):
    lv = (opp_intervals or {}).get(product)
    return _signed_midpoint(lv, "Q_sell_opp") - _signed_midpoint(lv, "Q_buy_opp")


def _note_product(product, day, turn_net):
    cur = _CURRENT[product]
    if cur["day"] is None:
        cur["day"] = int(day)
        cur["net"] = float(turn_net)
        return
    if int(day) != int(cur["day"]):
        _HISTORY[product].append(float(cur["net"]))
        if len(_HISTORY[product]) > 8:
            _HISTORY[product] = _HISTORY[product][-8:]
        cur["day"] = int(day)
        cur["net"] = float(turn_net)
        return
    cur["net"] = float(cur["net"]) + float(turn_net)


def note_turn(state, opp_intervals):
    try:
        day = int(getattr(state, "day", 0) or 0)
    except (TypeError, ValueError):
        return
    for product in _PRODUCTS:
        _note_product(product, day, _turn_net(opp_intervals, product))


def _mean3(product):
    hist = _HISTORY.get(product) or []
    if len(hist) < 3:
        return None
    tail = hist[-3:]
    return sum(tail) / 3.0


def _block(cfg, product):
    key = "wheat" if product == "WHEAT" else "melon"
    blob = cfg.get(key) if isinstance(cfg, dict) else None
    if not isinstance(blob, dict):
        return None
    if not blob.get("fitted"):
        return None
    try:
        return {"q10": float(blob.get("q10", 0.0)), "q90": float(blob.get("q90", 0.0))}
    except (TypeError, ValueError):
        return None


def _atoms(mean_l, q10, q90):
    lo = mean_l + q10
    hi = mean_l + q90
    if hi < lo:
        lo, hi = hi, lo
    a = int(round(lo))
    b = int(round(hi))
    if a > b:
        a, b = b, a
    if b - a > 16:
        mid = int(round((lo + hi) / 2.0))
        return sorted({a, mid, b})
    return list(range(a, b + 1)) or [0]


def _pick_qty(product, sell_n, inv, atoms, alpha):
    qtys = legal_qtys(sell_n)
    if not qtys:
        return 0
    n_atom = len(atoms) or 1
    weight = 1.0 / float(n_atom)
    best_q = qtys[-1]
    best_cvar = -1e18
    best_robust = -1e18
    for q in qtys:
        payoffs = []
        weights = []
        for atom in atoms:
            opp_q = max(0, int(round(float(atom) / 24.0)))
            cash = _settle_cash(q, opp_q, inv, product)
            payoffs.append(cash)
            weights.append(weight)
        robust = min(payoffs) if payoffs else 0.0
        cvar = _cvar(payoffs, weights, alpha)
        if (
            cvar > best_cvar + 1e-15
            or (abs(cvar - best_cvar) <= 1e-15 and robust > best_robust + 1e-15)
            or (abs(cvar - best_cvar) <= 1e-15 and abs(robust - best_robust) <= 1e-15 and q < best_q)
        ):
            best_cvar = cvar
            best_robust = robust
            best_q = q
    return int(best_q)


def adjust_sell_n(state, item, sell_n, opp_intervals, liquidate=False):
    """Snap WHEAT (and gated MELON) SELL qty when the layer is ON and fitted."""
    try:
        sell_n = int(sell_n)
    except (TypeError, ValueError):
        return 0
    if sell_n < 0:
        sell_n = 0
    if not is_enabled():
        return sell_n
    if liquidate:
        return sell_n
    try:
        note_turn(state, opp_intervals)
    except Exception:
        return sell_n
    if item not in _PRODUCTS:
        return sell_n
    cfg = strategy_params(L_INTERVAL_CVAR_CONSUMER)
    if item == "MELON" and not cfg.get("melon_enabled"):
        return sell_n
    fitted = _block(cfg, item)
    if fitted is None:
        return sell_n
    mean_l = _mean3(item)
    if mean_l is None:
        return sell_n
    try:
        alpha = float(cfg.get("cvar_alpha", 0.4) or 0.4)
    except (TypeError, ValueError):
        alpha = 0.4
    if alpha <= 0:
        alpha = 0.4
    atoms = _atoms(mean_l, fitted["q10"], fitted["q90"])
    try:
        inv = int((state.market.get("inventory") or {}).get(item, 10000) or 10000)
    except (TypeError, ValueError, AttributeError):
        inv = 10000
    try:
        return _pick_qty(item, sell_n, inv, atoms, alpha)
    except Exception:
        return sell_n
