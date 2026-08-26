"""Budget loader (BLUEPRINT §4, layer 0).

Single source of truth for ``params/budget.json``. Before this module, three
call sites (``policy._load_budget``, ``planner_day._load_animal_cfg`` and the
unimplemented perf ladder) each re-opened and re-parsed the file, so the agent
performed two disk reads per turn and no one owned validation.

Failure policy is deliberately RunMode dependent (§8):

  * ``BUILD`` / ``LOCAL_DEV`` -- a missing, unreadable or structurally invalid
    budget file is a hard error. PKG-004 requires packaging to break loudly
    rather than ship an artifact whose parameters silently reverted to
    defaults.
  * ``SIM_EVAL`` -- fail fast like ``LOCAL_DEV`` so evidence cannot silently
    run with fallback parameters.
  * ``ONLINE`` -- never raise. A corrupt file must degrade to defaults instead
    of costing the episode, because raising here would surface as an Error.

The values are cached: budget.json is frozen profiling output and cannot change
mid-episode, so re-reading it 720 times only buys latency.
"""
import json
import os
import math

from src.agent.contracts import RunMode, get_run_mode

DEFAULTS = {
    "cash_reserve": 0.0,
    "shed_buffer": 10,
    "shed_warn_threshold": 90,
    "animals": {"enable": False, "species": "GOOSE"},
    # Per-turn wall-clock allowances. actTimeout is 1s online, so step0 keeps a
    # 2x margin and the steady-state turns keep far more.
    "perf_budget_s": {"step0": 0.5, "normal": 0.05, "day_boundary": 0.1},
    # Remaining overage (seconds) at or below which the degrade ladder engages.
    "overage_degrade_threshold": 10,
}

REQUIRED_KEYS = (
    "cash_reserve",
    "shed_buffer",
    "shed_warn_threshold",
    "perf_budget_s",
    "overage_degrade_threshold",
)

_CACHE = None
_LAST_ERROR = None


def default_path():
    base = globals().get("__file__") or os.path.join(
        os.getcwd(), "src", "agent", "budget.py"
    )
    return os.path.join(os.path.dirname(base), "params", "budget.json")


def reset_cache():
    """Test hook: drop the memoised budget so a new file/mode takes effect."""
    global _CACHE, _LAST_ERROR
    _CACHE = None
    _LAST_ERROR = None


def last_error():
    return _LAST_ERROR


def _validate(data, path):
    if not isinstance(data, dict):
        return "budget.json must contain a JSON object, got %s" % type(data).__name__
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        return "budget.json %s is missing required keys: %s" % (path, ", ".join(missing))
    def number(value, positive=False, nonnegative=False):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return False
        if not math.isfinite(float(value)):
            return False
        return value > 0 if positive else value >= 0 if nonnegative else True
    for key in ("cash_reserve", "shed_buffer", "shed_warn_threshold"):
        if not number(data.get(key), nonnegative=True):
            return "budget.json %s has an invalid %s" % (path, key)
    animals = data.get("animals")
    animal_kind = animals.get("archetype") if isinstance(animals, dict) else None
    if animal_kind is None and isinstance(animals, dict):
        animal_kind = animals.get("species")
    if (not isinstance(animals, dict) or
            not isinstance(animals.get("enable"), bool) or
            not isinstance(animal_kind, str) or not animal_kind):
        return "budget.json %s has an invalid animals block" % path
    pb = data.get("perf_budget_s")
    if not isinstance(pb, dict) or not all(
        number(pb.get(k), positive=True)
        for k in ("step0", "normal", "day_boundary")
    ):
        return "budget.json %s has an invalid perf_budget_s block" % path
    thr = data.get("overage_degrade_threshold")
    if not number(thr, nonnegative=True):
        return "budget.json %s has an invalid overage_degrade_threshold" % path
    return None


def load(path=None, force=False):
    """Return the merged budget dict. Cached unless ``force``."""
    global _CACHE, _LAST_ERROR
    if _CACHE is not None and not force and path is None:
        return _CACHE

    target = path or default_path()
    err = None
    data = None
    try:
        with open(target) as f:
            data = json.load(f)
    except FileNotFoundError:
        err = "budget.json not found at %s" % target
    except (ValueError, OSError) as exc:  # corrupt JSON / unreadable
        err = "budget.json at %s is unreadable: %s" % (target, exc)

    if err is None:
        err = _validate(data, target)

    if err is not None:
        mode = get_run_mode()
        if mode in (RunMode.BUILD, RunMode.LOCAL_DEV, RunMode.SIM_EVAL):
            raise ValueError(err)
        _LAST_ERROR = err
        merged = dict(DEFAULTS)
    else:
        _LAST_ERROR = None
        merged = dict(DEFAULTS)
        merged.update(data)

    if path is None:
        _CACHE = merged
    return merged


def perf_budget(path=None):
    pb = dict(DEFAULTS["perf_budget_s"])
    pb.update(load(path).get("perf_budget_s") or {})
    return pb


def overage_degrade_threshold(path=None):
    return float(load(path).get("overage_degrade_threshold",
                                DEFAULTS["overage_degrade_threshold"]))


def animals(path=None):
    return dict(load(path).get("animals") or {})
