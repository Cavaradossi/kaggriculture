"""Opponent flow interval tracker (BLUEPRINT E6 / layer 2).

Maintains per-product buy/sell QUANTITY intervals [low, high] for the opponent
from PUBLIC observation only (money + tile occupancy + market). Interval
tracking, NOT particle belief, NOT unique buy/sell decomposition (BLUEPRINT §5).
At price floor the balance equation becomes the primary bound.
Output is consumed by the ledger shared procurement cost path (score_candidate
opp_intervals) and, online, by planner_day for market-timing hedges.
"""
from src.agent.capability import ENV_VERSION, SOURCE_HASH
from src.agent.lib.prices import price_for, _MARKET, _PRICE_FLOOR, _FIXED_PRICE
from src.agent.consumption import LedgerValue, Provenance, Usage

TRACKED = ["WHEAT", "FERTILIZER"]   # BLUEPRINT §3.6: wheat + fertilizer mandatory
# Uninformed prior width = calibration baseline (tunable; see e6_opp.json).
_PRIOR_WIDTH = {"WHEAT": 2000, "FERTILIZER": 1000}


class OpponentTracker:
    def __init__(self):
        self.intervals = {p: {"buy": [0, _PRIOR_WIDTH[p]],
                              "sell": [0, _PRIOR_WIDTH[p]]} for p in TRACKED}
        self._prev_money = None

    def update(self, opp_farm, market=None):
        """O(1) incremental update from one PUBLIC opponent observation.

        opp_farm: the opponent's public farm dict (observation['farms'][1-p]).
        market: optional public market-inventory dict (observation['market']);
            used to compute the REAL price so the price-floor balance-equation
            branch (BLUEPRINT §5) is live instead of dead.
        Returns self.intervals for convenience.
        """
        money = float(opp_farm.get("money", 0))
        dm = (money - self._prev_money) if self._prev_money is not None else 0.0
        for p in TRACKED:
            if p in _MARKET:
                inv = (market or {}).get(p, _MARKET[p]["I0"]) if market else _MARKET[p]["I0"]
                price = price_for(p, inv) or _PRICE_FLOOR
            else:
                # Fixed-price good (e.g. FERTILIZER): no market inventory, constant
                # unit price. Balance-equation caps use this price directly.
                price = _FIXED_PRICE.get(p, _PRICE_FLOOR)
            buy_cap = max(0.0, -dm) / max(1.0, price)     # money leaving -> possible buy
            sell_cap = max(0.0, dm) / max(1.0, price)      # money arriving -> possible sell
            iv = self.intervals[p]
            # Net flow only bounds |buy-sell|; from money alone we keep the prior
            # upper bound (no false narrowing). The floor branch below is the only
            # valid narrowing from money, via the balance equation (BLUEPRINT §5).
            iv["buy"][1] = max(iv["buy"][1], buy_cap)
            iv["sell"][1] = max(iv["sell"][1], sell_cap)
            if price <= _PRICE_FLOOR:                      # floor -> balance eq primary
                net = abs(dm) / max(1.0, price)
                iv["buy"][1] = min(iv["buy"][1], net)
                iv["sell"][1] = min(iv["sell"][1], net)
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
