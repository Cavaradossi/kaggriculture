"""Opponent flow interval tracker (BLUEPRINT E6 / layer 2).

Maintains per-product buy/sell QUANTITY intervals [low, high] for the opponent
from PUBLIC observation only. Interval tracking, NOT particle belief, NOT unique
buy/sell decomposition (BLUEPRINT §5).

PRIMARY SIGNAL: MARKET INVENTORY CONSERVATION
---------------------------------------------
In the pinned env (kaggriculture.py 1.32.4) market["inventory"] is mutated in
exactly four places, and nowhere else:

    SELL          +1              line 637 (only when price > 1)
    BUY_PRODUCT   -1              line 648
    town shop     -multiplier     line 720
    town center   -center_mult    line 725

market["inventory"] and town["unlocked_shops"] are PUBLIC (snapshotted to every
player, lines 928-933), and town consumption is fully deterministic given the
step index and the unlocked shop set. Therefore the per-product opponent NET
flow is recovered exactly:

    d_inventory[p] = our_net[p] + opp_net[p] - town_consume[p](step)
    =>  opp_net[p] = d_inventory[p] - our_net[p] + town_consume[p](step)

The town term is ADDED BACK: d_inventory already carries it as a debit.
Verified against the real env on 4 seeds x 719 transitions x 2 products with
zero mismatches (tools/calibrate_opp.py reproduces this).

IDENTIFIABILITY LIMIT (why the upper bound is calibrated, not proven)
---------------------------------------------------------------------
A same-turn BUY_PRODUCT+SELL round trip on one product is quoted at the
post-buy inventory (kaggriculture.py:576-578) precisely so it nets EXACTLY zero
money and zero inventory. Such volume is provably invisible to ANY estimator
built on public observation. Consequently:

  * the per-turn directional sums are RIGOROUS LOWER bounds on gross flow
    (offsetting flow inside a turn can only hide volume, never invent it);
  * the upper bound is a CALIBRATED allowance (_ROUNDTRIP_SLACK), not a
    worst case -- a worst-case bound would be shed-capacity per turn, i.e.
    wider than the uninformed prior and therefore useless.

This is exactly why the prereg exit rule asks for coverage >= 0.8 rather than
1.0 (src/agent/experiments/prereg/e6_opp.json).

Output is consumed by the ledger shared procurement cost path and by the live
day planner.  The online consumer is intentionally small: sufficiently strong
observed WHEAT net-buy pressure shifts five planned tiles from melon to wheat.
"""
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.constants import (
    SHOPS, TOWN_CENTER_PRODUCTS, TOWN_CENTER_DEMAND_PER_EVENT,
    TOWN_SHOP_SELL_INTERVAL, TOWN_CENTER_SELL_INTERVAL, TURNS_PER_DAY,
)
from src.agent.lib.prices import price_for, _MARKET, _PRICE_FLOOR
from src.agent.consumption import LedgerValue, Provenance, Usage

# BLUEPRINT §3.6: wheat + fertilizer mandatory. Extended to the price-sensitive
# SELLABLE crops so the L3 sell-hold (market-timing) lever can react to the
# opponent dumping MELON/STRAWBERRY/TOMATO/CARROAT -- not just the glut-proof
# WHEAT. The conservation math in update() is product-agnostic (it only needs a
# market entry + town consumption, both present for every TOWN_CENTER_PRODUCT),
# so adding products here is sufficient; _own_net_supply / town_consume_units /
# price_for already cover them. Prior widths are conservative upper bounds on
# daily flow (wider = more cautious reads); the inventory-conservation signal
# still narrows them live. Re-verify with tools/calibrate_opp.py after edits.
TRACKED = ["WHEAT", "FERTILIZER", "MELON", "STRAWBERRY", "TOMATO", "CARROT"]
# Uninformed prior width = calibration baseline (tunable; see e6_opp.json).
_PRIOR_WIDTH = {"WHEAT": 2000, "FERTILIZER": 1000,
                "MELON": 300, "STRAWBERRY": 200, "TOMATO": 300, "CARROT": 400}
