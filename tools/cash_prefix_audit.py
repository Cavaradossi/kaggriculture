#!/usr/bin/env python3
"""Read the shipped agent's day-by-day cash position, and prove the reading against the engine.

Why this exists: every attempt to grow production through the deployed tape has been stopped by an
affordability judgement, and none of those judgements was ever compared with what the engine does with
the money. Before any candidate is scored, the reader of the cash path has to agree with the engine
coin by coin on the parent's own season, or nothing a later forecast says about a candidate is
trustworthy.

Nothing here intervenes. It plays the shipped entry unchanged against a chosen opponent, records every
coin movement through the engine's own functions, and reports per day what the seat started with, what
it ended with, and the lowest it ever held inside the day. The inside-the-day minimum is the point: a
daily close can look solvent while the sequence that produced it dipped below zero.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.market_cash_recorder import TURNS_PER_DAY, cash_summary, recording  # noqa: E402

DEFAULT_TURNS = 719


def money_at(step_row, seat):
    """Cash of one seat as the framework reported it at that step."""
    return float(step_row[seat]["observation"]["farms"][seat]["money"])


def cash_series(steps, seat, turns_per_day=TURNS_PER_DAY):
    """One cash reading per step for a seat, the shape the engine's own ledger can be compared to."""
    return [money_at(row, seat) for row in steps]


def daily_prefix(steps, seat, turns_per_day=TURNS_PER_DAY):
    """Start, low and end of one seat's cash for every day of the episode.

    Day boundaries follow the recorder: the day opens at the last step of the previous day, because
    that is the position the day's first order is judged against.
    """
    days = {}
    last_step = len(steps) - 1
    for first in range(0, len(steps), turns_per_day):
        day = first // turns_per_day
        final = min(first + turns_per_day - 1, last_step)
        window = steps[first:final + 1]
        values = [money_at(row, seat) for row in window]
        opening = money_at(steps[max(first - 1, 0)], seat)
        days[day] = {"opening": opening, "closing": values[-1], "lowest": min(values),
                     "spent_since_open": opening - min(values)}
    return days


def first_unsolvent_step(days):
    """The first day whose inside-the-day low drops below zero, or None."""
    for day in sorted(days):
        if days[day]["lowest"] < 0:
            return day
    return None


def audit_episode(entry_path, opponent_path, seat, seed, turns=DEFAULT_TURNS):
    """Play one seat of the episode with the shipped entry and report its cash path.

    The identity verdict comes from the recorder and covers both seats of the episode, opponent
    included, which is a stricter check than asking only about the seat we care about.
    """
    from kaggle_environments import make
    with recording() as rows:
        environment = make("kaggriculture", configuration={"seed": seed, "episodeSteps": turns + 1})
        environment.run([entry_path, opponent_path] if seat == 0 else [opponent_path, entry_path])
    steps = environment.steps
    if len(steps) < turns + 1:
        raise RuntimeError("the run issued %d of %d steps, so an agent raised and the engine "
                           "swallowed it" % (len(steps), turns + 1))
    summary = cash_summary(rows, steps)
    days = daily_prefix(steps, seat)
    terminal = money_at(steps[-1], seat)
    purchases = {}
    for step, row_seat, operation, item, _coins, committed in rows:
        if row_seat == seat and str(operation).startswith("BUY_"):
            key = "%s:%s" % (operation, item or "")
            record = purchases.setdefault(key, {"attempts": 0, "committed": 0, "first_step": step,
                                                "first_committed_step": None})
            record["attempts"] += 1
            record["committed"] += int(bool(committed))
            if committed and record["first_committed_step"] is None:
                record["first_committed_step"] = step
    return {"seed": seed, "seat": seat, "terminal_cash": terminal,
            "statuses": [steps[-1][0].status, steps[-1][1].status],
            "identity": summary["checks"],
            "cash_series": cash_series(steps, seat),
            "purchases": purchases,
            "entry_days": {str(day): value for day, value in sorted(days.items())},
            "first_unsolvent_day": first_unsolvent_step(days),
            "coin_rows": len(rows)}


def require_shipped_shape(entry_path):
    package = pathlib.Path(entry_path).resolve().parent
    if not (package / "actions.json").exists():
        raise SystemExit("%s has no actions.json beside it, so it is not the shipped package shape"
                         % entry_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=pathlib.Path, default=pathlib.Path("main.py"))
    parser.add_argument("--opponent", type=pathlib.Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--turns", type=int, default=DEFAULT_TURNS)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args()
    require_shipped_shape(args.entry)

    episodes = []
    for seed in args.seeds:
        for seat in (0, 1):
            report = audit_episode(str(args.entry), str(args.opponent), seat, seed, args.turns)
            episodes.append(report)
            print("seed %d seat %d: identity %s over %d seat-days, %d coin rows, terminal %.0f, "
                  "first unsolvent day %s"
                  % (seed, seat,
                     "exact" if report["identity"]["daily_identity_ok"] else "FAILED",
                     report["identity"]["days_checked"], report["coin_rows"],
                     report["terminal_cash"], report["first_unsolvent_day"]))

    payload = {
        "kind": "parent_cash_prefix_audit",
        "card_id": "CARD-PRODUCTION-CHAIN-GENERATION-20260921",
        "gate": "G0 instrument identity. The parent's unchanged season, no candidate and no intervention",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/cash_prefix_audit.py --seeds %s --opponent %s"
                  % (" ".join(str(seed) for seed in args.seeds), args.opponent),
        "entry_sha256": hashlib.sha256(args.entry.read_bytes()).hexdigest(),
        "tape_sha256": hashlib.sha256(
            (args.entry.resolve().parent / "actions.json").read_bytes()).hexdigest(),
        "tape_hash_note": ("hashed bytes are the working copy this run parsed. With core.autocrlf on "
                           "Windows that copy is CRLF and differs from the committed blob, so compare "
                           "against the packaged bytes, not git cat-file output, before calling a "
                           "mismatch a drift"),
        "episodes": episodes,
        "all_identities_exact": all(episode["identity"]["daily_identity_ok"]
                                    for episode in episodes),
        "any_terminal_status_not_done": [
            episode["statuses"] for episode in episodes if "DONE" not in episode["statuses"]],
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"episodes": len(episodes),
                      "all_identities_exact": payload["all_identities_exact"]}, indent=1))
    return 0 if payload["all_identities_exact"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
