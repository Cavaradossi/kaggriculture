"""Pinned constants for kaggle-environments==1.32.6 (source hash fb9215c5...)."""
from src.agent.capability import ENV_VERSION, SOURCE_HASH

BOARD_SIZE = 10
TILES_PER_QUADRANT = BOARD_SIZE * BOARD_SIZE // 4   # 10*10/4 = 25

# Land economics — source: kaggriculture.py (pinned kaggle_environments==1.32.6).
# NOTE: also defined locally in src/agent/ledger/core.py (LEDGER-owned). This copy
# exists so the live planner can import land params without crossing into the ledger
# package. Values MUST stay in sync with core.LAND_PRICES / core.LAND_ORDER until the
# two are consolidated to a single source of truth (see governance note in chat).
LAND_ORDER = ["NE", "SW", "SE"]      # unlock order for the 3 extra quadrants (beyond NW)
LAND_PRICES = [1000, 2000, 4000]     # cash cost of 1st / 2nd / 3rd extra quadrant

TURNS_PER_DAY = 24
SHED_CAPACITY = 100
MAX_MARKET_ORDERS = 10
STARTING_MONEY = 3000
WORKING_CAPITAL = 500

PRODUCTS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER"]


# --- hire pricing (single source of truth) ---------------------------------
# The n-th hire of a day costs fib(n) where fib = 1, 1, 2, 3, 5, 8, ...
# (kaggriculture ``_hire_cost``/``_fib``, engine line 685).
#
# HIRE-FIB-001: this used to be a FIXED 11-entry list, duplicated verbatim in
# both planner_day and market_planner. Raising HANDS_PER_DAY past 11 made
# market_planner index ``_FIB[11]`` and raise IndexError; policy.agent's ONLINE
# catch-all swallowed it and returned PASS for the WHOLE turn, so from day 12 the
# farm was never watered and rotted to 29 weed tiles (seed-0 reward 11534 vs
# 101457). A growing memo removes the length hazard entirely, and both callers
# now share this one implementation.
_FIB_MEMO = [1, 1]


def hire_cost(n):
    """Cash cost of the (n+1)-th hire made today (0-indexed)."""
    n = int(n)
    if n < 0:
        return 0
    while len(_FIB_MEMO) <= n:
        _FIB_MEMO.append(_FIB_MEMO[-1] + _FIB_MEMO[-2])
    return _FIB_MEMO[n]


def cumulative_hire_cost(k):
    """Total cash to take the crew from 0 to `k` hands in one morning."""
    return sum(hire_cost(i) for i in range(max(0, int(k))))

# Verified against kaggriculture.py CROPS (B.3, source hash bound).
# `interval` was MISSING from this mirror until the 2026-08-12 take-over (see
# BLUEPRINT §16 D9). It is the production CADENCE of an ongoing crop: the engine
# produces on ages first_yield_day + k*interval for k < max_yield
# (kaggriculture.py:776-784). Without it there is no way to know WHICH day a
# tomato/strawberry tile actually pays out on, and the fertilizer bonus is
# settled only on those days -- so the field is load-bearing, not decorative.
# It is 0 for non-ongoing crops (the engine never reads it for them).
CROPS = {
    "WHEAT":      {"seed": 10, "first_yield_day": 2, "max_yield_day": 4, "max_yield": 6, "interval": 0, "ongoing": False},
    "CARROT":     {"seed": 20, "first_yield_day": 2, "max_yield_day": 3, "max_yield": 4, "interval": 0, "ongoing": False},
    "TOMATO":     {"seed": 50, "first_yield_day": 8, "max_yield_day": 8, "max_yield": 4, "interval": 1, "ongoing": True},
    "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "max_yield": 4, "interval": 2, "ongoing": True},
    "MELON":      {"seed": 80, "first_yield_day": 10, "max_yield_day": 12, "max_yield": 6, "interval": 0, "ongoing": False},
}

