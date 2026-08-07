from enum import Enum


class RunMode(Enum):
    ONLINE = "online"
    PROFILING = "profiling"
    PRECOMP = "precomp"


# Placeholder: fill in action/observation schema constants from kaggriculture.json
CAPACITY_SHED = 100
MAX_MARKET_ORDERS_PER_TURN = 10