# Calibrated allowance for the unidentifiable round-trip volume described above:
# at most one hidden unit per turn across a full day. Kept deliberately small
# and explicit so the calibration report, not a magic number, justifies it.
_ROUNDTRIP_SLACK = {p: TURNS_PER_DAY for p in TRACKED}


def town_consume_units(product, step, unlocked_shops):
    """Replicate kaggriculture _town_consume (1.32.6, line 715) for ONE product/step.

    Returns the number of units the town removes from market inventory. Pure
    function of PUBLIC data (step + unlocked shop list).

    Getting this wrong silently corrupts the E6 conservation residual: the whole
    signal is `observed inventory delta - town_consume_units - our own flow`, so
    an over-stated town term is indistinguishable from opponent selling. The
    1.32.6 center term is FLAT (1 unit/product/event, once per 24-turn day); the
    1.32.4 day-threshold ramp is gone. `unlocked_shops` is a multiset -- iterate
    it, never dedupe.
    """
    if step is None:
        return 0
    step = int(step)
    units = 0
    if step % TOWN_SHOP_SELL_INTERVAL == 0:
        for shop in (unlocked_shops or []):
            products = SHOPS.get(shop) or []
            if product in products:
                # multiplier = 2 for single-product shops (line 726)
                units += 2 if len(products) == 1 else 1
    if step % TOWN_CENTER_SELL_INTERVAL == 0 and product in TOWN_CENTER_PRODUCTS:
        units += TOWN_CENTER_DEMAND_PER_EVENT
    return units


def _inventory_of(market):
    """Accept the full public market dict OR a bare {product: units} mapping.

    The real observation is {"inventory": {...}, "prices": {...}}; unit tests
    pass the bare mapping. Returning the wrong one silently degrades the signal
    to "always I0", so both shapes are handled explicitly.
    """
    if not isinstance(market, dict):
        return None
    inv = market.get("inventory")
    return inv if isinstance(inv, dict) else market


def _unlocked_shops_of(town):
    if isinstance(town, dict):
        shops = town.get("unlocked_shops")
        return list(shops) if isinstance(shops, (list, tuple)) else []
    if isinstance(town, (list, tuple)):
        return list(town)
    return []


def _own_net_supply(own_orders):
    """Net units WE add to market inventory: SELL adds, BUY_PRODUCT removes.

    Accepts either a market-order list or a whole action dict. MUST be fed the
    POST-sanitize orders: safety_layer._clean_market clamps SELL to the shed
    (INV-005) and truncates to 10 orders, so the planner's raw output is not
    what the env executes.
    """
    if isinstance(own_orders, dict):
        own_orders = own_orders.get("market")
    net = {p: 0 for p in TRACKED}
    for o in (own_orders or []):
        if not isinstance(o, (list, tuple)) or len(o) < 3:
            continue
        op, item = o[0], o[1]
        if item not in net:
            continue
        try:
            n = int(o[2])
        except (TypeError, ValueError):
            continue
        if n <= 0:
            continue
        if op == "SELL":
            net[item] += n
        elif op == "BUY_PRODUCT":
            net[item] -= n
    return net


