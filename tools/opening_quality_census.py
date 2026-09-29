"""Rank staged packages by the money they bank in the first days against a passive opponent.

Why this instrument exists: the operator asked whether any open-source package opens better than the
one we are running, and insisted the answer must come from source-level understanding. Before reading
368 packages, screen them on the one quantity an opening actually produces -- settled money per day --
with the opponent removed (`pass`), so nothing about match-up luck or the pool enters the reading.

Boundaries, stated because the repository has been burned by all three:
1. This is an OPEN-LOOP screen. A passive opponent never contests land, orders, or town demand, so the
   numbers rank openings, not strength, and they cannot support a win-rate or promotion claim (AGENTS.md
   reserves those for the paired gate). Its only authorized output is "which packages get read next".
2. Candidate always sits at seat 0 on every seed. Seat asymmetry is real in this engine, so a single
   seat is a deliberate fixed condition, not an oversight: it keeps the seeds comparable across entries.
3. Day d's money is read at step index d*24 -- the first observation of day d+1, which already carries
   day d's boundary settlement. A clamped tail is named in `truncated_days` rather than zeroed.

Offline-only research tooling; never imported by online code.
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import contextlib
import io
import json
import os
import hashlib
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ["PYTHONHASHSEED"] = "0"
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

ROOT = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or HERE.parent)
STEPS_PER_DAY = 24
DAYS_IN_SEASON = 30


def money_at_day(steps, seat, day, from_seat=0):
    """Money of `seat` as settled at the end of `day`, read from `from_seat`'s observation."""
    index = min(day * STEPS_PER_DAY, len(steps) - 1)
    return int(steps[index][from_seat]["observation"]["farms"][seat]["money"])


def daily_money_curve(steps, seat, days=DAYS_IN_SEASON, from_seat=0):
    """One settled money value per day; days past the last step are clamped and named."""
    last = len(steps) - 1
    curve, truncated = [], []
    for day in range(1, days + 1):
        index = day * STEPS_PER_DAY
        if index > last:
            truncated.append(day)
            index = last
        curve.append(int(steps[index][from_seat]["observation"]["farms"][seat]["money"]))
    return {"curve": curve, "truncated_days": truncated}


def action_stream(steps, seat, upto):
    """The actions `seat` emitted, counted from step 1; step 0 is an observation with no action."""
    return [str(steps[index][seat].get("action")) for index in range(1, min(upto, len(steps) - 1) + 1)]


def season_profile(steps, seat, days=DAYS_IN_SEASON, from_seat=0):
    """Money, worker hands, and unlocked quadrants at each day boundary.

    Cash alone is the wrong opening metric, measured 2026-09-29 on our own live byte: it spends down
    to 15 coins by day 1 and only reaches 204,840 by day 29, so a package that hoards cash early is
    not better, it is just later. These three counters are what an opening actually establishes.
    """
    last = len(steps) - 1
    out, truncated = [], []
    for day in range(1, days + 1):
        index = min(day * STEPS_PER_DAY, last)
        if day * STEPS_PER_DAY > last:
            truncated.append(day)
        farm = steps[index][from_seat]["observation"]["farms"][seat]
        out.append({"day": day, "money": int(farm["money"]),
                    "hands": len(farm.get("hands") or []),
                    "quadrants": len(farm.get("unlocked_quadrants") or [])})
    return {"profile": out, "truncated_days": truncated}


def rank_entries(rows, day, control, floor):
    """Rank entries by settled money at `day` against the control's median, floor-gated."""
    usable = [row for row in rows if "error" not in row]
    failed = sorted(row["entry"] for row in rows if "error" in row)
    for row in usable:
        if len(row["curve"]) < day:
            raise ValueError("no reading for day %d: %s only recorded %d day(s)"
                             % (day, row["entry"], len(row["curve"])))
    control_rows = [row for row in usable if row["entry"] == control]
    if not control_rows:
        raise ValueError("control %r was not run, so nothing is comparable" % control)
    control_value = statistics.median([row["curve"][day - 1] for row in control_rows])
    table = sorted(
        ({"entry": row["entry"],
          "money": int(row["curve"][day - 1]),
          "versus_control": int(row["curve"][day - 1] - control_value),
          "seeds_recorded": len(row.get("curves", [1])),
          "clamped_at_this_day": bool(day in row.get("truncated_days_union", [])),
          "opening_fixed_fraction": row.get("opening_fixed_fraction")
          } for row in usable),
        key=lambda item: (-item["versus_control"], item["entry"]))
    candidates = [item for item in table
                  if item["entry"] != control and item["versus_control"] >= floor]
    return {"day": day, "control": control, "control_value": control_value,
            "floor_coins": floor, "table": table, "candidates": candidates,
            "failed_entries": failed}


def _probe_one(job):
    entry, path, seed, days, upto = job
    import oss_ladder
    try:
        from kaggle_environments import make
        agent = oss_ladder.kaggle_entry(path)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": int(seed)},
                       debug=False)
            env.run([agent, "pass"])
        record = season_profile(env.steps, 0, days)
        curve = [item["money"] for item in record["profile"]]
        statuses = [str(step.get("status", "")) for step in env.steps[-1]]
        if statuses != ["DONE", "DONE"]:
            return {"entry": entry, "seed": seed, "error": "episode did not finish: %s" % statuses}
        return {"entry": entry, "seed": seed, "curve": curve,
                "hands": [item["hands"] for item in record["profile"]],
                "quadrants": [item["quadrants"] for item in record["profile"]],
                "truncated_days": record["truncated_days"],
                "stream": action_stream(env.steps, 0, upto)}
    except Exception as exc:  # a broken payload is a fact about the payload, not a crash of the census
        return {"entry": entry, "seed": seed, "error": repr(exc)[:200]}


