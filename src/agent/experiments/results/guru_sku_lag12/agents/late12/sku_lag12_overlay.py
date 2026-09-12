"""Half-day SKU sell shift for IsolatedFileAgent Guru wrappers.

Offline library. Copied beside generated agents so they do not import the repo.
Lag is a frozen integer in {-12, 0, +12}. Online code does not search or fit.
"""
from __future__ import annotations

from copy import deepcopy

LAG_STEPS = 12
MAX_ORDERS = 10
ROUTE_STEP = 144
FINAL_PLAN_STEP = 648
LAST_STEP = 718
YARN_STORE = "YARN_STORE"
SKU_YARN = "WOOL"
SKU_NO_YARN = "STRAWBERRY"
SAFE_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def first_two_shops(unlocked_shops):
    shops = [str(item) for item in list(unlocked_shops or []) if item]
    if len(shops) < 2:
        return None
    return (shops[0], shops[1])


def target_sku_for_shops(unlocked_shops):
    pair = first_two_shops(unlocked_shops)
    if pair is None:
        return None
    if YARN_STORE in pair:
        return SKU_YARN
    return SKU_NO_YARN


def _sell_qty(market, sku):
    total = 0
    for order in market or []:
        if not order or order[0] != "SELL" or len(order) < 3:
            continue
        if order[1] != sku:
            continue
        try:
            total += max(0, int(order[2]))
        except (TypeError, ValueError):
            continue
    return total


def _strip_sku(market, sku):
    kept = []
    qty = 0
    for order in list(market or []):
        if order and order[0] == "SELL" and len(order) >= 3 and order[1] == sku:
            try:
                qty += max(0, int(order[2]))
            except (TypeError, ValueError):
                pass
            continue
        kept.append(order)
    return kept, qty


def _insert_sell(market, sku, qty):
    qty = max(0, int(qty))
    if qty <= 0:
        return market
    for order in market:
        if order and order[0] == "SELL" and len(order) >= 3 and order[1] == sku:
            try:
                order[2] = int(order[2]) + qty
            except (TypeError, ValueError):
                order[2] = qty
            return market
    if len(market) < MAX_ORDERS:
        market.append(["SELL", sku, qty])
    return market


def _shed_qty(observation, sku):
    try:
        private = observation.get("private") or {}
        shed = private.get("shed") or {}
        return max(0, int(shed.get(sku, 0) or 0))
    except (TypeError, ValueError, AttributeError):
        return 0


def tape_sku_qty(tapes, plan, step, sku):
    if tapes is None or sku is None:
        return 0
    if step < 0 or step > LAST_STEP:
        return 0
    try:
        tape = tapes[int(plan)]
        row = tape[int(step)]
        market = row.get("market") if isinstance(row, dict) else []
    except (IndexError, TypeError, KeyError, ValueError):
        return 0
    return _sell_qty(market, sku)


def _normalize_lag(lag):
    try:
        value = int(lag)
    except (TypeError, ValueError):
        return 0
    if value in (-LAG_STEPS, 0, LAG_STEPS):
        return value
    return 0


class OverlaySession:
    """Per-process lag state. IsolatedFileAgent reset_sessions must call reset()."""

    def __init__(self, lag, tapes, shop_plans):
        self.lag = _normalize_lag(lag)
        self.tapes = tapes
        self.shop_plans = {}
        for key, value in (shop_plans or {}).items():
            pair = tuple(key)
            try:
                self.shop_plans[pair] = int(value)
            except (TypeError, ValueError):
                continue
        self.players = {}

    def reset(self):
        self.players = {}

    def _player(self, player, step):
        state = self.players.get(player)
        if state is None or step <= state["last_step"]:
            state = self.players[player] = {
                "last_step": -1,
                "plan": 0,
                "sku": None,
                "yarn": None,
                "delay": [],
            }
        if step == ROUTE_STEP:
            state["plan"] = 0
        state["last_step"] = step
        return state

    def _lock_route(self, state, observation, step):
        if step < ROUTE_STEP:
            return
        shops = ((observation.get("town") or {}).get("unlocked_shops"))
        if state["sku"] is None:
            pair = first_two_shops(shops)
            state["yarn"] = bool(pair and YARN_STORE in pair)
            state["sku"] = target_sku_for_shops(shops)
            if pair is not None and pair in self.shop_plans:
                state["plan"] = int(self.shop_plans[pair])
            elif pair is not None:
                state["plan"] = 0
        if step == FINAL_PLAN_STEP:
            state["plan"] = 2

    def apply(self, action, observation):
        if not isinstance(action, dict):
            return deepcopy(SAFE_ACTION)
        result = deepcopy(action)
        if "farmer" not in result:
            result["farmer"] = ["PASS"]
        if "hands" not in result:
            result["hands"] = []
        if "market" not in result or not isinstance(result["market"], list):
            result["market"] = []
        if self.lag == 0:
            result["market"] = result["market"][:MAX_ORDERS]
            return result
        try:
            step = int(observation.get("step", 0))
            player = int(observation.get("player", 0))
        except (TypeError, ValueError):
            result["market"] = result["market"][:MAX_ORDERS]
            return result
        state = self._player(player, step)
        self._lock_route(state, observation, step)
        sku = state.get("sku")
        if not sku:
            result["market"] = result["market"][:MAX_ORDERS]
            return result
        market, live_qty = _strip_sku(result.get("market") or [], sku)
        shed = _shed_qty(observation, sku)
        if self.lag > 0:
            if live_qty > 0:
                state["delay"].append([step + self.lag, live_qty])
            due = 0
            kept = []
            for due_step, qty in state["delay"]:
                if due_step <= step:
                    due += max(0, int(qty))
                else:
                    kept.append([due_step, qty])
            state["delay"] = kept
            market = _insert_sell(market, sku, min(shed, due))
        else:
            look = step - self.lag
            qty = tape_sku_qty(self.tapes, state.get("plan", 0), look, sku)
            market = _insert_sell(market, sku, min(shed, qty))
        result["market"] = market[:MAX_ORDERS]
        return result


def safe_passthrough(action):
    if isinstance(action, dict):
        result = deepcopy(action)
        market = result.get("market")
        if isinstance(market, list):
            result["market"] = market[:MAX_ORDERS]
        else:
            result["market"] = []
        result.setdefault("farmer", ["PASS"])
        result.setdefault("hands", [])
        return result
    return deepcopy(SAFE_ACTION)


def wrap_inner(inner, session, observation, configuration=None):
    try:
        try:
            action = inner(observation, configuration)
        except TypeError:
            action = inner(observation)
    except Exception:
        return deepcopy(SAFE_ACTION)
    try:
        return session.apply(action, observation)
    except Exception:
        return safe_passthrough(action)
