"""CARD-OPP-01 offline helpers. Not imported by policy."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_PATH = ROOT / "src" / "agent" / "experiments" / "prereg" / "residual_supply_forecast.json"
ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
ENV_VERSION = "1.32.6"
PRODUCT_GATE0 = "WHEAT"
PRODUCT_GATE1 = "MELON"
L_MEAN = 3
CVAR_ALPHA = 0.2
SPLITS = {
    "generator_development": (13500, 13515),
    "evaluator_train": (13516, 13547),
    "validation": (13548, 13563),
    "holdout": (13564, 13579),
}
SEALED_SPLITS = frozenset({"holdout"})
SMOKE_SEEDS = (13500, 13501, 13502, 13503)
STRATA = {
    "warmup_ood": (0, 2),
    "early": (3, 7),
    "mid": (8, 16),
    "late": (17, 25),
    "liquidation": (26, 28),
}
PRIMARY = ("early", "mid", "late")
OOD_DAYS = frozenset((0, 1, 2))


class HoldoutLocked(RuntimeError):
    """CARD-OPP-01 must not read the sealed holdout split."""


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_prereg():
    return json.loads(PREREG_PATH.read_text(encoding="utf-8"))


def engine_sha():
    import kaggle_environments.envs.kaggriculture.kaggriculture as kag
    return hashlib.sha256(open(kag.__file__, "rb").read()).hexdigest()


def require_engine():
    got = engine_sha()
    if got != ENGINE_SHA:
        raise SystemExit("engine hash %s != pin %s" % (got, ENGINE_SHA))
    return got


def split_for_seed(seed):
    seed = int(seed)
    for name, (lo, hi) in SPLITS.items():
        if lo <= seed <= hi:
            return name
    return None


def seeds_for_split(name):
    lo, hi = SPLITS[name]
    return list(range(lo, hi + 1))


def assert_split_readable(split, unlock_holdout=False):
    if split in SEALED_SPLITS and not unlock_holdout:
        raise HoldoutLocked("holdout split %s is sealed for CARD-OPP-01" % split)


def stratum_for_day(day):
    day = int(day)
    for name, (lo, hi) in STRATA.items():
        if lo <= day <= hi:
            return name
    return None


def is_ood_day(day, sell_blind=False, conservation_ready=True):
    if int(day) in OOD_DAYS:
        return True
    if sell_blind:
        return True
    if not conservation_ready:
        return True
    return False


def quantile(values, q):
    if not values:
        return 0.0
    xs = sorted(float(v) for v in values)
    if len(xs) == 1:
        return xs[0]
    pos = (len(xs) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    frac = pos - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac


def pinball(y, yhat, tau):
    err = float(y) - float(yhat)
    return err * (float(tau) - (1.0 if err < 0 else 0.0))


def winkler(y, lo, hi, alpha=CVAR_ALPHA):
    y, lo, hi = float(y), float(lo), float(hi)
    width = hi - lo
    if y < lo:
        return width + (2.0 / alpha) * (lo - y)
    if y > hi:
        return width + (2.0 / alpha) * (y - hi)
    return width


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def append_jsonl(path, rec):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")