def run_census(entries, seeds, days, upto, workers):
    jobs = [(entry, path, seed, days, upto) for entry, path in sorted(entries.items())
            for seed in seeds]
    per_entry = {}
    pool_kwargs = {"max_workers": workers}
    if sys.version_info >= (3, 11):
        pool_kwargs["max_tasks_per_child"] = 4
    import time
    started = time.monotonic()
    with cf.ProcessPoolExecutor(**pool_kwargs) as pool:
        for index, row in enumerate(pool.map(_probe_one, jobs, chunksize=1), start=1):
            per_entry.setdefault(row["entry"], []).append(row)
            if index % 40 == 0 or index == len(jobs):
                print("probed %d/%d games  %.0fs  entries %d"
                      % (index, len(jobs), time.monotonic() - started, len(per_entry)), flush=True)
    rows = []
    for entry, results in sorted(per_entry.items()):
        good = [item for item in results if "error" not in item]
        bad = [item for item in results if "error" in item]
        if not good:
            rows.append({"entry": entry, "error": "; ".join(item["error"] for item in bad)[:400]})
            continue
        curves = [item["curve"] for item in good]
        streams = [item["stream"] for item in good]
        width = min((len(stream) for stream in streams), default=0)
        fixed = (sum(1 for index in range(width)
                     if len({stream[index] for stream in streams}) == 1) / width) if width else None
        rows.append({"entry": entry, "seeds_ok": len(good), "seeds_failed": len(bad),
                     "curves": curves, "opening_fixed_fraction": fixed, "width": width,
                     "curve_median": [int(statistics.median(column)) for column in zip(*curves)],
                     "truncated_days_union": sorted({day for item in good
                                                     for day in item["truncated_days"]}),
                     "opening_first": streams[0] if streams else [],
                     "hands_median": [int(statistics.median(column))
                                      for column in zip(*[item["hands"] for item in good])],
                     "quadrants_median": [int(statistics.median(column))
                                          for column in zip(*[item["quadrants"] for item in good])],
                     "curve": [int(statistics.median(column)) for column in zip(*curves)]})
    return rows, jobs, per_entry


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default="34000,34001,34002,34003")
    parser.add_argument("--days", type=int, default=DAYS_IN_SEASON)
    parser.add_argument("--upto", type=int, default=144, help="steps of the opening to keep")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--only", default="", help="comma list of staged names or sha12 to restrict to")
    parser.add_argument("--control", default="36812d632b18", help="entry ranked against, by staged name")
    parser.add_argument("--floor", type=int, default=500)
    parser.add_argument("--rank-days", default="8,29", help="comma list of days to rank on")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)

    import oss_ladder
    registry = oss_ladder.build_registry()
    by_hash = {}
    for name, item in registry.items():
        by_hash.setdefault(item["sha256_12"], []).append(name)
    wanted = ({s.strip() for s in args.only.split(",") if s.strip()}
              if args.only else set(registry))
    entries = {}
    for token in sorted(wanted):
        if token in registry:
            entries[token] = registry[token]["path"]
        elif len(by_hash.get(token, [])) == 1:
            name = by_hash[token][0]
            entries[name] = registry[name]["path"]
        else:
            for name in by_hash.get(token, []):
                entries[name] = registry[name]["path"]
    seeds = [int(x) for x in args.seeds.split(",") if x.strip()]
    rows, jobs, _raw = run_census(entries, seeds, args.days, args.upto, args.workers)
    rankings = []
    for day in (int(x) for x in args.rank_days.split(",") if x.strip()):
        try:
            rankings.append(rank_entries(rows, day=day, control=args.control, floor=args.floor))
        except ValueError as exc:
            rankings.append({"day": day, "error": str(exc)})
    for row in rows:  # the full opening text is not evidence to commit; keep the money, name the streams
        row["opening_sha256_12"] = [oss_ladder._sha256_text(joined)[:12] for joined in row.pop("openings", [])] \
            if "openings" in row else []
    payload = {"kind": "opening_quality_census",
               "captured_at": datetime.now(timezone.utc).isoformat(),
               "source": " ".join([sys.executable, "tools/opening_quality_census.py",
                                   *(argv or [])]),
               "seeds": seeds, "games": len(jobs), "control": args.control,
               "opponent": "pass", "seat": 0,
               "caveat": "open-loop screen: ranks the money an opening banks with no contested "
                         "land, orders, or town demand; supports no win-rate or promotion reading",
               "rows": rows, "rankings": rankings}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    for item in rankings:
        if "error" in item:
            print("day %s: %s" % (item["day"], item["error"]))
            continue
        print("day %d  control %s = %s  floor %d  candidates %d  failed %d"
              % (item["day"], item["control"], item["control_value"], item["floor_coins"],
                 len(item["candidates"]), len(item["failed_entries"])))
        for row in item["table"][:12]:
            print("   %-24s %10s  %+10s%s" % (row["entry"], row["money"], row["versus_control"],
                                              "  [clamped]" if row["clamped_at_this_day"] else ""))
    print("written:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
