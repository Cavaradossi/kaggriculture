#!/usr/bin/env python3
"""Where do our unit-turns actually GO, versus the top players'?

Why this tool exists
--------------------
`tools/verb_profile.py` showed our single biggest behavioural gap is WATER: 527
per episode against the top-20's 1025 (ratio 0.51).  `tools/land_cap_sweep.py`
then showed that buying the land the top players own COSTS us 7-25%, because our
tiles dry out and weed over -- i.e. the binding constraint is LABOUR, not land.

But "we are short of labour" is not yet a lever, because there are three
completely different reasons a farm can be short of watering turns, and they
have opposite fixes:

  1. CAPACITY   -- we hire fewer hands than they do        -> hire more
  2. IDLENESS   -- our hands hold slots but emit PASS      -> fill the slots
  3. TRAVEL     -- our hands spend their turns WALKING     -> route better

The engine makes (3) a first-class cost.  `_apply_unit_action` handles movement
FIRST and returns immediately (kaggriculture.py:310-319):

    if op in FARMER_MOVES:
        ...
        _set_farmer_position(farm, idx, (nx, ny))
        return

so a unit-turn is EITHER one step of walking OR one unit of work, never both.
With FARMER_MOVES = {NORTH, SOUTH, EAST, WEST} (single-tile, 4-way, no
diagonals) on a 10x10 board, crossing the farm can burn a dozen unit-turns.
Travel is therefore a tax on every action, and the tax rate is a *strategy
variable* nobody can see in a verb histogram.

This script splits every unit-turn into MOVE / WORK / IDLE for both sides, so
the WATER deficit gets attributed to a cause instead of a label.

Capacity accounting
-------------------
Available slots in a turn are 1 (the farmer, who always exists) + the number of
hands actually hired, read from `observation.farms[seat]["hands"]` rather than
from the length of the submitted `hands` list -- otherwise a player who simply
omits entries for idle hands would score a perfect utilisation.  Hands are wiped
every night (`farm["hands"] = []`, engine:867), so this is re-read every turn.

Usage
-----
    .venv/bin/python tools/labour_audit.py
    .venv/bin/python tools/labour_audit.py --seeds 0,1,2 --top-quantile 20
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import statistics
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

TOP_GLOB = os.path.join(ROOT, "replay", "reference", "top-live", "episodes", "*.json")

MOVES = {"NORTH", "SOUTH", "EAST", "WEST"}
IDLE = {"PASS"}
# Market ops are issued by the farm as a whole, not by a standing unit, so they
# cost no unit-turn and must not be counted as either work or travel.
MARKET_OPS = {"BUY_SEED", "BUY_ANIMAL", "BUY_PRODUCT", "BUY_LAND", "SELL", "HIRE"}


def classify_turn(action, capacity):
    """Split one turn's unit slots into move / work / idle counts.

    `capacity` is 1 + hands_hired.  Slots the player left unfilled are idle, and
    submitted entries beyond the hired hand count are dropped by the engine
    (`_unit_pos` returns None), so they are neither work nor travel -- they are
    counted separately as `wasted` because they are a real planning bug.
    """
    out = collections.Counter()
    if not isinstance(action, dict):
        out["idle"] += capacity
        return out

    units = []
    farmer = action.get("farmer")
    units.append(farmer if isinstance(farmer, list) and farmer else None)
    for sub in (action.get("hands") or []):
        units.append(sub if isinstance(sub, list) and sub else None)

    for slot, op_list in enumerate(units):
        if slot >= capacity:
            if op_list is not None and op_list[0] not in IDLE:
                out["wasted"] += 1      # submitted for a hand that does not exist
            continue
        if op_list is None:
            out["idle"] += 1
            continue
        verb = op_list[0]
        if not isinstance(verb, str) or verb in IDLE:
            out["idle"] += 1
        elif verb in MOVES:
            out["move"] += 1
        elif verb in MARKET_OPS:
            # A unit CAN legally spend its turn on a market op; count as work.
            out["work"] += 1
            out[f"w:{verb}"] += 1
        else:
            out["work"] += 1
            out[f"w:{verb}"] += 1

    # Unfilled slots: the player submitted fewer entries than it had units.
    filled = min(len(units), capacity)
    out["idle"] += max(0, capacity - filled)
    out["slots"] += capacity
    return out


def audit_steps(steps, seat):
    """Accumulate move/work/idle over a whole episode for one seat."""
    tot = collections.Counter()
    hands_by_day = {}
    for step in steps:
        if seat >= len(step):
            continue
        s = step[seat]
        obs = s.get("observation") or {}
        # Only the shared (seat 0) observation carries `farms` in a replay; every
        # seat sees the same list, so fall back to step[0] when seat 1 is thin.
        farms = obs.get("farms")
        if not farms and step:
            farms = (step[0].get("observation") or {}).get("farms")
        capacity = 1
        if farms and seat < len(farms):
            capacity = 1 + len(farms[seat].get("hands") or [])
            day = (obs.get("step") or (step[0].get("observation") or {}).get("step") or 0) // 24
            hands_by_day[day] = max(hands_by_day.get(day, 0), capacity - 1)
        tot += classify_turn(s.get("action"), capacity)
    tot["peak_hands"] = max(hands_by_day.values()) if hands_by_day else 0
    tot["mean_hands"] = (statistics.fmean(hands_by_day.values())
                         if hands_by_day else 0.0)
    return tot


def top_profile():
    seats = []
    for path in sorted(glob.glob(TOP_GLOB)):
        with open(path) as fh:
            doc = json.load(fh)
        rewards = doc.get("rewards") or [None, None]
        steps = doc.get("steps") or []
        for seat in (0, 1):
            tot = audit_steps(steps, seat)
            seats.append({"reward": rewards[seat], "tot": tot})
    return seats


def our_profile(seed, opponent):
    from kaggle_environments import make
    env = make("kaggriculture", configuration={"seed": seed})
    env.run([os.path.join(ROOT, "main.py"), opponent])
    steps = [[dict(seat) for seat in step] for step in env.steps]
    tot = audit_steps(steps, 0)
    reward = env.steps[-1][0].get("reward") if env.steps and env.steps[-1] else None
    return {"reward": reward, "tot": tot}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="0")
    ap.add_argument("--opponent", default="pass")
    ap.add_argument("--top-quantile", type=int, default=20)
    args = ap.parse_args()

    seats = [s for s in top_profile() if s["reward"] is not None]
    seats.sort(key=lambda s: -s["reward"])
    ref = seats[: args.top_quantile]
    if not ref:
        print("no cached top-live replays; run tools/sync_top_replays.py first")
        return 1

    ours = [our_profile(int(s), args.opponent)
            for s in args.seeds.split(",") if s.strip()]

    def m(rows, key):
        return statistics.fmean([r["tot"].get(key, 0) for r in rows]) if rows else 0.0

    print(f"top reference: {len(ref)} seats, reward mean="
          f"{statistics.fmean([s['reward'] for s in ref]):.0f}")
    print(f"ours:          {len(ours)} episode(s), reward mean="
          f"{statistics.fmean([o['reward'] for o in ours if o['reward'] is not None]):.0f}")
    print()

    rows = ["slots", "work", "move", "idle", "wasted", "peak_hands", "mean_hands"]
    print(f"{'metric':<16}{'ours':>12}{'top':>12}{'delta':>12}{'ratio':>8}")
    for k in rows:
        o, t = m(ours, k), m(ref, k)
        ratio = (o / t) if t else float("inf") if o else 1.0
        print(f"{k:<16}{o:>12.1f}{t:>12.1f}{o - t:>+12.1f}{ratio:>8.2f}")

    print()
    print(f"{'share':<16}{'ours':>12}{'top':>12}")
    for k in ("work", "move", "idle"):
        o = m(ours, k) / m(ours, "slots") * 100 if m(ours, "slots") else 0
        t = m(ref, k) / m(ref, "slots") * 100 if m(ref, "slots") else 0
        print(f"{k + ' %':<16}{o:>11.1f}%{t:>11.1f}%")

    om, ow = m(ours, "move"), m(ours, "work")
    tm, tw = m(ref, "move"), m(ref, "work")
    print()
    print(f"travel tax (moves per work action):  ours {om / ow if ow else 0:.2f}"
          f"   top {tm / tw if tw else 0:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
