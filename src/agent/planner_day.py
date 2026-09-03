import os
from src.agent.constants import (
    L1_CROP_CAPS, CROPS, STARTING_MONEY, LAND_PRICES, TILES_PER_QUADRANT,
    HANDS_PER_DAY, TILES_PER_ACTOR, WORKING_CAPITAL, hire_cost,
    _CROP_PLANT_PRIORITY, is_production_day, PRODUCTS, ANIMAL_COST,
    SHED_CAPACITY, SHOPS,
)
from src.agent import budget as budget_mod
from src.agent.ledger.param_grid import build_param_grid
from src.agent.archetypes import FERTILIZER_BOOTSTRAP
from src.agent import e6_consumer  # L3 opponent-flow consumer (takeover D-track)
from src.agent import meta_controller  # L4 tournament meta-control (takeover D-track)
from src.agent import strategy as _strategy  # feature flags (E5-OPTION-002 staged_cap2)
from src.agent.ledger.absorption import daily_absorption, unlocked_instance_count

# Products we liquidate, highest unit value first. Order matters: market orders
# are truncated to MAX_MARKET_ORDERS per turn (INV-002), so the valuable goods
# must be queued ahead of the cheap ones. Every crop we plant is listed --
# leaving MELON/TOMATO out (the old ["WHEAT","CARROT"]) meant the highest-value
# harvest just accumulated in the shed and was never converted to reward.
SELL_PRODUCTS = ["MELON", "TOMATO", "CARROT", "WOOL", "MILK", "EGG",
                 "FERTILIZER", "WHEAT", "STRAWBERRY"]

# Hire pricing now lives in constants.hire_cost (HIRE-FIB-001): the engine puts
# NO cap on hands (``_do_hire`` simply appends, kaggriculture.py:689), so the only
# limit is the fib price, and a fixed-length table silently broke the turn once
# HANDS_PER_DAY passed its length. Cumulative cost: 8->54, 11->232, 14->986.

ANIMAL_CFG_PATH_HINT = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "params", "budget.json"
)

_WINNER_CACHE = None

#: Pinned mirror of the promoted E5 live A/B cap and the online lightweight
#: proxy, used only when the degrade ladder strips candidate re-score before
#: the proxy has run. The detailed E4 mean-field winner is intentionally not
#: authoritative for this live route-cost decision.
FALLBACK_BUY_LAND = 1

def _load_animal_cfg():
    # Delegates to the layer-0 budget loader (single parse + cache).
    return budget_mod.animals()

def _land_winner_buy(allow_rescore=True):
    """E5: how many extra quadrants the ledger search wants (0/1/2).

    ``allow_rescore=False`` is the degrade path: return the warm cache if we
    have one (free), otherwise the pinned fallback. The cache is deliberately
    left unpopulated in that case, so a later healthy turn still runs the real
    search instead of freezing the guess for the rest of the episode.
    """
    global _WINNER_CACHE
    if _WINNER_CACHE is not None:
        return _WINNER_CACHE
    if not allow_rescore:
        return FALLBACK_BUY_LAND
    w = build_param_grid(detailed=False).get("winner")
    _WINNER_CACHE = w["params"].get("buy_land", 0) if w else 0
    return _WINNER_CACHE

def _affordable_land(seed_cost):
    """Max extra quadrants buyable after reserving cash for seeds (start 3000)."""
    money = STARTING_MONEY - seed_cost
    k = 0
    for price in LAND_PRICES:
        if money >= price:
            money -= price
            k += 1
        else:
            break
    return k

def _hire_count(money, reserve=80, already=0):
    """TARGET crew size for today, capped at HANDS_PER_DAY.

    Hands do NOT persist across days (kaggriculture.py:867), so this runs every
    morning. Cost is fib(n); we stop once the next hire would breach the cash
    reserve we keep for land/seeds. PERF-GAP: the old agent skipped this after
    step 0, leaving a solo farmer for the rest of the season.

    `already` is `hires_today` -- the hands bought earlier in this same day.
    The env prices the (n+1)-th hire of the day at fib(n), so a mid-morning
    top-up must start the ladder at index `already`.  HIRE-QUEUE-001: hires are
    now spread over the opening hours (the ten-order market queue cannot carry
    a 14-hire burst), which makes this function a *top-up* query; pricing it
    from fib(0) every call over-promised the remaining hires badly once the
    crew passed ~8 (fib(0..5) sum to 20, fib(8..13) sum to 932).

    The return value is the total crew target INCLUDING `already`, so callers
    can treat it as an idempotent set-point rather than an increment.

    The reserve is deliberately SMALL. A full crew of 8 costs 54 total and
    multiplies the day's throughput by 9 -- it is the cheapest thing on the
    board. A 300 reserve (the previous value) meant that any day opening under
    301 cash ran a solo farmer, which is exactly how the mid-season collapse
    happened: crops went unwatered and half the board turned to WEED.
    """
    k = max(0, int(already))
    spent = 0
    while k < HANDS_PER_DAY:
        c = hire_cost(k)  # cost of the (k+1)-th hire this day
        if money - (spent + c) - reserve < 0:
            break
        spent += c
        k += 1
    return k


