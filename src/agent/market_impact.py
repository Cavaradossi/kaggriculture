"""L2 market-impact / shared-price coordination (takeover addition: D-track).

The competition is a *shared* market: every SELL we emit and every SELL the
opponent emits lands in the same public ``market['inventory']``, and the price
is a decreasing function of that inventory (lib.prices.price_for). Two agents
that both dump the same product on the same turn destroy each other's price --
mutual price destruction. This layer decides a per-product SELL cadence that
avoids pouring fuel on a glut we did not start.

It consumes ONLY the public shared inventory (``state.market['inventory']``),
which already embeds the opponent's selling. No opponent-interval belief is
required, so it is cheaper and more robust than inferring opponent intent.

Outputs a per-product max-sell-this-turn cap. ``build_market_orders`` tightens
its steady-state cadence to that cap when the layer is enabled. It is a pure,
testable decision function and is gated by the ``market_impact`` flag.
"""
from src.agent.lib.prices import price_for, market_i0
from src.agent.strategy import L_MARKET_IMPACT, is_enabled, params as strategy_params

# Steady-state per-product sell cap (matches market_planner.SELL_CAP_PER_TURN).
DEFAULT_SELL_CAP = 8


def advise(state, plan, cfg=None, liquidate=False, opp_contrib=None):
    """Per-product max units we may SELL this turn.

    Returns ``{product: int}`` for every product in ``plan['sell_products']``.
    The cap is ``DEFAULT_SELL_CAP`` normally, tightened only when the glut in the
    SHARED book is driven by the OPPONENT (``opp_contrib``), not by our own
    harvest we still need to liquidate.

    ``opp_contrib`` is the opponent's share of ``market['inventory']`` per
    product (shared inventory minus our own shed/backpack holdings). When it is
    omitted we fall back to the raw shared inventory so the layer degrades to a
    safe conservative throttle rather than silently disabling itself.

    During end-game liquidation the cap is left at full: unsold goods score
    nothing, so dumping beats holding even into a weak price.
    """
    if not is_enabled(L_MARKET_IMPACT):
        return {}
    if liquidate:
        return {}
    cfg = cfg or strategy_params(L_MARKET_IMPACT)
    throttle_frac = float(cfg.get("inventory_throttle_frac", 0.5))
    glut_cap = max(1, int(cfg.get("glut_sell_cap", 3)))

    inv = (state.market or {}).get("inventory") or {}
    caps = {}
    for p in plan.get("sell_products", []):
        i0 = market_i0(p)
        if not i0:
            caps[p] = DEFAULT_SELL_CAP
            continue
        shared = inv.get(p)
        if not isinstance(shared, (int, float)):
            caps[p] = DEFAULT_SELL_CAP
            continue
        # OPPONENT-GATED: only throttle when the opponent is the one pouring
        # product into the shared book. If the glut is mostly our own harvest
        # we must keep selling to realise reward -- throttling here is pure
        # self-harm (it stranded our own liquidation and regressed the gate).
        opp = None
        if isinstance(opp_contrib, dict):
            opp = opp_contrib.get(p)
        if opp is None:
            opp = shared  # safe fallback: treat the whole book as the signal
        if opp > 0 and (opp / i0) > throttle_frac:
            caps[p] = glut_cap
            continue
        caps[p] = DEFAULT_SELL_CAP
    return caps


def projected_price_after_sell(item, inventory, units):
    """What the quote for ``item`` would be after we add ``units`` to inventory.

    Pure helper used by tests and by future adaptive cadence tuning. Returns the
    integer price at inventory ``inventory + units`` (clamped to the floor).
    """
    base = price_for(item, inventory)
    after = price_for(item, inventory + max(0, int(units)))
    return after if after is not None else base
