#!/usr/bin/env python3
"""RESIDUAL-SUPPLY-FORECAST-002. Offline. Does not change production."""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.lib.prices import price_for, _PRICE_FLOOR  # noqa: E402
from src.agent.opponent_tracker import TRACKED, _own_net_supply, town_consume_units  # noqa: E402
from tools.obs_codec import encode_observation  # noqa: E402
from tools.opp_forecast_v2_common import (  # noqa: E402
    CVAR_ALPHA, L_MEAN, PRIMARY, PRODUCT_GATE0, PRODUCT_GATE1, SMOKE_SEEDS,
    HoldoutLocked, assert_split_readable, interval_gate_ok, is_ood_day, load_prereg,
    nonzero_primary_rate, pinball, quantile, require_engine, seeds_for_split,
    split_for_seed, stratum_for_day, winkler, write_json,
)

RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "opp_forecast_v2")


def _inv(obs):
    market = obs.get("market") or {}
    inv = market.get("inventory") if isinstance(market, dict) else None
    return dict(inv) if isinstance(inv, dict) else {}


def _town_shops(obs):
    town = obs.get("town") or {}
    shops = town.get("unlocked_shops") if isinstance(town, dict) else town
    return list(shops) if isinstance(shops, (list, tuple)) else []


def _unit_shed_delta(action, product):
    delta = 0
    units = [action.get("farmer") or []]
    units.extend(action.get("hands") or [])
    for unit in units:
        if not isinstance(unit, (list, tuple)) or not unit:
            continue
        op = unit[0]
        if op == "FERTILIZE" and product == "FERTILIZER":
            delta -= 1
        elif op == "COLLECT_FERTILIZER" and product == "FERTILIZER":
            delta += 1
        elif op == "PICKUP" and len(unit) > 1 and unit[1] == product:
            delta -= int(unit[2]) if len(unit) > 2 else 1
        elif op == "DROP" and len(unit) > 1 and unit[1] == product:
            delta += int(unit[2]) if len(unit) > 2 else 1
    return delta


def _clamp_sell_net(net, action, obs):
    shed = dict(((obs.get("private") or {}).get("shed")) or {})
    out = dict(net)
    for product, qty in list(out.items()):
        if qty <= 0:
            continue
        available = int(shed.get(product, 0) or 0) + _unit_shed_delta(action, product)
        out[product] = min(qty, max(0, available))
    return out


def _visible_sells(own_sell, opp_sell, inv, product):
    own_v = opp_v = 0
    o, p = int(own_sell), int(opp_sell)
    inv = int(inv)
    while o or p:
        px = price_for(product, inv) or 1
        if o:
            if px > 1:
                inv += 1
                own_v += 1
            o -= 1
        if p:
            if px > 1:
                inv += 1
                opp_v += 1
            p -= 1
    return own_v, opp_v


def _inventory_affecting_nets(our_net, opp_net, prev_inv):
    our_vis, opp_vis = {}, {}
    for product in TRACKED:
        our = int((our_net or {}).get(product, 0))
        opp = int((opp_net or {}).get(product, 0))
        our_sell, our_buy = max(our, 0), max(-our, 0)
        opp_sell, opp_buy = max(opp, 0), max(-opp, 0)
        own_v, opp_v = _visible_sells(our_sell, opp_sell, (prev_inv or {}).get(product, 0), product)
        our_vis[product] = own_v - our_buy
        opp_vis[product] = opp_v - opp_buy
    return our_vis, opp_vis


def _artifact_paths():
    from tools.eval_local_field import ensure_incumbent_artifact
    prod = os.path.join(ROOT, "main.py")
    inc = ensure_incumbent_artifact()
    if os.path.normcase(os.path.abspath(inc)) == os.path.normcase(os.path.abspath(prod)):
        raise RuntimeError("incumbent path collapsed onto in-tree production")
    return prod, inc


