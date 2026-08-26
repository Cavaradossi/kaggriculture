from enum import Enum


class RunMode(Enum):
    BUILD = "build"          # packaging/CI: assert & verify
    LOCAL_DEV = "local_dev"  # raise on contract violation
    SIM_EVAL = "sim_eval"    # simulation: fail fast on contract errors
    ONLINE = "online"        # submission: zero assert, never raise


_RUN_MODE = RunMode.ONLINE


def set_run_mode(mode):
    global _RUN_MODE
    _RUN_MODE = mode if isinstance(mode, RunMode) else RunMode(mode)


def get_run_mode():
    return _RUN_MODE


# Pinned from kaggriculture.json (episodeSteps=720, boardSize=10, ...)
CAPACITY_SHED = 100
MAX_MARKET_ORDERS_PER_TURN = 10
TURNS_PER_DAY = 24
BOARD_SIZE = 10


def empty_action():
    return {"farmer": ["PASS"], "hands": [], "market": []}
