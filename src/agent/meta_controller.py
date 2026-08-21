"""L4 tournament meta-controller (takeover addition: D-track).

The objective is pairwise win rate, not absolute balance. A bot that farms a
fixed, comfortable score can still LOSE to an opponent that happens to farm
more. So the agent should calibrate risk to the live match state:

  * AHEAD  (lead_frac >= lead_frac_safe)  -> de-risk: execute the proven plan,
    do not gamble the lead. Mode ``safe``.
  * BEHIND (lead_frac <= lag_frac_risk)   -> take measured risk to raise the
    ceiling: expand one more land quadrant if affordable (more tiles => more
    throughput => higher expected score, at the cost of more watering variance).
    Mode ``risk``.
  * MID -> ``neutral``: proven plan unchanged.

The only lever it pulls today is ``buy_land_target`` (the dominant throughput
knob). It is intentionally small and monotonic so the BLUEPRINT double gate can
falsify it cleanly. Gated by the ``meta_control`` flag; never raises.
"""
from src.agent.strategy import L_META_CONTROL, is_enabled, params as strategy_params


def lead_lag_mode(self_money, opp_money, cfg=None):
    """``safe`` / ``neutral`` / ``risk`` from the money lead over the opponent."""
    try:
        self_m = float(self_money)
        opp_m = float(opp_money)
    except (TypeError, ValueError):
        return "neutral"
    denom = max(abs(self_m), abs(opp_m), 1.0)
    lead = (self_m - opp_m) / denom
    cfg = cfg or strategy_params(L_META_CONTROL)
    safe = float(cfg.get("lead_frac_safe", 0.25))
    risk = float(cfg.get("lag_frac_risk", -0.10))
    if lead >= safe:
        return "safe"
    if lead <= risk:
        return "risk"
    return "neutral"


def adjust_plan(plan, self_money, opp_money, cfg=None):
    """Apply the meta-control adjustment and return ``(plan, mode)``.

    No-op unless the ``meta_control`` flag is on. ``safe`` and ``neutral`` return
    the plan unchanged. ``risk`` raises ``buy_land_target`` by one when the plan
    already intends any expansion, otherwise leaves it.
    """
    if not is_enabled(L_META_CONTROL):
        return plan, "neutral"
    mode = lead_lag_mode(self_money, opp_money, cfg)
    if mode != "risk":
        return plan, mode
    new_plan = dict(plan)
    target = int(plan.get("buy_land_target", 1))
    base = int(plan.get("buy_land", 0))
    # Only add risk when we are already in an expansion posture, so we never
    # trigger a late, un-watered land grab from a 1-land baseline.
    if target >= 1:
        new_plan["buy_land_target"] = target + 1
        # Mirror the WHEAT cap bump that _live_land_target implies for the extra
        # quadrant, so the plan's crop mix stays consistent with the new target.
        from src.agent.constants import TILES_PER_QUADRANT
        plant_caps = dict(plan.get("plant_caps", {}))
        plant_caps["WHEAT"] = plant_caps.get("WHEAT", 0) + TILES_PER_QUADRANT
        new_plan["plant_caps"] = plant_caps
    return new_plan, mode
