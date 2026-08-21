import math

from src.agent.constants import MAX_MARKET_ORDERS, PRODUCTS, CROPS, ANIMALS
from src.agent.contracts import empty_action


_FARMER_OPS = {"NORTH", "SOUTH", "EAST", "WEST", "PASS", "PICKUP", "PLANT",
               "WATER", "HARVEST", "FERTILIZE", "DIG", "BUILD_COOP",
               "BUILD_PASTURE", "PLACE", "DROP", "FEED", "COLLECT_FERTILIZER", "CARE"}
_MARKET_OPS = {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL", "HIRE", "BUY_LAND"}
_BUYABLE_PRODUCTS = {"WHEAT", "FERTILIZER"}


def _valid_unit_item(op, item):
    if op == "PLANT":
        return item in CROPS
    if op in ("PICKUP", "PLACE"):
        return item in ANIMALS or item in PRODUCTS
    return False


def _valid_market_item(op, item):
    if op == "BUY_SEED":
        return item in CROPS
    if op == "BUY_PRODUCT":
        return item in _BUYABLE_PRODUCTS
    if op == "BUY_ANIMAL":
        return item in ANIMALS
    if op == "SELL":
        return item in PRODUCTS
    return False


def _finite_pos_int(n):
    try:
        f = float(n)
        if not math.isfinite(f) or not f.is_integer() or f <= 0:
            return None
        return int(f)
    except (TypeError, ValueError, OverflowError):
        return None


def _clean_unit(action):
    if not isinstance(action, list) or not action:
        return ["PASS"]
    op = action[0]
    if op not in _FARMER_OPS:
        return ["PASS"]
    if op in ("PLANT", "PICKUP", "PLACE"):  # only these three take an item arg
        item = action[1] if len(action) > 1 else None
        if not _valid_unit_item(op, item):
            return ["PASS"]
        n = _finite_pos_int(action[2]) if len(action) > 2 else 1
        if op in ("PICKUP", "PLACE") and n is None:
            return ["PASS"]
        return [op, item] + ([n] if n is not None else [])
    return [op]


def _clean_market(state, orders):
    try:
        shed = state.shed() if state is not None else {}
    except Exception:
        shed = {}
    if not isinstance(shed, dict):
        shed = {}
    remaining = {}
    for item, quantity in shed.items():
        try:
            remaining[item] = max(0, int(quantity))
        except (TypeError, ValueError, OverflowError):
            remaining[item] = 0
    out = []
    for o in (orders or []):
        if not isinstance(o, list) or not o:
            continue
        op = o[0]
        if op not in _MARKET_OPS:
            continue
        if op in ("BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL"):
            item = o[1] if len(o) > 1 else None
            if not _valid_market_item(op, item):
                continue
            n = _finite_pos_int(o[2]) if len(o) > 2 else 1
            if n is None:
                continue
            if op == "SELL":
                try:
                    available = remaining.get(item, 0)
                except (TypeError, ValueError, OverflowError):
                    available = 0
                n = min(n, available)  # INV-005
                if n <= 0:
                    continue
                remaining[item] = available - n
            out.append([op, item, n])
        else:  # HIRE / BUY_LAND
            out.append([op])
    return out[:MAX_MARKET_ORDERS]  # INV-002


def sanitize(action, state=None):
    """Idempotent schema/feasibility cleaner. Never raises (INV-001/015)."""
    try:
        if not isinstance(action, dict):
            return empty_action()
        farmer = _clean_unit(action.get("farmer"))
        try:
            positions = state.unit_positions() if state is not None else []
            n_hands = max(0, len(positions) - 1)
        except Exception:
            n_hands = 0
        hands_in = action.get("hands", []) if isinstance(action.get("hands"), list) else []
        hands = [_clean_unit(h) for h in hands_in]
        while len(hands) < n_hands:
            hands.append(["PASS"])
        hands = hands[:n_hands] if n_hands > 0 else []
        market = _clean_market(state, action.get("market"))
        return {"farmer": farmer, "hands": hands, "market": market}
    except Exception:
        return empty_action()


def fallback():
    return empty_action()
