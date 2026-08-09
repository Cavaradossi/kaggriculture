"""Capability registry: CAP_ID enum, three-state, source binding.

Source of truth: kaggle-environments==1.32.6, kaggriculture.py SHA-256
fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf

Pin history: 1.32.4 (9741c047...) -> 1.32.6 (fb9215c5...), the "8/6 balance
changes" release. Three mechanism changes are load-bearing for this agent:
  1. Town-center demand flattened: TOWN_CENTER_DEMAND_SCHEDULE is gone, the
     center now removes exactly 1 unit per product per event and the default
     townCenterSellInterval moved 12 -> 24 (i.e. 1 event/day, not 2).
  2. Shops unlock WITH replacement, capped at MAX_SHOP_INSTANCES=8. Variety is
     no longer guaranteed; duplicate instances consume independently.
  3. PLACE / shed DROP moved ahead of the `tile == "LOCKED"` guard in
     _apply_unit_action, so the shed is reachable from LOCKED-adjacent tiles.
"""
from enum import Enum
from dataclasses import dataclass

ENV_VERSION = "1.32.6"
SOURCE_HASH = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"


class CapState(str, Enum):
    VERIFIED = "verified"
    VERSION_SPECIFIC = "version_specific"
    UNRESOLVED = "unresolved"


class CAP_ID(str, Enum):
    # --- 7 L1 pure-crop (E1) ---
    ACTION_SCHEMA = "CAP_ACTION_SCHEMA"
    SELL_SOURCE = "CAP_SELL_SOURCE"
    HIRE_TIMING = "CAP_HIRE_TIMING"
    SHED_ACCESS_CONCURRENCY = "CAP_SHED_ACCESS_CONCURRENCY"
    PLANT_ATOMICITY = "CAP_PLANT_ATOMICITY"
    BUY_USE_ORDER = "CAP_BUY_USE_ORDER"
    UNIT_INVENTORY_CAP = "CAP_UNIT_INVENTORY_CAP"
    # --- animal three + fert (E3) ---
    ANIMAL_ECONOMY = "CAP_ANIMAL_ECONOMY"
    FEED_COST = "CAP_FEED_COST"
    HARVEST_GRANULARITY = "CAP_HARVEST_GRANULARITY"
    ONGOING_FERT_CAP = "CAP_ONGOING_FERT_CAP"
    # --- P1 gates ---
    TOWN_BOUNDARY = "CAP_TOWN_BOUNDARY"
    OPP_FLOW_IDENTIFIABILITY = "CAP_OPP_FLOW_IDENTIFIABILITY"


@dataclass
class Capability:
    cap_id: CAP_ID
    state: CapState
    env_version: str = ENV_VERSION
    source_hash: str = SOURCE_HASH
    source_location: str = ""
    note: str = ""

    def is_consumable(self) -> bool:
        if self.state is CapState.VERIFIED:
            return True
        if self.state is CapState.VERSION_SPECIFIC:
            return self.env_version == ENV_VERSION and self.source_hash == SOURCE_HASH
        return False