# Crops where spending a FERTILIZER unit beats selling it. DERIVED from engine
# arithmetic (tools/fertilizer_roi.py), not copied from top replays -- the
# replays told us fertilizer matters, they did not tell us WHY or on WHAT.
#
# The mechanism is narrow and easy to get wrong. An ongoing production event
# settles as (kaggriculture.py:786-787):
#     fertilized = was_watered and fertilized_until_day >= current_day
#     yield_units = min(max_yield, yield_units + (2 if fertilized else 1))
# so water ALONE is worth nothing and fertilizer ALONE is worth nothing: only
# the PAIR pays, and only on a settle day. That is the latent variable behind
# the top seats' throughput -- not their tile count, which we already match.
#
# One FERTILIZE covers day..day+2 inclusive (engine:468), so a single unit
# covers as many production events as fall in a 3-day window:
#     STRAWBERRY interval 2 -> events at ages 10,12,14,16 -> 2 events/unit
#                              2 x 120 = 240 gross, 2 units per tile -> +280/tile
#     TOMATO     interval 1 -> events at ages 8,9,10,11   -> 3 then 1 event
#                              3 x 60 = 180 on unit one, 60 on unit two -> +40/tile
# FERT-ONESHOT-001 -- the one-shot crops do NOT all lose. This block previously
# read "the one-shot crops all LOSE (WHEAT -50, CARROT -65, MELON -300): they are
# clamped by max_yield, which daily watering already reaches, so the doubling is
# thrown away." That sentence is true of MELON and FALSE of WHEAT and CARROT, and
# it hid half of this lever for several submissions. Two separate errors:
#
#   1. WRONG ENGINE PATH. One-shot crops are never touched by the settle loop
#      (`if not cd["ongoing"]: continue`, engine:773). Their yield is paid by the
#      WATER HANDLER itself, once per watered day inside the ripening window:
#          bonus = 2 if fertilized_until_day >= day else 1        (engine:429)
#      So "fertilizer needs a settle day" simply does not apply to them, and
#      is_production_day() -- a settle predicate -- returns False for all three,
#      which made them look mechanically unfertilizable.
#
#   2. THE CLAMP CUTS THE OTHER WAY. Only MELON's window reaches the cap
#      unfertilized. The other two windows are SHORTER than their caps, so
#      unfertilized they can never fill:
#          WHEAT  ages 2..4, cap 6:  plain 1+1+1+1 = 4   fert 1+2+2+1 = 6  (+2)
#          CARROT ages 2..3, cap 4:  plain 1+1+1   = 3   fert 1+2+2   = 4  (+1)
#          MELON  ages 6..12, cap 6: plain already 6     fert 6            (+0)
#      i.e. the clamp is what makes MELON worthless, and it is ALSO what makes
#      wheat's short 2-day cover sufficient (see is_fertilizer_day).
#
# The per-tile arithmetic for the one-shot crops is therefore:
#     WHEAT   +2 units at a REALISED 46.2/unit (tools/flow_gap.py, seed 0 -- the
#             25 base understates it; market inventory sits below I0 all season)
#             = +92 against a marginal fertilizer, and wheat is our largest
#             planting (93 of 125 tiles). It is also our biggest flow gap by far:
#             56 units delivered vs the top-20's 665.
#     CARROT  +1 unit at 41.0 realised, and we plant 3 tiles.
#     MELON   +0 units, on arithmetic alone.
#
# AND YET WHEAT IS NOT ADOPTED. The per-tile margin is real and the wiring
# fires (FERTILIZE 27 -> 99, i.e. ~72 wheat applications landed), but the paired
# ablation REJECTED it -- tools/fertilizer_ablation.py with CONTROL={STRAWBERRY}
# vs CANDIDATE={STRAWBERRY,WHEAT}, replay_catalog/references/
# fertilizer-oneshot-ablation.json:
#     seed 0  122441 -> 121503   -938  (-0.77%)
#     seed 1  122649 -> 127891  +5242  (+4.27%)
#     seed 2  126695 -> 134123  +7428  (+5.86%)
#     seed 3  130653 -> 120052 -10601  (-8.11%)
#     seed 4  124235 -> 111715 -12520 (-10.08%)
#     2/5 seeds improved, mean -2278, worst -12520  -> REJECT
#
# Three SYSTEM costs, none of them visible in a per-tile NPV, eat the margin:
#   1. LABOUR. Those 72 FERTILIZE turns are taken from watering, and labour is
#      our proven binding constraint -- tools/land_cap_sweep.py showed adding
#      land (i.e. more work per hand) costs 7-25%. A per-tile margin computed at
#      zero labour cost is not the margin we actually face.
#   2. FERTILIZER REVENUE. Fertilizer sales are 13.8% of revenue (242 units at
#      71.7 avg = 18200). Diverting 72 units forgoes ~5162 of that, and the
#      offsetting wheat is worth 46.2/unit against fertilizer's 71.7.
#   3. SHED CONTENTION. shedCapacity is 100 and end-of-day overflow is
#      DISCARDED (engine:_drop_inventories_to_shed). +144 wheat units at 46.2
#      crowd out STRAWBERRY/MILK/WOOL at 185-273, so the marginal wheat unit can
#      have NEGATIVE value once the shed binds.
# Keep this as the standing reason not to retry wheat on per-tile arithmetic
# alone. It would need a shed-aware and labour-aware trigger, not a crop-set
# flip, and that is a separate change with its own gate.
#
# On the cost side, charging 100 (the base) per unit is what produced the old
# -50/-65 verdicts, and it is the wrong price for OUR fertilizer. We do not buy
# it: we collect 269 units/season free off the animals (COLLECT_FERTILIZER is a
# pure faucet -- `fertilizer_available` is reset to True unconditionally every
# night, engine:817) and spend only 27. The other 242 are DUMPED, and because
# FERTILIZER has no town sink (absent from TOWN_CENTER_PRODUCTS, listed by no
# shop) our own dumping is the only thing moving its quote, so the marginal unit
# sells for far less than the 71.7 season average we realise. The correct cost of
# the next fertilizer applied is that depressed marginal price, not 100.
#
# TOMATO is still kept OUT deliberately. +40/tile is inside the noise of price
# depression and needs perfect 3-event timing to realise; STRAWBERRY at +280 is
# a 7x thicker edge. Adding tomato later is a separate, separately-gated change.
FERTILIZE_CROPS = {"STRAWBERRY"}