def collect_episode(seed):
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from tools.obs_codec import farm_money
    from tools.winrate_gate import IsolatedFileAgent

    require_engine()
    split = split_for_seed(seed)
    if split is None:
        raise ValueError("seed %s is not in CARD-OPP-02 registry" % seed)
    assert_split_readable(split)
    set_run_mode(RunMode.LOCAL_DEV)
    prod_path, inc_path = _artifact_paths()
    pending = None
    daily = {}
    mismatches = []
    acts_seen = [0, 0]

    def apply_conservation(obs0):
        nonlocal pending
        if pending is None:
            return
        our_net, opp_net, prev_step, prev_shops, prev_inv_p = pending
        inv = _inv(obs0)
        for product in TRACKED:
            if product not in inv or product not in prev_inv_p:
                continue
            try:
                d_inv = int(inv[product]) - int(prev_inv_p[product])
            except (TypeError, ValueError):
                continue
            our_vis, opp_vis = _inventory_affecting_nets(our_net, opp_net, prev_inv_p)
            town_u = town_consume_units(product, prev_step, prev_shops)
            our_v = int(our_vis.get(product, 0))
            opp_v = int(opp_vis.get(product, 0))
            if d_inv - our_v + town_u != opp_v:
                our_sell = max(int(our_net.get(product, 0)), 0)
                opp_sell = max(int(opp_net.get(product, 0)), 0)
                own_only, _ = _visible_sells(
                    our_sell, opp_sell, prev_inv_p.get(product, 0), product,
                )
                our_buy = max(-int(our_net.get(product, 0)), 0)
                if our_buy and d_inv - own_only + town_u == opp_v:
                    our_v = own_only
                elif max(-int(opp_net.get(product, 0)), 0) and d_inv - our_v + town_u == max(opp_v, 0):
                    opp_v = max(int(opp_vis.get(product, 0)), 0)
            conserved = d_inv - our_v + town_u
            label = int(opp_net.get(product, 0))
            label_vis = opp_v
            px = price_for(product, prev_inv_p.get(product))
            claimed_sell = max(int(our_net.get(product, 0)), 0) + max(int(opp_net.get(product, 0)), 0)
            visible_sell = max(int(our_vis.get(product, 0)), 0) + max(int(opp_vis.get(product, 0)), 0)
            sell_blind = (px is not None and px <= _PRICE_FLOOR) or (claimed_sell > visible_sell)
            prev_day = int(prev_step) // 24
            key = (prev_day, product)
            rec = daily.setdefault(key, {
                "seed": int(seed),
                "split": split,
                "day": prev_day,
                "product": product,
                "label_net": 0,
                "conserved_net": 0,
                "sell_blind": False,
                "conservation_ready": True,
                "turns": 0,
                "mismatch_turns": 0,
            })
            rec["label_net"] += label
            rec["conserved_net"] += conserved
            rec["turns"] += 1
            if sell_blind:
                rec["sell_blind"] = True
            if (not sell_blind) and conserved != label_vis and int(opp_net.get(product, 0)) != 0:
                rec["mismatch_turns"] += 1
                mismatches.append({
                    "seed": int(seed), "day": prev_day, "hour": int(prev_step) % 24,
                    "product": product, "label": label_vis, "conserved": conserved,
                })
        pending = None

    def wrap(agent_fn, seat):
        def fn(observation, configuration):
            nonlocal pending
            enc = encode_observation(observation)
            if int(seat) == 0:
                apply_conservation(enc)
            act = agent_fn(observation, configuration)
            acts_seen[int(seat)] += 1
            if int(seat) == 0:
                day = int(enc.get("day", 0) or 0)
                hour = int(enc.get("hour", 0) or 0)
                pending = (
                    _clamp_sell_net(_own_net_supply(act), act, enc),
                    None,
                    day * 24 + hour,
                    _town_shops(enc),
                    _inv(enc),
                )
            else:
                if pending is None:
                    return act
                our_net, _, prev_step, shops, inv = pending
                pending = (
                    our_net,
                    _clamp_sell_net(_own_net_supply(act), act, enc),
                    prev_step, shops, inv,
                )
            return act
        return fn

    with IsolatedFileAgent(prod_path) as p0, IsolatedFileAgent(inc_path) as p1:
        p0.reset()
        p1.reset()
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run([wrap(p0, 0), wrap(p1, 1)])
        apply_conservation(encode_observation(env.state[0].observation))
        crash = any(str(s).upper() in ("ERROR", "INVALID", "TIMEOUT") for s in (
            env.state[0].status, env.state[1].status,
        ))
        cash0 = farm_money(env, 0)
        cash1 = farm_money(env, 1)
        turns = int(getattr(env, "steps", None) and (len(env.steps) - 1) or acts_seen[0])
    rows = []
    for rec in daily.values():
        rec["stratum"] = stratum_for_day(rec["day"])
        rec["ood"] = is_ood_day(rec["day"], rec["sell_blind"], rec["conservation_ready"])
        rec["crash"] = crash
        rows.append(rec)
    return {
        "seed": int(seed),
        "split": split,
        "crash": crash,
        "turns": turns,
        "cash0": cash0,
        "cash1": cash1,
        "mismatch_count": len(mismatches),
        "mismatches": mismatches[:20],
        "rows": rows,
    }


