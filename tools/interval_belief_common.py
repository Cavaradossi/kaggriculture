"""CARD-MARKET-03 offline helpers. Not imported by policy."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_PATH = ROOT / "src" / "agent" / "experiments" / "prereg" / "interval_belief_consumer.json"
ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
ENV_VERSION = "1.32.6"
PRODUCT_GATE0 = "WHEAT"
PRODUCT_GATE1 = "MELON"
VETO_PRODUCTS = frozenset(("WHEAT", "MELON"))
L_MEAN = 3
WINKLER_ALPHA = 0.2
CVAR_ALPHA = 0.4
SPLITS = {
    "forecast_generator_development": (13800, 13815),
    "forecast_evaluator_train": (13816, 13847),
    "forecast_validation": (13848, 13863),
    "forecast_holdout": (13864, 13879),
    "closed_loop_smoke": (13900, 13903),
    "closed_loop_unused": (13904, 13907),
    "closed_loop_validation": (13908, 13923),
    "closed_loop_holdout": (13924, 13939),
}
SEALED_SPLITS = frozenset({
    "forecast_holdout",
    "closed_loop_holdout",
    "closed_loop_unused",
})
FORBIDDEN_HOLDOUTS = (
    (13564, 13579),
    (13624, 13639),
    (13764, 13779),
    (13864, 13879),
    (13924, 13939),
)
FORECAST_SMOKE_SEEDS = (13800, 13801, 13802, 13803)
OFFPATH_SEEDS = (13800, 13801, 13802, 13803)
CLOSED_LOOP_SMOKE_SEEDS = (13900, 13901, 13902, 13903)
STRATA = {
    "warmup_ood": (0, 2),
    "early": (3, 7),
    "mid": (8, 16),
    "late": (17, 25),
    "liquidation": (26, 28),
}
PRIMARY = ("early", "mid", "late")
OOD_DAYS = frozenset((0, 1, 2))
OPP_FORECAST_V2_SUMMARY = (
    ROOT / "src" / "agent" / "experiments" / "results" / "opp_forecast_v2" / "summary.json"
)
FERTILIZER_DIAGNOSTIC = {
    "source": "src/agent/experiments/results/opp_forecast_v2/summary.json",
    "seed": 13707,
    "day": 26,
    "product": "FERTILIZER",
    "label_net": 12,
    "conserved_net": 13,
    "note": "OPP-02 TRACKED veto; MARKET-03 diagnostic only; do not reopen 13764-13779",
}


class HoldoutLocked(RuntimeError):
    """CARD-MARKET-03 must not read sealed holdouts."""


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
        if lo <= seed <= hi:
            name = None
            for n, bounds in SPLITS.items():
                if bounds[0] <= seed <= bounds[1]:
                    name = n
                    break
            if name in SEALED_SPLITS:
                return name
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
        raise HoldoutLocked("split %s is sealed for CARD-MARKET-03" % split)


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


def is_conservation_veto(product, conserved, label_vis, sell_blind, opp_net):
    """WHEAT/MELON only. FERTILIZER and other TRACKED products never veto."""
    if product not in VETO_PRODUCTS:
        return False
    if sell_blind:
        return False
    try:
        if int(opp_net) == 0:
            return False
    except (TypeError, ValueError):
        return False
    return int(conserved) != int(label_vis)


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


def winkler(y, lo, hi, alpha=WINKLER_ALPHA):
    y, lo, hi = float(y), float(lo), float(hi)
    width = hi - lo
    if y < lo:
        return width + (2.0 / alpha) * (lo - y)
    if y > hi:
        return width + (2.0 / alpha) * (y - hi)
    return width


def action_hash(action):
    payload = json.dumps(action, sort_keys=True, default=str, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")


def append_jsonl(path, rec):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")


def load_jsonl(path):
    rows = []
    path = Path(path)
    if not path.is_file():
        return rows
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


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


def interval_gate_ok(cand_macro, pers_macro, val_gates):
    if cand_macro is None or pers_macro is None:
        return False, ["empty_macro"]
    reasons = []
    score_ok = cand_macro["interval_score"] <= (
        val_gates["interval_score_max_frac_of_persistence"] * pers_macro["interval_score"]
    )
    cov_ok = (
        cand_macro["coverage"] >= val_gates["coverage_min"]
        or cand_macro["coverage"] >= pers_macro["coverage"]
    )
    width_ok = cand_macro["mean_width"] <= (
        val_gates["width_max_frac_of_persistence"] * pers_macro["mean_width"]
    )
    if not score_ok:
        reasons.append("interval_score")
    if not cov_ok:
        reasons.append("coverage")
    if not width_ok:
        reasons.append("width")
    return score_ok and cov_ok and width_ok, reasons


def fertilizer_diagnostic():
    payload = dict(FERTILIZER_DIAGNOSTIC)
    path = OPP_FORECAST_V2_SUMMARY
    if path.is_file():
        try:
            blob = json.loads(path.read_text(encoding="utf-8"))
            detail = blob.get("mismatch_detail") or {}
            payload["observed"] = {
                "seed": detail.get("seed"),
                "day": detail.get("day"),
                "product": detail.get("product"),
                "label_net": detail.get("label_net"),
                "conserved_net": detail.get("conserved_net"),
            }
        except (OSError, ValueError):
            payload["observed"] = None
    payload["veto"] = False
    return payload
