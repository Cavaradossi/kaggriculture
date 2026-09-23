"""Measure our own live public episodes in coins, and keep only derived evidence.

Kaggle's publicScore is a Bradley-Terry reading over opponents we do not choose, so everything the
repository has said about the top of the board has been about that number. The episode files carry
both teams' names and both teams' final cash, so joining them to a leaderboard export answers the
question publicScore cannot: against a given strength of opponent, how often do we win, by how many
coins, and is the money on the table the same thing as who gets it.

Downloads are streamed one episode at a time and deleted once the row is extracted, so raw replays
never reach Git or the disk for long. Reads only: no submission, no slot, no opponent code.
Re-runnable: `python tools/live_field_margin_measurement.py --help`.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import glob
import io
import json
import math
import statistics
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.kaggle_cli import run_kaggle  # noqa: E402

OUR_TEAM = "OnlyFarms"
# Labels match those in the committed artifact so a re-run joins the same lineage, not a new one.
DEFAULT_PACKAGES = {"56480046": "v15-market-stack in-slot",
                   "56470272": "v7m1-onto-pipe18 in-slot",
                   "56445007": "pipe18 out-of-slot"}
BANDS = [(0.0, 2000.0), (2000.0, 2300.0), (2300.0, 2500.0), (2500.0, 2700.0), (2700.0, 4000.0)]
FUNDING_LINE = 2000.0


def cli(*args):
    """Tolerant of a slow 36 MB replay: one retry at a longer budget, then the game is skipped.

    A batch died at 41 games when a download passed the CLI default timeout and the exception ended
    the run, so a timeout must read as a skipped episode, never as a lost batch.
    """
    import subprocess
    for attempt, allowance in enumerate((600, 900)):
        try:
            return run_kaggle(*args, check=False, timeout=allowance)
        except subprocess.TimeoutExpired:
            print("  attempt %d timed out on the last three arguments of a kaggle call" % (attempt + 1),
                  flush=True)
    return type("TimedOut", (), {"returncode": 124, "stdout": "", "stderr": "timed out"})()


def first_document(text):
    return json.JSONDecoder().raw_decode(text.lstrip())[0]


def stdout_text(done):
    return done.stdout if isinstance(done.stdout, str) else done.stdout.decode("utf-8", "replace")


def board_by_team(work_dir):
    """Fresh leaderboard export joined by team name: name to (rank, score)."""
    work_dir.mkdir(parents=True, exist_ok=True)
    if cli("competitions", "leaderboard", "kaggriculture", "--download", "-p", str(work_dir)).returncode:
        raise ValueError("leaderboard download failed")
    archive = max(Path(path) for path in glob.glob(str(work_dir / "*.zip")))
    with zipfile.ZipFile(archive) as package:
        with package.open(package.namelist()[0]) as handle:
            rows = list(csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8-sig")))
    table = {row["TeamName"]: (int(row["Rank"]), float(row["Score"]))
             for row in rows if row.get("TeamName") and row.get("Score")}
    return table, len(rows)


def episode_ids(submission_id, limit):
    done = cli("competitions", "episodes", str(submission_id), "--format", "json", "-q")
    if done.returncode:
        return []
    body = first_document(stdout_text(done))
    rows = [row for row in (body if isinstance(body, list) else [])
            if row.get("state") == "EpisodeState.COMPLETED"]
    rows.sort(key=lambda row: row["id"], reverse=True)
    return rows[:limit]


def extract(episode_id, work_dir):
    """Identity and cash of both seats from one episode; the raw file is deleted at the end.

    What these files really carry was measured before relying on them: the opponent entry of
    `observation.farms` is a mirror of our own row except for its money (tiles and farmer positions
    identical 720/720), and the second seat's action column repeats ours on 606/720 steps. So
    opponent layout and orders are NOT recoverable here, and nothing in this tool claims otherwise.
    """
    path = work_dir / ("episode-%s-replay.json" % episode_id)
    if cli("competitions", "replay", str(episode_id), "-p", str(work_dir), "-q").returncode \
            or not path.exists():
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            body = json.load(handle)
        info = body.get("info") or {}
        names = info.get("TeamNames") or []
        if OUR_TEAM not in names or len(names) != 2:
            return {"skip": "not our episode or not two seats", "names": names}
        our_seat = names.index(OUR_TEAM)
        steps = body.get("steps") or []
        rewards, statuses = body.get("rewards") or [], body.get("statuses") or []
        return {"episode_id": episode_id, "seed": info.get("seed"), "our_seat": our_seat,
                "opponent": names[1 - our_seat], "our_reward": rewards[our_seat],
                "opponent_reward": rewards[1 - our_seat], "our_status": statuses[our_seat],
                "opponent_status": statuses[1 - our_seat], "steps": len(steps),
                "daily_cash": daily_cash(steps, our_seat)}
    finally:
        if path.exists():
            path.unlink()


def daily_cash(steps, our_seat):
    """Both farms' cash at the end of each observed day, keyed by the observation's own day.

    A first attempt sampled at `day * 24 - 1` and labelled the row by that loop counter, which is
    one day ahead of what the observation reports, so the row named day 12 held day 11's cash.
    """
    last_for_day = {}
    for step in steps:
        observation = step[0]["observation"]
        farms = observation["farms"]
        last_for_day[observation["day"]] = [farms[our_seat]["money"], farms[1 - our_seat]["money"]]
    return [[day, last_for_day[day][0], last_for_day[day][1]] for day in sorted(last_for_day)]


def collect(packages, episodes_per_package, ledger):
    seen = {json.loads(line)["episode_id"] for line in ledger.read_text(encoding="utf-8").splitlines()
            if line.strip()} if ledger.exists() else set()
    ledger.parent.mkdir(parents=True, exist_ok=True)
    for submission_id, label in packages.items():
        for row in episode_ids(submission_id, episodes_per_package):
            if row["id"] in seen:
                continue
            record = extract(row["id"], ledger.parent)
            if record is None or record.get("skip"):
                print("skip", row["id"], record, flush=True)
                continue
            record.update(submission=submission_id, package=label, created_at=row.get("createTime"))
            with ledger.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            seen.add(row["id"])
            print("recorded %d of %d games" % (len(seen), episodes_per_package * len(packages)), flush=True)


def mean(values):
    return statistics.fmean(values) if values else None


def phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def inverse_phi(p):
    low, high = -10.0, 10.0
    for _ in range(200):
        middle = (low + high) / 2
        if phi(middle) < p:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def level_and_margin(rows):
    """Split 'how much money was on the table' from 'who got the larger part of it'.

    This is the statistic that says why production-shaped gains keep failing to move the board: both
    seats' cash rises and falls with the table, and the difference between them is uncorrelated with
    how large the table was.
    """
    ours = [r["our_reward"] for r in rows]
    theirs = [r["opponent_reward"] for r in rows]
    level = [(a + b) / 2 for a, b in zip(ours, theirs)]
    margin = [a - b for a, b in zip(ours, theirs)]

    def correlation(x, y):
        mean_x, mean_y = statistics.fmean(x), statistics.fmean(y)
        numerator = sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y))
        denominator = math.sqrt(sum((a - mean_x) ** 2 for a in x) * sum((b - mean_y) ** 2 for b in y))
        return numerator / denominator if denominator else None

    level_sd, margin_sd = statistics.pstdev(level), statistics.pstdev(margin)
    return {
        "correlation_between_our_cash_and_theirs": round(correlation(ours, theirs), 3),
        "sd_of_table_level": round(level_sd), "sd_of_our_margin": round(margin_sd),
        "level_varies_this_many_times_more_than_outcome": round(level_sd / margin_sd, 1),
        "correlation_between_level_and_margin": round(correlation(level, margin), 3),
        "reading": "Money on a table and who wins it are nearly separate facts here. A policy that "
                   "raises what the position earns tends to raise what the opponent earns too, while "
                   "the outcome is a small difference on top of a level neither side controls, so a "
                   "claim must be stated as a split of the same table, not as absolute cash.",
    }


def shape(rows, margins):
    wins = [m for m in margins if m > 0]
    losses = sorted(-m for m in margins if m < 0)
    return {
        "mean_margin_when_we_win": mean(wins), "mean_deficit_when_we_lose": mean(losses),
        "largest_win": max(margins), "largest_loss": min(margins),
        "wins_above_funding_line": sum(1 for m in margins if m > FUNDING_LINE),
        "losses_below_funding_line": sum(1 for m in margins if m < -FUNDING_LINE),
        "median_deficit_of_a_loss": statistics.median(losses) if losses else None,
        "share_of_games_decided_by_less_than": {
            str(threshold): round(sum(1 for m in margins if abs(m) < threshold) / len(margins), 4)
            for threshold in (100, 500, 1000, 2000, 5000, 10000)},
        "losses_a_mechanism_would_have_turned": {
            str(gain): sum(1 for deficit in losses if deficit < gain)
            for gain in (250, 500, 1000, 2000, 5000)},
        "reading": "Wins are clustered and losses have a tail. The arithmetic in "
                   "losses_a_mechanism_would_have_turned moves a paired-cash figure into this "
                   "population, which is exactly the step whose transfer coefficient is unmeasured: "
                   "read it as how thin the games are, not as a projected win count.",
    }


def report(ledger, packages_note, work_dir):
    rows = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    table, board_rows = board_by_team(work_dir)
    margins = [r["our_reward"] - r["opponent_reward"] for r in rows]
    bands = {}
    for low, high in BANDS:
        group = [r for r in rows if r["opponent"] in table and low <= table[r["opponent"]][1] < high]
        if not group:
            continue
        group_margin = [r["our_reward"] - r["opponent_reward"] for r in group]
        bands["%d-%d" % (low, high)] = {
            "games": len(group), "wins": sum(1 for m in group_margin if m > 0),
            "mean_coin_margin": mean(group_margin), "median_coin_margin": statistics.median(group_margin),
            "best_margin": max(group_margin), "worst_margin": min(group_margin),
            "mean_our_cash": mean([r["our_reward"] for r in group]),
            "mean_opponent_cash": mean([r["opponent_reward"] for r in group]),
            "mean_cash_share": mean([r["our_reward"] / (r["our_reward"] + r["opponent_reward"])
                                     for r in group])}
    by_package = collections.defaultdict(list)
    for row in rows:
        by_package[row["package"]].append(row)
    packages = {}
    for label, group in by_package.items():
        group_margin = [r["our_reward"] - r["opponent_reward"] for r in group]
        packages[label] = {"games": len(group), "wins": sum(1 for m in group_margin if m > 0),
                           "mean_coin_margin": mean(group_margin),
                           "median_coin_margin": statistics.median(group_margin),
                           "mean_our_cash": mean([r["our_reward"] for r in group])}
    unmatched = sorted({r["opponent"] for r in rows if r["opponent"] not in table})
    return {
        "kind": "live field margin measurement",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": " ".join([Path(sys.executable).name, *sys.argv]),
        "instrument": "tools/live_field_margin_measurement.py",
        "packages_read": packages_note,
        "what_this_is": "Our own public episodes: both seats' final cash and our cash curve per day, "
                        "joined to a fresh leaderboard export by team name. A description of the "
                        "field we are given, not a paired experiment and not a promotion gate.",
        "games_recorded": len(rows),
        "win_draw_loss": [sum(1 for m in margins if m > 0), sum(1 for m in margins if m == 0),
                          sum(1 for m in margins if m < 0)],
        "coin_margin": {"mean": mean(margins), "median": statistics.median(margins),
                        "min": min(margins), "max": max(margins), "sd": statistics.pstdev(margins),
                        "mean_cash_share": mean([r["our_reward"] / (r["our_reward"] + r["opponent_reward"])
                                                 for r in rows])},
        "level_versus_margin": level_and_margin(rows),
        "shape": shape(rows, margins),
        "by_opponent_board_score_band": bands,
        "by_package": packages,
        "leaderboard_export": {"rows": board_rows, "teams_joined": len(table),
                               "our_rank_and_score": list(table.get(OUR_TEAM, (None, None))),
                               "opponents_not_found_on_the_board": [len(unmatched), unmatched[:10]]},
        "limits": [
            "Kaggle chooses the pairing, so this is the field we are given rather than a sample of "
            "the whole board, and taking the newest episodes per submission over-weights recent form.",
            "Two packages can share one tape lineage, and two seats of one episode are not two "
            "samples; per-package rows here are descriptive and not a ranking.",
            "Opponent identity is joined by team name at export time, so a rename between the game "
            "and the export drops out and is counted above rather than silently.",
            "The downloadable episode carries the opponent's cash but not their farm or orders, so no "
            "statement about how another team plays may be built on this file.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packages", nargs="*", default=None, metavar="SUBMISSION_ID[:LABEL]",
                        help="our submissions to read; default is the current in-slot pair")
    parser.add_argument("--episodes-per-package", type=int, default=24)
    parser.add_argument("--work-dir", type=Path, default=ROOT / ".research" / "live_field")
    parser.add_argument("--out", type=Path, default=None, help="write the derived artifact here")
    parser.add_argument("--analyse-only", action="store_true")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        # Opponent team names are user-chosen text; the console default codec aborts the run on one.
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    args.work_dir.mkdir(parents=True, exist_ok=True)
    ledger = args.work_dir / "episodes.jsonl"
    packages = parse_packages(args.packages)
    note = json.dumps(packages, ensure_ascii=False)
    if not args.analyse_only:
        collect(packages, args.episodes_per_package, ledger)
    body = report(ledger, note, args.work_dir)
    print(json.dumps({key: body[key] for key in
                      ("games_recorded", "win_draw_loss", "coin_margin", "level_versus_margin",
                       "shape", "by_opponent_board_score_band", "by_package")},
                     ensure_ascii=False, indent=1))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("wrote", args.out.relative_to(ROOT))


def parse_packages(values):
    if not values:
        return dict(DEFAULT_PACKAGES)
    picked = {}
    for value in values:
        submission_id, _, label = value.partition(":")
        picked[submission_id] = label or "package %s" % submission_id
    return picked


if __name__ == "__main__":
    main()