def _write_rows(path, rows):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        for rec in rows:
            fh.write(json.dumps(rec, default=str) + "\n")


def _load_rows(path):
    rows = []
    if not os.path.isfile(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _worker_seeds(seeds, conn):
    os.chdir(ROOT)
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    rows = []
    reports = []
    mismatch = 0
    try:
        for seed in seeds:
            report = collect_episode(int(seed))
            reports.append({k: report[k] for k in ("seed", "split", "crash", "turns", "mismatch_count", "cash0", "cash1")})
            mismatch += report["mismatch_count"]
            rows.extend(report["rows"])
            conn.send(("tick", {"seed": int(seed), "mismatch": report["mismatch_count"]}))
            if report["mismatch_count"]:
                break
    except Exception as exc:
        conn.send(("error", "%s: %s" % (type(exc).__name__, exc)))
        conn.close()
        return
    conn.send(("done", {"rows": rows, "reports": reports, "mismatch": mismatch}))
    conn.close()


def collect_seeds(seeds, workers=1):
    from tools.eval_local_field import ram_frac_used

    seeds = [int(s) for s in seeds]
    if ram_frac_used() >= 0.75:
        workers = 1
    if int(workers) <= 1 or len(seeds) == 1:
        rows, reports, mismatch = [], [], 0
        for seed in seeds:
            report = collect_episode(int(seed))
            reports.append({k: report[k] for k in ("seed", "split", "crash", "turns", "mismatch_count", "cash0", "cash1")})
            mismatch += report["mismatch_count"]
            rows.extend(report["rows"])
            if report["mismatch_count"]:
                break
        return rows, reports, mismatch
    workers = max(1, min(int(workers), 8, os.cpu_count() or 1))
    chunks = [[] for _ in range(workers)]
    for i, seed in enumerate(seeds):
        chunks[i % workers].append(seed)
    chunks = [c for c in chunks if c]
    ctx = mp.get_context("spawn")
    procs = []
    rows, reports, mismatch = [], [], 0
    for chunk in chunks:
        parent, child = ctx.Pipe(duplex=False)
        proc = ctx.Process(target=_worker_seeds, args=(chunk, child), daemon=False)
        proc.start()
        child.close()
        procs.append((proc, parent))
    try:
        live = list(procs)
        while live:
            remaining = []
            for proc, parent in live:
                while parent.poll():
                    kind, payload = parent.recv()
                    if kind == "error":
                        raise RuntimeError(payload)
                    if kind == "done":
                        rows.extend(payload["rows"])
                        reports.extend(payload["reports"])
                        mismatch += payload["mismatch"]
                        proc.join(timeout=5)
                        parent.close()
                        proc = None
                        break
                if proc is None:
                    continue
                if not proc.is_alive() and not parent.poll():
                    proc.join(timeout=1)
                    parent.close()
                    continue
                remaining.append((proc, parent))
            live = remaining
            if live:
                import time
                time.sleep(0.2)
    finally:
        for proc, parent in procs:
            if proc.is_alive():
                proc.join(timeout=2)
            if proc.is_alive():
                proc.terminate()
    return rows, reports, mismatch


def _history_points(series, day, L):
    prior = [row["label_net"] for row in series if row["day"] < day]
    yesterday = prior[-1] if prior else None
    mean_l = None
    if len(prior) >= L:
        mean_l = sum(prior[-L:]) / float(L)
    return yesterday, mean_l


def _group_seed_product(rows, product):
    grouped = defaultdict(list)
    for row in rows:
        if row["product"] != product:
            continue
        grouped[int(row["seed"])].append(row)
    for seed in grouped:
        grouped[seed].sort(key=lambda r: r["day"])
    return grouped


def fit_quantiles(train_rows, product):
    persist_res = []
    cand_res = []
    grouped = _group_seed_product(train_rows, product)
    for series in grouped.values():
        for row in series:
            if row.get("ood"):
                continue
            yesterday, mean_l = _history_points(series, row["day"], L_MEAN)
            if yesterday is None:
                continue
            persist_res.append(row["label_net"] - yesterday)
            if mean_l is None:
                continue
            cand_res.append(row["label_net"] - mean_l)
    return {
        "product": product,
        "split": "evaluator_train",
        "n_persist": len(persist_res),
        "n_candidate": len(cand_res),
        "persistence": {"q10": quantile(persist_res, 0.1), "q90": quantile(persist_res, 0.9)},
        "candidate": {"q10": quantile(cand_res, 0.1), "q90": quantile(cand_res, 0.9)},
    }


def score_rows(rows, fitted, product):
    grouped = _group_seed_product(rows, product)
    scored = []
    for series in grouped.values():
        for row in series:
            yesterday, mean_l = _history_points(series, row["day"], L_MEAN)
            item = dict(row)
            item["persistence_point"] = yesterday
            item["candidate_point"] = mean_l
            if yesterday is None:
                item["persistence_interval"] = None
            else:
                lo = yesterday + fitted["persistence"]["q10"]
                hi = yesterday + fitted["persistence"]["q90"]
                if hi < lo:
                    lo, hi = hi, lo
                item["persistence_interval"] = [lo, hi]
            if mean_l is None:
                item["candidate_interval"] = None
                if not item.get("ood"):
                    item["ood"] = True
                    item["ood_reason"] = "mean3_unavailable"
            else:
                lo = mean_l + fitted["candidate"]["q10"]
                hi = mean_l + fitted["candidate"]["q90"]
                if hi < lo:
                    lo, hi = hi, lo
                item["candidate_interval"] = [lo, hi]
            scored.append(item)
    return scored


def _metrics_for(scored, which):
    by_stratum = {name: [] for name in PRIMARY}
    extra = {"liquidation": [], "warmup_ood": []}
    for row in scored:
        interval = row.get("%s_interval" % which)
        if interval is None or row.get("ood"):
            continue
        y = row["label_net"]
        lo, hi = interval
        rec = {
            "interval_score": winkler(y, lo, hi, CVAR_ALPHA),
            "coverage": 1.0 if lo <= y <= hi else 0.0,
            "width": hi - lo,
            "pinball_0.1": pinball(y, lo, 0.1),
            "pinball_0.9": pinball(y, hi, 0.9),
        }
        name = row.get("stratum")
        if name in by_stratum:
            by_stratum[name].append(rec)
        elif name in extra:
            extra[name].append(rec)

    def _agg(items):
        if not items:
            return None
        n = float(len(items))
        return {
            "n": len(items),
            "interval_score": sum(x["interval_score"] for x in items) / n,
            "coverage": sum(x["coverage"] for x in items) / n,
            "mean_width": sum(x["width"] for x in items) / n,
            "pinball_0.1": sum(x["pinball_0.1"] for x in items) / n,
            "pinball_0.9": sum(x["pinball_0.9"] for x in items) / n,
        }

    strata = {name: _agg(items) for name, items in by_stratum.items()}
    present = [strata[name] for name in PRIMARY if strata[name]]
    macro = None
    if present:
        macro = {
            "interval_score": sum(x["interval_score"] for x in present) / len(present),
            "coverage": sum(x["coverage"] for x in present) / len(present),
            "mean_width": sum(x["mean_width"] for x in present) / len(present),
            "pinball_0.1": sum(x["pinball_0.1"] for x in present) / len(present),
            "pinball_0.9": sum(x["pinball_0.9"] for x in present) / len(present),
            "n_strata": len(present),
        }
    return {"macro": macro, "strata": strata, "extra": {k: _agg(v) for k, v in extra.items()}}


def coverage_counts(rows, product):
    counts = {name: 0 for name in PRIMARY}
    for row in rows:
        if row["product"] != product or row.get("ood"):
            continue
        name = row.get("stratum")
        if name in counts:
            counts[name] += 1
    return counts


def decide_wheat(dev_rows, val_rows, val_metrics, cons_ok, product=PRODUCT_GATE0):
    prereg = load_prereg()
    gates = prereg["gates"]
    counts = coverage_counts(dev_rows, product)
    before = all(
        counts[name] >= gates["before_validation"]["min_non_ood_days_per_primary_stratum"]
        for name in PRIMARY
    )
    reasons = []
    if not cons_ok:
        reasons.append("conservation_mismatch")
    if not before:
        reasons.append("dev_stratum_n=%s" % counts)
    deg = nonzero_primary_rate(val_rows, product)
    if deg["rate"] < gates["validation"]["wheat_nonzero_day_rate_min"]:
        reasons.append("degenerate_labels rate=%s" % deg["rate"])
        return False, reasons, counts, deg, True
    cand = val_metrics["candidate"]["macro"]
    pers = val_metrics["persistence"]["macro"]
    interval_ok, extra = interval_gate_ok(cand, pers, gates)
    reasons.extend(extra)
    strata_ok = True
    for name in PRIMARY:
        block = val_metrics["candidate"]["strata"].get(name)
        if block and block["coverage"] < gates["validation"]["no_primary_stratum_coverage_below"]:
            strata_ok = False
    if not strata_ok:
        reasons.append("stratum_coverage")
    passed = cons_ok and before and interval_ok and strata_ok
    return passed, reasons, counts, deg, False


def cmd_collect(args):
    require_engine()
    if args.split:
        assert_split_readable(args.split, unlock_holdout=args.unlock_holdout)
        seeds = seeds_for_split(args.split)
    else:
        seeds = [int(s) for s in args.seeds]
        for seed in seeds:
            split = split_for_seed(seed)
            if split is None:
                raise SystemExit("seed %s not registered" % seed)
            assert_split_readable(split, unlock_holdout=args.unlock_holdout)
    if args.smoke:
        seeds = [s for s in seeds if s in SMOKE_SEEDS] or list(SMOKE_SEEDS)
    rows, reports, mismatch = collect_seeds(seeds, workers=args.workers)
    path = os.path.join(RESULTS, args.out or "daily_rows.jsonl")
    existing = _load_rows(path)
    keep = {r["seed"] for r in rows}
    merged = [r for r in existing if r.get("seed") not in keep] + rows
    _write_rows(path, merged)
    summary = {
        "experiment_id": "RESIDUAL-SUPPLY-FORECAST-002",
        "seeds": seeds,
        "n_rows": len(rows),
        "mismatch_count": mismatch,
        "conservation_pass": mismatch == 0,
        "reports": reports,
    }
    write_json(os.path.join(RESULTS, args.summary or "conservation.json"), summary)
    print(json.dumps({
        "path": path, "n_rows": len(rows), "mismatch": mismatch,
        "conservation_pass": mismatch == 0,
    }))
    if mismatch:
        raise SystemExit(2)
    return rows


def cmd_fit(args):
    assert_split_readable("evaluator_train")
    rows = _load_rows(os.path.join(RESULTS, args.rows))
    train = [r for r in rows if r.get("split") == "evaluator_train"]
    if not train:
        raise SystemExit("no evaluator_train rows in %s" % args.rows)
    fitted = fit_quantiles(train, args.product)
    path = os.path.join(RESULTS, args.out or ("quantiles_%s.json" % args.product.lower()))
    write_json(path, fitted)
    print(json.dumps(fitted))
    return fitted


def cmd_score(args):
    assert_split_readable(args.split, unlock_holdout=args.unlock_holdout)
    if args.split == "holdout" and not args.unlock_holdout:
        raise HoldoutLocked("holdout is sealed")
    rows = _load_rows(os.path.join(RESULTS, args.rows))
    subset = [r for r in rows if r.get("split") == args.split]
    fitted = json.loads(open(os.path.join(RESULTS, args.quantiles), encoding="utf-8").read())
    scored = score_rows(subset, fitted, args.product)
    metrics = {
        "persistence": _metrics_for(scored, "persistence"),
        "candidate": _metrics_for(scored, "candidate"),
    }
    payload = {
        "experiment_id": "RESIDUAL-SUPPLY-FORECAST-002",
        "split": args.split,
        "product": args.product,
        "n": len(scored),
        "metrics": metrics,
        "nonzero": nonzero_primary_rate(subset, args.product),
    }
    write_json(os.path.join(RESULTS, args.out or ("score_%s_%s.json" % (args.product.lower(), args.split))), payload)
    print(json.dumps({"split": args.split, "product": args.product, "macro": {
        "persistence": metrics["persistence"]["macro"],
        "candidate": metrics["candidate"]["macro"],
    }}))
    return payload


def cmd_all(args):
    require_engine()
    _artifact_paths()
    workers = args.workers
    collect_splits = ["generator_development", "evaluator_train", "validation"]
    all_rows = []
    mismatch = 0
    reports = []
    for split in collect_splits:
        assert_split_readable(split)
        seeds = seeds_for_split(split)
        if args.smoke and split == "generator_development":
            seeds = list(SMOKE_SEEDS)
        elif args.smoke:
            continue
        rows, reps, miss = collect_seeds(seeds, workers=workers)
        all_rows.extend(rows)
        reports.extend(reps)
        mismatch += miss
        if miss:
            break
    _write_rows(os.path.join(RESULTS, "daily_rows.jsonl"), all_rows)
    cons = {
        "experiment_id": "RESIDUAL-SUPPLY-FORECAST-002",
        "mismatch_count": mismatch,
        "conservation_pass": mismatch == 0,
        "reports": reports,
        "n_rows": len(all_rows),
    }
    write_json(os.path.join(RESULTS, "conservation.json"), cons)
    if mismatch:
        write_json(os.path.join(RESULTS, "summary.json"), {
            "verdict": "DECIDED_REJECT", "reason": "conservation_mismatch", "conservation": cons,
            "holdout_unread": True, "e6_consumer": False,
        })
        print(json.dumps({"verdict": "DECIDED_REJECT", "reason": "conservation_mismatch"}))
        raise SystemExit(2)
    if args.smoke:
        write_json(os.path.join(RESULTS, "summary.json"), {
            "verdict": "SMOKE_CONSERVATION_PASS", "conservation": cons, "holdout_unread": True,
        })
        print(json.dumps({"smoke": True, "conservation_pass": True, "n_rows": len(all_rows)}))
        return
    train = [r for r in all_rows if r.get("split") == "evaluator_train"]
    dev = [r for r in all_rows if r.get("split") == "generator_development"]
    val = [r for r in all_rows if r.get("split") == "validation"]
    fitted = fit_quantiles(train, PRODUCT_GATE0)
    write_json(os.path.join(RESULTS, "quantiles_wheat.json"), fitted)
    scored = score_rows(val, fitted, PRODUCT_GATE0)
    wheat_metrics = {
        "persistence": _metrics_for(scored, "persistence"),
        "candidate": _metrics_for(scored, "candidate"),
    }
    write_json(os.path.join(RESULTS, "score_wheat_validation.json"), {
        "product": PRODUCT_GATE0, "split": "validation", "metrics": wheat_metrics,
        "nonzero": nonzero_primary_rate(val, PRODUCT_GATE0),
    })
    passed, reasons, counts, deg, degenerate = decide_wheat(dev, val, wheat_metrics, True)
    melon = None
    if passed and not degenerate:
        fitted_m = fit_quantiles(train, PRODUCT_GATE1)
        write_json(os.path.join(RESULTS, "quantiles_melon.json"), fitted_m)
        scored_m = score_rows(val, fitted_m, PRODUCT_GATE1)
        melon_metrics = {
            "persistence": _metrics_for(scored_m, "persistence"),
            "candidate": _metrics_for(scored_m, "candidate"),
        }
        write_json(os.path.join(RESULTS, "score_melon_validation.json"), {
            "product": PRODUCT_GATE1, "split": "validation", "metrics": melon_metrics,
        })
        melon_pass, melon_reasons, _, _, _ = decide_wheat(
            dev, val, melon_metrics, True, product=PRODUCT_GATE1,
        )
        melon = {
            "verdict": "PASS" if melon_pass else "MELON_INCONCLUSIVE",
            "reasons": melon_reasons,
            "metrics": melon_metrics,
        }
    if degenerate:
        verdict = "DECIDED_REJECT_DEGENERATE"
    elif passed:
        verdict = "DECIDED_ACCEPT"
    else:
        verdict = "DECIDED_REJECT"
    summary = {
        "experiment_id": "RESIDUAL-SUPPLY-FORECAST-002",
        "verdict": verdict,
        "reasons": reasons,
        "dev_stratum_n": counts,
        "nonzero_wheat_validation": deg,
        "wheat": wheat_metrics,
        "quantiles": fitted,
        "melon": melon,
        "holdout_unread": True,
        "e6_consumer": False,
        "market_bellman_consumer": False,
        "opp_01_holdout_unread": True,
        "eval_holdout_unread": True,
    }
    write_json(os.path.join(RESULTS, "summary.json"), summary)
    print(json.dumps({
        "verdict": verdict,
        "reasons": reasons,
        "nonzero": deg,
        "wheat_macro": {
            "persistence": wheat_metrics["persistence"]["macro"],
            "candidate": wheat_metrics["candidate"]["macro"],
        },
        "melon": None if melon is None else melon["verdict"],
    }))


def main(argv=None):
    parser = argparse.ArgumentParser(description="CARD-OPP-02 residual supply vs incumbent")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_c = sub.add_parser("collect")
    p_c.add_argument("--split", default="")
    p_c.add_argument("--seeds", nargs="*", default=[])
    p_c.add_argument("--smoke", action="store_true")
    p_c.add_argument("--workers", type=int, default=1)
    p_c.add_argument("--out", default="daily_rows.jsonl")
    p_c.add_argument("--summary", default="conservation.json")
    p_c.add_argument("--unlock-holdout", action="store_true")
    p_f = sub.add_parser("fit")
    p_f.add_argument("--rows", default="daily_rows.jsonl")
    p_f.add_argument("--product", default=PRODUCT_GATE0)
    p_f.add_argument("--out", default="")
    p_s = sub.add_parser("score")
    p_s.add_argument("--rows", default="daily_rows.jsonl")
    p_s.add_argument("--quantiles", required=True)
    p_s.add_argument("--split", default="validation")
    p_s.add_argument("--product", default=PRODUCT_GATE0)
    p_s.add_argument("--out", default="")
    p_s.add_argument("--unlock-holdout", action="store_true")
    p_a = sub.add_parser("all")
    p_a.add_argument("--workers", type=int, default=4)
    p_a.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "collect":
        cmd_collect(args)
    elif args.cmd == "fit":
        cmd_fit(args)
    elif args.cmd == "score":
        cmd_score(args)
    else:
        cmd_all(args)


if __name__ == "__main__":
    main()
