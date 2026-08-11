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

# Verified against kaggriculture.py CROPS (B.3, source hash bound).
CROPS = {
    "WHEAT":      {"seed": 10, "first_yield_day": 2, "max_yield_day": 4, "max_yield": 6, "ongoing": False},
    "CARROT":     {"seed": 20, "first_yield_day": 2, "max_yield_day": 3, "max_yield": 4, "ongoing": False},
    "TOMATO":     {"seed": 50, "first_yield_day": 8, "max_yield_day": 8, "max_yield": 4, "ongoing": True},
    "STRAWBERRY": {"seed": 100, "first_yield_day": 10, "max_yield_day": 10, "max_yield": 4, "ongoing": True},
    "MELON":      {"seed": 80, "first_yield_day": 10, "max_yield_day": 12, "max_yield": 6, "ongoing": False},
}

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
# => 8 hands/day = 54 cash, trivial next to the throughput it unlocks. The
# winning opponent in the scored episodes hired 8/day; that is the throughput
# ceiling this board can use (9 actors x 1 unit-action/turn).
# PERF-GAP root cause: the old agent hired hands ONLY on step 0, then ran a solo
# farmer for 29 days -- 1 actor vs the opponent's 9. See PERF-GAP post-mortem.
HANDS_PER_DAY = 8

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
