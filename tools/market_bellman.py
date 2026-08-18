#!/usr/bin/env python3
"""MARKET-BELLMAN-REPAIR-001. Offline. Does not change production."""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.lib.prices import price_for  # noqa: E402
from tools.market_bellman_common import (  # noqa: E402
    CVAR_ALPHA, ENGINE_SHA, MELON, MICRO_SEEDS, PRODUCT, RESIDUAL_TOL,
    SNAPSHOT_SEEDS, TYPES, beliefs_from_prereg, belief_weights, load_prereg,
    one_hot_belief, project_belief, require_engine,
)
from tools.obs_codec import encode_observation, farm_money  # noqa: E402
from tools.value_atlas_common import write_json  # noqa: E402

RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "market_bellman")


def _pass(market=None):
    return {"farmer": ["PASS"], "hands": [], "market": list(market or [])}


def market_inv(env, item=PRODUCT):
    m = env.state[0].observation.market
    if isinstance(m, dict):
        return int((m.get("inventory") or {}).get(item, 0) or 0)
    return int(m["inventory"][item])


def run_micros():
    from kaggle_environments import make

    require_engine()
    findings = []

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["price"]})
    i0 = market_inv(env)
    p_sell = price_for(PRODUCT, i0)
    p_buy = price_for(PRODUCT, i0 - 1)
    findings.append({
        "name": "buy_sell_price_path",
        "ok": p_sell is not None and p_buy is not None and p_buy >= p_sell,
        "I": i0, "p_sell": p_sell, "p_buy": p_buy,
    })

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["empty_sell"]})
    env.step([_pass([["SELL", PRODUCT, 3]]), _pass()])
    sell_i = market_inv(env)
    sell_cash = farm_money(env, 0)
    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["empty_sell"]})
    env.step([_pass(), _pass()])
    pass_i = market_inv(env)
    pass_cash = farm_money(env, 0)
    findings.append({
        "name": "sell_empty_shed_matches_pass",
        "ok": sell_i == pass_i and sell_cash == pass_cash,
        "sell_i": sell_i, "pass_i": pass_i,
    })

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["buy_sell"]})
    env.step([_pass(), _pass()])
    i_pass = market_inv(env)
    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["buy_sell"]})
    env.step([_pass([["BUY_PRODUCT", PRODUCT, 2]]), _pass()])
    i_after_buy = market_inv(env)
    shed = encode_observation(env.state[0].observation)["private"]["shed"]
    env.step([_pass([["SELL", PRODUCT, 2]]), _pass()])
    i_after_sell = market_inv(env)
    findings.append({
        "name": "buy_two_then_sell_two_vs_pass_and_town",
        "ok": i_after_buy == i_pass - 2 and int(shed.get(PRODUCT, 0) or 0) == 2
        and i_after_sell == i_after_buy + 2,
        "i_pass": i_pass, "i_after_buy": i_after_buy, "i_after_sell": i_after_sell,
    })

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["lockstep"]})
    env.step([_pass(), _pass()])
    i_pass = market_inv(env)
    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["lockstep"]})
    env.step([
        _pass([["BUY_PRODUCT", PRODUCT, 1]]),
        _pass([["BUY_PRODUCT", PRODUCT, 1]]),
    ])
    i_both = market_inv(env)
    findings.append({
        "name": "lockstep_both_buy_minus_two_vs_pass",
        "ok": i_both == i_pass - 2,
        "pass": i_pass, "both": i_both,
    })

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["order_cap"]})
    orders = [["BUY_SEED", "WHEAT", 1] for _ in range(12)]
    env.step([_pass(orders), _pass()])
    seeds = encode_observation(env.state[0].observation)["private"]["seeds"]
    wheat_seeds = int(seeds.get("WHEAT", 0) or 0)
    findings.append({
        "name": "order_cap_10_drops_tail",
        "ok": wheat_seeds == 10,
        "wheat_seeds": wheat_seeds,
    })

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["cash"]})
    cash = farm_money(env, 0)
    melon_seed = 80
    env.step([_pass([["BUY_SEED", MELON, 1000]]), _pass()])
    after_cash = farm_money(env, 0)
    bought = int(encode_observation(env.state[0].observation)["private"]["seeds"].get(MELON, 0) or 0)
    expected_n = int(cash // melon_seed)
    findings.append({
        "name": "cash_constraint_truncates_overbuy",
        "ok": bought == expected_n and abs(after_cash - (cash - expected_n * melon_seed)) < 1e-6,
        "cash": cash, "after": after_cash, "bought": bought, "expected_n": expected_n,
    })

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["town"]})
    i_a = market_inv(env, PRODUCT)
    for _ in range(24):
        env.step([_pass(), _pass()])
    i_b = market_inv(env, PRODUCT)
    findings.append({
        "name": "town_center_consumes_each_day",
        "ok": i_b < i_a,
        "before": i_a, "after_day": i_b,
    })

    env = make("kaggriculture", configuration={"seed": MICRO_SEEDS["terminal"]})
    env.step([_pass([["BUY_PRODUCT", PRODUCT, 1]]), _pass()])
    for _ in range(719):
        if getattr(env, "done", False):
            break
        env.step([_pass(), _pass()])
    reward = float(env.state[0].reward or 0)
    cash_end = farm_money(env, 0)
    findings.append({
        "name": "unsold_inventory_not_in_terminal_reward",
        "ok": abs(reward - cash_end) < 1e-6,
        "reward": reward, "cash": cash_end,
    })

    ok = all(bool(f["ok"]) for f in findings)
    return {
        "experiment_id": "MARKET-BELLMAN-REPAIR-001",
        "engine_sha": ENGINE_SHA,
        "micro_pass": ok,
        "mismatch": 0 if ok else sum(1 for f in findings if not f["ok"]),
        "findings": findings,
    }


