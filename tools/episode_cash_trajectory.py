#!/usr/bin/env python3
"""When does a lost game actually separate? Per-season-day cash delta from recorded replays.

`docs/RESEARCH.md` carries two contradictory readings of the same question: one says the collapse sits on
season days 22-28, the other that losing games start bleeding on days 6-9. Both were read off 6-7 games.
The cached replay library now holds about 90 games with a decisive margin, so this measures it instead.

Where the money is read from: each seat's step carries `observation.farms[i].money`, the live cash of farm
`i`, and the list is the same in both seats' views with `farms[seat].money == rewards[seat]` at the end.
The tool checks that identity on every file it reads and refuses to report a game whose boundary money
disagrees with the recorded result, so a wrong index cannot quietly become a curve.

A day's boundary is the money at the first step of the following day, i.e. after that day's actions were
resolved; the last day falls back to the final step. Day numbers in the output are 1-based season days.

Offline and read-only: 0 engine games, no network.

Run:  python tools/episode_cash_trajectory.py --episode-list <file of replay paths> [--out <json>]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from action_stream_divergence import episode_label  # same filename rule as the divergence ruler

HOURS_PER_DAY = 24

#: Season-day boundary pairs (1-based) used for the window table: early, mid, the last third, and its halves.
WINDOWS = [(1, 9), (9, 15), (15, 21), (21, 25), (25, 30)]


def label(path):
    """The episode number a human can look up, from either filename shape on disk."""
    return episode_label(path, {})


def _median(values):
    return round(statistics.median(values), 1) if values else None


def window_gain_by_outcome(games, windows=WINDOWS):
    """Median cash gained per window by the eventual winner and by the eventual loser.

    Third-party games have no "our seat", so the two sides are named by the outcome. Seat order is
    ignored on purpose: which seat won is an assignment detail, not a fact about the programmes.
    """
    out = []
    for lo, hi in windows:
        winners, losers, nets = [], [], []
        for game in games:
            by_day = {day["day"]: day for day in game["days"]}
            if lo not in by_day or hi not in by_day:
                continue
            seat0 = by_day[hi]["our_money"] - by_day[lo]["our_money"]
            seat1 = by_day[hi]["their_money"] - by_day[lo]["their_money"]
            winner, loser = (seat0, seat1) if game["terminal_delta"] >= 0 else (seat1, seat0)
            winners.append(winner)
            losers.append(loser)
            nets.append(winner - loser)
        out.append({"window": "day%d->day%d" % (lo, hi), "games": len(nets),
                    "winner_gain_median": _median(winners), "loser_gain_median": _median(losers),
                    "net_median": _median(nets)})
    return out

CAVEATS = [
    "cash at a boundary is what the engine recorded for that seat, not a counterfactual: a day that "
    "looks flat can hide an order that was refused and a day that looks rich can hide a purchase that "
    "only paid off later",
    "the curve pools games against different opponents, so a dip on one day is a field-average statement "
    "about the games in that bucket, not a mechanism located in time",
    "bucket membership is decided by the terminal margin, which is an outcome, so these curves describe "
    "how games that ended thin or wide unfolded; they do not by themselves say what to change",
]


def _money(record, seat):
    farms = (record.get("observation") or {}).get("farms") or []
    return farms[seat]["money"] if len(farms) > seat else None


def daily_delta_curve(episode, our_seat=0, hours_per_day=HOURS_PER_DAY):
    """Per-season-day cash of both seats and how the gap between them moved."""
    steps = episode["steps"]
    first_of_day = {}
    for index, step in enumerate(steps):
        day = (step[our_seat].get("observation") or {}).get("day")
        if day is not None and day not in first_of_day:
            first_of_day[day] = index
    days = sorted(first_of_day)
    final = len(steps) - 1
    opening = steps[0][our_seat].get("observation") or {}
    start_ours = opening["farms"][our_seat]["money"]
    start_theirs = opening["farms"][1 - our_seat]["money"]
    previous_delta = start_ours - start_theirs
    out = []
    for day in days:
        boundary = first_of_day[day + 1] if (day + 1) in first_of_day else final
        ours = _money(steps[boundary][our_seat], our_seat)
        theirs = _money(steps[boundary][1 - our_seat], 1 - our_seat)
        delta = ours - theirs
        out.append({"day": day + 1, "our_money": ours, "their_money": theirs,
                    "delta": round(delta, 2), "delta_change": round(delta - previous_delta, 2)})
        previous_delta = delta
    return {"season_days": len(out), "opening_delta": round(start_ours - start_theirs, 2),
            "terminal_delta": out[-1]["delta"] if out else None, "days": out}


def pooled_mean_change(games):
    """Mean per-day change of the cash gap across a bucket of games, by 1-based season day."""
    totals = {}
    counts = {}
    for game in games:
        for day in game["days"]:
            totals[day["day"]] = totals.get(day["day"], 0.0) + day["delta_change"]
            counts[day["day"]] = counts.get(day["day"], 0) + 1
    return [round(totals[day] / counts[day], 1) for day in sorted(totals)]


def pooled_mean_delta(games):
    """Mean level of the cash gap on each day, which is what 'where do we start losing' asks."""
    totals = {}
    counts = {}
    for game in games:
        for day in game["days"]:
            totals[day["day"]] = totals.get(day["day"], 0.0) + day["delta"]
            counts[day["day"]] = counts.get(day["day"], 0) + 1
    return [round(totals[day] / counts[day], 1) for day in sorted(totals)]


def buckets(rows):
    scored = [row for row in rows if row.get("terminal_delta") is not None]
    return {
        "win": [r for r in scored if r["terminal_delta"] > 0],
        "tie": [r for r in scored if r["terminal_delta"] == 0],
        "loss_thin_le_2000": [r for r in scored if -2000 <= r["terminal_delta"] < 0],
        "loss_wide_gt_2000": [r for r in scored if r["terminal_delta"] < -2000],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode-list", required=True, help="file with one replay path per line")
    parser.add_argument("--our-team", default="OnlyFarms")
    parser.add_argument("--out", default=str(ROOT / "src/agent/experiments/results/action-divergence-in-thin-losses/cash_trajectory.json"))
    args = parser.parse_args()

    paths = [line.strip() for line in
             pathlib.Path(args.episode_list).read_text(encoding="utf-8").splitlines() if line.strip()]
    rows, failures = [], []
    for path in paths:
        episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        names = episode.get("info", {}).get("TeamNames") or []
        if len(names) < 2:
            failures.append({"file": path, "error": "no TeamNames"})
            continue
        our_seat = names.index(args.our_team) if args.our_team in names else 0
        curve = daily_delta_curve(episode, our_seat=our_seat)
        rewards = episode.get("rewards") or [None, None]
        # Known-answer control: the boundary cash must be the recorded result for both seats.
        last = episode["steps"][-1]
        check = [_money(last[seat], seat) for seat in (0, 1)]
        if check != list(rewards):
            failures.append({"file": path, "error": "boundary money %s != rewards %s" % (check, rewards)})
            continue
        rows.append({"file": pathlib.Path(path).name, "teams": names, "our_seat": our_seat,
                     "terminal_delta": curve["terminal_delta"], **curve})
        print("  %-11s %-20s terminal delta %+9.0f over %s season days"
              % (label(path), names[1 - our_seat][:20],
                 curve["terminal_delta"], curve["season_days"]), flush=True)

    groups = buckets(rows)
    document = {
        "kind": "episode-cash-trajectory",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": " ".join([sys.executable, "tools/episode_cash_trajectory.py"] + sys.argv[1:]),
        "games_read": len(rows), "games_rejected": failures,
        "by_outcome": {name: {"n": len(members),
                              "mean_terminal_delta": round(statistics.fmean([r["terminal_delta"] for r in members]), 1)
                              if members else None,
                              "pooled_mean_delta_by_day": pooled_mean_delta(members),
                              "pooled_mean_change_by_day": pooled_mean_change(members),
                              "window_gain_by_outcome": window_gain_by_outcome(members)}
                       for name, members in groups.items()},
        "caveats": CAVEATS,
        "rows": rows,
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, stats in document["by_outcome"].items():
        print("  %-20s n=%-4s mean terminal %+9.1f | level by day %s"
              % (name, stats["n"], stats["mean_terminal_delta"] or 0.0,
                 stats["pooled_mean_delta_by_day"][:6]), flush=True)
    print("rejected", len(failures), "games; wrote", out)


if __name__ == "__main__":
    main()
