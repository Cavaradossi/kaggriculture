"""Run two staged payloads and write down what they did, not just who won.

Why this exists: the strength panel can only say that melon loses to v53 by about 3,400 coins while
melon beats population and pipe18 by about 10,300. Module ablation then showed the difference is not
carried by any transplantable layer. What is left is the accounting: these packages publish their own
counters through `agent.telemetry` (a ChainMap each layer adds to), and the pinned engine's coin
movements can be watched directly, so a game can report "who committed how many units at what price,
and which mechanism fired how often" instead of a single terminal number.

Measured on 2026-09-25 with one melon-versus-v53 game: the telemetry dicts are mutable in the parent
process (17 of v53's counters changed, including `or2_rival_harvest=1450` and `cs_ev="COW:-379,
GOOSE:1354"`), and melon self-reported `advance_declined_full=10`. So both the opponent model and the
shed blockage are readable rather than inferred.

Offline research instrument. It reads engine-private bookkeeping, so nothing here is a legal online
input, and it never writes into the shipping package.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import json
import os
import pathlib
import statistics
import sys

os.environ.setdefault("KAG_OSS_LADDER_ROOT", "D:/project/kaggriculture")
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import market_cash_recorder as recorder  # noqa: E402
import oss_ladder as L  # noqa: E402


def counters(agent, before):
    """Telemetry entries this side actually moved during the game."""
    after = dict(getattr(agent, "telemetry", {}) or {})
    return {key: value for key, value in after.items() if before.get(key) != value}


def play(job):
    """One game: returns cash, per-side moved counters, and the engine's own coin ledger."""
    left, right, seed, seat = job
    tag_l, tag_r = f"M{seed}{seat}L", f"M{seed}{seat}R"
    out = {"left": left, "right": right, "seed": seed, "seat": seat}
    try:
        mod_l = L.load(L.resolve(left), tag_l)
        mod_r = L.load(L.resolve(right), tag_r)
        before_l = dict(getattr(mod_l.agent, "telemetry", {}) or {})
        before_r = dict(getattr(mod_r.agent, "telemetry", {}) or {})
        from kaggle_environments import make

        with recorder.recording() as rows:
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed},
                       debug=False)
            agents = [None, None]
            agents[seat] = mod_l.agent
            agents[1 - seat] = mod_r.agent
            env.run(agents)
        last = env.steps[-1][0]["observation"]["farms"]
        ours, theirs = last[seat]["money"], last[1 - seat]["money"]
        orders = [len(steps[seat].get("action", {}).get("market") or []) for steps in env.steps[1:]
                  if isinstance(steps[seat], dict) and steps[seat].get("status") == "ACTIVE"]
        out.update({
            "cash": [int(ours), int(theirs)],
            "statuses": [steps[seat].get("status") for steps in (env.steps[-1], env.steps[1])],
            "steps_seen": len(env.steps),
            "turns_with_orders": sum(1 for n in orders if n),
            "orders_placed": sum(orders),
            "left_counters": counters(mod_l.agent, before_l),
            "right_counters": counters(mod_r.agent, before_r),
            "ledger": recorder.cash_summary(rows, env.steps)})
        # A seat that placed no order in 719 turns is either idle or swallowed an exception; the
        # engine reports both as a clean DONE, so it must never be read as a behavioural zero.
        out["silent"] = out["orders_placed"] == 0
    except Exception as exc:  # recorded, not dropped: a missing row looks like an unplayed pair
        out["error"] = repr(exc)[:300]
        out["silent"] = True
    finally:
        for tag in (tag_l, tag_r):
            sys.modules.pop(tag, None)
    return out


def band(text):
    lo, hi = text.split("-")
    return list(range(int(lo), int(hi) + 1))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--pair", action="append", required=True,
                    help="LEFT,RIGHT staged payload names, repeatable")
    ap.add_argument("--seeds", required=True, help="START-END band")
    ap.add_argument("--seats", type=int, default=2)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", type=str, required=True)
    args = ap.parse_args()

    seeds = band(args.seeds)
    seats = range(args.seats)
    jobs = [(pair[0], pair[1], seed, seat) for spec in args.pair for pair in [spec.split(",")]
            for seed in seeds for seat in seats]
    print(f"{len(args.pair)} pairings x {len(seeds)} seeds x {len(seats)} seats = {len(jobs)} games",
          flush=True)
    with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
        games = list(pool.map(play, jobs))

    path = pathlib.Path(args.out)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"band": args.seeds, "games": games}, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    errors = [g for g in games if g.get("error")]
    silent = [g for g in games if g.get("silent")]
    by_pairing = {}
    for g in games:
        if g.get("error") or g.get("silent"):
            continue
        by_pairing.setdefault((g["left"], g["right"]), []).append(g["cash"][0] - g["cash"][1])
    print(f"games {len(games)}  errors {len(errors)}  silent {len(silent)}", flush=True)
    for (left, right), margins in sorted(by_pairing.items()):
        med = statistics.median(margins)
        sd = statistics.stdev(margins) if len(margins) > 1 else 0.0
        print(f"  {left} vs {right}: median {med:+8.0f} sd {sd:7.0f} n={len(margins)} "
              f"positive {sum(1 for m in margins if m > 0)}/{len(margins)}", flush=True)
    print("wrote", path)
    return 1 if errors or silent else 0


if __name__ == "__main__":
    raise SystemExit(main())