def _model(prereg=None, horizon=None, sheds=None, n_buckets=None, orders=None):
    prereg = prereg or load_prereg()
    opp = prereg["opponent_transition"]
    st = prereg["state"]
    cells = beliefs_from_prereg(prereg)
    trans = [list(row) for row in opp["transition"]]
    emit = [int(opp["emission_wheat"][name]) for name in TYPES]
    i0 = int(st["market_I_wheat"]["I0"])
    width = int(st["market_I_wheat"]["bucket_width"])
    n_buckets = int(n_buckets if n_buckets is not None else st["market_I_wheat"]["n_buckets"])
    sheds = list(sheds if sheds is not None else st["own_shed_wheat"])
    orders = list(orders if orders is not None else st["orders_left"])
    h_full = int(horizon if horizon is not None else st["remaining_days"]["hi_full"])
    return {
        "prereg": prereg,
        "cells": cells,
        "trans": trans,
        "emit": emit,
        "i0": i0,
        "width": width,
        "n_buckets": n_buckets,
        "sheds": sheds,
        "orders": orders,
        "horizon": h_full,
        "alpha": float(prereg["operators"]["cvar"]["alpha"]),
    }


def inventory_of_bucket(model, ib):
    mid = model["n_buckets"] // 2
    return model["i0"] + (ib - mid) * model["width"]


def bucket_of_inventory(model, inv):
    mid = model["n_buckets"] // 2
    raw = int(round((inv - model["i0"]) / float(model["width"]))) + mid
    return max(0, min(model["n_buckets"] - 1, raw))


def snap_shed(model, own):
    best = model["sheds"][0]
    for level in model["sheds"]:
        if abs(level - own) < abs(best - own):
            best = level
    return best


def legal_qtys(own, orders):
    raw = [0, 1, 2, 4, own]
    return sorted({max(0, min(int(q), int(own), int(orders))) for q in raw})


def settle(q_own, q_opp, inv, product=PRODUCT):
    cash = 0.0
    o, p = int(q_own), int(q_opp)
    while o or p:
        px = float(price_for(product, inv) or 1)
        if o:
            cash += px
            if px > 1:
                inv += 1
            o -= 1
        if p:
            if px > 1:
                inv += 1
            p -= 1
    return cash, inv


def predictive_weights(model, cell):
    b = belief_weights(cell)
    pred = [0.0, 0.0, 0.0]
    for src, p_src in enumerate(b):
        for dst in range(3):
            pred[dst] += p_src * model["trans"][src][dst]
    return pred


def successor(model, rem, own, ib, orders, cell, q, type_next):
    inv = inventory_of_bucket(model, ib)
    cash, inv2 = settle(q, model["emit"][type_next], inv)
    own2 = snap_shed(model, own - q)
    ib2 = bucket_of_inventory(model, inv2)
    cell2 = one_hot_belief(type_next, model["cells"])
    return cash, (rem - 1, own2, ib2, orders, cell2)


