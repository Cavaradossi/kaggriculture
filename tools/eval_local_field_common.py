"""CARD-EVAL-01 offline helpers. Not imported by policy."""
from __future__ import annotations

import hashlib
import json
import math
import random
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_PATH = ROOT / "src" / "agent" / "experiments" / "prereg" / "eval_local_field_transfer.json"
ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
ENV_VERSION = "1.32.6"
P3_COMMIT = "2c6ea812917ede770e8b4434fef8c8e1379432aa"
INCUMBENT_COMMIT = "6ad08fe6bc4435176c6ee1ee98a812045b88b636"
P3_DIR = ROOT / "dist" / "p3-55575319"
INCUMBENT_DIR = ROOT / "dist" / "incumbent-6ad08fe"
PRODUCTION_MAIN = ROOT / "main.py"
SPLITS = {
    "generator_development": (13600, 13607),
    "validation": (13608, 13623),
    "holdout": (13624, 13639),
}
SEALED_SPLITS = frozenset({"holdout"})
SMOKE_SEEDS = (13600, 13601, 13602, 13603)
OPPONENTS = ("production", "incumbent")
COLLAPSE_DAYS = (3, 25)
ABS_FILTER = 500
BOOTSTRAP_N = 1000
BOOTSTRAP_SEED = 13608
SIGN_MIN_N = 8


class HoldoutLocked(RuntimeError):
    """CARD-EVAL-01 must not read the sealed holdout split."""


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
        raise HoldoutLocked("holdout split %s is sealed for CARD-EVAL-01" % split)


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


def wheat_net_from_action(action):
    net = 0
    market = (action or {}).get("market") or []
    for order in market:
        if not isinstance(order, (list, tuple)) or len(order) < 2:
            continue
        op, item = order[0], order[1]
        if item != "WHEAT":
            continue
        qty = int(order[2]) if len(order) > 2 else 0
        if op == "SELL":
            net += qty
        elif op == "BUY_PRODUCT":
            net -= qty
    return net


def game_key(seed, opponent, candidate_first):
    return "%s|%s|%s" % (int(seed), opponent, 1 if candidate_first else 0)


def paired_margin(margins):
    if not margins:
        return 0.0
    return sum(float(x) for x in margins) / len(margins)


def spearman(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0
    rx = [sorted(range(n), key=lambda i, seq=xs: seq[i]).index(i) for i in range(n)]
    ry = [sorted(range(n), key=lambda i, seq=ys: seq[i]).index(i) for i in range(n)]
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denx = sum((a - mx) ** 2 for a in rx) ** 0.5
    deny = sum((b - my) ** 2 for b in ry) ** 0.5
    if denx == 0 or deny == 0:
        return 0.0
    return num / (denx * deny)


def _percentile(sorted_xs, q):
    if not sorted_xs:
        return 0.0
    pos = (len(sorted_xs) - 1) * float(q)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_xs) - 1)
    frac = pos - lo
    return sorted_xs[lo] * (1.0 - frac) + sorted_xs[hi] * frac


def bootstrap_spearman(xs, ys, n_resamples=BOOTSTRAP_N, seed=BOOTSTRAP_SEED):
    rng = random.Random(int(seed))
    n = len(xs)
    stats = []
    for _ in range(int(n_resamples)):
        idx = [rng.randrange(n) for _ in range(n)]
        stats.append(spearman([xs[i] for i in idx], [ys[i] for i in idx]))
    stats.sort()
    return _percentile(stats, 0.025), _percentile(stats, 0.975)


def sign_agreement(xs, ys, abs_filter=ABS_FILTER):
    kept = 0
    agree = 0
    for x, y in zip(xs, ys):
        if abs(x) < abs_filter or abs(y) < abs_filter:
            continue
        kept += 1
        sx = 0 if x == 0 else (1 if x > 0 else -1)
        sy = 0 if y == 0 else (1 if y > 0 else -1)
        if sx == sy:
            agree += 1
    rate = (agree / kept) if kept else None
    return {"n": kept, "agree": agree, "rate": rate}


def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def cluster_wilson(margins):
    n = len(margins)
    wins = sum(1 for m in margins if m > 0)
    draws = sum(1 for m in margins if m == 0)
    losses = sum(1 for m in margins if m < 0)
    score = (wins + 0.5 * draws) / n if n else 0.0
    low, high = wilson_ci(wins + 0.5 * draws, n)
    mean_m = sum(margins) / n if n else 0.0
    return {
        "n": n,
        "wins": wins,
        "draws": draws,
        "losses": losses,
        "paired_score": score,
        "ci_low": low,
        "ci_high": high,
        "mean_paired_margin": mean_m,
    }