def is_production_day(tile, day, spec=None):
    """Does an ONGOING tile settle a production event at the END of `day`?

    Mirrors kaggriculture.py:_daily_refresh_plants (776-787) exactly, including
    its off-by-one: the engine settles the night that CLOSES `day` using
    next_day = day + 1, so the age it compares against is (day+1) - planted_day.

    Lives here, next to the CROPS mirror it reads, because BOTH the scheduler
    (which decides where to send a hand) and the market planner (which decides
    how much FERTILIZER to hold back) have to agree on which days pay. Two
    copies of this predicate would drift, which is precisely how the duplicated
    _FIB tables produced HIRE-FIB-001.
    """
    if not (isinstance(tile, dict) and tile.get("kind") == "PLANT"):
        return False
    spec = spec or CROPS.get(tile.get("crop"))
    if spec is None or not spec.get("ongoing"):
        return False
    interval = int(spec.get("interval", 0) or 0)
    if interval <= 0:
        return False
    days_since_first = (day + 1) - tile.get("planted_day", 0) - spec["first_yield_day"]
    if days_since_first < 0 or days_since_first % interval != 0:
        return False
    return (days_since_first // interval + 1) <= spec["max_yield"]


def ripening_window(spec):
    """[first, last] tile AGE over which WATER adds yield to a one-shot crop.

    engine:427 -- `window_start = (max_yield_day + 1) // 2`, and the bonus
    applies for `window_start <= age_days <= max_yield_day`.
        WHEAT  ages 2..4   CARROT ages 2..3   MELON ages 6..12
    """
    return (spec["max_yield_day"] + 1) // 2, spec["max_yield_day"]


def is_fertilizer_day(tile, day, spec=None):
    """The single day on which a FERTILIZER should be spent on this tile.

    The two crop families pay through DIFFERENT engine paths, and conflating
    them is how the one-shot half of this lever stayed hidden:

      * ONGOING (strawberry/tomato) -- the NIGHTLY SETTLE pays:
            yield += 2 if (was_watered and fertilized) else 1   (engine:786)
        so the fertilizer must be down on the settle day itself.

      * ONE-SHOT (wheat/carrot/melon) -- the WATER HANDLER pays, once per
        watered day inside the ripening window:
            bonus = 2 if fertilized_until_day >= day else 1     (engine:429)
        This is NOT a settle-night effect at all, which is why
        is_production_day() (a settle predicate) returns False for these crops
        and why they looked unfertilizable.

    Timing for one-shot crops: FERTILIZE covers day..day+2 (engine:462-468), so
    we apply at age `window_start - 1`. Two reasons it is the day BEFORE:
      1. No intra-turn race. Applying ON `window_start` competes with that same
         day's WATER; if the water resolves first it takes bonus 1 and that
         unit of fertilizer is wasted. At window_start-1 the flag is already set
         when the first in-window water lands, so ordering cannot matter.
      2. Nothing is lost to the short cover. WHEAT's window is 3 days and the
         cover only reaches the first 2 of them, but max_yield CLAMPS the total:
             fertilized   1 + 2 + 2 + 1 = 6 = max_yield
             plain        1 + 1 + 1 + 1 = 4
         so the third day's doubling would have been thrown away regardless.
         CARROT's 2-day window is covered entirely (1 + 2 + 2 -> clamp 4).

    MELON is excluded by FERTILIZE_CROPS, not by this predicate: its 7-day
    window already reaches the cap of 6 unfertilized, so the doubling buys
    literally zero units (tools/fertilizer_roi.py: net -300).
    """
    if not (isinstance(tile, dict) and tile.get("kind") == "PLANT"):
        return False
    spec = spec or CROPS.get(tile.get("crop"))
    if spec is None:
        return False
    if spec.get("ongoing"):
        return is_production_day(tile, day, spec)
    window_start, _last = ripening_window(spec)
    return (day - tile.get("planted_day", 0)) == window_start - 1

SHOPS = {
    "BAKERY": ["EGG", "WHEAT"], "PIZZA_SHOP": ["MILK", "TOMATO", "WHEAT"],
    "BRUNCH_SPOT": ["EGG", "WHEAT", "STRAWBERRY"], "YARN_STORE": ["WOOL"],
    "ICE_CREAM_SHOP": ["STRAWBERRY", "MILK", "WHEAT"], "PET_CAFE": ["CARROT"],
    "SMOOTHIE_SHOP": ["STRAWBERRY", "MILK"],
    "FARMERS_MARKET": ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY"],
}

TOWN_CENTER_PRODUCTS = [p for p in PRODUCTS if p != "FERTILIZER"]
# Town center demand is FLAT in 1.32.6: `market["inventory"][item] -= 1` for every
# TOWN_CENTER_PRODUCTS item, once per center event. The 1.32.4 day-threshold ramp
# (TOWN_CENTER_DEMAND_SCHEDULE = [(20,4),(10,2),(0,1)]) was deleted upstream.
TOWN_CENTER_DEMAND_PER_EVENT = 1
# Town consume cadence (kaggriculture.py _town_consume, pinned env 1.32.6).
TOWN_SHOP_SELL_INTERVAL = 4     # towns consume from shops every N turns
TOWN_CENTER_SELL_INTERVAL = 24  # town center consumes every N turns (was 12 in 1.32.4)

# Shop unlock (kaggriculture.py _end_of_day, pinned env 1.32.6).
# One instance is drawn every TOWN_SHOP_UNLOCK_INTERVAL days, WITH REPLACEMENT,
# until MAX_SHOP_INSTANCES instances exist. `unlocked_shops` is therefore a
# MULTISET: duplicates are normal and each copy consumes independently. Do not
# assume the 8 distinct shops are ever all live (empirically seed 0 ends the
# season with 8 instances spanning only 5 distinct shops).
TOWN_SHOP_UNLOCK_INTERVAL = 3
MAX_SHOP_INSTANCES = 8

ANIMALS = {"GOOSE": "COOP", "COW": "PASTURE", "SHEEP": "PASTURE"}
# BUY_ANIMAL cash cost, mirrored from kaggriculture.py ANIMALS[item]["cost"]
# (our ANIMALS maps species->structure-string, so cost lives here separately).
ANIMAL_COST = {"GOOSE": 300, "COW": 400, "SHEEP": 500}

# L1 scaffold caps (A.1)
L1_CROP_CAPS = {"WHEAT": 16, "CARROT": 4}

# Hands are wiped at day-end by the engine (kaggriculture.py:867), so the agent
# must (re)hire them every morning. Cost grows as fib(n): 1,1,2,3,5,8,13,21,...
# PERF-GAP root cause: the old agent hired hands ONLY on step 0, then ran a solo
# farmer for 29 days -- 1 actor vs the opponent's 9. See PERF-GAP post-mortem.
#
# LABOUR-CEILING (2026-08-12 take-over, measured): the previous comment here
# asserted "the winning opponent hired 8/day; that is the throughput ceiling this
# board can use". That claim is FALSE and it was capping our score. Evidence:
#   * The engine imposes NO cap on hands -- ``_do_hire`` appends unconditionally
#     and only checks that fib(hires_today) is affordable (kaggriculture.py:689).
#   * Direct measurement of replay/reference/top-live (4 episodes, both seats):
#     top players run 7 hands by day 9, 10-11 by day 12, and 12-14 through
#     days 15-24. Nobody stops at 8.
#   * Our own seed-0 trace watered only 511 times against their ~990 with a
#     comparable board, i.e. each of our tiles got water every OTHER day. Yield
#     for non-ongoing crops accrues per WATERED day inside the ripening window
#     (kaggriculture.py:425), so half the watering is literally half the harvest.
#   * The cash was there and idle: we held 4.9k on day 7 and 15.7k on day 11
#     while top players spend down to near-zero every morning.
# The 8-ceiling is nevertheless the wrong FIX, because copying the top seats'
# head count ignores what makes it affordable for them. Measured dose-response
# (tools/hand_land_sweep.py, seeds 0/1/2, min over seeds | mean over seeds):
#     crew  4:  71462 |  82901        crew 10: 106366 | 110526   <-- argmax
#     crew  6:  89940 |  96883        crew 12: 102547 | 105221
#     crew  8: 103025 | 105629        crew 14:  91968 (seed 0)
# The curve has an INTERIOR optimum at 10 and 10 wins on all three seeds
# individually, so this is not seed luck. The reason is that the wage ladder is
# convex while our board is not: cumulative fib is 54 for eight hands, 143 for
# ten, 376 for twelve, 986 for fourteen, i.e. hands 11-14 cost 843/day between
# them, whereas the 50 tiles of a 2-quadrant farm are already saturated by ten
# actors. Buying more land to feed a bigger crew does NOT rescue it -- measured
# at crew 10, seed 0: 1 extra quadrant 111948, 2 extra 102066, 3 extra 89310.
# So hands and land are NOT the complements the replays suggest; the binding
# constraint past ten actors is yield PER TILE (fertilizer, watering cadence),
# not tile count or head count.
# ``_hire_count`` still gates every additional hire on the live cash reserve, so
# this is a ceiling, not a quota: a poor morning still hires fewer.
HANDS_PER_DAY = 10

# Planted tiles PER ACTOR (farmer + hands); the crew-size safety valve behind
# plan["max_planted"] = TILES_PER_ACTOR * (1 + hands).
#
# This started at 7 to stop a "seed shredder" trace (1761 PLANT vs 226 HARVEST).
# That diagnosis was right about the symptom and wrong about the cause: the
# over-planting came from every unit reading the SAME stale board snapshot
# inside one turn, so 9 actors all planted into the last free slot under a cap.
# scheduler_turn._plant_budget now tracks commitments within the turn, which
# fixes the shredder at its source; the per-crop caps then bind correctly and a
# global tile ceiling only costs us yield. Measured on seed 0 after that fix:
#   T=6 33117 | T=7 34087 | T=8 34453 | T=9 33122 | T=10 34670 | T>=12 35674
# 12 gives 12*9 = 108 > 100 board tiles, i.e. deliberately NON-BINDING at full
# crew. The knob is kept (not deleted) because it still bounds a degraded crew:
# if hiring fails, a solo farmer is held to 12 tiles instead of planting a board
# it cannot possibly water.
#
# Deliberately a literal, not an env read: BOUNDARY forbids os.environ in the
# agent package (the submission runs with no environment we control), so the
# sweep harness that produced the table above is not something the shipped agent
# may depend on.
TILES_PER_ACTOR = 12

# Plant priority when filling free tiles (DEFAULT; a plan may override via
# plan["plant_priority"]). Ordered by NET VALUE PER TILE-DAY (computed from the
# engine's CROPS + MARKET_PARAMS at base price):
#     MELON 118.3 >> CARROT 28.3 > STRAWBERRY 23.8 > WHEAT 22.5 > TOMATO 17.3
# MELON leads by ~4x: 6 units/tile at base 250 = 1500 gross off an 80 seed.
# This default is also the REGRESSION-FREE 1-land ordering: on a tile-saturated
# 1-land board MELON+WHEAT fill it, and CARROT/TOMATO/STRAWBERRY only claim
# tiles when spare room exists (verified -- reordering WHEAT to last regressed
# seed0 by ~20% on wide boards, where the diversifiers steal WHEAT's tiles).
# planner_day.decide() overrides the priority per land count: 2+ land boards
# lead with STRAWBERRY so the expansion tiles actually diversify instead of
# being swallowed by the WHEAT glut-proof filler.
_CROP_PLANT_PRIORITY = ["MELON", "WHEAT", "CARROT", "TOMATO", "STRAWBERRY"]

# Base market prices (kaggriculture.MARKET_PARAMS[item]["base"]). Used to make
# selling price-aware: we stop dumping a product once its quote falls below a
# fraction of base, instead of cratering the market.
MARKET_BASE = {
    "WHEAT": 25, "CARROT": 35, "TOMATO": 60, "STRAWBERRY": 120, "MELON": 250,
    "EGG": 50, "MILK": 160, "WOOL": 200, "FERTILIZER": 100,
}

# How many units of each product the market can absorb before the price decays
# to roughly half of base. Derived by integrating market_price() upward from
# I0=10000 (see PERF-GAP post-mortem). These are GLUT GUARDS, not plant targets:
#     WHEAT/EGG  -> "log" decay, above_target 0.20: essentially glut-proof
#                   (1000 units still quote 19 / 38). Volume backbone.
#     MELON      -> "sq" decay but huge base: 150 units = 26.4k, then saturated.
#     CARROT/TOMATO -> "sqrt": useful mid-volume diversification.
#     STRAWBERRY/MILK/WOOL -> "linear"/"sq" on a small T: price hits the floor
#                   after ~50 units. NOTE: an earlier "strawberry scored 212"
#                   claim was a PRE-1.32.6 town-rebalance artifact (a degenerate
#                   dumping strategy, not careful planting). Post-rebalance top
#                   players all run STRAWBERRY profitably (base 120, 4 harvests
#                   = 480 gross/plant). Keep it MODEST (not token) and let the
#                   land-scaled caps in planner_day grow it on a 2-land board.
MARKET_ABSORB = {
    "WHEAT": 1200, "EGG": 1200, "MELON": 150, "CARROT": 300,
    "TOMATO": 200, "STRAWBERRY": 50, "MILK": 50, "WOOL": 50,
}

# Stop selling a product once its quote drops below this fraction of base.
# Protects the melon/strawberry markets from being dumped into the floor.
SELL_PRICE_FLOOR_FRAC = 0.45