class OpponentTracker:
    def __init__(self):
        self.intervals = {p: {"buy": [0, _PRIOR_WIDTH[p]],
                              "sell": [0, _PRIOR_WIDTH[p]]} for p in TRACKED}
        self._prev_money = None
        self._prev_inv = None
        # (own_net, unlocked_shops, step) describing the turn just submitted;
        # its inventory effect only becomes visible in the NEXT observation.
        self._pending = None
        self._acc = {p: {"buy": 0, "sell": 0} for p in TRACKED}
        self._conserved = {p: False for p in TRACKED}   # inventory signal live
        self._sell_blind = {p: False for p in TRACKED}  # floor hit -> sells hidden
        # --- Q56 signal-layer fix (BUG2 from Q55): recent-window opponent supply.
        # _acc is season-cumulative (Q55 used this as 'dumping' -> latched on).
        # _recent holds per-game-day net-sell buckets so recent_net_sell(p, W)
        # returns the LAST W game-days' net sell, not the whole game. Additive;
        # _acc is unchanged for existing consumers. See prereg
        # option_consumer_signal_layer_fix_q56.json.
        self._cur_day = None
        self._day_net = {p: 0.0 for p in TRACKED}
        self._recent = {p: [] for p in TRACKED}         # list of (day, net_sell)

    def start_new_window(self):
        """Begin a fresh accumulation window (e.g. a new day) WITHOUT dropping
        the inventory baseline.

        Rebuilding the tracker instead would discard _prev_inv/_pending and
        silently lose the transition that straddles the boundary, under-counting
        exactly one turn of flow per window.
        """
        self._acc = {p: {"buy": 0, "sell": 0} for p in TRACKED}
        self._sell_blind = {p: False for p in TRACKED}
        self.intervals = {p: {"buy": [0, _PRIOR_WIDTH[p]],
                              "sell": [0, _PRIOR_WIDTH[p]]} for p in TRACKED}
        return self.intervals

    def update(self, opp_farm, market=None, own_orders=None, town=None, step=None):
        """O(1) incremental update from one PUBLIC observation.

        opp_farm:    opponent public farm dict (observation['farms'][1-p]).
        market:      public market dict (observation['market']) -- enables the
                     inventory-conservation signal, which is the only source of
                     real narrowing.
        own_orders:  the POST-sanitize market orders we are submitting THIS
                     turn. Buffered and consumed on the next call, because the
                     env applies them between this observation and the next.
        town:        public town dict, used to replicate town consumption.
        step:        interpreter step index of the turn being submitted now
                     (day * TURNS_PER_DAY + hour).

        Returns self.intervals for convenience.
        """
        money = float((opp_farm or {}).get("money", 0) or 0)
        dm = (money - self._prev_money) if self._prev_money is not None else 0.0
        inv = _inventory_of(market)

        # --- Q56: flush per-game-day net-sell buckets on day change ---
        # step is day*TURNS_PER_DAY + hour; bucket opp_net by game-day so
        # recent_net_sell(p, W) sees only the last W days, not the whole game
        # (fixes Q55 BUG2 where 'dumping' latched on from cumulative _acc).
        if step is not None:
            _day = step // TURNS_PER_DAY
            if self._cur_day is None:
                self._cur_day = _day
            elif _day != self._cur_day:
                if _day < self._cur_day:
                    self._recent = {p: [] for p in TRACKED}  # new episode
                for p in TRACKED:
                    if self._day_net[p] != 0.0:
                        self._recent[p].append((self._cur_day, self._day_net[p]))
                        if len(self._recent[p]) > 60:
                            del self._recent[p][:len(self._recent[p]) - 60]
                self._cur_day = _day
                self._day_net = {p: 0.0 for p in TRACKED}

        # --- conservation step: attribute the observed inventory delta ---
        if inv is not None and self._prev_inv is not None and self._pending is not None:
            own_net, shops, prev_step = self._pending
            for p in TRACKED:
                if p not in inv or p not in self._prev_inv:
                    continue
                price = price_for(p, self._prev_inv[p])
                if price is not None and price <= _PRICE_FLOOR:
                    # At the floor a SELL no longer increments inventory
                    # (line 636), so supply becomes invisible. BUY_PRODUCT still
                    # decrements, so the buy side stays exact; only sell degrades.
                    self._sell_blind[p] = True
                try:
                    d_inv = int(inv[p]) - int(self._prev_inv[p])
                except (TypeError, ValueError):
                    continue
                opp_net = (d_inv - own_net.get(p, 0)
                           + town_consume_units(p, prev_step, shops))
                if opp_net > 0:
                    self._acc[p]["sell"] += opp_net
                elif opp_net < 0:
                    self._acc[p]["buy"] += -opp_net
                self._day_net[p] += opp_net          # Q56 recent-window bucket
                self._conserved[p] = True

        # --- publish intervals ---
        for p in TRACKED:
            iv = self.intervals[p]
            if self._conserved[p]:
                slack = _ROUNDTRIP_SLACK[p]
                iv["buy"][0] = self._acc[p]["buy"]
                iv["buy"][1] = self._acc[p]["buy"] + slack
                iv["sell"][0] = self._acc[p]["sell"]
                # Sells hidden at the floor -> fall back to the uninformed upper
                # bound for supply (BLUEPRINT §5 balance-equation primary).
                iv["sell"][1] = (_PRIOR_WIDTH[p] if self._sell_blind[p]
                                 else self._acc[p]["sell"] + slack)
                continue
            # No inventory signal yet: money-only bound. Net flow alone cannot
            # narrow GROSS buy/sell, so this only ever widens up to the prior
            # (clamped, or the width criterion could exceed the baseline).
            if p not in _MARKET:
                continue
            ref = inv[p] if (isinstance(inv, dict) and p in inv) else _MARKET[p]["I0"]
            price = price_for(p, ref) or _PRICE_FLOOR
            buy_cap = max(0.0, -dm) / max(1.0, price)     # money leaving -> possible buy
            sell_cap = max(0.0, dm) / max(1.0, price)     # money arriving -> possible sell
            iv["buy"][1] = min(_PRIOR_WIDTH[p], max(iv["buy"][1], buy_cap))
            iv["sell"][1] = min(_PRIOR_WIDTH[p], max(iv["sell"][1], sell_cap))
            if price <= _PRICE_FLOOR:                     # floor -> balance eq primary
                net = abs(dm) / max(1.0, price)
                iv["buy"][1] = min(iv["buy"][1], net)
                iv["sell"][1] = min(iv["sell"][1], net)

        # --- roll state forward ---
        if inv is not None:
            self._prev_inv = dict(inv)
        self._pending = (_own_net_supply(own_orders),
                         _unlocked_shops_of(town), step)
        self._prev_money = money
        return self.intervals

    def as_ledger_values(self):
        """Wrap as LedgerValue(usage=SCORE) for the shared procurement path."""
        out = {}
        for p in TRACKED:
            iv = self.intervals[p]
            out[p] = LedgerValue(
                value={"Q_buy_opp": tuple(iv["buy"]), "Q_sell_opp": tuple(iv["sell"])},
                provenance=Provenance.LEDGER, usage=Usage.SCORE,
                cap_id="CAP_OPP_FLOW_IDENTIFIABILITY",
                env_version=ENV_VERSION, source_hash=SOURCE_HASH,
            )
        return out

    def recent_net_sell(self, p, window_days=1):
        """Net sell of product `p` over the last `window_days` game-days.

        Q56 signal-layer fix (BUG2): returns a RECENT increment, NOT the
        season-cumulative _acc. Positive => opponent net-sold (dumping-ish);
        negative => opponent net-bought (withholding-ish). The in-progress
        current day lives in `_day_net` (the MOST recent day); `_recent` holds
        completed prior days. So the window is: current day + the last
        (window_days-1) completed days. Returns 0.0 if `p` untracked.
        """
        if p not in self._recent:
            return 0.0
        completed = self._recent[p]  # oldest -> newest
        if window_days == 1:
            completed = []  # current day only
        elif window_days and window_days > 1:
            completed = completed[-(window_days - 1):]  # last (W-1) completed days
        total = sum(net for (_d, net) in completed)
        total += self._day_net.get(p, 0.0)  # current (in-progress) day
        return float(total)

    def confidence(self, direction="buy"):
        """Per-product read confidence in [0, 1] for the live consumer.

        A read is confident only when the inventory-conservation signal is LIVE
        (a real narrowed bound exists, not the money-only prior) AND the
        posterior interval is meaningfully tighter than the uninformed prior
        width. A consumer must not act on an uninformed bound: that is exactly
        the noise that regressed the paired gate. Callers gate L3 on this.
        """
        if direction not in ("buy", "sell"):
            raise ValueError("direction must be 'buy' or 'sell'")
        out = {}
        for p in TRACKED:
            if not self._conserved[p]:
                out[p] = 0.0
                continue
            lo, hi = self.intervals[p][direction]
            width = max(1, hi - lo)
            prior = _PRIOR_WIDTH[p]
            out[p] = max(0.0, min(1.0, 1.0 - width / prior))
        return out
