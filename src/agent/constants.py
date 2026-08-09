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
