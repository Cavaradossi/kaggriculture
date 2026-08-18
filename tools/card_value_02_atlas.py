#!/usr/bin/env python3
"""CARD-VALUE-02 offline production-state value atlas. Does not import as policy."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
import time
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

ENGINE_SHA = "fb9215c5e21a25243e2d13e75b3d70a79cf7d78fff150a90f1bb5eacf9ba2bcf"
SAMPLE_DAYS = (3, 5, 8, 11, 14, 18, 22, 25)
OPTIONS = (
    "continue",
    "sell_available",
    "withhold",
    "buy_land",
    "hire",
    "crop_posture",
    "animal_posture",
)
HORIZONS = (1, 2, 4, 8, "terminal")
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "card_value_02")
BLOB_DIR = os.path.join(ROOT, "replay", "card_value_02")
PREREG = os.path.join(
    ROOT, "src", "agent", "experiments", "prereg", "card_value_02_atlas.json",
)


def write_json(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str)
        fh.write("\n")


def append_jsonl(path, rec):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, default=str) + "\n")
        fh.flush()


def load_jsonl(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def require_engine():
    import kaggle_environments.envs.kaggriculture.kaggriculture as kag
    got = hashlib.sha256(open(kag.__file__, "rb").read()).hexdigest()
    if got != ENGINE_SHA:
        raise SystemExit("engine hash %s != pin %s" % (got, ENGINE_SHA))
    return got


def phase_of(day):
    day = int(day)
    if day <= 5:
        return "early"
    if day <= 14:
        return "mid"
    if day <= 22:
        return "late"
    return "liquidation"


def spearman(xs, ys):
    n = len(xs)
    if n < 2:
        return 0.0
    if len(set(xs)) < 2 or len(set(ys)) < 2:
        return 0.0
    rx = [sorted(range(n), key=lambda i: xs[i]).index(i) for i in range(n)]
    ry = [sorted(range(n), key=lambda i: ys[i]).index(i) for i in range(n)]
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denx = sum((a - mx) ** 2 for a in rx) ** 0.5
    deny = sum((b - my) ** 2 for b in ry) ** 0.5
    if denx == 0 or deny == 0:
        return 0.0
    return num / (denx * deny)


def ndcg_at_k(true_vals, pred_scores, k=3):
    n = len(true_vals)
    if n == 0:
        return 0.0
    k = min(int(k), n)
    order_true = sorted(range(n), key=lambda i: true_vals[i], reverse=True)
    gains = [0.0] * n
    for rank, i in enumerate(order_true):
        gains[i] = 1.0 / (rank + 1)
    dcg = 0.0
    order_pred = sorted(range(n), key=lambda i: pred_scores[i], reverse=True)
    for r, i in enumerate(order_pred[:k]):
        dcg += gains[i] / _log2(r + 2)
    idcg = 0.0
    ideal = sorted(gains, reverse=True)
    for r in range(k):
        idcg += ideal[r] / _log2(r + 2)
    return dcg / idcg if idcg else 0.0


def _log2(x):
    from math import log2
    return log2(x)


def market_price_map(market):
    out = {}
    if not isinstance(market, dict):
        return out
    products = market.get("products") or market.get("goods") or {}
    if isinstance(products, dict):
        for item, rec in products.items():
            if isinstance(rec, dict):
                price = rec.get("price", rec.get("sell_price"))
            else:
                price = rec
            try:
                out[str(item)] = float(price or 0)
            except (TypeError, ValueError):
                out[str(item)] = 0.0
        return out
    if isinstance(products, list):
        for rec in products:
            if not isinstance(rec, dict):
                continue
            item = rec.get("product") or rec.get("item") or rec.get("name")
            try:
                out[str(item)] = float(rec.get("price") or 0)
            except (TypeError, ValueError):
                out[str(item)] = 0.0
    return out


def mark_to_market(shed, market):
    prices = market_price_map(market)
    total = 0.0
    for item, qty in (shed or {}).items():
        try:
            total += float(qty or 0) * float(prices.get(str(item), 0.0) or 0.0)
        except (TypeError, ValueError):
            continue
    return total


def observable_terminal_score(root, option):
    """Online-observable heuristic: cash spread plus option-adjusted shed MTM."""
    cash = float(root.get("cash") or 0)
    opp = float(root.get("opp_cash") or 0)
    nav = cash - opp
    shed = (root.get("own_private") or {}).get("shed") or {}
    market = (root.get("public_obs") or {}).get("market")
    mtm = mark_to_market(shed, market)
    if option == "sell_available":
        return nav + mtm
    if option == "withhold":
        return nav
    if option == "buy_land":
        return nav + 0.5 * mtm - (1000.0 if cash >= 1000 else 0.0)
    if option == "hire":
        return nav + 0.5 * mtm - 150.0
    if option == "crop_posture":
        return nav + 0.5 * mtm - 40.0
    if option == "animal_posture":
        return nav + 0.5 * mtm - 300.0
    return nav + 0.5 * mtm


def encode_obs_value(obs):
    from tools.obs_codec import encode_observation
    return encode_observation(obs)


def harness_state(env, seat):
    getter = getattr(env, "_Environment__get_shared_state", None)
    if callable(getter):
        return getter(int(seat))
    return env.state[int(seat)]


def encode_obs(env, seat):
    from tools.obs_codec import encode_observation
    data = encode_observation(harness_state(env, seat).observation)
    data["player"] = int(seat)
    return data


def farm_money(env, player):
    from tools.obs_codec import farm_money as _fm
    return _fm(env, player)


def action_digest(action):
    return hashlib.sha256(
        json.dumps(action, sort_keys=True, default=str).encode()
    ).hexdigest()


def wrap_macro(base_fn, macro):
    def agent(observation, configuration):
        raw = base_fn(observation, configuration)
        act = dict(raw) if isinstance(raw, dict) else {
            "farmer": ["PASS"], "hands": [], "market": [],
        }
        market = [list(o) for o in (act.get("market") or []) if isinstance(o, list)]
        obs = observation if isinstance(observation, dict) else encode_obs_value(observation)
        private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
        shed = dict(private.get("shed") or {})
        farm = _farm_of(obs)
        money = float(farm.get("money", 0) or 0)
        if macro == "sell_available":
            have = {o[1] for o in market if len(o) >= 2 and o[0] == "SELL"}
            for item, n in shed.items():
                n = int(n or 0)
                if n > 0 and item not in have:
                    market.append(["SELL", item, n])
        elif macro == "withhold":
            market = [o for o in market if not o or o[0] != "SELL"]
        elif macro == "buy_land":
            if money >= 1000 and not any(o and o[0] == "BUY_LAND" for o in market):
                market.append(["BUY_LAND"])
        elif macro == "hire":
            if not any(o and o[0] == "HIRE" for o in market):
                market.append(["HIRE"])
        elif macro == "crop_posture":
            if money >= 10:
                market.append(["BUY_SEED", "WHEAT", 4])
        elif macro == "animal_posture":
            if money >= 300:
                market.append(["BUY_ANIMAL", "GOOSE", 1])
        act["market"] = market[:10]
        return act
    return agent


def _farm_of(obs):
    player = int(obs.get("player", 0) or 0)
    farms = obs.get("farms") or []
    return farms[player] if player < len(farms) and isinstance(farms[player], dict) else {}


def make_isolated(path):
    from tools.crop_mix_search import IsolatedFileAgent
    return IsolatedFileAgent(os.path.abspath(path))


def close_maybe(fn):
    close = getattr(fn, "close", None)
    if callable(close):
        close()


class IsolatedPair:
    """Two IsolatedFileAgent processes so each seat has its own policy session."""

    def __init__(self, own_path, opp_path):
        self.own = make_isolated(own_path)
        self.opp = make_isolated(opp_path)
        self.history = []

    def close(self):
        close_maybe(self.own)
        close_maybe(self.opp)

    def step(self, env, cfg, record=True, own_wrap=None):
        raw0 = harness_state(env, 0).observation
        raw1 = harness_state(env, 1).observation
        if record:
            self.history.append((encode_obs(env, 0), encode_obs(env, 1)))
        own_fn = own_wrap(self.own) if own_wrap else self.own
        a0 = own_fn(raw0, cfg)
        a1 = self.opp(raw1, cfg)
        env.step([a0, a1])
        return a0, a1

    def warmup(self, history, cfg):
        for o0, o1 in history:
            self.own(o0, cfg)
            self.opp(o1, cfg)


def source_paths(source, p3_main):
    prod_path = os.path.join(ROOT, "main.py")
    p3_path = os.path.abspath(p3_main)
    if source == "production":
        return prod_path, prod_path
    if source == "p3":
        if not os.path.isfile(p3_path):
            raise FileNotFoundError("P3 main.py not found: %s" % p3_path)
        return p3_path, prod_path
    raise ValueError("unknown source %s" % source)


def at_day(env, day):
    obs = encode_obs(env, 0)
    return int(obs.get("day") or 0) == int(day) and int(obs.get("hour") or 0) == 0


def past_day(env, day):
    return int(encode_obs(env, 0).get("day") or 0) > int(day)


def advance_to_day(env, pair, day, cfg):
    while True:
        if at_day(env, day):
            return True
        if past_day(env, day) or getattr(env, "done", False):
            return False
        pair.step(env, cfg, record=True)
        if getattr(env, "done", False):
            return False


def snapshot_root(env, seat, meta):
    from tools.obs_codec import encode_observation
    obs = encode_obs(env, seat)
    farm = (obs.get("farms") or [{}])[int(seat)] if obs.get("farms") else {}
    private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
    blob = pickle.dumps(env, protocol=4)
    rec = {
        "engine": "1.32.6",
        "seed": meta["seed"],
        "source": meta["source"],
        "day": int(obs.get("day", 0) or 0),
        "hour": int(obs.get("hour", 0) or 0),
        "seat": int(seat),
        "phase": phase_of(obs.get("day", 0) or 0),
        "public_obs": {
            "day": obs.get("day"),
            "hour": obs.get("hour"),
            "farms": obs.get("farms"),
            "market": obs.get("market"),
            "town": obs.get("town"),
        },
        "own_private": {
            "shed": dict(private.get("shed") or {}),
            "seeds": dict(private.get("seeds") or {}),
        },
        "privileged_full_state_hash": hashlib.sha256(blob).hexdigest(),
        "cash": farm_money(env, seat),
        "opp_cash": farm_money(env, 1 - int(seat)),
        "land": list(farm.get("unlocked_quadrants") or ["NW"]),
        "status": [env.state[0].status, env.state[1].status],
        "player_encoded": encode_observation(env.state[int(seat)].observation).get("player"),
    }
    return rec, blob


def _horizon_turns(days):
    from src.agent.constants import TURNS_PER_DAY
    return 720 if days == "terminal" else max(1, int(days) * TURNS_PER_DAY)


def _status_crash(env):
    return any(
        str(s).upper() in ("ERROR", "INVALID", "TIMEOUT")
        for s in (env.state[0].status, env.state[1].status)
    )


def rollout_option(blob, history, own_path, opp_path, option, days, cfg):
    pair = IsolatedPair(own_path, opp_path)
    try:
        pair.warmup(history, cfg)
        env = pickle.loads(blob)
        cfg = getattr(env, "configuration", cfg)
        wrap = (lambda base: wrap_macro(base, option)) if option != "continue" else None
        crash = False
        for _ in range(_horizon_turns(days)):
            if getattr(env, "done", False):
                break
            pair.step(env, cfg, record=False, own_wrap=wrap)
            crash = _status_crash(env)
            if crash:
                break
        own = farm_money(env, 0)
        opp = farm_money(env, 1)
        return {
            "own": own,
            "opp": opp,
            "game_margin": own - opp,
            "legal": not crash,
            "crash": crash,
        }
    finally:
        pair.close()


def option_action_hash(blob, history, own_path, opp_path, option, cfg, steps=24):
    pair = IsolatedPair(own_path, opp_path)
    try:
        pair.warmup(history, cfg)
        env = pickle.loads(blob)
        cfg = getattr(env, "configuration", cfg)
        wrap = (lambda base: wrap_macro(base, option)) if option != "continue" else None
        hasher = hashlib.sha256()
        for _ in range(int(steps)):
            if getattr(env, "done", False):
                break
            a0, _a1 = pair.step(env, cfg, record=False, own_wrap=wrap)
            hasher.update(json.dumps(a0, sort_keys=True, default=str).encode())
        return hasher.hexdigest()
    finally:
        pair.close()


def fork_suffix(blob, pair, cfg, steps=24):
    env = pickle.loads(blob)
    digests = []
    for _ in range(int(steps)):
        if getattr(env, "done", False):
            break
        a0, a1 = pair.step(env, cfg, record=False)
        digests.append((action_digest(a0), action_digest(a1)))
    return digests


def unforked_suffix(seed, own_path, opp_path, day, cfg, steps=24):
    from kaggle_environments import make
    pair = IsolatedPair(own_path, opp_path)
    try:
        env = make("kaggriculture", configuration={"seed": int(seed)})
        cfg = env.configuration
        if not advance_to_day(env, pair, day, cfg):
            return None
        digests = []
        for _ in range(int(steps)):
            if getattr(env, "done", False):
                break
            a0, a1 = pair.step(env, cfg, record=False)
            digests.append((action_digest(a0), action_digest(a1)))
        return digests
    finally:
        pair.close()


def label_state(blob, history, own_path, opp_path, cfg, horizons):
    labels = {}
    crashes = 0
    for option in OPTIONS:
        labels[option] = {}
        for hz in horizons:
            row = rollout_option(blob, history, own_path, opp_path, option, hz, cfg)
            labels[option][str(hz)] = row
            if row.get("crash"):
                crashes += 1
    by_h = {}
    for hz in horizons:
        key = str(hz)
        ranked = sorted(
            OPTIONS,
            key=lambda m: labels[m][key]["game_margin"],
            reverse=True,
        )
        by_h[key] = ranked
        best = labels[ranked[0]][key]["game_margin"]
        for i, m in enumerate(ranked):
            labels[m][key]["rank"] = i
            labels[m][key]["regret"] = best - labels[m][key]["game_margin"]
    return labels, by_h, crashes


def job_key(seed, source, day, seat):
    return "%s|%s|%s|%s" % (seed, source, day, seat)


def plan_jobs(seeds, sources, days, limit):
    jobs = []
    for seed in seeds:
        for source in sources:
            for day in days:
                jobs.append((int(seed), source, int(day), 0))
                if limit and len(jobs) >= int(limit):
                    return jobs
    return jobs


def tie_or_no_effect(labels):
    margins = [labels[m]["terminal"]["game_margin"] for m in OPTIONS]
    spread = max(margins) - min(margins)
    return spread <= 1e-9, spread


def summarize(rows):
    by_stratum = defaultdict(list)
    hashes = defaultdict(set)
    n_crash = 0
    n_tie = 0
    n_rows = 0
    for rec in rows:
        n_rows += 1
        labels = rec.get("labels") or {}
        if not labels or "continue" not in labels:
            continue
        if any(labels[m]["terminal"].get("crash") for m in OPTIONS if m in labels):
            n_crash += 1
        is_tie, _spread = tie_or_no_effect(labels)
        if is_tie:
            n_tie += 1
        true_m = [labels[m]["terminal"]["game_margin"] for m in OPTIONS]
        cash_s = [labels[m]["terminal"]["own"] for m in OPTIONS]
        obs_s = [observable_terminal_score(rec, m) for m in OPTIONS]
        stratum = "%s|%s" % (rec.get("source"), rec.get("phase"))
        by_stratum[stratum].append({
            "spearman_obs": spearman(true_m, obs_s),
            "spearman_cash": spearman(true_m, cash_s),
            "ndcg_obs": ndcg_at_k(true_m, obs_s, 3),
            "ndcg_cash": ndcg_at_k(true_m, cash_s, 3),
            "regret_obs": _top1_regret(true_m, obs_s),
            "regret_cash": _top1_regret(true_m, cash_s),
            "tie": is_tie,
        })
        for name, digest in (rec.get("option_hashes") or {}).items():
            hashes[stratum].add(digest)
    strata = {}
    for key, items in by_stratum.items():
        nontie = [x for x in items if not x["tie"]]
        strata[key] = {
            "n": len(items),
            "n_nontie": len(nontie),
            "n_distinct_option_hashes": len(hashes.get(key) or []),
            "macro_spearman_obs": _mean([x["spearman_obs"] for x in nontie]),
            "macro_spearman_cash": _mean([x["spearman_cash"] for x in nontie]),
            "ndcg3_obs": _mean([x["ndcg_obs"] for x in nontie]),
            "median_top1_regret_obs": _median([x["regret_obs"] for x in nontie]),
            "median_top1_regret_cash": _median([x["regret_cash"] for x in nontie]),
        }
    nontie_all = [x for xs in by_stratum.values() for x in xs if not x["tie"]]
    return {
        "n": n_rows,
        "n_crash": n_crash,
        "n_tie": n_tie,
        "no_effect_rate": (n_tie / n_rows) if n_rows else None,
        "pooled_spearman_obs": _mean([x["spearman_obs"] for x in nontie_all]),
        "pooled_spearman_cash": _mean([x["spearman_cash"] for x in nontie_all]),
        "macro_spearman_obs_over_strata": _mean([
            v["macro_spearman_obs"] for v in strata.values()
            if v["macro_spearman_obs"] is not None
        ]),
        "strata": strata,
        "note": "pooled metrics cannot promote; smoke cannot be called teacher success",
    }


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return (sum(xs) / len(xs)) if xs else None


def _median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    mid = len(xs) // 2
    if len(xs) % 2:
        return xs[mid]
    return 0.5 * (xs[mid - 1] + xs[mid])


def _top1_regret(true_vals, pred_scores):
    pred_i = max(range(len(pred_scores)), key=lambda i: pred_scores[i])
    best = max(true_vals)
    return best - true_vals[pred_i]


def smoke_gates(summary, fork_ok, distinct_ok, n_states):
    reasons = []
    if not fork_ok:
        reasons.append("fork_inequivalence")
    if not distinct_ok:
        reasons.append("options_not_action_hash_distinct")
    if n_states > 100:
        reasons.append("smoke_exceeded_100_states")
    if summary.get("n_crash"):
        reasons.append("crash")
    strata = summary.get("strata") or {}
    coverage = {
        key: strata.get(key, {}).get("n", 0)
        for source in ("production", "p3")
        for key in (
            "%s|early" % source, "%s|mid" % source,
            "%s|late" % source, "%s|liquidation" % source,
        )
    }
    return {
        "fork_ok": fork_ok,
        "distinct_ok": distinct_ok,
        "n_states": n_states,
        "stratum_counts": coverage,
        "enter_validation": False,
        "reasons": reasons,
        "note": (
            "Smoke does not enter validation. Enter-validation still needs "
            ">=30 non-tie states and >=3 distinct options per key stratum."
        ),
    }


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="smoke", choices=("smoke", "train", "validate"))
    ap.add_argument("--seeds", default="13000-13003")
    ap.add_argument("--days", default="3,5,8,11,14,18,22,25")
    ap.add_argument("--sources", default="production")
    ap.add_argument("--limit", type=int, default=32)
    ap.add_argument("--fork-turns", type=int, default=24)
    ap.add_argument("--hash-turns", type=int, default=16)
    ap.add_argument("--horizons", default="terminal")
    ap.add_argument("--p3-main", default=os.path.join(ROOT, "..", ".wt_p3_port", "main.py"))
    ap.add_argument("--skip-labels", action="store_true")
    return ap.parse_args()


def parse_seeds(spec):
    spec = str(spec).strip()
    if "-" in spec and "," not in spec:
        lo, hi = spec.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(x) for x in spec.split(",") if x.strip()]


def parse_days(spec):
    return [int(x) for x in str(spec).split(",") if x.strip()]


def parse_horizons(spec):
    out = []
    for part in str(spec).split(","):
        part = part.strip()
        if part == "terminal":
            out.append("terminal")
        else:
            out.append(int(part))
    return tuple(out) or ("terminal",)


def main():
    args = parse_args()
    if args.mode == "validate":
        raise SystemExit("validation is sealed until train/smoke gates pass")
    require_engine()
    seeds = parse_seeds(args.seeds)
    if args.mode == "smoke":
        if min(seeds) < 13000 or max(seeds) > 13031:
            raise SystemExit("smoke must use generator_development seeds 13000-13031")
        if args.limit > 100:
            raise SystemExit("smoke limit must be <=100")
    if args.mode == "train" and (min(seeds) < 13032 or max(seeds) > 13095):
        raise SystemExit("train must use evaluator_train seeds 13032-13095")
    days = parse_days(args.days)
    sources = [s.strip() for s in args.sources.split(",") if s.strip()]
    horizons = parse_horizons(args.horizons)
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(BLOB_DIR, exist_ok=True)
    jobs = plan_jobs(seeds, sources, days, args.limit)
    jsonl = os.path.join(RESULTS, "%s.jsonl" % args.mode)
    out_path = os.path.join(RESULTS, "%s.json" % args.mode)
    prior = load_jsonl(jsonl)
    by_key = {rec["key"]: rec for rec in prior if rec.get("key")}
    rows = list(by_key.values())
    fork_ok = True
    fork_fail = None
    distinct_global = set()
    t0 = time.perf_counter()
    from kaggle_environments import make
    cfg = {}
    for seed, source, day, seat in jobs:
        key = job_key(seed, source, day, seat)
        if key in by_key:
            distinct_global.update((by_key[key].get("option_hashes") or {}).values())
            continue
        own_path, opp_path = source_paths(source, args.p3_main)
        pair = IsolatedPair(own_path, opp_path)
        try:
            env = make("kaggriculture", configuration={"seed": int(seed)})
            cfg = env.configuration
            ok = advance_to_day(env, pair, day, cfg)
            if not ok:
                rec = {"key": key, "seed": seed, "source": source, "day": day,
                       "status": "ADVANCE_FAILED"}
                append_jsonl(jsonl, rec)
                by_key[key] = rec
                rows.append(rec)
                print("advance_failed", key, flush=True)
                continue
            history = list(pair.history)
            meta = {"seed": seed, "source": source}
            rec, blob = snapshot_root(env, seat, meta)
            rec["key"] = key
            rec["n_warmup_turns"] = len(history)
            blob_path = os.path.join(BLOB_DIR, key.replace("|", "_") + ".pkl")
            with open(blob_path, "wb") as fh:
                fh.write(blob)
            rec["blob"] = blob_path
            rec["fork_match"] = None
            rec["fork_n"] = 0
            if args.fork_turns > 0:
                forked = fork_suffix(blob, pair, cfg, steps=args.fork_turns)
                live = unforked_suffix(
                    seed, own_path, opp_path, day, cfg, steps=args.fork_turns,
                )
                rec["fork_match"] = bool(live is not None and forked == live)
                rec["fork_n"] = len(forked)
                if not rec["fork_match"]:
                    fork_ok = False
                    fork_fail = key
            option_hashes = {}
            if args.hash_turns > 0:
                for option in OPTIONS:
                    option_hashes[option] = option_action_hash(
                        blob, history, own_path, opp_path, option, cfg,
                        steps=args.hash_turns,
                    )
            rec["option_hashes"] = option_hashes
            distinct_global.update(option_hashes.values())
            rec["n_distinct_options"] = len(set(option_hashes.values()))
            if not args.skip_labels:
                labels, ranks, crashes = label_state(
                    blob, history, own_path, opp_path, cfg, horizons,
                )
                rec["labels"] = labels
                rec["ranks"] = ranks
                rec["label_crashes"] = crashes
                is_tie, spread = tie_or_no_effect(labels)
                rec["tie"] = is_tie
                rec["margin_spread"] = spread
            rec["obs_eval"] = {
                option: observable_terminal_score(rec, option) for option in OPTIONS
            }
            slim = {k: rec[k] for k in rec if k != "public_obs"}
            append_jsonl(jsonl, slim)
            by_key[key] = slim
            rows.append(slim)
            print(
                "atlas %s fork=%s cash=%s/%s distinct=%s spread=%s" % (
                    key,
                    rec.get("fork_match"),
                    rec.get("cash"),
                    rec.get("opp_cash"),
                    rec.get("n_distinct_options"),
                    rec.get("margin_spread"),
                ),
                flush=True,
            )
            if not fork_ok:
                break
        finally:
            pair.close()

    labeled = [r for r in rows if r.get("labels")]
    summary = summarize(labeled) if labeled else {
        "n": len(rows), "note": "no labels yet",
    }
    distinct_ok = len(distinct_global) >= 3
    gates = smoke_gates(summary, fork_ok, distinct_ok, len(rows))
    if fork_fail:
        gates["fork_fail_key"] = fork_fail
        gates["stop"] = "fork_inequivalence"
    payload = {
        "experiment_id": "CARD-VALUE-02",
        "mode": args.mode,
        "prereg": PREREG,
        "n_jobs": len(jobs),
        "n_done": len(rows),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "engine_sha": ENGINE_SHA,
        "summary": summary,
        "gates": gates,
        "forbid": "smoke/pooled correlation is not teacher success; no upload",
    }
    write_json(out_path, payload)
    print("wrote %s n=%d fork_ok=%s" % (out_path, len(rows), fork_ok))
    if not fork_ok:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