def _cvar(payoffs, weights, alpha):
    pairs = sorted(zip(payoffs, weights), key=lambda x: x[0])
    remain = float(alpha)
    acc = 0.0
    mass = 0.0
    for payoff, weight in pairs:
        if remain <= 0:
            break
        take = min(weight, remain)
        acc += payoff * take
        mass += take
        remain -= take
    if mass <= 0:
        return min(payoffs) if payoffs else 0.0
    return acc / mass


def _score_q(model, values, rem, own, ib, orders, cell, q, operator):
    pred = predictive_weights(model, cell)
    payoffs = []
    weights = []
    for type_next, weight in enumerate(pred):
        cash, nxt = successor(model, rem, own, ib, orders, cell, q, type_next)
        cont = 0.0 if nxt[0] <= 0 else values[nxt]
        payoffs.append(cash + cont)
        weights.append(weight)
    if operator == "expected":
        return sum(p * w for p, w in zip(payoffs, weights))
    if operator == "robust":
        support = [p for p, w in zip(payoffs, weights) if w > 1e-15]
        return min(support) if support else min(payoffs)
    if operator == "cvar":
        return _cvar(payoffs, weights, model["alpha"])
    raise ValueError(operator)


def solve_operator(model, operator, values_next_override=None):
    """Fill V and greedy policy. Continuation is this table unless override (forbidden path)."""
    values = {}
    policy = {}
    sheds = model["sheds"]
    orders_list = model["orders"]
    cells = model["cells"]
    n_ib = model["n_buckets"]
    for rem in range(0, model["horizon"] + 1):
        for own in sheds:
            for ib in range(n_ib):
                for orders in orders_list:
                    for cell in cells:
                        key = (rem, own, ib, orders, cell)
                        if rem == 0:
                            values[key] = 0.0
                            policy[key] = 0
                            continue
                        best_q = 0
                        best_v = -1e18
                        for q in legal_qtys(own, orders):
                            table = values_next_override if values_next_override is not None else values
                            score = _score_q(model, table, rem, own, ib, orders, cell, q, operator)
                            if score > best_v + 1e-15 or (abs(score - best_v) <= 1e-15 and q < best_q):
                                best_v = score
                                best_q = q
                        values[key] = best_v
                        policy[key] = best_q
    return values, policy


def residual_max(model, values, operator):
    worst = 0.0
    worst_key = None
    for key, val in values.items():
        rem, own, ib, orders, cell = key
        if rem == 0:
            continue
        tv = max(
            _score_q(model, values, rem, own, ib, orders, cell, q, operator)
            for q in legal_qtys(own, orders)
        )
        err = abs(tv - val)
        if err > worst:
            worst = err
            worst_key = key
    return worst, worst_key


def disagreement_cells(policy_e, policy_r, policy_c, limit=8):
    found = []
    for key in policy_e:
        if policy_e[key] != policy_r[key] or policy_e[key] != policy_c[key] or policy_r[key] != policy_c[key]:
            found.append({
                "state": _key_json(key),
                "expected_q": policy_e[key],
                "robust_q": policy_r[key],
                "cvar_q": policy_c[key],
            })
            if len(found) >= limit:
                break
    return found


def _key_json(key):
    rem, own, ib, orders, cell = key
    return {
        "remaining_days": rem,
        "own_shed": own,
        "I_bucket": ib,
        "orders_left": orders,
        "belief": list(cell),
    }


def solve_wheat(horizon=None, smoke=False):
    prereg = load_prereg()
    h = int(prereg["state"]["remaining_days"]["hi_smoke"] if smoke else prereg["state"]["remaining_days"]["hi_full"])
    if horizon is not None:
        h = int(horizon)
    model = _model(prereg, horizon=h)
    v_e, p_e = solve_operator(model, "expected")
    v_r, p_r = solve_operator(model, "robust")
    v_c, p_c = solve_operator(model, "cvar")
    res = {}
    for name, table, op in (("expected", v_e, "expected"), ("robust", v_r, "robust"), ("cvar", v_c, "cvar")):
        worst, where = residual_max(model, table, op)
        res[name] = {"max_abs": worst, "where": _key_json(where) if where else None}
    disagree = disagreement_cells(p_e, p_r, p_c)
    v_shared, p_shared = solve_operator(model, "robust", values_next_override=v_e)
    shared_gap = max(abs(v_shared[k] - v_r[k]) for k in v_r)
    return {
        "model": model,
        "values": {"expected": v_e, "robust": v_r, "cvar": v_c},
        "policy": {"expected": p_e, "robust": p_r, "cvar": p_c},
        "report": {
            "experiment_id": "MARKET-BELLMAN-REPAIR-001",
            "horizon": h,
            "n_states": len(v_e),
            "residuals": res,
            "residual_pass": all(item["max_abs"] <= RESIDUAL_TOL for item in res.values()),
            "disagreement_count_sampled": len(disagree),
            "disagreement_examples": disagree,
            "disagreement_pass": len(disagree) > 0,
            "shared_expected_continuation_gap": shared_gap,
            "shared_continuation_is_wrong": shared_gap > RESIDUAL_TOL,
        },
    }