def _terminal_sweep_hires(state, params):
    """Day-29 crew target from visible harvest/drop work only."""
    try:
        max_hands = max(0, int(params.get("max_hands", 4)))
    except (TypeError, ValueError):
        max_hands = 4
    if max_hands <= 0:
        return 0
    try:
        tasks_per_hand = max(1, int(params.get("mature_tasks_per_hand", 2)))
    except (TypeError, ValueError):
        tasks_per_hand = 2
    try:
        min_value = max(0.0, float(params.get("min_value_per_hand", 100)))
    except (TypeError, ValueError):
        min_value = 100.0

    mature_tasks = 0
    visible_value = 0.0
    for row in state.farm.get("tiles", []) or []:
        if not isinstance(row, list):
            continue
        for tile in row:
            if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
                continue
            units = max(0, int(tile.get("yield_units", 0) or 0))
            crop = tile.get("crop")
            if units > 0 and crop in CROPS:
                mature_tasks += 1
                visible_value += units * state.price(crop)
    for inv in state.unit_inventories():
        for item, qty in inv.items():
            if item in PRODUCTS:
                try:
                    units = max(0, int(qty or 0))
                except (TypeError, ValueError):
                    units = 0
                visible_value += units * state.price(item)
    if mature_tasks <= 0 and visible_value <= 0:
        return 0
    value_limited = max_hands
    if min_value > 0:
        value_limited = int(visible_value // min_value)
    task_limited = (mature_tasks + tasks_per_hand - 1) // tasks_per_hand
    return max(0, min(max_hands, max(task_limited, 1), value_limited))


SEASON_DAYS = 30        # 720 turns / 24 turns-per-day; valid days are 0..29
LAND_CASH_RESERVE = WORKING_CAPITAL
ANIMAL_MAX_EXTRA_LAND = 1  # live route-cost ablation; independent of ledger winner
# Production crop mix selected by the corrected isolated champion gate.  Keep
# these explicit: they are strategy parameters, not geometry-derived quadrant
# capacities.  One-land totals are 25W/15M/12C/8T/12S.
ONE_LAND_WHEAT_BONUS = 9
ONE_LAND_MELON_CAP = 15
ONE_LAND_STRAWBERRY_CAP = 18
# The tracker remains live, but the decision consumer is opt-in.  The paired
# ablation found no response against the reactive champion and seed-dependent
# gains/losses against the pressure replay, so no empirical threshold is safe
# enough to ship as a production default yet.
def _plant_deadline(crop):
    """Last day on which planting `crop` can still reach a harvest.

    Production must reach the live scheduler's harvest condition by day 28 so
    the regular end-of-day drop can put it in the shed for day-29 liquidation.
    Non-ongoing crops that cannot reach their cap without fertilizer use the
    max-yield age gate; melon reaches its cap early under daily watering.
    """
    spec = CROPS[crop]
    harvest_age = spec["first_yield_day"]
    if not spec.get("ongoing"):
        units = 1
        window_start = (spec["max_yield_day"] + 1) // 2
        harvest_age = spec["max_yield_day"]
        for age in range(window_start, spec["max_yield_day"] + 1):
            units = min(spec["max_yield"], units + 1)
            if units >= spec["max_yield"] and age >= spec["first_yield_day"]:
                harvest_age = age
                break
    return SEASON_DAYS - 2 - harvest_age


def _live_land_target(state, seed_cost, want, bootstrap):
    """How many extra quadrants we should own by now.

    At bootstrap this is the ledger grid's answer, clamped by opening cash
    (test_e5_land pins it at 1). After that it is re-derived from LIVE money
    every morning: land is the single highest-leverage purchase in the game --
    each quadrant is 25 tiles and melon nets ~118/tile/day -- so we keep
    unlocking NE/SW/SE the moment the cash is there, rather than freezing at
    the opening-cash answer of 1 quadrant (50 tiles instead of 100).
    """
    if bootstrap:
        return min(want, _affordable_land(seed_cost))
    owned = max(0, len(list(state.farm.get("unlocked_quadrants", ["NW"]))) - 1)
    money = state.money()
    k = owned
    for price in LAND_PRICES[owned:]:
        if k >= want:
            break
        if money - price < LAND_CASH_RESERVE:
            break
        money -= price
        k += 1
    return k


def _staged_land_target(state, params=None):
    """Paid-land target from the staged day/cash/herd schedule.

    Production json enables ``staged_cap2``, so this *is* the live land
    target. ``strategy.DEFAULTS`` keeps the layer false as the ONLINE
    fail-close skeleton; do not read this docstring as "the path is dead".

    ``first_land_day`` (default 6) is a calendar floor, not the observed
    purchase day. The binding constraint in public games is cash: this
    function requires ``reserve = LAND_CASH_RESERVE + WORKING_CAPITAL``
    (1000) *plus* the first paid-land price (1000), so the second quadrant
    is bought on day 8 when cash finally clears ~2000. Changing
    ``first_land_day`` between 6 and 8 is a documented null alias; do not
    retune that integer as if it moved land. A later card that wants earlier
    land must change the reserve or the early-game cash path.

    Replay counters count total unlocked quadrants, so LAND_2 means the
    first paid land. Returns the total number of paid quadrants to own.
    Cash or herd shortfalls preserve the currently-owned target.
    """
    params = params or _strategy.params(_strategy.L_STAGED_CAP2)
    day = int(state.day)
    money = state.money()
    owned = max(0, len(list(state.farm.get("unlocked_quadrants", ["NW"]))) - 1)
    # Reserve enough to still hire a crew next morning after a land purchase.
    reserve = LAND_CASH_RESERVE + WORKING_CAPITAL
    herd = len(state.animal_structures())
    first_day = int(params.get("first_land_day", 6))
    second_day = int(params.get("second_land_day", 11))
    third_day = int(params.get("third_land_day", 12))
    crops = sum(state.crop_count(crop) for crop in CROPS)
    shops = state.unlocked_shops()
    desired = 0
    if (day >= first_day
            and herd >= int(params.get("first_land_min_herd", 5))):
        desired = 1
    if (day >= second_day
            and herd >= int(params.get("second_land_min_herd", 12))):
        desired = 2
    yarn_ok = (not params.get("third_land_requires_yarn", True)
               or "YARN_STORE" in shops)
    if (day >= third_day and yarn_ok
            and herd >= int(params.get("third_land_min_herd", 14))
            and crops >= int(params.get("third_land_min_crops", 50))):
        desired = 3
    desired = min(desired, int(params.get("max_paid_land", 2)))
    desired = max(owned, desired)
    # Cap by what we can actually afford from the current owned count.
    k = owned
    for price in LAND_PRICES[owned:]:
        if k >= desired:
            break
        if money - price - reserve < 0:
            break
        money -= price
        k += 1
    return k


def _opponent_wheat_pressure(opp_intervals):
    """Signed midpoint pressure: positive means the opponent is a net buyer."""
    if not opp_intervals or "WHEAT" not in opp_intervals:
        return 0.0
    value = opp_intervals["WHEAT"].value
    buy = value.get("Q_buy_opp", (0, 0))
    sell = value.get("Q_sell_opp", (0, 0))
    return (buy[0] + buy[1] - sell[0] - sell[1]) / 2.0


def _opponent_net_sell(opp_intervals, product):
    value = getattr((opp_intervals or {}).get(product), "value", {}) or {}
    try:
        buys = value.get("Q_buy_opp", (0, 0))
        sells = value.get("Q_sell_opp", (0, 0))
        return (float(sells[0]) + float(sells[1])
                - float(buys[0]) - float(buys[1])) / 2.0
    except (TypeError, ValueError, IndexError):
        return 0.0


# --- option_consumer_v3 (P2 opponent-conditioned ADAPTIVE crop-cap push) -----
# v3 raises the crop cap toward the v1 push level ONLY when the opponent is
# actively supplying that crop (exploitable competition) AND the shared market
# can still absorb more supply (not glutted, price not crashing) AND the crop
# can still mature and sell before season end. Otherwise it holds the cap at the
# current standing units (maintain existing crops, start no new cohort). This is
# the opposite of v1's unconditional fixed push: v1 over-produced even against
# weak opponents, which turned the shared-market glut into a +637 cash externality
# for the weak opponent (Q54). v3 conditions expansion on opponent strength, so it
# keeps the +1699 margin vs the strong champion while removing the weak-opponent
# externality. See prereg option_consumer_v3_adaptive_q55.json (algorithm FROZEN).
# --- Q56 signal-layer fix (BUG1 from Q55): price history sampled ONCE per
# game-day, retained across days within an episode, reset across episodes. The
# old version reset on every repeated-day turn (day <= _V3_LAST_DAY) so slope
# was always ~0 and the price-fall guardrail never fired. See prereg
# option_consumer_signal_layer_fix_q56.json.
_V3_PRICE_HIST = {}        # crop -> list of (day, price), one point per game-day
_V3_LAST_RECORDED_DAY = None
Q56_FEATURE_LOG = []       # LOCAL_DEV distillation samples; never consumed ONLINE


def reset_q56_feature_log():
    global Q56_FEATURE_LOG
    Q56_FEATURE_LOG = []


def reset_v3_price_hist():
    """Drop module-level v3/q56 price history. Call on episode boundaries.

    These globals are only written when option_consumer_v3/q56 are ON, but
    they are not keyed by seat. Clearing them on session reset prevents
    in-process eval from leaking slope across episodes.
    """
    global _V3_PRICE_HIST, _V3_LAST_RECORDED_DAY
    _V3_PRICE_HIST = {}
    _V3_LAST_RECORDED_DAY = None


def reset_planner_episode_state():
    reset_q56_feature_log()
    reset_v3_price_hist()


def _v3_record_prices(crops, prices, day):
    """Append ONE price point per game-day to the trailing history.

    `day` is the game-day (state.day == step // TURNS_PER_DAY), constant across
    the 24 turns of a day. We record only when `day` strictly increases, so the
    history holds exactly one sample per game-day (not one per turn). A day
    rollback (day < last recorded) means a new episode started -> reset so one
    episode never leaks its slope into the next.
    """
    global _V3_PRICE_HIST, _V3_LAST_RECORDED_DAY
    new_episode = (_V3_LAST_RECORDED_DAY is not None and day < _V3_LAST_RECORDED_DAY)
    if new_episode:
        _V3_PRICE_HIST = {}  # new episode started
    if _V3_LAST_RECORDED_DAY is None or new_episode or day > _V3_LAST_RECORDED_DAY:
        # first call, a day rollback (new episode), or a strictly-greater day:
        # record exactly one sample for this game-day.
        _V3_LAST_RECORDED_DAY = day
        for c in crops:
            p = prices.get(c) if isinstance(prices, dict) else None
            if p is None:
                continue
            try:
                p = float(p)
            except (TypeError, ValueError):
                continue
            hist = _V3_PRICE_HIST.setdefault(c, [])
            hist.append((day, p))
            if len(hist) > 24:
                del hist[:len(hist) - 24]


def _v3_price_slope(crops, window):
    """Trailing price slope per crop over `window` GAME-DAYS: (now - window_ago)/ref.

    Returns 0.0 when there is not enough history (no false pause on cold start).
    """
    out = {}
    for c in crops:
        hist = _V3_PRICE_HIST.get(c, [])
        if len(hist) < 2:
            out[c] = 0.0
            continue
        cur_day, cur_price = hist[-1]
        ref = None
        for d, p in hist:
            if d <= cur_day - window:
                ref = p
        if ref is None or ref <= 0:
            out[c] = 0.0
        else:
            out[c] = (cur_price - ref) / ref
    return out


def _q56_classify_state(recent_net_sell, price_slope, inv_ratio,
                        opp_dump_threshold, price_fall_frac, inv_glut_frac):
    """Pure 4-state classifier for the opponent-conditioned crop controller.

    Q56 (Phase1): takes already-corrected signals (recent-window opponent net
    sell + game-day price slope + inventory ratio) and returns the four
    independent boolean market features. This is the SAME function used by the
    deterministic micro-scenario harness and (later) by the distilled controller,
    so Phase1 validates exactly what Phase2/Phase3 consume. No action rule here.
    """
    price_falling = price_slope < -price_fall_frac
    return {
        "dump": recent_net_sell >= opp_dump_threshold and price_falling,
        "withhold": recent_net_sell <= 0.0,
        "price_falling": price_falling,
        "glut": inv_ratio > inv_glut_frac,
    }


def _cohort_commitment_allowed(state, crop, opp_intervals, params):
    """Whether one more daily crop cohort can clear before its deadline."""
    if state.day > _plant_deadline(crop):
        return False
    absorption = daily_absorption(crop, state.day, state.unlocked_shops())
    lead = max(1, int(CROPS[crop].get("first_yield_day", 1)))
    clearable = absorption * lead * float(
        params.get("cohort_commitment_absorption_mult", 1.0)
    )
    exposure = int(state.shed().get(crop, 0)) + state.crop_count(crop)
    soft = state.price_ratio(crop) < float(params.get("cohort_price_floor", 0.65))
    dumping = _opponent_net_sell(opp_intervals, crop) >= float(
        params.get("cohort_opponent_dump_threshold", 8)
    )
    return not ((soft or dumping) and exposure >= clearable)


PRODUCTION_STRAWBERRY_CAP = 34


def strawberry_shop_instance_count(unlocked_shops, decision_day=9):
    """Count strawberry-consuming shop INSTANCES in the day-N freeze prefix.

    ``unlocked_shops`` is a multiset: two ICE_CREAM_SHOP rows count as 2.
    Later-day unlocks are ignored by keeping only
    ``unlocked_instance_count(decision_day)`` leading entries.
    """
    n_keep = unlocked_instance_count(int(decision_day))
    prefix = list(unlocked_shops or [])[:n_keep]
    return sum(1 for shop in prefix if "STRAWBERRY" in SHOPS.get(shop, []))


def _apply_demand_conditioned_strawberry(state, plant_caps, reference_cap):
    """Maybe cut the strawberry cap; return (caps, reserved_empty tiles).

    Pure function of observation shops + current day + layer params. No
    module globals. Layer OFF or a control cap of 34 leaves reserved_empty=0.
    """
    if not _strategy.is_enabled(_strategy.L_DEMAND_CONDITIONED_STRAWBERRY):
        return plant_caps, 0
    params = _strategy.params(_strategy.L_DEMAND_CONDITIONED_STRAWBERRY)
    try:
        decision_day = int(params.get("decision_day", 9))
        low_signal_max = int(params.get("low_signal_max", 1))
        low_signal_cap = int(params.get("low_signal_cap", 34))
        high_signal_cap = int(params.get("high_signal_cap", 34))
        reference_cap = int(reference_cap)
    except (TypeError, ValueError):
        return plant_caps, 0
    if int(state.day) < decision_day:
        return plant_caps, 0
    n = strawberry_shop_instance_count(state.unlocked_shops(), decision_day)
    cap = low_signal_cap if n <= low_signal_max else high_signal_cap
    adjusted = dict(plant_caps)
    applied = min(int(adjusted.get("STRAWBERRY", 0)), cap)
    adjusted["STRAWBERRY"] = applied
    reserved = 0
    if n <= low_signal_max:
        reserved = max(0, reference_cap - applied)
    return adjusted, reserved


def _animal_target(day):
    """Conservative hard target pending a conditional fast-ramp policy.

    Top replays reach 13 around day 11, but an unconditional replay-shaped ramp
    regressed the minimum paired reward. Keep the promoted gradual schedule;
    the scheduler's intra-turn commitment still makes this a real hard ceiling.
    """
    day = max(0, int(day))
    return min(13, 5 + day // 2)


def _staged_animal_targets(state, params):
    """Top-1 conditional herd option reconstructed from observable shops."""
    if not params.get("shop_animal_mix", True):
        return None
    day = max(0, int(state.day))
    yarn = "YARN_STORE" in state.unlocked_shops()
    # The opening book starts 1 COW + 4 SHEEP. Targets never ask the scheduler
    # to remove animals; they only determine which species fills new pastures.
    if day < 6:
        return {"COW": min(4, 1 + day // 2), "SHEEP": 4}
    if day == 6:
        return {"COW": 4, "SHEEP": 4}
    if day == 7:
        return {"COW": 4, "SHEEP": 4}
    if day == 8:
        return {"COW": 6, "SHEEP": 4}
    if yarn:
        total = (12 if day < 11 else 14 if day < 12 else
                 int(params.get("yarn_branch_animals", 18)))
        return {"COW": 6, "SHEEP": max(4, total - 6)}
    total = 12 if day < 11 else int(params.get("cow_branch_animals", 14))
    return {"COW": max(8, total - 4), "SHEEP": 4}


def _plant_needs_harvest(tile, day):
    if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
        return False
    crop = tile.get("crop")
    spec = CROPS.get(crop)
    units = int(tile.get("yield_units", 0) or 0)
    if spec is None:
        return units > 0
    if units <= 0:
        return False
    age = day - int(tile.get("planted_day", 0) or 0)
    if age < int(spec.get("first_yield_day", 0)):
        return False
    return spec.get("ongoing") or units >= spec["max_yield"] or age >= spec["max_yield_day"]


def _plant_needs_water(tile, day):
    if not isinstance(tile, dict) or tile.get("kind") != "PLANT":
        return False
    if tile.get("watered_today", False):
        return False
    if int(tile.get("consecutive_unwatered", 0) or 0) >= 1:
        return True
    crop = tile.get("crop")
    spec = CROPS.get(crop)
    if spec is None:
        return False
    age = day - int(tile.get("planted_day", 0) or 0)
    if spec.get("ongoing"):
        return is_production_day(tile, day, spec) and int(
            tile.get("fertilized_until_day", -1) or -1
        ) >= day
    start = (spec["max_yield_day"] + 1) // 2
    return start <= age <= spec["max_yield_day"]


def _maintenance_backlog(state):
    """Approximate same-day work that should outrank new commitments."""
    backlog = 0
    for row in state.farm.get("tiles", []) or []:
        if not isinstance(row, list):
            continue
        for tile in row:
            if _plant_needs_harvest(tile, state.day):
                backlog += 1
            elif _plant_needs_water(tile, state.day):
                backlog += 1
            elif isinstance(tile, dict) and tile.get("kind") in ("COOP", "PASTURE"):
                if tile.get("animal") is None:
                    continue
                if tile.get("yield_units", 0):
                    backlog += 1
                elif not tile.get("fed_today", False):
                    backlog += 1
                elif not tile.get("cared_today", False):
                    backlog += 1
    return backlog


def _maintenance_fallback_active(state, params, hire_count):
    if not params.get("maintenance_fallback", False):
        return False
    if int(state.day) < int(params.get("maintenance_fallback_min_day", 8)):
        return False
    units = max(1, len(state.unit_positions()), int(hire_count) + 1)
    backlog = _maintenance_backlog(state)
    ratio = float(params.get("maintenance_fallback_backlog_ratio", 1.5))
    cash_floor = float(params.get("maintenance_fallback_cash_floor", 1000))
    return backlog > units * ratio or state.money() < cash_floor


def _backlog_crew_target(state, hire_count):
    if not _strategy.is_enabled(_strategy.L_BACKLOG_CREW):
        return hire_count
    params = _strategy.params(_strategy.L_BACKLOG_CREW)
    try:
        min_day = int(params.get("min_day", 5))
    except (TypeError, ValueError):
        min_day = 5
    try:
        max_day = int(params.get("max_day", 24))
    except (TypeError, ValueError):
        max_day = 24
    day = int(state.day)
    if day < min_day or day > max_day:
        return hire_count
    try:
        trigger_ratio = max(0.0, float(params.get("trigger_ratio", 1.25)))
    except (TypeError, ValueError):
        trigger_ratio = 1.25
    try:
        tasks_per_actor = max(1, int(params.get("tasks_per_actor", 2)))
    except (TypeError, ValueError):
        tasks_per_actor = 2
    try:
        max_hands = max(0, min(HANDS_PER_DAY, int(params.get("max_hands", HANDS_PER_DAY))))
    except (TypeError, ValueError):
        max_hands = HANDS_PER_DAY
    current_actors = max(1, int(hire_count) + 1)
    backlog = _maintenance_backlog(state)
    if backlog <= current_actors * trigger_ratio:
        return hire_count
    needed_actors = (backlog + tasks_per_actor - 1) // tasks_per_actor
    return max(int(hire_count), min(max_hands, max(0, needed_actors - 1)))


def _capital_payback_animal_target(state, target):
    """Late-season capex guard: preserve maintenance, stop new animal buys."""
    if not _strategy.is_enabled(_strategy.L_CAPITAL_PAYBACK):
        return target
    params = _strategy.params(_strategy.L_CAPITAL_PAYBACK)
    try:
        cutoff = int(params.get("animal_cutoff_day", 18))
    except (TypeError, ValueError):
        cutoff = 18
    if int(state.day) < cutoff:
        return target
    placed = sum(1 for (_x, _y, tile) in state.animal_structures()
                 if tile.get("animal"))
    return min(int(target), max(0, placed))


def _apply_day_cash_dp(state, buy_land_target, animal_target):
    """1-day cash feasibility: hold expansion when overnight feed+reserve exceeds cash."""
    if not _strategy.is_enabled(_strategy.L_DAY_CASH_DP):
        return buy_land_target, animal_target, False
    params = _strategy.params(_strategy.L_DAY_CASH_DP)
    try:
        reserve = max(0, int(params.get("min_reserve", 400)))
    except (TypeError, ValueError):
        reserve = 400
    hungry = 0
    placed = 0
    for (_x, _y, tile) in state.animal_structures():
        if tile.get("animal"):
            placed += 1
            if not tile.get("fed_today", False):
                hungry += 1
    wheat_px = float(state.price("WHEAT") or 1.0)
    need = hungry * wheat_px + reserve
    if float(state.money()) >= need:
        return buy_land_target, animal_target, False
    owned = max(0, len(list(state.farm.get("unlocked_quadrants", ["NW"]))) - 1)
    return min(int(buy_land_target), owned), min(int(animal_target), placed), True


_ANIMAL_PRODUCTS = {"GOOSE": "EGG", "COW": "MILK", "SHEEP": "WOOL"}
_ANIMAL_FIRST_YIELD = {"GOOSE": 4, "COW": 8, "SHEEP": 6}
_ANIMAL_INTERVAL = {"GOOSE": 1, "COW": 2, "SHEEP": 3}


def _remaining_new_animal_revenue(state, species, params):
    product = _ANIMAL_PRODUCTS.get(species)
    if product not in PRODUCTS:
        return 0.0
    try:
        sellable_until = int(params.get("sellable_until_day", 28))
    except (TypeError, ValueError):
        sellable_until = 28
    first = _ANIMAL_FIRST_YIELD.get(species, 99)
    interval = max(1, _ANIMAL_INTERVAL.get(species, 1))
    first_day = int(state.day) + first
    if first_day > sellable_until:
        return 0.0
    events = 1 + max(0, (sellable_until - first_day) // interval)
    return float(events * max(1, state.price(product)))


def _animal_roi_guard_targets(state, animal_targets, animal_target):
    if not _strategy.is_enabled(_strategy.L_ANIMAL_ROI_GUARD):
        return animal_targets, animal_target
    params = _strategy.params(_strategy.L_ANIMAL_ROI_GUARD)
    try:
        min_roi = max(0.0, float(params.get("min_roi", 1.0)))
    except (TypeError, ValueError):
        min_roi = 1.0
    placed = {}
    for _x, _y, tile in state.animal_structures():
        species = tile.get("animal")
        if species:
            placed[species] = placed.get(species, 0) + 1
    if animal_targets:
        guarded = {}
        for species, wanted in animal_targets.items():
            current = int(placed.get(species, 0))
            revenue = _remaining_new_animal_revenue(state, species, params)
            cost = float(ANIMAL_COST.get(species, 1 << 30))
            if revenue < cost * min_roi:
                guarded[species] = min(int(wanted), current)
            else:
                guarded[species] = int(wanted)
        return guarded, sum(guarded.values())
    primary = "GOOSE"
    revenue = _remaining_new_animal_revenue(state, primary, params)
    cost = float(ANIMAL_COST.get(primary, 1 << 30))
    if revenue < cost * min_roi:
        placed_total = sum(placed.values())
        return animal_targets, min(int(animal_target), placed_total)
    return animal_targets, animal_target


def _apply_market_commitment_guard(state, plant_caps):
    if not _strategy.is_enabled(_strategy.L_MARKET_COMMITMENT_GUARD):
        return plant_caps, False
    params = _strategy.params(_strategy.L_MARKET_COMMITMENT_GUARD)
    try:
        price_floor = max(0.0, float(params.get("price_floor", 0.65)))
    except (TypeError, ValueError):
        price_floor = 0.65
    products = params.get("products", ["MELON", "STRAWBERRY"])
    if not isinstance(products, list):
        products = ["MELON", "STRAWBERRY"]
    guarded = dict(plant_caps)
    changed = False
    for crop in products:
        if crop not in CROPS or crop not in guarded:
            continue
        if state.price_ratio(crop) < price_floor:
            frozen = state.crop_count(crop)
            if guarded[crop] > frozen:
                guarded[crop] = frozen
                changed = True
    return guarded, changed


def _visible_opponent_crop_supply(state, crop, lookahead_days):
    total = 0
    spec = CROPS.get(crop)
    if spec is None:
        return 0
    for farm in state.opponent_farms():
        tiles = farm.get("tiles", [])
        if not isinstance(tiles, list):
            continue
        for row in tiles:
            if not isinstance(row, list):
                continue
            for tile in row:
                if not (isinstance(tile, dict)
                        and tile.get("kind") == "PLANT"
                        and tile.get("crop") == crop):
                    continue
                age = int(state.day) - int(tile.get("planted_day", 0) or 0)
                if age + int(lookahead_days) >= int(spec.get("first_yield_day", 0)):
                    total += max(0, int(tile.get("yield_units", 0) or 0))
    return total


def _distance_to_shed(x, y):
    return min(abs(x - sx) + abs(y - sy) for sx, sy in state_shed_access())


def state_shed_access():
    return ((4, 3), (3, 4), (5, 4), (4, 5))


def _visible_reachable_crop_units(farms, crop, day, window_turns):
    total = 0
    spec = CROPS.get(crop)
    if spec is None:
        return 0
    for farm in farms:
        tiles = farm.get("tiles", [])
        if not isinstance(tiles, list):
            continue
        for y, row in enumerate(tiles):
            if not isinstance(row, list):
                continue
            for x, tile in enumerate(row):
                if not (isinstance(tile, dict)
                        and tile.get("kind") == "PLANT"
                        and tile.get("crop") == crop):
                    continue
                units = max(0, int(tile.get("yield_units", 0) or 0))
                if units <= 0:
                    continue
                age = int(day) - int(tile.get("planted_day", 0) or 0)
                if age < int(spec.get("first_yield_day", 0)):
                    continue
                # HARVEST + route to shed access + DROP. SELL can occur on the
                # next observation, matching the Q40 top-tier coverage audit.
                if 1 + _distance_to_shed(x, y) + 1 <= int(window_turns):
                    total += units
    return total


def _self_executable_crop_units(state, crop, window_turns):
    shed_units = max(0, int(state.shed().get(crop, 0) or 0))
    reachable = _visible_reachable_crop_units(
        [state.farm], crop, state.day, window_turns
    )
    return shed_units + reachable


def _apply_supply_aware_macro(state, plant_caps):
    if not _strategy.is_enabled(_strategy.L_SUPPLY_AWARE_MACRO):
        return plant_caps, False
    params = _strategy.params(_strategy.L_SUPPLY_AWARE_MACRO)
    product = params.get("product", "MELON")
    if product not in CROPS:
        return plant_caps, False
    try:
        min_day = int(params.get("min_day", 9))
        max_day = int(params.get("max_day", 11))
        lookahead = max(0, int(params.get("lookahead_days", 1)))
        threshold = max(1, int(params.get("supply_threshold", 24)))
        healthy = float(params.get("healthy_price_ratio", 0.70))
    except (TypeError, ValueError):
        return plant_caps, False
    day = int(state.day)
    if day < min_day or day > max_day:
        return plant_caps, False
    if state.price_ratio(product) < healthy:
        return plant_caps, False
    if _visible_opponent_crop_supply(state, product, lookahead) < threshold:
        return plant_caps, False
    guarded = dict(plant_caps)
    guarded[product] = min(int(guarded.get(product, 0)), state.crop_count(product))
    return guarded, True


def _pressure_exec_macro_state(state):
    if not _strategy.is_enabled(_strategy.L_PRESSURE_EXEC_MACRO):
        return None
    params = _strategy.params(_strategy.L_PRESSURE_EXEC_MACRO)
    product = params.get("product", "MELON")
    if product not in CROPS:
        return None
    try:
        min_day = int(params.get("min_day", 9))
        max_day = int(params.get("max_day", 11))
        window = max(1, int(params.get("window_turns", 24)))
        opp_threshold = max(1, int(params.get("opponent_reachable_threshold", 24)))
        self_threshold = max(1, int(params.get("self_executable_threshold", 1)))
        healthy = float(params.get("healthy_price_ratio", 0.70))
    except (TypeError, ValueError):
        return None
    day = int(state.day)
    opponent_reachable = _visible_reachable_crop_units(
        state.opponent_farms(), product, day, window
    )
    self_executable = _self_executable_crop_units(state, product, window)
    triggered = (
        min_day <= day <= max_day
        and state.price_ratio(product) >= healthy
        and opponent_reachable >= opp_threshold
        and self_executable >= self_threshold
    )
    return {
        "product": product,
        "triggered": triggered,
        "window_turns": window,
        "opponent_reachable": opponent_reachable,
        "self_executable": self_executable,
        "sell_cap": max(1, int(params.get("sell_cap", 48))),
    }


def _paid_land_count(state):
    return max(0, len(list(state.farm.get("unlocked_quadrants", ["NW"]))) - 1)


def _option_consumer_state(state, buy_land_target, hire_count, plant_caps):
    if not _strategy.is_enabled(_strategy.L_OPTION_CONSUMER):
        return None
    params = _strategy.params(_strategy.L_OPTION_CONSUMER)
    try:
        min_day = int(params.get("min_day", 9))
        max_day = int(params.get("max_day", 18))
        min_cash_after_land = float(params.get("min_cash_after_land", 900))
        min_herd = int(params.get("min_herd", 8))
        min_crop_units = int(params.get("min_crop_units", 32))
        max_paid_land = max(0, min(3, int(params.get("max_paid_land", 2))))
        target_hands = max(0, min(HANDS_PER_DAY, int(params.get("target_hands", 12))))
    except (TypeError, ValueError):
        return None
    day = int(state.day)
    paid_land = _paid_land_count(state)
    herd = len(state.animal_structures())
    crop_units = sum(state.crop_count(crop) for crop in CROPS)
    shed_used = sum(max(0, int(state.shed().get(product, 0) or 0))
                    for product in PRODUCTS)
    next_land_price = LAND_PRICES[paid_land] if paid_land < len(LAND_PRICES) else None
    land_feasible = (
        next_land_price is not None
        and paid_land < max_paid_land
        and state.money() >= next_land_price + min_cash_after_land
    )
    production_feasible = (
        crop_units >= min_crop_units
        and shed_used <= 80
        and herd >= min_herd
        and day <= max_day
    )
    triggered = (
        min_day <= day <= max_day
        and production_feasible
        and (land_feasible or paid_land >= max_paid_land)
    )
    target_land = max(int(buy_land_target), min(max_paid_land, paid_land + 1))
    if not land_feasible:
        target_land = max(int(buy_land_target), paid_land)
    return {
        "triggered": triggered,
        "day": day,
        "paid_land": paid_land,
        "target_paid_land": target_land,
        "target_hands": target_hands,
        "cash_after_next_land": (
            state.money() - next_land_price if next_land_price is not None else state.money()
        ),
        "herd": herd,
        "crop_units": crop_units,
        "shed_used": shed_used,
        "land_feasible": land_feasible,
        "production_feasible": production_feasible,
        "base_hire_count": int(hire_count),
        "base_plant_caps": dict(plant_caps),
    }


def _apply_option_consumer(state, buy_land_target, hire_count, plant_caps):
    option_state = _option_consumer_state(
        state, buy_land_target, hire_count, plant_caps
    )
    if not option_state or not option_state["triggered"]:
        return buy_land_target, hire_count, plant_caps, option_state
    params = _strategy.params(_strategy.L_OPTION_CONSUMER)
    adjusted = dict(plant_caps)
    for crop, key in (
        ("WHEAT", "target_wheat"),
        ("STRAWBERRY", "target_strawberry"),
        ("CARROT", "target_carrot"),
        ("TOMATO", "target_tomato"),
    ):
        try:
            adjusted[crop] = max(0, int(params.get(key, adjusted.get(crop, 0))))
        except (TypeError, ValueError):
            pass
    try:
        melon_target = max(0, int(params.get("target_melon", adjusted.get("MELON", 0))))
        adjusted["MELON"] = min(int(adjusted.get("MELON", 0)), melon_target)
    except (TypeError, ValueError):
        pass
    return (
        max(int(buy_land_target), int(option_state["target_paid_land"])),
        max(int(hire_count), int(option_state["target_hands"])),
        adjusted,
        option_state,
    )


# --- option_consumer_v2 (P2 repair lane) ------------------------------------
# v1 applies a fixed crop-cap push (WHEAT 50->56, STRAWBERRY 34->40, CARROT
# 4->8, +16 tiles) on days 9-18. On seat/matchup-driven cases this over-commits
# the daily action budget and the downstream scheduler shifts the high-value
# COW line toward SHEEP, costing reward (observed -14355 paired margin on
# top_tier_cow_sheep_profile seed 31 candidate_first; the IDENTICAL trigger-day
# state WINS on candidate_second, so the failure is seat/matchup instability,
# not a fixable plan-time state -- see docs/RESEARCH.md). v2 applies the SAME
# push only when a joint-risk predicate proves the four invariants the user
# named -- maintenance, cash reserve, shed headroom, end-game liquidability --
# plus a cow-line capital reservation all hold. Otherwise it returns the inputs
# UNCHANGED (the `maintain` null transform), byte-identical to v1-OFF. This is
# the single allowed repair; if it still fails the paired gate the lane is
# archived and enters cooldown (no promotion to production).
def _projected_cow_floor(state):
    """Conservative high-value COW-line floor the push must not crowd."""
    return max(8, _animal_target(state.day))


def _option_consumer_v2_state(state, buy_land_target, hire_count, plant_caps):
    if not _strategy.is_enabled(_strategy.L_OPTION_CONSUMER_V2):
        return None
    params = _strategy.params(_strategy.L_OPTION_CONSUMER_V2)
    try:
        min_day = int(params.get("min_day", 9))
        max_day = int(params.get("max_day", 18))
        min_cash_after_land = float(params.get("min_cash_after_land", 900))
        min_herd = int(params.get("min_herd", 8))
        min_crop_units = int(params.get("min_crop_units", 32))
        max_paid_land = max(0, min(3, int(params.get("max_paid_land", 2))))
        target_hands = max(0, min(HANDS_PER_DAY, int(params.get("target_hands", 12))))
        liquidation_headroom = max(0, int(params.get("shed_liquidation_headroom", 10)))
        min_liquidation_days = max(0, int(params.get("min_liquidation_days", 8)))
        cow_capital_reserve_mult = float(params.get("cow_capital_reserve_mult", 1.0))
        crop_push_headroom = max(0, int(params.get("crop_push_headroom", 16)))
    except (TypeError, ValueError):
        return None
    day = int(state.day)
    paid_land = _paid_land_count(state)
    herd = len(state.animal_structures())
    crop_units = sum(state.crop_count(crop) for crop in CROPS)
    shed_used = sum(max(0, int(state.shed().get(product, 0) or 0))
                    for product in PRODUCTS)
    next_land_price = LAND_PRICES[paid_land] if paid_land < len(LAND_PRICES) else None
    land_feasible = (
        next_land_price is not None
        and paid_land < max_paid_land
        and state.money() >= next_land_price + min_cash_after_land
    )
    production_feasible = (
        crop_units >= min_crop_units
        and shed_used <= 80
        and herd >= min_herd
        and day <= max_day
    )
    triggered = (
        min_day <= day <= max_day
        and production_feasible
        and (land_feasible or paid_land >= max_paid_land)
    )
    target_land = max(int(buy_land_target), min(max_paid_land, paid_land + 1))
    if not land_feasible:
        target_land = max(int(buy_land_target), paid_land)
    # Apply the same push as v1 to compute the candidate caps.
    pushed = dict(plant_caps)
    for crop, key in (
        ("WHEAT", "target_wheat"),
        ("STRAWBERRY", "target_strawberry"),
        ("CARROT", "target_carrot"),
        ("TOMATO", "target_tomato"),
    ):
        try:
            pushed[crop] = max(0, int(params.get(key, pushed.get(crop, 0))))
        except (TypeError, ValueError):
            pass
    try:
        melon_target = max(0, int(params.get("target_melon", pushed.get("MELON", 0))))
        pushed["MELON"] = min(int(pushed.get("MELON", 0)), melon_target)
    except (TypeError, ValueError):
        pass
    # --- joint-risk predicate (the repair) ---
    # (1) maintenance: the push only ever raises hire_count/land, never reduces
    #     them, so maintenance stays feasible by construction.
    maintenance_ok = True
    # (2) cash reserve after the implied land buy.
    cash_after_land = (state.money() - next_land_price
                       if next_land_price is not None else state.money())
    cash_reserve_ok = cash_after_land >= WORKING_CAPITAL
    # (3) shed headroom: projected extra harvest from the push must fit with
    #     liquidation headroom to spare.
    extra_harvest = sum(
        max(0, int(pushed.get(c, 0)) - int(plant_caps.get(c, 0)))
        * CROPS.get(c, {}).get("max_yield", 0)
        for c in CROPS
    )
    shed_ok = shed_used + extra_harvest <= SHED_CAPACITY - liquidation_headroom
    # (4) end-game liquidability: enough days remain to sell the larger book.
    remaining_days = SEASON_DAYS - day
    liquidation_ok = remaining_days >= min_liquidation_days
    # (5) cow-line capital reservation: keep enough cash to also fund the
    #     high-value COW line after the push (seed + land cost included).
    cow_floor = _projected_cow_floor(state)
    cow_capital_reserve = cow_floor * ANIMAL_COST.get("COW", 400) * cow_capital_reserve_mult
    extra_seed_cost = sum(
        max(0, int(pushed.get(c, 0)) - int(plant_caps.get(c, 0)))
        * CROPS.get(c, {}).get("seed", 0)
        for c in CROPS
    )
    cash_after_push = cash_after_land - extra_seed_cost
    cow_reserve_ok = cash_after_push >= WORKING_CAPITAL + cow_capital_reserve
    # (5b) crop-push headroom: never push beyond the safe baseline plus a
    #      reservation for the animal economy's share of the action budget.
    base_crop = sum(int(plant_caps.get(c, 0)) for c in CROPS)
    pushed_crop = sum(int(pushed.get(c, 0)) for c in CROPS)
    crop_ceiling = base_crop + crop_push_headroom
    cow_mix_ok = pushed_crop <= crop_ceiling
    joint_risk_ok = (
        maintenance_ok and cash_reserve_ok and shed_ok
        and liquidation_ok and cow_reserve_ok and cow_mix_ok
    )
    reasons = []
    if not cash_reserve_ok:
        reasons.append("cash_reserve")
    if not shed_ok:
        reasons.append("shed_headroom")
    if not liquidation_ok:
        reasons.append("liquidation")
    if not cow_reserve_ok:
        reasons.append("cow_capital")
    if not cow_mix_ok:
        reasons.append("crop_headroom")
    return {
        "triggered": triggered,
        "joint_risk_ok": joint_risk_ok,
        "fallback_reason": None if joint_risk_ok else ",".join(reasons),
        "day": day,
        "paid_land": paid_land,
        "target_paid_land": target_land,
        "target_hands": target_hands,
        "cash_after_land": cash_after_land,
        "cash_after_push": cash_after_push,
        "shed_used": shed_used,
        "extra_harvest": extra_harvest,
        "cow_floor": cow_floor,
        "pushed_crop_caps": dict(pushed),
        "base_crop_caps": dict(plant_caps),
    }


def _apply_option_consumer_v2(state, buy_land_target, hire_count, plant_caps):
    option_state = _option_consumer_v2_state(
        state, buy_land_target, hire_count, plant_caps
    )
    if (not option_state or not option_state["triggered"]
            or not option_state["joint_risk_ok"]):
        # Null transform: identical to v1-OFF / maintain. No behavior change.
        return buy_land_target, hire_count, plant_caps, option_state
    pushed = option_state["pushed_crop_caps"]
    return (
        max(int(buy_land_target), int(option_state["target_paid_land"])),
        max(int(hire_count), int(option_state["target_hands"])),
        pushed,
        option_state,
    )


# --- option_consumer_v3 (P2 opponent-conditioned ADAPTIVE crop-cap push) -----
# Reuses v1's land/hands push (when triggered) but replaces the fixed crop caps
# with dynamic, opponent-conditioned caps. The algorithm is FROZEN (prereg Q55):
# expand toward v1 caps only when the opponent is actively supplying that crop
# (exploitable competition) AND the shared market can absorb more AND the crop
# can still mature; otherwise hold at current standing units (maintain existing).
def _option_consumer_v3_state(state, buy_land_target, hire_count, plant_caps,
                              opp_intervals=None, market=None, opp_recent_net=None):
    if not _strategy.is_enabled(_strategy.L_OPTION_CONSUMER_V3):
        return None
    params = _strategy.params(_strategy.L_OPTION_CONSUMER_V3)
    try:
        min_day = int(params.get("min_day", 9))
        max_day = int(params.get("max_day", 18))
        min_cash_after_land = float(params.get("min_cash_after_land", 900))
        min_herd = int(params.get("min_herd", 8))
        min_crop_units = int(params.get("min_crop_units", 32))
        max_paid_land = max(0, min(3, int(params.get("max_paid_land", 2))))
        target_hands = max(0, min(HANDS_PER_DAY, int(params.get("target_hands", 10))))
        opp_dump_threshold = float(params.get("opp_dump_threshold", 6))
        inv_glut_frac = float(params.get("inv_glut_frac", 1.5))
        price_fall_frac = float(params.get("price_fall_frac", 0.05))
        min_mature_days = int(params.get("min_mature_days", 6))
        price_slope_window = int(params.get("price_slope_window", 6))
    except (TypeError, ValueError):
        return None
    day = int(state.day)
    paid_land = _paid_land_count(state)
    herd = len(state.animal_structures())
    crop_units = sum(state.crop_count(crop) for crop in CROPS)
    shed_used = sum(max(0, int(state.shed().get(product, 0) or 0))
                    for product in PRODUCTS)
    next_land_price = LAND_PRICES[paid_land] if paid_land < len(LAND_PRICES) else None
    land_feasible = (
        next_land_price is not None
        and paid_land < max_paid_land
        and state.money() >= next_land_price + min_cash_after_land
    )
    production_feasible = (
        crop_units >= min_crop_units
        and shed_used <= 80
        and herd >= min_herd
        and day <= max_day
    )
    triggered = (
        min_day <= day <= max_day
        and production_feasible
        and (land_feasible or paid_land >= max_paid_land)
    )
    crops = ["WHEAT", "STRAWBERRY", "MELON", "CARROT", "TOMATO"]
    # --- signals ---
    mkt = market if isinstance(market, dict) else {}
    prices = mkt.get("prices") if isinstance(mkt.get("prices"), dict) else {}
    inv = mkt.get("inventory") if isinstance(mkt.get("inventory"), dict) else {}
    _v3_record_prices(crops, prices, day)
    slope = _v3_price_slope(crops, price_slope_window)
    # Q56 BUG2: prefer near-window net sell. Cumulative _acc / ledger intervals
    # remain available for other consumers via _opponent_net_sell.
    if isinstance(opp_recent_net, dict) and opp_recent_net:
        opp_pressure = {c: float(opp_recent_net.get(c, 0.0) or 0.0) for c in crops}
    else:
        opp_pressure = {c: _opponent_net_sell(opp_intervals, c) for c in crops}
    I0 = 10000.0
    inv_ratio = {}
    for c in crops:
        try:
            iv = float(inv.get(c, I0))
        except (TypeError, ValueError):
            iv = I0
        inv_ratio[c] = iv / I0
    base_cap = {
        "WHEAT": int(params.get("base_wheat", 50)),
        "STRAWBERRY": int(params.get("base_strawberry", 34)),
        "MELON": int(params.get("base_melon", 15)),
        "CARROT": int(params.get("base_carrot", 8)),
        "TOMATO": int(params.get("base_tomato", 0)),
    }
    v1_cap = {
        "WHEAT": int(params.get("v1_wheat", 56)),
        "STRAWBERRY": int(params.get("v1_strawberry", 40)),
        "MELON": int(params.get("v1_melon", 10)),
        "CARROT": int(params.get("v1_carrot", 8)),
        "TOMATO": int(params.get("v1_tomato", 0)),
    }
    adjusted = dict(plant_caps)
    maturity_ok = (max_day - day) >= min_mature_days
    cap_decision = {}
    for c in crops:
        dumping = opp_pressure[c] >= opp_dump_threshold
        glutted = inv_ratio[c] > inv_glut_frac
        falling = slope.get(c, 0.0) < -price_fall_frac
        if dumping and (not glutted) and (not falling) and maturity_ok:
            cap = v1_cap[c]                 # EXPAND: exploit active opponent competition
            decision = "expand"
        elif (not dumping) or glutted or falling:
            cap = state.crop_count(c)      # PAUSE new cohort: maintain existing crops
            decision = "pause_maintain"
        else:
            cap = base_cap[c]               # NEUTRAL: production baseline
            decision = "neutral"
        cap = max(0, min(int(cap), v1_cap[c]))   # liquidation guard (mirror v2)
        adjusted[c] = cap
        cap_decision[c] = decision
    target_land = max(int(buy_land_target), min(max_paid_land, paid_land + 1))
    if not land_feasible:
        target_land = max(int(buy_land_target), paid_land)
    return {
        "triggered": triggered,
        "day": day,
        "adjusted_crop_caps": dict(adjusted),
        "cap_decision": cap_decision,
        "opp_pressure": opp_pressure,
        "inv_ratio": inv_ratio,
        "price_slope": slope,
        "maturity_ok": maturity_ok,
        "target_paid_land": target_land,
        "target_hands": target_hands,
        "base_crop_caps": dict(base_cap),
        "v1_crop_caps": dict(v1_cap),
        "land_feasible": land_feasible,
        "production_feasible": production_feasible,
    }


def _apply_option_consumer_v3(state, buy_land_target, hire_count, plant_caps,
                              opp_intervals=None, market=None, opp_recent_net=None):
    option_state = _option_consumer_v3_state(
        state, buy_land_target, hire_count, plant_caps,
        opp_intervals=opp_intervals, market=market,
        opp_recent_net=opp_recent_net)
    if not option_state or not option_state["triggered"]:
        # Null transform: identical to v1-OFF / maintain. No behavior change.
        return buy_land_target, hire_count, plant_caps, option_state
    adjusted = option_state["adjusted_crop_caps"]
    return (
        max(int(buy_land_target), int(option_state["target_paid_land"])),
        max(int(hire_count), int(option_state["target_hands"])),
        adjusted,
        option_state,
    )


def _q56_arm_caps(arm, state, params):
    """Map a Q56 crop arm onto plant caps. Crop-only; no land/hands push."""
    base = {
        "WHEAT": int(params.get("base_wheat", 50)),
        "STRAWBERRY": int(params.get("base_strawberry", 34)),
        "MELON": int(params.get("base_melon", 15)),
        "CARROT": int(params.get("base_carrot", 8)),
        "TOMATO": int(params.get("base_tomato", 0)),
    }
    v1 = {
        "WHEAT": int(params.get("v1_wheat", 56)),
        "STRAWBERRY": int(params.get("v1_strawberry", 40)),
        "MELON": int(params.get("v1_melon", 10)),
        "CARROT": int(params.get("v1_carrot", 8)),
        "TOMATO": int(params.get("v1_tomato", 0)),
    }
    if arm == "pause":
        return {c: int(state.crop_count(c)) for c in base}
    if arm == "v1_push":
        return dict(v1)
    return dict(base)


def _q56_feature_key(flags):
    return "%d%d%d%d%d" % (
        int(bool(flags.get("dump"))),
        int(bool(flags.get("withhold"))),
        int(bool(flags.get("price_falling"))),
        int(bool(flags.get("glut"))),
        int(bool(flags.get("maturity_ok"))),
    )


def _apply_option_consumer_q56(state, plant_caps, opp_recent_net=None, market=None):
    """Default-OFF distilled/search crop-cap consumer. Null transform when OFF."""
    if not _strategy.is_enabled(_strategy.L_OPTION_CONSUMER_Q56):
        return plant_caps, None
    params = _strategy.params(_strategy.L_OPTION_CONSUMER_Q56)
    try:
        min_day = int(params.get("min_day", 9))
        max_day = int(params.get("max_day", 18))
        arm = str(params.get("arm", "base") or "base")
        primary = str(params.get("primary_crop", "MELON") or "MELON")
        opp_dump_threshold = float(params.get("opp_dump_threshold", 6))
        inv_glut_frac = float(params.get("inv_glut_frac", 1.5))
        price_fall_frac = float(params.get("price_fall_frac", 0.05))
        min_mature_days = int(params.get("min_mature_days", 6))
        price_slope_window = int(params.get("price_slope_window", 6))
    except (TypeError, ValueError):
        return plant_caps, None
    day = int(state.day)
    if day < min_day or day > max_day:
        return plant_caps, None
    crops = ["WHEAT", "STRAWBERRY", "MELON", "CARROT", "TOMATO"]
    mkt = market if isinstance(market, dict) else {}
    prices = mkt.get("prices") if isinstance(mkt.get("prices"), dict) else {}
    inv = mkt.get("inventory") if isinstance(mkt.get("inventory"), dict) else {}
    _v3_record_prices(crops, prices, day)
    slope = _v3_price_slope(crops, price_slope_window)
    rns = 0.0
    if isinstance(opp_recent_net, dict):
        try:
            rns = float(opp_recent_net.get(primary, 0.0) or 0.0)
        except (TypeError, ValueError):
            rns = 0.0
    I0 = 10000.0
    try:
        inv_ratio = float(inv.get(primary, I0) or I0) / I0
    except (TypeError, ValueError):
        inv_ratio = 1.0
    crop_slope = float(slope.get(primary, 0.0) or 0.0)
    maturity_ok = (max_day - day) >= min_mature_days
    flags = _q56_classify_state(
        rns, crop_slope, inv_ratio, opp_dump_threshold, price_fall_frac, inv_glut_frac)
    flags["maturity_ok"] = bool(maturity_ok)
    key = _q56_feature_key(flags)
    chosen = arm
    table = params.get("distilled_table") or {}
    if arm == "distilled":
        chosen = str(table.get(key, "base") or "base")
        if chosen not in ("pause", "base", "v1_push"):
            chosen = "base"
    adjusted = dict(plant_caps)
    adjusted.update(_q56_arm_caps(chosen, state, params))
    rec = {
        "triggered": True,
        "day": day,
        "arm": arm,
        "chosen_arm": chosen,
        "feature_key": key,
        "flags": flags,
        "recent_net_sell": rns,
        "price_slope": crop_slope,
        "inv_ratio": inv_ratio,
        "primary_crop": primary,
        "adjusted_crop_caps": dict(adjusted),
    }
    try:
        from src.agent.contracts import RunMode, get_run_mode
        if get_run_mode() != RunMode.ONLINE:
            Q56_FEATURE_LOG.append(dict(rec))
    except Exception:
        pass
    return adjusted, rec


def _herd_feed_oracle_state(state, plant_caps):
    if not _strategy.is_enabled(_strategy.L_HERD_FEED_ORACLE):
        return None
    params = _strategy.params(_strategy.L_HERD_FEED_ORACLE)
    try:
        min_day = int(params.get("min_day", 10))
        max_day = int(params.get("max_day", 24))
        min_herd = int(params.get("min_herd", 10))
        feed_days = max(1, int(params.get("feed_days", 3)))
        wheat_tiles_per_feed = max(0, int(params.get("wheat_tiles_per_feed_unit", 1)))
        min_wheat_cap = max(0, int(params.get("min_wheat_cap", 50)))
    except (TypeError, ValueError):
        return None
    day = int(state.day)
    herd = sum(1 for (_x, _y, tile) in state.animal_structures()
               if tile.get("animal"))
    wheat_visible = (
        int(state.shed().get("WHEAT", 0) or 0)
        + int(state.seeds().get("WHEAT", 0) or 0)
        + int(state.crop_count("WHEAT"))
    )
    required = herd * feed_days
    shortage = max(0, required - wheat_visible)
    triggered = (
        min_day <= day <= max_day
        and herd >= min_herd
        and shortage > 0
    )
    return {
        "triggered": triggered,
        "day": day,
        "herd": herd,
        "feed_days": feed_days,
        "wheat_visible": wheat_visible,
        "required_wheat": required,
        "wheat_shortage": shortage,
        "min_wheat_cap": min_wheat_cap,
        "wheat_tiles_per_feed_unit": wheat_tiles_per_feed,
        "base_plant_caps": dict(plant_caps),
    }


def _apply_herd_feed_oracle(state, plant_caps, plant_priority, seed_priority):
    oracle_state = _herd_feed_oracle_state(state, plant_caps)
    if not oracle_state or not oracle_state["triggered"]:
        return plant_caps, plant_priority, seed_priority, oracle_state
    params = _strategy.params(_strategy.L_HERD_FEED_ORACLE)
    adjusted = dict(plant_caps)
    wheat_needed_cap = (
        state.crop_count("WHEAT")
        + oracle_state["wheat_shortage"] * oracle_state["wheat_tiles_per_feed_unit"]
    )
    adjusted["WHEAT"] = max(
        int(adjusted.get("WHEAT", 0)),
        int(oracle_state["min_wheat_cap"]),
        int(wheat_needed_cap),
    )
    freeze = params.get("freeze_crops", ["STRAWBERRY", "MELON", "CARROT", "TOMATO"])
    if not isinstance(freeze, list):
        freeze = ["STRAWBERRY", "MELON", "CARROT", "TOMATO"]
    for crop in freeze:
        if crop in CROPS and crop in adjusted:
            adjusted[crop] = min(int(adjusted.get(crop, 0)), state.crop_count(crop))

    def wheat_first(priority):
        ordered = [crop for crop in list(priority) if crop != "WHEAT"]
        return ["WHEAT"] + ordered

    return (
        adjusted,
        wheat_first(plant_priority),
        wheat_first(seed_priority),
        oracle_state,
    )


def _resource_oracle_state(state, buy_land_target, hire_count, plant_caps):
    """Legacy Q48 static coarse-posture consumer. Rejected and default OFF.

    When the ``resource_oracle`` layer is enabled, this overrides the crop caps,
    land target and (pre-terminal) crew target with the posture serialized by
    tools/resource_oracle.py. When the layer is disabled it is a
    pure no-op: it returns ``None`` and the caller passes the inputs through
    unchanged, so production stays byte-identical to the staged_cap2 baseline.
    """
    if not _strategy.is_enabled(_strategy.L_RESOURCE_ORACLE):
        return None
    params = _strategy.params(_strategy.L_RESOURCE_ORACLE)
    try:
        posture_land = int(params.get("buy_land", buy_land_target))
        posture_hands = int(params.get("hands", hire_count))
        posture_crops = dict(params.get("crops", {}) or {})
    except (TypeError, ValueError):
        return None
    posture_land = max(0, min(3, posture_land))
    posture_hands = max(0, posture_hands)
    return {
        "enabled": True,
        "buy_land": posture_land,
        "hands": posture_hands,
        "crops": posture_crops,
        "day": int(state.day),
    }


def _apply_resource_oracle(state, buy_land_target, hire_count, plant_caps,
                           plant_priority, seed_priority):
    oracle_state = _resource_oracle_state(state, buy_land_target, hire_count, plant_caps)
    if not oracle_state or not oracle_state.get("enabled"):
        return (buy_land_target, hire_count, plant_caps,
                plant_priority, seed_priority, oracle_state)
    adjusted = dict(plant_caps)
    for crop, cap in oracle_state["crops"].items():
        if crop in CROPS:
            adjusted[crop] = max(0, int(cap))
    new_land = oracle_state["buy_land"]
    # Preserve the terminal-day hire logic (terminal_sweep / terminal_crew): do
    # not override crew on the last day.
    new_hands = hire_count
    if int(state.day) < SEASON_DAYS - 1:
        new_hands = oracle_state["hands"]
    return (new_land, new_hands, adjusted, plant_priority, seed_priority, oracle_state)


def _phase_name(day):
    day = int(day)
    if day < 5:
        return "opening"
    if day < 12:
        return "expansion"
    if day < 27:
        return "production"
    return "liquidation"


def decide(state, allow_rescore=True, opp_intervals=None, opp_money=None, market=None,
           opp_recent_net=None, opp_confidence=None):
    bootstrap = (state.step == 0)
    acfg = _load_animal_cfg()
    bootstrap_animals = bool(acfg.get("enable")) and (
        acfg.get("archetype") == FERTILIZER_BOOTSTRAP["name"]
    )
    seed_cost = sum(CROPS[c]["seed"] * n for c, n in L1_CROP_CAPS.items())
    want = _land_winner_buy(allow_rescore=allow_rescore)
    # Joint cash constraint: cannot buy land we can't afford after seeds.
    # Always defined; for the staged path the actual purchase is driven by
    # `buy_land_target` in market_planner, so this only matters at bootstrap.
    buy_land = min(want, _affordable_land(seed_cost)) if bootstrap else 0
    # E5-OPTION-002: when the staged_cap2 flag is ON, derive the land target
    # from the day/cash schedule instead of the frozen ledger `want`. The
    # proven cap1 path (flag OFF) is left byte-for-byte unchanged.
    staged = _strategy.is_enabled(_strategy.L_STAGED_CAP2)
    staged_params = _strategy.params(_strategy.L_STAGED_CAP2)
    if staged:
        buy_land_target = _staged_land_target(state, staged_params)
    else:
        # Progressive land target: recomputed every turn as money grows, so we
        # keep buying NE/SW/SE the moment we can afford them (not just on step 0).
        buy_land_target = _live_land_target(state, seed_cost, want, bootstrap)
    if bootstrap_animals and not staged:
        # Current router/maintenance capacity cannot monetize more than one
        # extra quadrant.  Paired local ablation (seeds 0..2) gave cap-1
        # 17.9k..25.3k versus cap-2 13.1k..18.3k.  Keep this empirical guard
        # separate from the ledger winner until route costs enter that oracle.
        # E5-OPTION-002 (staged_cap2 ON) deliberately lifts the clamp: the
        # staged bundle's whole point is the 2nd/3rd land expansion, and the
        # router already walks every unlocked tile, so the cap1 regression is not
        # a foregone conclusion once the land-aware caps + strawberry cohort
        # come along. The win-rate gate is the judge; cap1 (flag OFF) is
        # unchanged because `not staged` keeps the clamp in force here.
        buy_land_target = min(buy_land_target, ANIMAL_MAX_EXTRA_LAND)
    plant_caps = dict(L1_CROP_CAPS)
    # Use the isolated-gate crop cluster rather than filling a new quadrant
    # with WHEAT. NOTE: caps are built
    # from buy_land_TARGET (the persistent total we aim to own), NOT the
    # per-turn `buy_land` buy count -- the latter is 0 on every non-bootstrap
    # turn, and zeroing the caps there would silently kill the diversified
    # crops (STRAWBERRY/MELON/TOMATO) for the whole season. PERF-GAP.
    plant_caps["WHEAT"] = (
        plant_caps.get("WHEAT", 0) + buy_land_target * ONE_LAND_WHEAT_BONUS
    )
    extra = max(0, buy_land_target - 1)   # 0 on 1-land, grows on 2+ lands
    # MELON is held below the former 26-tile glut while STRAWBERRY receives a
    # material allocation. This intermediate mix retains CARROT/TOMATO rather
    # than copying the extreme top-cluster replay mix verbatim.
    plant_caps["MELON"] = ONE_LAND_MELON_CAP
    plant_caps["CARROT"] = plant_caps.get("CARROT", 0) + buy_land_target * 4 + extra * 4
    plant_caps["TOMATO"] = 8 + extra * 2
    plant_caps["STRAWBERRY"] = ONE_LAND_STRAWBERRY_CAP
    if staged:
        unlocked = len(state.farm.get("unlocked_quadrants", ["NW"]))
        second_day = int(staged_params.get("second_land_day", 10))
        # Production pins all three strawberry keys at 34; the 6/12/18
        # values were an E5 cohort ramp that is not in effect. Fallback
        # must match PARAM_DEFAULTS so a missing json key cannot revive it.
        if unlocked < 3:
            plant_caps["STRAWBERRY"] = int(
                staged_params.get("strawberry_pre_cap", 34)
            )
        elif state.day <= second_day:
            plant_caps["STRAWBERRY"] = int(
                staged_params.get("strawberry_open_cap", 34)
            )
        else:
            plant_caps["STRAWBERRY"] = int(
                staged_params.get("strawberry_full_cap", 34)
            )
        if (staged_params.get("cohort_control", False)
                and not _cohort_commitment_allowed(
                    state, "STRAWBERRY", opp_intervals, staged_params)):
            # Freeze exposure at what is already committed. Existing crops are
            # still maintained and sold; only the next cohort is rejected.
            plant_caps["STRAWBERRY"] = state.crop_count("STRAWBERRY")
        if buy_land_target >= 1:
            plant_caps["WHEAT"] = int(staged_params.get("wheat_full_cap", 40))
            plant_caps["CARROT"] = 4
            plant_caps["TOMATO"] = 0
            if state.day <= 10:
                plant_caps["MELON"] = int(
                    staged_params.get("melon_early_cap", 20)
                )
            else:
                # Top-1 liquidates the opening melon cohort around day 11 and
                # does not recommit scarce expansion cash to another long cycle.
                plant_caps["MELON"] = state.crop_count("MELON")
    # Plant priority is land-aware (see constants._CROP_PLANT_PRIORITY for the
    # rationale). Both paths bring STRAWBERRY forward so early capacity is not
    # swallowed by MELON/WHEAT before the diversified seeds are planted.
    if buy_land_target > 1:
        plant_priority = ["STRAWBERRY", "WHEAT", "MELON", "CARROT", "TOMATO"]
        seed_priority = ["STRAWBERRY", "WHEAT", "MELON", "CARROT", "TOMATO"]
    else:
        # The scheduler deliberately preserves this promoted cap1 order. Keep
        # the published plan truthful even though cap1 does not consume the
        # override, so a future refactor cannot silently move STRAWBERRY ahead
        # of WHEAT and repeat the measured ~20% regression.
        plant_priority = list(_CROP_PLANT_PRIORITY)
        # Purchasing and planting solve different constraints. Preserve the
        # promoted one-land cash allocation instead of letting a second WHEAT
        # tranche consume all diversified-crop seed cash.
        seed_priority = ["MELON", "STRAWBERRY", "CARROT", "TOMATO", "WHEAT"]
    # L3 opponent-flow consumer (takeover D-track). Delegated to e6_consumer,
    # which shifts WHEAT/MELON tiles when the public conservation tracker says
    # the opponent is a net WHEAT buyer. Gated by the ``e6_consumer`` strategy
    # flag in params/strategy.json (pinned by the experiment-decision contract).
    # The layer promotes only after the BLUEPRINT double gate passes.
    # Past a crop's planting deadline the seed can never mature -- zero the cap
    # so neither the seed buyer nor the scheduler wastes cash/actions on it.
    for crop in list(plant_caps):
        if crop in CROPS and state.day > _plant_deadline(crop):
            plant_caps[crop] = 0
    if bootstrap_animals:
        # Top replay skeleton grows the crew by one per day after the four-hand
        # opening.  This avoids spending the day-1 liquidity needed to preserve
        # the five-animal loop, while converging to full throughput later.
        hire_count = min(HANDS_PER_DAY, max(1, state.day))
        if staged and state.day >= int(staged_params.get("second_land_day", 10)):
            hire_count = max(
                hire_count, int(staged_params.get("expansion_hands", 12))
            )
    else:
        # Set-point, not an increment: pass the hands already bought today so
        # the Fibonacci ladder is priced from the right index (HIRE-QUEUE-001).
        hire_count = _hire_count(state.money(), already=state.hires_today())
    hire_count = _backlog_crew_target(state, hire_count)
    if state.day >= SEASON_DAYS - 1:
        # No new production starts on day 29, but cheap hands may still pay for
        # themselves by completing HARVEST -> route -> DROP -> SELL chains.
        # This is an isolated experiment: production keeps the historical zero
        # unless a terminal layer passes the strict gate.
        if _strategy.is_enabled(_strategy.L_TERMINAL_SWEEP):
            hire_count = _terminal_sweep_hires(
                state, _strategy.params(_strategy.L_TERMINAL_SWEEP)
            )
        elif _strategy.is_enabled(_strategy.L_TERMINAL_CREW):
            hire_count = max(0, int(_strategy.params(
                _strategy.L_TERMINAL_CREW).get("hands", 4)))
        else:
            hire_count = 0
    maintenance_fallback = bool(
        staged and _maintenance_fallback_active(state, staged_params, hire_count)
    )
    if maintenance_fallback:
        owned = max(0, len(list(state.farm.get("unlocked_quadrants", ["NW"]))) - 1)
        buy_land_target = min(buy_land_target, owned)
        for crop in ("STRAWBERRY", "MELON", "CARROT", "TOMATO"):
            plant_caps[crop] = min(int(plant_caps.get(crop, 0)), state.crop_count(crop))
    buy_land_target, hire_count, plant_caps, option_consumer_state = (
        _apply_option_consumer(state, buy_land_target, hire_count, plant_caps)
    )
    buy_land_target, hire_count, plant_caps, option_consumer_v2_state = (
        _apply_option_consumer_v2(state, buy_land_target, hire_count, plant_caps)
    )
    buy_land_target, hire_count, plant_caps, option_consumer_v3_state = (
        _apply_option_consumer_v3(
            state, buy_land_target, hire_count, plant_caps,
            opp_intervals=opp_intervals, market=market,
            opp_recent_net=opp_recent_net)
    )
    plant_caps, option_consumer_q56_state = _apply_option_consumer_q56(
        state, plant_caps, opp_recent_net=opp_recent_net, market=market)
    plant_caps, plant_priority, seed_priority, herd_feed_oracle_state = (
        _apply_herd_feed_oracle(
            state, plant_caps, plant_priority, seed_priority
        )
    )
    # P2/P3 resource-oracle lane (default OFF). Pure no-op unless the
    # ``resource_oracle`` layer is enabled; see _apply_resource_oracle.
    (buy_land_target, hire_count, plant_caps, plant_priority, seed_priority,
     resource_oracle_state) = _apply_resource_oracle(
        state, buy_land_target, hire_count, plant_caps,
        plant_priority, seed_priority,
    )
    for crop in list(plant_caps):
        if crop in CROPS and state.day > _plant_deadline(crop):
            plant_caps[crop] = 0
    animal_mix = dict(FERTILIZER_BOOTSTRAP["animals"]) if bootstrap_animals else {}
    primary_species = acfg.get("species") or next(iter(animal_mix), "GOOSE")
    # Animal expansion target. The frozen opening plants exactly five animals
    # and the legacy planner never requested more, so throughput was hard-capped
    # at the day-0 herd (all 26 submission replays sit at 5 animals). Top replay
    # templates grow the herd to ~13 by mid-game: more animals => more fertilizer
    # => more plantable tiles => higher throughput. Expand toward a day-indexed
    # target; the scheduler only builds a new pasture (and market_planner only
    # buys the animal) when cash + a free tile allow.
    animal_targets = (_staged_animal_targets(state, staged_params)
                      if staged and bool(acfg.get("enable", False)) else None)
    animal_target = (sum(animal_targets.values()) if animal_targets else
                     _animal_target(state.day) if bool(acfg.get("enable", False)) else 5)
    animal_targets, animal_target = _animal_roi_guard_targets(
        state, animal_targets, animal_target
    )
    animal_target = _capital_payback_animal_target(state, animal_target)
    buy_land_target, animal_target, day_cash_hold = _apply_day_cash_dp(
        state, buy_land_target, animal_target
    )
    plant_caps, market_commitment_guarded = _apply_market_commitment_guard(
        state, plant_caps
    )
    plant_caps, supply_aware_macro_triggered = _apply_supply_aware_macro(
        state, plant_caps
    )
    pressure_exec_macro = _pressure_exec_macro_state(state)
    if pressure_exec_macro and pressure_exec_macro["triggered"]:
        crop = pressure_exec_macro["product"]
        plant_caps = dict(plant_caps)
        plant_caps[crop] = min(int(plant_caps.get(crop, 0)), state.crop_count(crop))
    strawberry_reference = int(
        staged_params.get("strawberry_full_cap", PRODUCTION_STRAWBERRY_CAP)
        if staged else PRODUCTION_STRAWBERRY_CAP
    )
    plant_caps, reserved_empty = _apply_demand_conditioned_strawberry(
        state, plant_caps, strawberry_reference
    )
    plan = {
        "plant_caps": plant_caps,
        "plant_priority": plant_priority,
        "seed_priority": seed_priority,
        # Hard ceiling on simultaneously planted tiles, sized by the crew that
        # has to water them. Land and seed caps say what we MAY plant; this
        # says what we can actually keep alive.
        "max_planted": TILES_PER_ACTOR * (1 + hire_count),
        "reserved_empty": int(reserved_empty),
        "sell_products": list(SELL_PRODUCTS),
        "buy_land": buy_land,
        "buy_land_target": buy_land_target,
        "staged_cap2": staged,
        "spatial_cluster": bool(
            _strategy.is_enabled(_strategy.L_SPATIAL_CLUSTER)
            or (staged and staged_params.get("spatial_cluster", False))
        ),
        "plant_quadrants": {
            "STRAWBERRY": ["SW", "NE", "NW"],
            "MELON": ["NW", "NE", "SW"],
            "CARROT": ["NE", "NW", "SW"],
            "TOMATO": ["NE", "SW", "NW"],
            "WHEAT": ["NW", "NE", "SW"],
        },
        "cohort_control": bool(staged and staged_params.get("cohort_control", False)),
        "cohort_sell_absorption_mult": float(
            staged_params.get("cohort_sell_absorption_mult", 1.0)
        ),
        "cohort_opponent_dump_threshold": float(
            staged_params.get("cohort_opponent_dump_threshold", 8)
        ),
        "cohort_price_floor": float(
            staged_params.get("cohort_price_floor", 0.65)
        ),
        "hire_count": hire_count,
        "bootstrap_day0": bootstrap,
        "enable_animals": bool(acfg.get("enable", False)),
        "animal_species": primary_species,
        "animal_target": animal_target,
        "animal_targets": animal_targets,
        "feed_pickup_batch": (int(staged_params.get("feed_pickup_batch", 2))
                              if staged else None),
        "animal_mix": animal_mix,
        "opening_book": (
            FERTILIZER_BOOTSTRAP["opening_book"]
            if bootstrap_animals and _strategy.is_enabled(_strategy.L_OPENING_BOOK)
            else None
        ),
        "opening_book_max_step": int(
            _strategy.params(_strategy.L_OPENING_BOOK).get("max_step", 49)
        ),
        "shared_pickup_budget": _strategy.is_enabled(
            _strategy.L_SHARED_PICKUP_BUDGET
        ),
        "maintenance_fallback": maintenance_fallback,
        "deadline_sched": _strategy.is_enabled(_strategy.L_DEADLINE_SCHED),
        "mission_stick": _strategy.is_enabled(_strategy.L_MISSION_STICK),
        "day_cash_dp": _strategy.is_enabled(_strategy.L_DAY_CASH_DP),
        "day_cash_hold": day_cash_hold,
        "supply_interval": _strategy.is_enabled(_strategy.L_SUPPLY_INTERVAL),
        "opp_recent_net": dict(opp_recent_net) if isinstance(opp_recent_net, dict) else {},
        "market_priority": _strategy.is_enabled(_strategy.L_MARKET_PRIORITY),
        "opponent_supply_pressure": _strategy.is_enabled(
            _strategy.L_OPPONENT_SUPPLY_PRESSURE
        ),
        "market_commitment_guard": _strategy.is_enabled(
            _strategy.L_MARKET_COMMITMENT_GUARD
        ),
        "market_commitment_guarded": market_commitment_guarded,
        "supply_aware_macro": _strategy.is_enabled(
            _strategy.L_SUPPLY_AWARE_MACRO
        ),
        "supply_aware_macro_triggered": supply_aware_macro_triggered,
        "pressure_exec_macro": _strategy.is_enabled(
            _strategy.L_PRESSURE_EXEC_MACRO
        ),
        "pressure_exec_macro_state": pressure_exec_macro,
        "backlog_crew": _strategy.is_enabled(_strategy.L_BACKLOG_CREW),
        "option_consumer": _strategy.is_enabled(_strategy.L_OPTION_CONSUMER),
        "option_consumer_state": option_consumer_state,
        "option_consumer_v2": _strategy.is_enabled(_strategy.L_OPTION_CONSUMER_V2),
        "option_consumer_v2_state": option_consumer_v2_state,
        "option_consumer_v3": _strategy.is_enabled(_strategy.L_OPTION_CONSUMER_V3),
        "option_consumer_v3_state": option_consumer_v3_state,
        "option_consumer_q56": _strategy.is_enabled(_strategy.L_OPTION_CONSUMER_Q56),
        "option_consumer_q56_state": option_consumer_q56_state,
        "herd_feed_oracle": _strategy.is_enabled(_strategy.L_HERD_FEED_ORACLE),
        "herd_feed_oracle_state": herd_feed_oracle_state,
        "capital_payback": _strategy.is_enabled(_strategy.L_CAPITAL_PAYBACK),
        "animal_roi_guard": _strategy.is_enabled(_strategy.L_ANIMAL_ROI_GUARD),
    }
    if _strategy.is_enabled(_strategy.L_PHASE_POLICY):
        phase_cfg = _strategy.params(_strategy.L_PHASE_POLICY)
        plan["phase_policy"] = True
        plan["phase_sell_slots"] = {
            "opening": int(phase_cfg.get("opening_sell_slots", 1)),
            "expansion": int(phase_cfg.get("expansion_sell_slots", 2)),
            "production": int(phase_cfg.get("production_sell_slots", 4)),
            "liquidation": int(phase_cfg.get("liquidation_sell_slots", 10)),
        }
        plan["phase_sell_cap"] = {
            "opening": int(phase_cfg.get("opening_sell_cap", 4)),
            "expansion": int(phase_cfg.get("expansion_sell_cap", 8)),
            "production": int(phase_cfg.get("production_sell_cap", 12)),
            "liquidation": int(phase_cfg.get("liquidation_sell_cap", 999)),
        }
    if staged and _strategy.is_enabled(_strategy.L_MACRO_MIX):
        macro = _strategy.params(_strategy.L_MACRO_MIX)
        phase = _phase_name(state.day)
        plan["macro_mix"] = True
        plan["macro_phase"] = phase
        if buy_land_target > 1:
            ordered = list(macro.get("phase_priority") or [])
            if ordered:
                plan["plant_priority"] = ordered
            ordered = list(macro.get("phase_seed_priority") or [])
            if ordered:
                plan["seed_priority"] = ordered
            if phase == "expansion":
                plant_caps["MELON"] = min(
                    int(plant_caps.get("MELON", 0)),
                    int(macro.get("expansion_melon_cap", 12)),
                )
            elif phase == "production":
                plant_caps["MELON"] = min(
                    int(plant_caps.get("MELON", 0)),
                    int(macro.get("production_melon_cap", 8)),
                )
            plan["plant_caps"] = plant_caps
    # P5 (post-P4, EXPERIMENT_HISTORY 16.19.10): the 3 graph-mined divergences are REAL
    # (state-controlled re-mine 6/6 persist), but the cause is day-level planner
    # resource allocation, not turn-scheduler task rank. So these corrections are
    # planner-authored flags consumed by scheduler_turn.py -- the DEFAULT (layer
    # OFF) leaves `plan` untouched, so behaviour is byte-identical to production.
    if _strategy.is_enabled(_strategy.L_PLANNER_BEHAVIOR):
        pb = _strategy.params(_strategy.L_PLANNER_BEHAVIOR)
        herd_n = len(state.animal_structures())
        # Axis 1 -- early tend existing animals: signal the scheduler to route
        # idle/available units to uncared animals (CARE) at highest priority.
        # CRITICAL coupling (found via P5 diagnostic): the scheduler's branch order
        # is fed -> care, so an UNFED animal only ever gets a FEED task, and FEED
        # only fires if a unit / the shed has WHEAT. Without wheat procurement
        # the animal stays unfed and no CARE task is ever generated -- which is
        # exactly why P0's care-rank tweak was a no-op. So enabling route_animal_care
        # ALSO forces the wheat top-up (Axis 2's signal) so animals get fed -> cared.
        if bool(pb.get("route_animal_care", False)):
            # P8 conditional gate: default mode="day" keeps the legacy fixed-day
            # window (zero-regression vs production). The conditional modes fire
            # care-routing + the coupled wheat topup ONLY when there is real
            # upkeep backlog to clear (uncared animals), mirroring the P7 Axis-3
            # conditional rule. This is the fragile-seed guard the P6/P7 Gate-B
            # failures demanded: on seeds/states where forcing early care backfires
            # (no backlog to clear) the gate is a no-op -> production-identical.
            care_mode = pb.get("route_animal_care_mode", "day")
            day_ok = state.day <= int(pb.get("route_animal_care_day", 3))
            care_fire = False
            if care_mode == "day":
                care_fire = day_ok
            elif care_mode in ("uncared", "uncared_herd") and day_ok:
                _animals = list(state.animal_structures())
                _uncared = sum(
                    1 for (_x, _y, _t) in _animals
                    if not _t.get("cared_today", False))
                if _uncared > 0:
                    if care_mode == "uncared":
                        care_fire = True
                    else:  # uncared_herd: also require a meaningful herd
                        care_fire = len(_animals) >= int(
                            pb.get("route_animal_care_herd_min", 8))
            if care_fire:
                plan["route_animal_care"] = True
                plan["early_wheat_topup"] = True
        # Axis 2 -- early WHEAT procurement: raise WHEAT in seed/plant priority
        # so the opening allocates to wheat alongside the cash crops.
        if (bool(pb.get("early_wheat_priority", False))
                and state.day <= int(pb.get("early_wheat_day", 3))):
            for _prio in ("plant_priority", "seed_priority"):
                if "WHEAT" in plan[_prio]:
                    plan[_prio].remove("WHEAT")
                    plan[_prio].insert(0, "WHEAT")
            plan["early_wheat_topup"] = True
        # Axis 3 -- large-herd midgame CONDITIONAL rule (P7, EXPERIMENT_HISTORY 16.19.13):
        # P6 Gate-B proved the OLD unconditional cap-scaling crashed fragile seeds
        # (forced large_herd_redirect=True -> train min ratio 0.8477). Fix: only
        # divert cash-crop expansion / stop FERTILIZER sales when there is REAL
        # upkeep to redirect to -- i.e. uncared animals exist -- and scale the
        # diversion proportionally to the uncared share (capped at crop_factor).
        # When the herd is large but already tended (uncared_n == 0) this is a
        # no-op, so we never sacrifice cash-crop output for nothing.
        if (bool(pb.get("large_herd_redirect", False))
                and herd_n >= int(pb.get("large_herd_threshold", 12))):
            uncared_n = sum(
                1 for (_x, _y, t) in state.animal_structures()
                if not t.get("cared_today", False))
            if uncared_n > 0:
                # crop_factor = MAX fraction of cash-crop cap diverted (when every
                # animal is uncared). Diversion scales with the uncared share.
                divert = min(uncared_n / max(herd_n, 1), 1.0) * float(
                    pb.get("large_herd_crop_factor", 0.5))
                scale = 1.0 - divert
                plan["plant_caps"]["STRAWBERRY"] = int(
                    plan["plant_caps"].get("STRAWBERRY", 0) * scale)
                plan["plant_caps"]["MELON"] = int(
                    plan["plant_caps"].get("MELON", 0) * scale)
                if "FERTILIZER" in plan["sell_products"]:
                    plan["sell_products"] = [
                        p for p in plan["sell_products"] if p != "FERTILIZER"]
    # L3 is controlled only by params/strategy.json. Offline A/B tools use the
    # explicit strategy.temporary_overrides context instead of a second flag.
    if e6_consumer.is_enabled() and opp_intervals:
        plan = e6_consumer.apply_production(
            plan, opp_intervals, confidence=opp_confidence
        )
    # L4: tournament meta-control -- calibrate risk to the live money lead/lag
    # (gated by meta_control flag). No-op unless enabled.
    plan, _meta_mode = meta_controller.adjust_plan(plan, state.money(), opp_money)
    return plan
