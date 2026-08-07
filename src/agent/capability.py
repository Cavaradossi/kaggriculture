"""Capability registry: CAP_ID enum, three-state, source binding.

Source of truth: kaggle-environments==1.32.4, kaggriculture.py SHA-256
9741c0470a8db98a70644491d5121ae6295413343d1a08ef9fcee35e0b76f2c5
"""
from enum import Enum
from dataclasses import dataclass

ENV_VERSION = "1.32.4"
SOURCE_HASH = "9741c0470a8db98a70644491d5121ae6295413343d1a08ef9fcee35e0b76f2c5"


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