def fixed_adversary_ablation(horizon=4):
    """Singleton dump path: expected greedy must equal robust greedy."""
    prereg = load_prereg()
    model = _model(prereg, horizon=horizon)
    dump = TYPES.index("dump")
    saved = [row[:] for row in model["trans"]]
    model["trans"] = [[1.0 if j == dump else 0.0 for j in range(3)] for _ in range(3)]
    v_e, p_e = solve_operator(model, "expected")
    v_r, p_r = solve_operator(model, "robust")
    model["trans"] = saved
    mismatches = sum(1 for k in p_e if p_e[k] != p_r[k])
    return {
        "experiment_id": "MARKET-BELLMAN-REPAIR-001",
        "ablation": "fixed_dump",
        "horizon": horizon,
        "mismatched_actions": mismatches,
        "collapse_pass": mismatches == 0,
        "note": "singleton path must collapse robust into expected",
    }


def evaluate_policy_on_expected(model, values_e, policy, keys=None):
    """Expected value of a (possibly other) policy under V_expected dynamics."""
    acc = 0.0
    n = 0
    keys = keys if keys is not None else [k for k in values_e if k[0] == model["horizon"]]
    for key in keys:
        rem, own, ib, orders, cell = key
        q = policy.get(key, 0)
        acc += _score_q(model, values_e, rem, own, ib, orders, cell, q, "expected")
        n += 1
    return acc / n if n else 0.0


def snapshot_regret(solved):
    from kaggle_environments import make
    from src.agent.policy import agent, reset_sessions

    require_engine()
    model = solved["model"]
    v_e = solved["values"]["expected"]
    p_e = solved["policy"]["expected"]
    rows = []
    for seed in SNAPSHOT_SEEDS:
        reset_sessions()
        env = make("kaggriculture", configuration={"seed": int(seed)})
        target_day = 8
        while True:
            obs0 = encode_observation(env.state[0].observation)
            if int(obs0.get("day", 0) or 0) >= target_day and int(obs0.get("hour", 0) or 0) == 0:
                break
            if getattr(env, "done", False):
                break
            a0 = agent(obs0, {})
            obs1 = encode_observation(env.state[1].observation)
            obs1["player"] = 1
            a1 = agent(obs1, {})
            env.step([a0, a1])
        obs = encode_observation(env.state[0].observation)
        shed = int((obs.get("private") or {}).get("shed", {}).get(PRODUCT, 0) or 0)
        inv = market_inv(env, PRODUCT)
        own = snap_shed(model, shed)
        ib = bucket_of_inventory(model, inv)
        rem = min(model["horizon"], max(0, 29 - int(obs.get("day", 0) or 0)))
        orders = 10
        cell = project_belief((1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0), model["cells"])
        key = (rem, own, ib, orders, cell)
        if key not in v_e:
            # horizon in solved table may be 12; rem<=12 is present
            key = (min(rem, model["horizon"]), own, ib, orders, cell)
        greedy = min(own, orders)
        opt = p_e.get(key, 0)
        opt_v = v_e.get(key)
        greedy_v = None
        if key in v_e and rem > 0:
            greedy_v = _score_q(model, v_e, key[0], own, ib, orders, cell, greedy, "expected")
        regret = None if opt_v is None or greedy_v is None else (opt_v - greedy_v)
        rows.append({
            "seed": seed,
            "day": obs.get("day"),
            "shed_raw": shed,
            "own": own,
            "I_raw": inv,
            "I_bucket": ib,
            "remaining_days": key[0],
            "opt_q": opt,
            "greedy_sell_all_q": greedy,
            "opt_value": opt_v,
            "greedy_value": greedy_v,
            "regret": regret,
        })
    regrets = [r["regret"] for r in rows if r["regret"] is not None]
    return {
        "experiment_id": "MARKET-BELLMAN-REPAIR-001",
        "seeds": list(SNAPSHOT_SEEDS),
        "n": len(rows),
        "mean_regret": sum(regrets) / len(regrets) if regrets else None,
        "rows": rows,
    }


