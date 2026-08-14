"""Paired win-rate, CVaR10, disaster floor, and p99 helpers."""
import math


def wilson_ci(k, n, z=1.96):
    if n <= 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def cvar(values, q=0.10):
    if not values:
        return 0.0
    ordered = sorted(float(v) for v in values)
    n = max(1, int(math.ceil(q * len(ordered))))
    return sum(ordered[:n]) / n


def percentile(values, p):
    if not values:
        return 0.0
    ordered = sorted(float(v) for v in values)
    if len(ordered) == 1:
        return ordered[0]
    idx = min(len(ordered) - 1, max(0, int(math.ceil(p * len(ordered))) - 1))
    return ordered[idx]


def seed_cluster_summary(games, disaster_threshold=40000, cvar_q=0.10, z=1.96):
    """Collapse mirrored seats into one independent cluster per seed."""
    margins = {}
    rewards = {}
    opp_rewards = {}
    crashes = 0
    illegal = 0
    for row in games:
        seed = row["seed"]
        cand = float(row["candidate_reward"])
        opp = float(row["opponent_reward"])
        margins.setdefault(seed, []).append(cand - opp)
        rewards.setdefault(seed, []).append(cand)
        opp_rewards.setdefault(seed, []).append(opp)
        status = str(row.get("status") or "")
        if row.get("crash") or status not in ("DONE", "done", ""):
            if status and status.upper() != "DONE":
                crashes += 1
        if row.get("illegal"):
            illegal += 1
    rows = []
    for seed in sorted(margins):
        margin = sum(margins[seed])
        outcome = 1.0 if margin > 0 else 0.5 if margin == 0 else 0.0
        cand_mean = sum(rewards[seed]) / len(rewards[seed])
        rows.append({
            "cluster": seed,
            "games": len(margins[seed]),
            "margin_sum": margin,
            "candidate_mean": cand_mean,
            "opponent_mean": sum(opp_rewards[seed]) / len(opp_rewards[seed]),
            "outcome": outcome,
            "disaster": cand_mean < disaster_threshold,
        })
    n = len(rows)
    wins = sum(r["outcome"] == 1.0 for r in rows)
    draws = sum(r["outcome"] == 0.5 for r in rows)
    losses = sum(r["outcome"] == 0.0 for r in rows)
    score = (wins + 0.5 * draws) / n if n else 0.0
    low, high = wilson_ci(wins + 0.5 * draws, n, z=z)
    cand_all = [g["candidate_reward"] for g in games]
    opp_all = [g["opponent_reward"] for g in games]
    pair_margins = [g["candidate_reward"] - g["opponent_reward"] for g in games]
    disaster_rate = (
        sum(1 for r in cand_all if r < disaster_threshold) / len(cand_all)
        if cand_all else 0.0
    )
    return {
        "n_clusters": n,
        "n_games": len(games),
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "paired_score": score,
        "ci_low": low,
        "ci_high": high,
        "mean_reward": (sum(cand_all) / len(cand_all)) if cand_all else 0.0,
        "mean_opponent": (sum(opp_all) / len(opp_all)) if opp_all else 0.0,
        "mean_margin": (sum(pair_margins) / len(pair_margins)) if pair_margins else 0.0,
        "cvar10_margin": cvar(pair_margins, cvar_q),
        "cvar10_reward": cvar(cand_all, cvar_q),
        "disaster_rate": disaster_rate,
        "disaster_threshold": disaster_threshold,
        "crashes": crashes,
        "illegal": illegal,
        "rows": rows,
    }


def oracle_screen_pass(summary, spec, baseline=None):
    reasons = []
    ok = True
    if summary["paired_score"] <= spec.get("paired_score_gt", 0.5):
        ok = False
        reasons.append("paired_score")
    if summary["mean_margin"] <= spec.get("mean_margin_gt", 0.0):
        ok = False
        reasons.append("mean_margin")
    if summary["crashes"] != spec.get("crashes", 0):
        ok = False
        reasons.append("crashes")
    if summary["illegal"] != spec.get("illegal", 0):
        ok = False
        reasons.append("illegal")
    if baseline is not None:
        delta = summary["cvar10_margin"] - baseline.get("cvar10_margin", 0.0)
        if delta < spec.get("cvar10_delta_min", -1500):
            ok = False
            reasons.append("cvar10")
        ddelta = summary["disaster_rate"] - baseline.get("disaster_rate", 0.0)
        if ddelta > spec.get("disaster_delta_max", 0.05):
            ok = False
            reasons.append("disaster")
    return ok, reasons


def promotion_pass(summary, spec, baseline=None, p99_ms=None):
    reasons = []
    ok = True
    if summary["ci_low"] <= spec.get("wilson_ci_low_gt", 0.5):
        ok = False
        reasons.append("wilson_ci_low")
    if summary["crashes"] != spec.get("crashes", 0):
        ok = False
        reasons.append("crashes")
    if summary["illegal"] != spec.get("illegal", 0):
        ok = False
        reasons.append("illegal")
    if p99_ms is not None and p99_ms >= spec.get("p99_ms_lt", 5.0):
        ok = False
        reasons.append("p99")
    if baseline is not None:
        if spec.get("mean_non_worse") and summary["mean_reward"] < baseline["mean_reward"]:
            ok = False
            reasons.append("mean_regressed")
        if spec.get("cvar10_non_worse") and summary["cvar10_margin"] < baseline["cvar10_margin"]:
            ok = False
            reasons.append("cvar10_regressed")
        if spec.get("disaster_non_worse") and summary["disaster_rate"] > baseline["disaster_rate"]:
            ok = False
            reasons.append("disaster_regressed")
    return ok, reasons
