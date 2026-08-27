"""Capability registry: CAP_ID enum, three-state, source binding.

Source of truth: kaggle-environments==1.32.7, kaggriculture.py SHA-256
bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e

Pin history: 1.32.4 (9741c047...) -> 1.32.6 (fb9215c5...), the "8/6 balance
changes" release. Those three mechanism changes remain load-bearing in 1.32.7:
  1. Town-center demand flattened: TOWN_CENTER_DEMAND_SCHEDULE is gone, the
     center now removes exactly 1 unit per product per event and the default
     townCenterSellInterval moved 12 -> 24 (i.e. 1 event/day, not 2).
  2. Shops unlock WITH replacement, capped at MAX_SHOP_INSTANCES=8. Variety is
     no longer guaranteed; duplicate instances consume independently.
  3. PLACE / shed DROP moved ahead of the `tile == "LOCKED"` guard in
     _apply_unit_action, so the shed is reachable from LOCKED-adjacent tiles.
"""
from enum import Enum

ENV_VERSION = "1.32.7"
SOURCE_HASH = "bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e"


class CAP_ID(str, Enum):
    # --- 7 L1 pure-crop (E1) ---
    ACTION_SCHEMA = "CAP_ACTION_SCHEMA"
    SELL_SOURCE = "CAP_SELL_SOURCE"
    HIRE_TIMING = "CAP_HIRE_TIMING"
    SHED_ACCESS_CONCURRENCY = "CAP_SHED_ACCESS_CONCURRENCY"
    PLANT_ATOMICITY = "CAP_PLANT_ATOMICITY"
    BUY_USE_ORDER = "CAP_BUY_USE_ORDER"
    BUY_PRODUCT = "CAP_BUY_PRODUCT"
    BUY_ANIMAL = "CAP_BUY_ANIMAL"
    UNIT_INVENTORY_CAP = "CAP_UNIT_INVENTORY_CAP"
    # --- animal three + fert (E3) ---
    ANIMAL_ECONOMY = "CAP_ANIMAL_ECONOMY"
    FEED_COST = "CAP_FEED_COST"
    HARVEST_GRANULARITY = "CAP_HARVEST_GRANULARITY"
    ONGOING_FERT_CAP = "CAP_ONGOING_FERT_CAP"
    # --- P1 gates ---
    TOWN_BOUNDARY = "CAP_TOWN_BOUNDARY"
    OPP_FLOW_IDENTIFIABILITY = "CAP_OPP_FLOW_IDENTIFIABILITY"