def solve_melon_gate(horizon=3):
    """WHEAT+MELON shared order slots. Opponent melon emit is 0."""
    prereg = load_prereg()
    model = _model(
        prereg,
        horizon=horizon,
        sheds=[0, 2, 4],
        n_buckets=3,
        orders=[0, 5, 10],
    )
    melon_sheds = [0, 2, 4]

    def legal_pairs(ow, om, orders):
        pairs = []
        for qw in legal_qtys(ow, orders):
            for qm in legal_qtys(om, max(0, orders - qw)):
                if qw + qm <= orders:
                    pairs.append((qw, qm))
        return pairs or [(0, 0)]

    def succ(rem, ow, om, ibw, ibm, orders, cell, qw, qm, type_next):
        cash_w, inv_w = settle(qw, model["emit"][type_next], inventory_of_bucket(model, ibw), PRODUCT)
        cash_m, inv_m = settle(qm, 0, inventory_of_bucket(model, ibm), MELON)
        cell2 = one_hot_belief(type_next, model["cells"])
        return cash_w + cash_m, (
            rem - 1,
            snap_shed(model, ow - qw),
            snap_shed(model, om - qm) if (om - qm) in melon_sheds else min(melon_sheds, key=lambda x: abs(x - (om - qm))),
            bucket_of_inventory(model, inv_w),
            bucket_of_inventory(model, inv_m),
            orders,
            cell2,
        )

    def score(values, rem, ow, om, ibw, ibm, orders, cell, qw, qm, operator):
        pred = predictive_weights(model, cell)
        payoffs, weights = [], []
        for type_next, weight in enumerate(pred):
            cash, nxt = succ(rem, ow, om, ibw, ibm, orders, cell, qw, qm, type_next)
            cont = 0.0 if nxt[0] <= 0 else values[nxt]
            payoffs.append(cash + cont)
            weights.append(weight)
        if operator == "expected":
            return sum(p * w for p, w in zip(payoffs, weights))
        if operator == "robust":
            support = [p for p, w in zip(payoffs, weights) if w > 1e-15]
            return min(support) if support else min(payoffs)
        return _cvar(payoffs, weights, model["alpha"])

    def solve_one(operator):
        values, policy = {}, {}
        for rem in range(0, horizon + 1):
            for ow in model["sheds"]:
                for om in melon_sheds:
                    for ibw in range(model["n_buckets"]):
                        for ibm in range(model["n_buckets"]):
                            for orders in model["orders"]:
                                for cell in model["cells"]:
                                    key = (rem, ow, om, ibw, ibm, orders, cell)
                                    if rem == 0:
                                        values[key] = 0.0
                                        policy[key] = (0, 0)
                                        continue
                                    best, best_pair = -1e18, (0, 0)
                                    for pair in legal_pairs(ow, om, orders):
                                        sc = score(values, rem, ow, om, ibw, ibm, orders, cell, pair[0], pair[1], operator)
                                        if sc > best + 1e-15:
                                            best = sc
                                            best_pair = pair
                                    values[key] = best
                                    policy[key] = best_pair
        return values, policy

    residuals = {}
    policies = {}
    for op in ("expected", "robust", "cvar"):
        values, policy = solve_one(op)
        policies[op] = policy
        worst = 0.0
        for key, val in values.items():
            rem, ow, om, ibw, ibm, orders, cell = key
            if rem == 0:
                continue
            tv = max(
                score(values, rem, ow, om, ibw, ibm, orders, cell, qw, qm, op)
                for qw, qm in legal_pairs(ow, om, orders)
            )
            worst = max(worst, abs(tv - val))
        residuals[op] = worst
    disagree = 0
    for key in policies["expected"]:
        if not (policies["expected"][key] == policies["robust"][key] == policies["cvar"][key]):
            disagree += 1
    residual_pass = all(v <= RESIDUAL_TOL for v in residuals.values())
    return {
        "experiment_id": "MARKET-BELLMAN-REPAIR-001",
        "gate": 1,
        "products": ["WHEAT", "MELON"],
        "horizon": horizon,
        "residuals": residuals,
        "residual_pass": residual_pass,
        "disagreement_cells": disagree,
        "verdict": "PASS" if residual_pass else "MULTI_PRODUCT_INCONCLUSIVE",
    }


