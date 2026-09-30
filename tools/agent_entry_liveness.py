"""Refuse to call a cached edge an opponent when that arm never actually played.

Measured 2026-09-30, card 69 stage 2: 64 of 288 games went to two "opponents" that were not agents at
all, and both looked like decisive wins in a margin table.

  `5557204731a1` finished 32/32 games at exactly 3,000 - the engine's starting cash, nothing earned in
  720 steps - because the loader picked the wrong callable. `kaggle_environments.agent.get_last_callable`
  returns `[v for v in env.values() if callable(v)][-1]` after exec'ing the module: `env` is a dict, so
  the order is by FIRST binding of each name, and rebinding an existing name does not move it. That
  notebook bound `agent` at line 978 and merely rebound it at line 3436, so the loader picked the
  two-argument helper at line 3410, which returns the configuration dict as an action and does nothing.

  `ee390840db7b` carried no cash in 32 rows: a 130-line IPython animation cell whose only top-level
  callable is `show_farm_motion`, so loading it raised ModuleNotFoundError.

There is deliberately no static entry predictor here. One was written and measured against the 21
payloads this ladder already has rows for: its answer disagreed with the entry the ladder actually
executed in 8 of 21 cases, so it cannot be used to predict anything and was deleted. The executed
entry IS recorded per row by `oss_ladder.one()` and that record is what this tool reports.

Run against a cache directory:
    .venv/Scripts/python.exe tools/agent_entry_liveness.py screen \
        --cache-dir .research/oss_reproduce_20260921/ladder --control <sha12> [--out FILE]
Exit code is non-zero when any opponent of the control is DEAD_ARM or NO_VALID_ROWS, so a card driver
can refuse to publish an edge built on those rows.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

START_CASH = 3000


def arm_cash(rows, agent: str):
    """Each recorded final cash belonging to `agent`, resolved by SEAT not by list position.

    cash[] is indexed by seat; row["seat"] says which seat `left` occupies. Reading cash[0] as "left's
    cash" makes a dead arm look alive in half its games - the mistake this function exists to stop.
    """
    out = []
    for row in rows:
        if row.get("bad") or row.get("error") or not row.get("cash"):
            continue
        if agent not in (row.get("left"), row.get("right")):
            continue
        at = 0 if ((row["seat"] == 0) == (row.get("left") == agent)) else 1
        out.append(row["cash"][at])
    return out


def arm_is_live(rows, agent: str, start_cash: int = START_CASH) -> bool:
    """True only if this arm moved off the engine's starting cash in at least one played game."""
    cash = arm_cash(rows, agent)
    return bool(cash) and any(value != start_cash for value in cash)


def verdict(rows, agent: str, start_cash: int = START_CASH) -> str:
    """NO_VALID_ROWS when nothing was played, DEAD_ARM when it played and earned nothing, else LIVE."""
    cash = arm_cash(rows, agent)
    if not cash:
        return "NO_VALID_ROWS"
    if all(value == start_cash for value in cash):
        return "DEAD_ARM"
    return "LIVE"


def executed_entries(rows, agent: str):
    """The callable names the ladder recorded as having actually played, newest rows first ignored."""
    return sorted({(row.get("entry") or {}).get(agent) for row in rows
                   if (row.get("entry") or {}).get(agent)})


def load_pair_rows(cache_dir: pathlib.Path, agent: str, control: str):
    rows = []
    for pattern in ("%s__%s__*" % (agent, control), "%s__%s__*" % (control, agent)):
        for path in cache_dir.glob(pattern):
            try:
                rows.append(json.loads(path.read_text(encoding="utf-8")))
            except (ValueError, OSError):
                print("unreadable row: %s" % path.name, file=sys.stderr)
    return rows


def cached_opponents(cache_dir: pathlib.Path, control: str):
    opponents = set()
    for path in cache_dir.glob("*__*__*.json"):
        parts = path.name.split("__")
        if len(parts) >= 4 and control in (parts[0], parts[1]):
            opponents.add(parts[1] if parts[0] == control else parts[0])
    return sorted(opponents)


def screen(cache_dir: pathlib.Path, control: str) -> list[dict]:
    report = []
    for agent in cached_opponents(cache_dir, control):
        rows = load_pair_rows(cache_dir, agent, control)
        cash = arm_cash(rows, agent)
        report.append({
            "agent": agent, "games": len(cash), "verdict": verdict(rows, agent),
            "executed_entry": executed_entries(rows, agent),
            "cash_min": min(cash) if cash else None, "cash_max": max(cash) if cash else None,
        })
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("action", choices=["screen"])
    ap.add_argument("--cache-dir", type=pathlib.Path, required=True)
    ap.add_argument("--control", required=True)
    ap.add_argument("--out", type=pathlib.Path)
    args = ap.parse_args(argv)

    report = screen(args.cache_dir, args.control)
    unusable = 0
    for row in report:
        flag = "" if row["verdict"] == "LIVE" else "  <-- not an opponent, do not report this as weaker"
        if flag:
            unusable += 1
        print("%-14s %-13s games=%-4d cash=%s..%s executed=%s%s"
              % (row["agent"], row["verdict"], row["games"], row["cash_min"], row["cash_max"],
                 ",".join(row["executed_entry"]) or "-", flag))
    if args.out:
        args.out.write_text(json.dumps(report, indent=1), encoding="utf-8")
        print("wrote %s" % args.out)
    return 1 if unusable else 0


if __name__ == "__main__":
    raise SystemExit(main())
