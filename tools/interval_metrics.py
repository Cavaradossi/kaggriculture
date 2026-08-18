"""Generic interval-forecast metrics for offline experiments."""
from __future__ import annotations


def quantile(values, q):
    if not values:
        return 0.0
    if not 0.0 <= float(q) <= 1.0:
        raise ValueError("q must be in [0, 1]")
    xs = sorted(float(value) for value in values)
    if len(xs) == 1:
        return xs[0]
    pos = (len(xs) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(xs) - 1)
    frac = pos - lo
    return xs[lo] * (1.0 - frac) + xs[hi] * frac


def pinball(y, yhat, tau):
    if not 0.0 <= float(tau) <= 1.0:
        raise ValueError("tau must be in [0, 1]")
    err = float(y) - float(yhat)
    return err * (float(tau) - (1.0 if err < 0 else 0.0))


def winkler(y, lo, hi, alpha=0.2):
    if not 0.0 < float(alpha) <= 1.0:
        raise ValueError("alpha must be in (0, 1]")
    y, lo, hi = float(y), float(lo), float(hi)
    if lo > hi:
        raise ValueError("lo must not exceed hi")
    width = hi - lo
    if y < lo:
        return width + (2.0 / alpha) * (lo - y)
    if y > hi:
        return width + (2.0 / alpha) * (y - hi)
    return width


def interval_gate_ok(candidate, persistence, gates):
    if candidate is None or persistence is None:
        return False, ["empty_macro"]

    reasons = []
    validation = gates["validation"]
    score_ok = (
        candidate["interval_score"]
        <= validation["interval_score_max_frac_of_persistence"]
        * persistence["interval_score"]
    )
    coverage_ok = (
        candidate["coverage"] >= validation["coverage_min"]
        or candidate["coverage"] >= persistence["coverage"]
    )
    width_ok = (
        candidate["mean_width"]
        <= validation["width_max_frac_of_persistence"]
        * persistence["mean_width"]
    )
    if not score_ok:
        reasons.append("interval_score")
    if not coverage_ok:
        reasons.append("coverage")
    if not width_ok:
        reasons.append("width")
    return score_ok and coverage_ok and width_ok, reasons
