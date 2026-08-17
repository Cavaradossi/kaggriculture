#!/usr/bin/env python3
"""MARKET-GAME-DP-001. Engine micro first; DP only if micros pass."""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.agent.lib.prices import price_for  # noqa: E402
from tools.foundation_common import require_engine, write_json  # noqa: E402
from tools.obs_codec import encode_observation, farm_money  # noqa: E402

RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "foundation", "market_dp",
)
PRODUCT = "WHEAT"


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def market_inv(env, item=PRODUCT):
    m = env.state[0].observation.market
    if isinstance(m, dict):
        return int((m.get("inventory") or {}).get(item, 0) or 0)
    return int(m["inventory"][item])


def _pass(market=None):
    return {"farmer": ["PASS"], "hands": [], "market": list(market or [])}


def run_micros():
    from kaggle_environments import make
    findings = []

    env = make("kaggriculture", configuration={"seed": 2100})
    i0 = market_inv(env)
    p_sell = price_for(PRODUCT, i0)
    p_buy = price_for(PRODUCT, i0 - 1)
    findings.append({
        "name": "buy_sell_price_path",
        "ok": p_sell is not None and p_buy is not None and p_buy >= p_sell,
        "I": i0, "p_sell": p_sell, "p_buy": p_buy,
    })

    env = make("kaggriculture", configuration={"seed": 2100})
    env.step([_pass([["SELL", PRODUCT, 3]]), _pass()])
    sell_i = market_inv(env)
    sell_cash = farm_money(env, 0)
    env = make("kaggriculture", configuration={"seed": 2100})
    env.step([_pass(), _pass()])
    pass_i = market_inv(env)
    pass_cash = farm_money(env, 0)
    findings.append({
        "name": "sell_empty_shed_matches_pass",
        "ok": sell_i == pass_i and sell_cash == pass_cash,
        "sell_i": sell_i, "pass_i": pass_i,
        "note": "step-0 town-center consume changes I even with no sale; empty SELL must match PASS",
    })

    env = make("kaggriculture", configuration={"seed": 2101})
    env.step([_pass(), _pass()])
    i_pass = market_inv(env)
    env = make("kaggriculture", configuration={"seed": 2101})
    env.step([_pass([["BUY_PRODUCT", PRODUCT, 2]]), _pass()])
    i_after_buy = market_inv(env)
    shed = encode_observation(env.state[0].observation)["private"]["shed"]
    env.step([_pass([["SELL", PRODUCT, 2]]), _pass()])
    i_after_sell = market_inv(env)
    findings.append({
        "name": "buy_two_then_sell_two_vs_pass_and_town",
        "ok": i_after_buy == i_pass - 2 and int(shed.get(PRODUCT, 0) or 0) == 2 and i_after_sell == i_after_buy + 2,
        "i_pass": i_pass, "i_after_buy": i_after_buy, "i_after_sell": i_after_sell,
        "shed_after_buy": int(shed.get(PRODUCT, 0) or 0),
    })

    env = make("kaggriculture", configuration={"seed": 2102})
    env.step([_pass(), _pass()])
    i_pass = market_inv(env)
    env = make("kaggriculture", configuration={"seed": 2102})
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

    env = make("kaggriculture", configuration={"seed": 2102})
    orders = [["BUY_SEED", "WHEAT", 1] for _ in range(12)]
    env.step([_pass(orders), _pass()])
    seeds = encode_observation(env.state[0].observation)["private"]["seeds"]
    wheat_seeds = int(seeds.get("WHEAT", 0) or 0)
    findings.append({
        "name": "order_cap_10_drops_tail",
        "ok": wheat_seeds == 10,
        "wheat_seeds": wheat_seeds,
    })

    env = make("kaggriculture", configuration={"seed": 2103})
    cash = farm_money(env, 0)
    melon_seed = 80
    env.step([_pass([["BUY_SEED", "MELON", 1000]]), _pass()])
    after_cash = farm_money(env, 0)
    bought = int(encode_observation(env.state[0].observation)["private"]["seeds"].get("MELON", 0) or 0)
    expected_n = int(cash // melon_seed)
    findings.append({
        "name": "cash_constraint_truncates_overbuy",
        "ok": bought == expected_n and abs(after_cash - (cash - expected_n * melon_seed)) < 1e-6,
        "cash": cash, "after": after_cash, "bought": bought, "expected_n": expected_n,
    })

    env = make("kaggriculture", configuration={"seed": 2100})
    i_a = market_inv(env, "WHEAT")
    for _ in range(24):
        env.step([_pass(), _pass()])
    i_b = market_inv(env, "WHEAT")
    findings.append({
        "name": "town_center_consumes_each_day",
        "ok": i_b < i_a,
        "before": i_a, "after_day": i_b,
    })

    env = make("kaggriculture", configuration={"seed": 2100})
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

    ok = all(f["ok"] for f in findings)
    return {"experiment_id": "MARKET-GAME-DP-001", "micro_pass": ok, "findings": findings}


def dp_solve(days=6, inv_max=8, market_buckets=6, liq_cap=3):
    """Simplified 1-product sell DP. Model conclusion, not engine proof."""
    # State: (t, own, mkt_bucket, opp_kind)
    # Action: sell q in 0..min(own, liq_cap)
    opp_kinds = ("no_sell", "early_dump", "delayed_dump", "staggered_sell", "bounded_adversarial")

    def opp_sell(kind, t, remaining, opp_inv):
        if kind == "no_sell":
            return 0
        if kind == "early_dump":
            return opp_inv if t <= 1 else 0
        if kind == "delayed_dump":
            return opp_inv if remaining <= 1 else 0
        if kind == "staggered_sell":
            return 1 if opp_inv else 0
        return min(2, opp_inv)

    def bucket(inv):
        return max(0, min(market_buckets - 1, inv // 400))

    # Value tables for EV / robust / CVaR-style (mean of worst 2 opp kinds)
    import math
    base_mkt = 10000
    V_ev = {}
    policy_ev = {}
    policy_robust = {}
    policy_cvar = {}

    for t in range(days, -1, -1):
        remaining = days - t
        for own in range(inv_max + 1):
            for mb in range(market_buckets):
                mkt = base_mkt + mb * 400
                if t == days:
                    for kind in opp_kinds:
                        V_ev[(t, own, mb, kind)] = 0.0  # unsold worth 0
                    continue
                best_ev = -1e18
                best_q = 0
                worst_of_q = {}
                cvar_of_q = {}
                for q in range(0, min(own, liq_cap) + 1):
                    pays = []
                    for kind in opp_kinds:
                        oq = opp_sell(kind, t, remaining, 3)
                        # lockstep: both sell q and oq units; approximate sequential price
                        cash = 0
                        inv = mkt
                        for _ in range(max(q, oq)):
                            px = price_for(PRODUCT, inv) or 1
                            if q > 0:
                                cash += px if px > 1 else 0
                                if px > 1:
                                    inv += 1
                                q_left = True
                            # simplified: charge own units first then opp
                        # recompute unit lockstep more honestly
                        cash = 0
                        inv = mkt
                        own_left, opp_left = q, oq
                        while own_left or opp_left:
                            px = price_for(PRODUCT, inv) or 1
                            if own_left:
                                cash += px
                                if px > 1:
                                    inv += 1
                                own_left -= 1
                            if opp_left:
                                if px > 1:
                                    inv += 1
                                opp_left -= 1
                        nxt = V_ev.get((t + 1, own - q, bucket(inv), kind), 0.0)
                        pays.append(cash + nxt)
                    ev = sum(pays) / len(pays)
                    worst = min(pays)
                    ordered = sorted(pays)
                    cvar = sum(ordered[: max(1, int(math.ceil(0.4 * len(ordered))))]) / max(1, int(math.ceil(0.4 * len(ordered))))
                    worst_of_q[q] = worst
                    cvar_of_q[q] = cvar
                    if ev > best_ev:
                        best_ev = ev
                        best_q = q
                    for kind, val in zip(opp_kinds, pays):
                        V_ev[(t, own, mb, kind)] = val if q == best_q else V_ev.get((t, own, mb, kind), val)
                policy_ev[(t, own, mb)] = best_q
                policy_robust[(t, own, mb)] = max(worst_of_q, key=worst_of_q.get)
                policy_cvar[(t, own, mb)] = max(cvar_of_q, key=cvar_of_q.get)

    # Front-run vs withhold boundary: q>0 vs q=0 at t=0
    boundary = []
    for own in range(inv_max + 1):
        for mb in range(market_buckets):
            boundary.append({
                "own": own, "market_bucket": mb,
                "ev_q": policy_ev[(0, own, mb)],
                "robust_q": policy_robust[(0, own, mb)],
                "cvar_q": policy_cvar[(0, own, mb)],
            })

    lookup = {
        "product": PRODUCT,
        "days": days,
        "ev": {("%s_%s_%s" % k): v for k, v in policy_ev.items()},
        "robust": {("%s_%s_%s" % k): v for k, v in policy_robust.items()},
        "cvar": {("%s_%s_%s" % k): v for k, v in policy_cvar.items()},
    }
    early_fail = {
        "fixed_early_sell": "fails when remaining_days large and opponent dumps later into a still-thin book? model: robust often withholds when own is small",
        "fixed_late_sell": "fails when opponent early-dumps and price>1 sales thicken the book before our sale",
    }
    return {
        "n_states": days * (inv_max + 1) * market_buckets,
        "lookup": lookup,
        "boundary": boundary,
        "counterexamples": early_fail,
        "note": "simplified-model conclusions, not engine-proven facts",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-dp", action="store_true")
    args = ap.parse_args()
    require_engine()
    os.makedirs(RESULTS, exist_ok=True)
    micro = run_micros()
    write_json(os.path.join(RESULTS, "micro.json"), micro)
    print("micro_pass=%s" % micro["micro_pass"], flush=True)
    if not micro["micro_pass"]:
        write_json(os.path.join(RESULTS, "decision.json"), {
            "verdict": "STOP_MICRO_FAIL",
            "micro": micro,
        })
        return 2
    if args.skip_dp:
        return 0
    import time
    t0 = time.perf_counter()
    dp = dp_solve()
    dp["elapsed_s"] = round(time.perf_counter() - t0, 3)
    write_json(os.path.join(RESULTS, "dp_lookup.json"), dp)
    write_json(os.path.join(RESULTS, "decision.json"), {
        "experiment_id": "MARKET-GAME-DP-001",
        "verdict": "ASSET_READY",
        "micro_pass": True,
        "wired_to_production": False,
        "n_states": dp["n_states"],
        "elapsed_s": dp["elapsed_s"],
    })
    print("wrote DP n_states=%s" % dp["n_states"])
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
