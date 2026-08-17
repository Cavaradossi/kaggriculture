#!/usr/bin/env python3
"""ENGINE-STATE-ATLAS-001. Offline. Does not import production policy."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def parse_seeds(spec):
    spec = str(spec).strip()
    if "-" in spec and "," not in spec:
        lo, hi = spec.split("-", 1)
        return list(range(int(lo), int(hi) + 1))
    return [int(x) for x in spec.split(",") if x.strip()]

from tools.foundation_common import (  # noqa: E402
    Heartbeat, append_jsonl, load_jsonl, require_engine, write_json,
)
from tools.foundation_generators import GENERATORS, get_agent  # noqa: E402
from tools.obs_codec import encode_observation, farm_money  # noqa: E402

SAMPLE_DAYS = (3, 5, 8, 11, 14, 18, 22, 25)
MACROS = (
    "continue", "sell_available", "withhold", "buy_land", "hire",
    "crop_posture", "animal_posture",
)
HORIZONS = (1, 2, 4, 8, "terminal")
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results", "foundation", "atlas")
BLOB_DIR = os.path.join(ROOT, "replay", "foundation_atlas")


def _obs(env, seat):
    data = encode_observation(env.state[int(seat)].observation)
    data["player"] = int(seat)
    return data


def action_hash(agent_fn, seed, steps=160):
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": int(seed)})
    hasher = hashlib.sha256()
    cash = []
    for _ in range(int(steps)):
        a0 = agent_fn(_obs(env, 0), {})
        a1 = {"farmer": ["PASS"], "hands": [], "market": []}
        hasher.update(json.dumps(a0, sort_keys=True, default=str).encode())
        env.step([a0, a1])
        cash.append(farm_money(env, 0))
        if getattr(env, "done", False):
            break
    return hasher.hexdigest(), tuple(cash[-8:]), farm_money(env, 0)


def prove_distinct(seed=2000):
    rows = {}
    collisions = []
    for name in GENERATORS:
        h, tail, end = action_hash(get_agent(name), seed)
        rows[name] = {"action_hash": h, "cash_tail": list(tail), "end_cash": end}
    names = list(rows)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if rows[a]["action_hash"] == rows[b]["action_hash"] and rows[a]["cash_tail"] == rows[b]["cash_tail"]:
                collisions.append([a, b])
    return {
        "seed": int(seed),
        "rows": rows,
        "collisions": collisions,
        "distinct": not collisions,
        "status": "OK" if not collisions else "GENERATOR_COLLISION",
    }


def snapshot_state(env, seat, meta):
    obs = _obs(env, seat)
    farm = (obs.get("farms") or [{}])[int(seat)] if obs.get("farms") else {}
    private = obs.get("private") if isinstance(obs.get("private"), dict) else {}
    blob = pickle.dumps(env, protocol=4)
    priv_hash = hashlib.sha256(blob).hexdigest()
    tiles = farm.get("tiles") or []
    crops, animals, water = [], [], 0
    for y, row in enumerate(tiles):
        for x, tile in enumerate(row or []):
            if not isinstance(tile, dict):
                continue
            if tile.get("kind") == "PLANT":
                crops.append({"crop": tile.get("crop"), "age": tile.get("age"), "xy": [x, y]})
                if tile.get("watered_today") or tile.get("watered"):
                    water += 1
            if tile.get("animal") or tile.get("kind") in ("COW", "SHEEP", "GOOSE", "CHICKEN"):
                animals.append({"kind": tile.get("animal") or tile.get("kind"), "xy": [x, y]})
    rec = {
        "engine": "1.32.6",
        "seed": meta["seed"],
        "generator": meta["generator"],
        "opponent": meta["opponent"],
        "day": int(obs.get("day", 0) or 0),
        "hour": int(obs.get("hour", 0) or 0),
        "seat": int(seat),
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
            "inventory": dict((private.get("inventories") or [{}])[0] or {})
            if private.get("inventories") else {},
        },
        "privileged_full_state_hash": priv_hash,
        "cash": farm_money(env, seat),
        "opp_cash": farm_money(env, 1 - int(seat)),
        "crop_cohort": crops,
        "animals": animals,
        "watered_plants": water,
        "land": list(farm.get("unlocked_quadrants") or ["NW"]),
        "crew": 1 + len(farm.get("hands") or []),
        "remaining_days": max(0, 29 - int(obs.get("day", 0) or 0)),
        "status": [env.state[0].status, env.state[1].status],
    }
    return rec, blob


def wrap_macro(base_fn, macro):
    def agent(observation, configuration):
        raw = base_fn(observation, configuration)
        act = dict(raw) if isinstance(raw, dict) else {"farmer": ["PASS"], "hands": [], "market": []}
        market = [list(o) for o in (act.get("market") or []) if isinstance(o, list)]
        obs = observation if isinstance(observation, dict) else {}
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


def rollout_from(blob, seat, own_fn, opp_fn, days):
    from src.agent.constants import TURNS_PER_DAY
    env = pickle.loads(blob)
    turns = 720 if days == "terminal" else max(1, int(days) * TURNS_PER_DAY)
    for _ in range(turns):
        acts = [own_fn(_obs(env, 0), {}), opp_fn(_obs(env, 1), {})]
        env.step(acts)
        if getattr(env, "done", False):
            break
    crash = any(str(s).upper() in ("ERROR", "INVALID", "TIMEOUT") for s in (
        env.state[0].status, env.state[1].status,
    ))
    own = farm_money(env, seat)
    opp = farm_money(env, 1 - int(seat))
    return {
        "own": own, "opp": opp, "game_margin": own - opp, "legal": not crash,
        "crash": crash, "day": int(getattr(env.state[0].observation, "day", 0) or 0),
    }


def label_state(blob, seat, gen_name, opp_name):
    base = get_agent(gen_name)
    opp = get_agent(opp_name)
    labels = {}
    for macro in MACROS:
        own_fn = wrap_macro(base, macro) if macro != "continue" else base
        labels[macro] = {}
        for hz in HORIZONS:
            labels[macro][str(hz)] = rollout_from(blob, seat, own_fn, opp, hz)
    by_h = {}
    for hz in HORIZONS:
        key = str(hz)
        ranked = sorted(MACROS, key=lambda m: labels[m][key]["game_margin"], reverse=True)
        by_h[key] = ranked
        for i, m in enumerate(ranked):
            labels[m][key]["rank"] = i
            best = labels[ranked[0]][key]["game_margin"]
            labels[m][key]["regret"] = best - labels[m][key]["game_margin"]
    return labels, by_h


def job_key(seed, gen, opp, day, seat):
    return "%s|%s|%s|%s|%s" % (seed, gen, opp, day, seat)


def plan_jobs(seeds, limit):
    jobs = []
    opps = list(GENERATORS)
    for seed in seeds:
        for i, gen in enumerate(GENERATORS):
            opp = opps[(i + 3) % len(opps)]
            if opp == gen:
                opp = opps[(i + 1) % len(opps)]
            for day in SAMPLE_DAYS:
                for seat in (0,):
                    jobs.append((int(seed), gen, opp, int(day), int(seat)))
                    if limit and len(jobs) >= int(limit):
                        return jobs
    return jobs


def kendall(xs, ys):
    n = len(xs)
    conc = disc = 0
    for i in range(n):
        for j in range(i + 1, n):
            a = xs[i] - xs[j]
            b = ys[i] - ys[j]
            if a * b > 0:
                conc += 1
            elif a * b < 0:
                disc += 1
    tot = conc + disc
    return (conc - disc) / tot if tot else 0.0


def spearman(xs, ys):
    n = len(xs)
    if n < 2:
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


def summarize(rows):
    from collections import defaultdict
    pairs = defaultdict(list)
    top1 = defaultdict(int)
    n = defaultdict(int)
    regret = defaultdict(list)
    for rec in rows:
        ranks = rec.get("ranks") or {}
        term = ranks.get("terminal") or []
        if not term:
            continue
        term_rank = {m: i for i, m in enumerate(term)}
        for hz in ("1", "2", "4", "8"):
            short = ranks.get(hz) or []
            if len(short) != len(term):
                continue
            xs = [term_rank[m] for m in MACROS]
            ys = [{m: i for i, m in enumerate(short)}[m] for m in MACROS]
            pairs[hz].append((spearman(xs, ys), kendall(xs, ys)))
            n[hz] += 1
            if short and term and short[0] == term[0]:
                top1[hz] += 1
            labels = rec.get("labels") or {}
            if "continue" in labels and hz in labels["continue"]:
                regret[hz].append(float(labels["continue"][hz].get("regret") or 0))
    out = {}
    for hz in ("1", "2", "4", "8"):
        vals = pairs[hz]
        out[hz] = {
            "n": n[hz],
            "spearman_vs_terminal": (sum(v[0] for v in vals) / len(vals)) if vals else None,
            "kendall_vs_terminal": (sum(v[1] for v in vals) / len(vals)) if vals else None,
            "top1_accuracy": (top1[hz] / n[hz]) if n[hz] else None,
            "mean_continue_regret": (sum(regret[hz]) / len(regret[hz])) if regret[hz] else None,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="2001-2012")
    ap.add_argument("--limit", type=int, default=100)
    ap.add_argument("--split", default="smoke_100")
    ap.add_argument("--skip-distinct", action="store_true")
    args = ap.parse_args()
    require_engine()
    seeds = parse_seeds(args.seeds)
    os.makedirs(RESULTS, exist_ok=True)
    os.makedirs(BLOB_DIR, exist_ok=True)
    distinct_path = os.path.join(RESULTS, "generator_distinctness.json")
    if not args.skip_distinct:
        proof = prove_distinct(2000)
        write_json(distinct_path, proof)
        if not proof["distinct"]:
            print("GENERATOR_COLLISION", proof["collisions"])
            return 2
    jsonl = os.path.join(RESULTS, "%s.jsonl" % args.split)
    status = os.path.join(RESULTS, "%s_status.json" % args.split)
    out = os.path.join(RESULTS, "%s.json" % args.split)
    jobs = plan_jobs(seeds, args.limit)
    prior = load_jsonl(jsonl)
    by_key = {}
    for rec in prior:
        key = rec.get("key")
        if key:
            by_key[key] = rec
    if len(prior) != len(by_key):
        tmp = jsonl + ".dedupe"
        if os.path.isfile(tmp):
            os.remove(tmp)
        for rec in by_key.values():
            append_jsonl(tmp, rec)
        os.replace(tmp, jsonl)
        print("deduped jsonl %d -> %d unique keys" % (len(prior), len(by_key)), flush=True)
    done = set(by_key)
    rows = list(by_key.values())
    hb = Heartbeat(status, "ENGINE-STATE-ATLAS-001", len(jobs), jsonl=jsonl,
                   extra={"split": args.split, "watch_cmd": "python tools/championship_status.py %s" % status})
    hb.tick(len(rows), state="running")
    from kaggle_environments import make
    t0 = time.perf_counter()
    try:
        import psutil
        proc = psutil.Process()
    except Exception:
        proc = None
    for seed, gen, opp, day, seat in jobs:
        key = job_key(seed, gen, opp, day, seat)
        if key in done:
            continue
        env = make("kaggriculture", configuration={"seed": int(seed)})
        own_fn = get_agent(gen)
        opp_fn = get_agent(opp)
        while int(getattr(env.state[0].observation, "day", 0) or 0) < int(day):
            env.step([own_fn(_obs(env, 0), {}), opp_fn(_obs(env, 1), {})])
            if getattr(env, "done", False):
                break
        meta = {"seed": seed, "generator": gen, "opponent": opp}
        rec, blob = snapshot_state(env, seat, meta)
        rec["key"] = key
        blob_path = os.path.join(BLOB_DIR, key.replace("|", "_") + ".pkl")
        with open(blob_path, "wb") as fh:
            fh.write(blob)
        rec["blob"] = blob_path
        labels, ranks = label_state(blob, seat, gen, opp)
        rec["labels"] = labels
        rec["ranks"] = ranks
        rec["status_ok"] = rec["status"] == ["ACTIVE", "ACTIVE"] or "DONE" in rec["status"]
        rows.append(rec)
        done.add(key)
        snap_path = os.path.join(BLOB_DIR, key.replace("|", "_") + ".json")
        write_json(snap_path, {
            "public_obs": rec["public_obs"],
            "own_private": rec["own_private"],
            "privileged_full_state_hash": rec["privileged_full_state_hash"],
            "meta": meta,
        })
        slim = {k: rec[k] for k in rec if k not in ("public_obs",)}
        slim["snapshot"] = snap_path
        append_jsonl(jsonl, slim)
        ram = None
        if proc is not None:
            ram = round(proc.memory_info().rss / (1024 * 1024), 1)
        hb.tick(len(done), last=key, ram_mb=ram, cpu_count=os.cpu_count())
        print("atlas %s margin_term_continue=%s" % (
            key, labels["continue"]["terminal"]["game_margin"],
        ), flush=True)
    payload = {
        "experiment_id": "ENGINE-STATE-ATLAS-001",
        "split": args.split,
        "n": len(rows),
        "expected": len(jobs),
        "horizon_vs_terminal": summarize(rows),
        "elapsed_s": round(time.perf_counter() - t0, 3),
        "engine_sha": require_engine(),
        "note": "No student trained. Rank correlations are atlas evidence only.",
    }
    write_json(out, payload)
    hb.tick(len(rows), state="complete", verdict="ATLAS_SPLIT_COMPLETE")
    print("wrote %s n=%d" % (out, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