def matchup_verdict(ci_low, ci_high, mean_margin):
    if ci_low > 0.5 and mean_margin >= 0:
        return "STRICTLY_BETTER"
    if ci_high < 0.5:
        return "WORSE"
    return "INCONCLUSIVE"


def cvar10(values):
    if not values:
        return 0.0
    ordered = sorted(float(v) for v in values)
    k = max(1, math.ceil(len(ordered) * 0.1))
    return sum(ordered[:k]) / k


def nonzero_day_rate(daily_rows, role, lo=COLLAPSE_DAYS[0], hi=COLLAPSE_DAYS[1]):
    flags = []
    for rec in daily_rows:
        if rec.get("role") != role:
            continue
        day = int(rec.get("day", -1))
        if day < lo or day > hi:
            continue
        flags.append(abs(float(rec.get("net", 0) or 0)) > 0)
    if not flags:
        return {"n_days": 0, "n_nonzero": 0, "rate": 0.0}
    n_nz = sum(1 for x in flags if x)
    return {"n_days": len(flags), "n_nonzero": n_nz, "rate": n_nz / len(flags)}


def flatten_daily(games):
    rows = []
    for game in games:
        role = game.get("seat1_role")
        for item in game.get("daily_wheat_seat1") or []:
            rows.append({
                "seed": game.get("seed"),
                "opponent": game.get("opponent"),
                "candidate_first": game.get("candidate_first"),
                "role": role,
                "day": item.get("day"),
                "net": item.get("net"),
            })
    return rows


def cluster_table(games):
    by_seed = {}
    for game in games:
        seed = int(game["seed"])
        opp = game["opponent"]
        by_seed.setdefault(seed, {}).setdefault(opp, []).append(float(game["game_margin"]))
    rows = []
    for seed in sorted(by_seed):
        block = by_seed[seed]
        if "production" not in block or "incumbent" not in block:
            continue
        if len(block["production"]) < 2 or len(block["incumbent"]) < 2:
            continue
        x = paired_margin(block["production"])
        y = paired_margin(block["incumbent"])
        rows.append({"seed": seed, "x": x, "y": y})
    return rows


def decide_transfer(clusters, production_wilson, incumbent_wilson, sign_stats):
    xs = [r["x"] for r in clusters]
    ys = [r["y"] for r in clusters]
    rho = spearman(xs, ys)
    ci_lo, ci_hi = bootstrap_spearman(xs, ys) if len(xs) >= 2 else (0.0, 0.0)
    prod_v = matchup_verdict(
        production_wilson["ci_low"], production_wilson["ci_high"],
        production_wilson["mean_paired_margin"],
    )
    inc_v = matchup_verdict(
        incumbent_wilson["ci_low"], incumbent_wilson["ci_high"],
        incumbent_wilson["mean_paired_margin"],
    )
    wilson_disagree = (
        (prod_v == "STRICTLY_BETTER" and inc_v == "WORSE")
        or (inc_v == "STRICTLY_BETTER" and prod_v == "WORSE")
    )
    sign_fire = (
        sign_stats["rate"] is not None
        and sign_stats["n"] >= SIGN_MIN_N
        and sign_stats["rate"] < 0.70
    )
    spearman_fire = rho < 0.35 and ci_hi < 0.50
    confirmed = spearman_fire or sign_fire or wilson_disagree
    rejected = (
        rho >= 0.35
        and ci_lo >= 0.20
        and not wilson_disagree
    )
    if confirmed:
        verdict = "CONFIRMED"
    elif rejected:
        verdict = "REJECTED"
    else:
        verdict = "INCONCLUSIVE"
    return {
        "spearman": rho,
        "bootstrap_ci": [ci_lo, ci_hi],
        "sign": sign_stats,
        "production_verdict": prod_v,
        "incumbent_verdict": inc_v,
        "wilson_qualitative_disagreement": wilson_disagree,
        "triggers": {
            "spearman_fire": spearman_fire,
            "sign_fire": sign_fire,
            "wilson_disagree": wilson_disagree,
        },
        "hypothesis_verdict": verdict,
    }
