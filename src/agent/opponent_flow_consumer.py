"""L3 opponent-flow consumer (takeover addition: D-track).

Supersedes the inline E6 block that previously lived in ``planner_day.py``.
The opponent flow intervals come from ``opponent_tracker.OpponentTracker``
(public-observation inventory conservation). This module turns those intervals
into two decisions:

  1. ``apply_production`` -- shift a few planned tiles from shallow MELON into
     WHEAT when the opponent is a net WHEAT *buyer* (defends our feed/cash
     supply; the original, AB-tested behaviour). Pure and testable.
  2. ``sell_hold_products`` -- when the opponent is a net WHEAT *seller*
     (dumping), hold our own WHEAT sales this turn so we do not compound the
     price crash they are causing. This is the "drive selling" half the
     game-designer review asked for and the original consumer lacked.

Both are gated by the ``e6_consumer`` strategy flag and by the presence of a
usable interval signal. They never raise; on missing data they are no-ops.

The E6 A/B (src/agent/experiments/results/e6_consumer_ab.json) closed as
``production_enabled: false`` with ``no_reward_uplift`` -- so this layer ships
OFF by default and is promoted only after a fresh paired gate passes.
"""
from src.agent.strategy import (
    L_OPPONENT_FLOW_CONSUMER,
    is_enabled as strategy_is_enabled,
    params as strategy_params,
)


def is_enabled():
    """Convenience: is the opponent_flow_consumer strategy layer promoted?"""
    return strategy_is_enabled(L_OPPONENT_FLOW_CONSUMER)


def _signed_midpoint(ledger_value, key):
    """Signed midpoint of an opponent flow interval.

    ``key`` is ``"Q_buy_opp"`` or ``"Q_sell_opp"``. A WHEAT net-buy signal is
    ``buy - sell``; a net-sell signal is ``sell - buy``. Returns 0.0 when the
    interval is absent or malformed.
    """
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


def wheat_net_buy(opp_intervals):
    """Opponent signed WHEAT midpoint: positive = net buyer."""
    lv = (opp_intervals or {}).get("WHEAT")
    return _signed_midpoint(lv, "Q_buy_opp") - _signed_midpoint(lv, "Q_sell_opp")


def wheat_net_sell(opp_intervals):
    """Opponent signed WHEAT midpoint: positive = net seller (dumping)."""
    lv = (opp_intervals or {}).get("WHEAT")
    return _signed_midpoint(lv, "Q_sell_opp") - _signed_midpoint(lv, "Q_buy_opp")


def _confidence_for(confidence, product):
    """Resolve a per-product confidence in [0,1].

    ``confidence`` may be:
      * None            -> 0.0 (missing tracker data is not evidence);
      * a dict          -> looked up by product (missing == 0.0, i.e. act only
                           when a real read exists);
      * an OpponentTracker -> its ``confidence()`` accessor is used.
    """
    if confidence is None:
        # Missing tracker data is not a confident observation. `force=True`
        # remains the explicit offline-test escape hatch.
        return 0.0
    if hasattr(confidence, "confidence"):
        try:
            return float(confidence.confidence().get(product, 0.0))
        except Exception:
            return 0.0
    if isinstance(confidence, dict):
        return float(confidence.get(product, 0.0))
    return 0.0


def apply_production(plan, opp_intervals, cfg=None, force=False, confidence=None):
    """Return a NEW plan with WHEAT/MELON tiles shifted on net-buy pressure.

    Conservative: only moves a small number of tiles, only when the signal
    passes ``wheat_pressure_threshold``, AND only when the opponent read is
    CONFIDENT (``confidence[WHEAT]`` above ``confidence_threshold``). Acting on
    an uninformed bound is exactly what regressed the paired gate, so a weak or
    absent read is a no-op.

    ``force=True`` bypasses the strategy flag and confidence gate for focused
    unit tests. Offline A/B runs override the unified strategy configuration.
    """
    if not (force or strategy_is_enabled(L_OPPONENT_FLOW_CONSUMER)):
        return plan
    if not opp_intervals:
        return plan
    cfg = cfg or strategy_params(L_OPPONENT_FLOW_CONSUMER)
    threshold = float(cfg.get("wheat_pressure_threshold", 12))
    shift = int(cfg.get("wheat_tile_shift", 5))
    conf_thr = float(cfg.get("confidence_threshold", 0.5))
    if shift <= 0:
        return plan
    if not force and _confidence_for(confidence, "WHEAT") < conf_thr:
        return plan
    pressure = wheat_net_buy(opp_intervals)
    if pressure <= threshold:
        return plan
    new_plan = dict(plan)
    plant_caps = dict(plan.get("plant_caps", {}))
    shift = max(0, int(shift))
    plant_caps["WHEAT"] = plant_caps.get("WHEAT", 0) + shift
    plant_caps["MELON"] = max(0, plant_caps.get("MELON", 0) - shift)
    new_plan["plant_caps"] = plant_caps
    return new_plan


def net_sell(opp_intervals, product):
    """Opponent signed net-SELL midpoint for `product` (positive = dumping)."""
    lv = (opp_intervals or {}).get(product)
    return _signed_midpoint(lv, "Q_sell_opp") - _signed_midpoint(lv, "Q_buy_opp")


def sell_hold_products(opp_intervals, cfg=None, force=False, confidence=None):
    """Products whose sales we should HOLD this turn (don't compound a crash).

    Returns a set of product names. Default (no config): hold nothing.

    Reacts to the opponent's net-SELL signal PER PRODUCT -- when they dump a
    crop onto the shared book, our own sales of that crop would only deepen the
    price crash, so we wait and sell later (when the price recovers or at
    end-game liquidation). Covers the price-sensitive sellable crops
    (MELON/STRAWBERRY/TOMATO/CARROT) plus WHEAT, configured via
    ``sell_hold_products`` in params/opponent_flow_consumer.

    Only acts on a CONFIDENT read when not forced; a weak/absent read holds
    nothing. The live market_planner path additionally guards the hold behind a
    price-soft check (state.price_ratio < HOLD_SOFT_FRAC) so we never withhold a
    crop that is still quoting well.
    """
    if not (force or strategy_is_enabled(L_OPPONENT_FLOW_CONSUMER)):
        return set()
    if not opp_intervals:
        return set()
    cfg = cfg or strategy_params(L_OPPONENT_FLOW_CONSUMER)
    threshold = float(cfg.get("wheat_sell_hold_threshold", 12))
    conf_thr = float(cfg.get("confidence_threshold", 0.5))
    products = cfg.get("sell_hold_products") or ["WHEAT"]
    held = set()
    for product in products:
        if product == "FERTILIZER":
            continue  # we never sell fertilizer; nothing to hold
        if not force and _confidence_for(confidence, product) < conf_thr:
            continue
        if net_sell(opp_intervals, product) > threshold:
            held.add(product)
    return held
