"""CARD-OPP-02 offline helpers. Not imported by policy. Splits are not OPP-01."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_PATH = ROOT / "src" / "agent" / "experiments" / "prereg" / "residual_supply_forecast_v2.json"
ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
ENV_VERSION = "1.32.6"
PRODUCT_GATE0 = "WHEAT"
PRODUCT_GATE1 = "MELON"
L_MEAN = 3
CVAR_ALPHA = 0.2
SPLITS = {
    "generator_development": (13700, 13715),
    "evaluator_train": (13716, 13747),
    "validation": (13748, 13763),
    "holdout": (13764, 13779),
}
SEALED_SPLITS = frozenset({"holdout"})
FORBIDDEN_HOLDOUTS = ((13564, 13579), (13624, 13639), (13764, 13779))
SMOKE_SEEDS = (13700, 13701, 13702, 13703)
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
    """CARD-OPP-02 must not read sealed holdouts."""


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
    for lo, hi in FORBIDDEN_HOLDOUTS:
        if lo <= seed <= hi and not (SPLITS["holdout"][0] <= seed <= SPLITS["holdout"][1]):
            raise HoldoutLocked("seed %s is a sealed foreign holdout" % seed)
    for name, (lo, hi) in SPLITS.items():
        if lo <= seed <= hi:
            return name
    return None


def seeds_for_split(name):
    lo, hi = SPLITS[name]
    return list(range(lo, hi + 1))


def assert_split_readable(split, unlock_holdout=False):
    if split in SEALED_SPLITS and not unlock_holdout:
        raise HoldoutLocked("holdout split %s is sealed for CARD-OPP-02" % split)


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


def nonzero_primary_rate(rows, product=PRODUCT_GATE0):
    flags = []
    for row in rows:
        if row.get("product") != product or row.get("ood"):
            continue
        if row.get("stratum") not in PRIMARY:
            continue
        flags.append(abs(float(row.get("label_net", 0) or 0)) > 0)
    if not flags:
        return {"n": 0, "n_nonzero": 0, "rate": 0.0}
    n_nz = sum(1 for x in flags if x)
    return {"n": len(flags), "n_nonzero": n_nz, "rate": n_nz / len(flags)}


def interval_gate_ok(cand_macro, pers_macro, gates):
    if cand_macro is None or pers_macro is None:
        return False, ["empty_macro"]
    reasons = []
    val = gates["validation"]
    score_ok = cand_macro["interval_score"] <= val["interval_score_max_frac_of_persistence"] * pers_macro["interval_score"]
    cov_ok = (
        cand_macro["coverage"] >= val["coverage_min"]
        or cand_macro["coverage"] >= pers_macro["coverage"]
    )
    width_ok = cand_macro["mean_width"] <= val["width_max_frac_of_persistence"] * pers_macro["mean_width"]
    if not score_ok:
        reasons.append("interval_score")
    if not cov_ok:
        reasons.append("coverage")
    if not width_ok:
        reasons.append("width")
    return score_ok and cov_ok and width_ok, reasons