def cmd_micros(_args):
    report = run_micros()
    path = os.path.join(RESULTS, "engine_micros.json")
    write_json(path, report)
    print(json.dumps({"path": path, "micro_pass": report["micro_pass"], "mismatch": report["mismatch"]}))
    if not report["micro_pass"]:
        raise SystemExit(2)


def cmd_solve(args):
    micros = run_micros()
    if not micros["micro_pass"]:
        write_json(os.path.join(RESULTS, "engine_micros.json"), micros)
        raise SystemExit("engine micros failed; DP not opened")
    write_json(os.path.join(RESULTS, "engine_micros.json"), micros)
    solved = solve_wheat(horizon=args.horizon, smoke=args.smoke)
    report = dict(solved["report"])
    ablation = fixed_adversary_ablation(horizon=min(4, report["horizon"]))
    report["fixed_adversary_ablation"] = ablation
    report["wheat_gate_pass"] = (
        report["residual_pass"]
        and report["disagreement_pass"]
        and ablation["collapse_pass"]
        and micros["micro_pass"]
    )
    write_json(os.path.join(RESULTS, "wheat_bellman.json"), report)
    print(json.dumps({
        "wheat_gate_pass": report["wheat_gate_pass"],
        "residuals": report["residuals"],
        "disagreement": report["disagreement_count_sampled"],
        "ablation": ablation["collapse_pass"],
    }))
    return solved, report


def cmd_snapshots(args):
    solved = solve_wheat(horizon=args.horizon, smoke=args.smoke)
    snap = snapshot_regret(solved)
    write_json(os.path.join(RESULTS, "snapshot_regret.json"), snap)
    print(json.dumps({"mean_regret": snap["mean_regret"], "n": snap["n"]}))


def cmd_melon(args):
    wheat = json.loads(open(os.path.join(RESULTS, "wheat_bellman.json"), encoding="utf-8").read())
    if not wheat.get("wheat_gate_pass"):
        raise SystemExit("WHEAT gate0 failed; MELON gate not opened")
    report = solve_melon_gate(horizon=args.horizon)
    write_json(os.path.join(RESULTS, "melon_gate.json"), report)
    print(json.dumps({"verdict": report["verdict"], "residuals": report["residuals"]}))


def cmd_all(args):
    solved, wheat = cmd_solve(args)
    snap = snapshot_regret(solved)
    write_json(os.path.join(RESULTS, "snapshot_regret.json"), snap)
    melon = None
    if wheat["wheat_gate_pass"]:
        melon = solve_melon_gate(horizon=3)
        write_json(os.path.join(RESULTS, "melon_gate.json"), melon)
    summary = {
        "experiment_id": "MARKET-BELLMAN-REPAIR-001",
        "wheat_gate_pass": wheat["wheat_gate_pass"],
        "wheat": wheat,
        "snapshot_mean_regret": snap["mean_regret"],
        "melon": melon,
    }
    write_json(os.path.join(RESULTS, "summary.json"), summary)
    print(json.dumps({
        "wheat_gate_pass": wheat["wheat_gate_pass"],
        "snapshot_mean_regret": snap["mean_regret"],
        "melon": None if melon is None else melon["verdict"],
    }))


def main(argv=None):
    parser = argparse.ArgumentParser(description="CARD-MARKET-02 synthetic-belief Bellman repair")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("micros")
    p_solve = sub.add_parser("solve")
    p_solve.add_argument("--horizon", type=int, default=None)
    p_solve.add_argument("--smoke", action="store_true")
    p_snap = sub.add_parser("snapshots")
    p_snap.add_argument("--horizon", type=int, default=None)
    p_snap.add_argument("--smoke", action="store_true")
    p_melon = sub.add_parser("melon")
    p_melon.add_argument("--horizon", type=int, default=3)
    p_all = sub.add_parser("all")
    p_all.add_argument("--horizon", type=int, default=None)
    p_all.add_argument("--smoke", action="store_true")
    args = parser.parse_args(argv)
    if args.cmd == "micros":
        cmd_micros(args)
    elif args.cmd == "solve":
        cmd_solve(args)
    elif args.cmd == "snapshots":
        cmd_snapshots(args)
    elif args.cmd == "melon":
        cmd_melon(args)
    else:
        cmd_all(args)


if __name__ == "__main__":
    main()
