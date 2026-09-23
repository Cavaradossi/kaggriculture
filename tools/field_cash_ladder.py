"""Measure the whole field in coins: what a team at a given board rating actually earns.

Our own episodes can only describe the pool we are paired into, so they cannot say how many coins
separate us from rank one. Other competitors' episodes can: `team-submissions <teamId>` and
`competitions episodes <submission_id>` answer for any team on the board, and the downloadable
replay of a game we were not in carries both seats' final cash unchanged. Sampling a ladder of
ranks therefore measures two things we have never been able to state:

  coins per rating point  - the exchange rate the transfer-coefficient gap needs, and
  how thin decisive margins are at each level of the board - whether the funding line is the right
                            size for a team that wants first place rather than tenth hundred.

Raw replays are deleted after each row is extracted; only aggregates and identities are kept.
"""
from __future__ import annotations

import argparse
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

SCRATCH = ROOT / ".research" / "field_ladder"
LEDGER = SCRATCH / "games.jsonl"
TEAMS = SCRATCH / "teams.json"
EPISODES_PER_TEAM = 6
UPPER_FIELD_RANK = 2000
LADDER_RANKS = [1, 2, 3, 5, 8, 12, 20, 35, 60, 100, 180, 300, 500, 800, 1200,
                1800, 2600, 4000, 6000, 8500, 9900]


def cli(*args):
    """One CLI call, tolerant of a slow 36 MB replay.

    A run died at 41 games when one download passed the CLI default timeout and the exception ended
    the whole batch; a timed-out download is a skipped game here, retried once at a longer budget.
    """
    import subprocess
    for attempt, allowance in enumerate((600, 900)):
        try:
            return run_kaggle(*args, check=False, timeout=allowance)
        except subprocess.TimeoutExpired:
            print("  attempt %d timed out for: %s" % (attempt + 1, " ".join(args[-3:])), flush=True)
    return type("TimedOut", (), {"returncode": 124, "stdout": "", "stderr": "timed out"})()


def csv_rows(text, first_field):
    lines = [line for line in text.splitlines() if line.strip()]
    start = next((i for i, line in enumerate(lines)
                  if line.split(",")[0].strip() == first_field), None)
    if start is None:
        return []
    return [row for row in csv.DictReader(io.StringIO("\n".join(lines[start:]))) if row.get(first_field)]


def board_ladder(ranks):
    """Full leaderboard export, then the rows at the ranks we want to sample."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    done = cli("competitions", "leaderboard", "kaggriculture", "--download", "-p", str(SCRATCH))
    if done.returncode:
        raise ValueError("leaderboard download failed: %s" % str(done.stderr)[:200])
    archive = max(Path(path) for path in glob.glob(str(SCRATCH / "*.zip")))
    with zipfile.ZipFile(archive) as package:
        with package.open(package.namelist()[0]) as handle:
            rows = csv_rows(handle.read().decode("utf-8-sig"), "Rank")
    board = {int(row["Rank"]): row for row in rows if row.get("TeamId") and row.get("Score")}
    by_name = {row["TeamName"]: float(row["Score"]) for row in rows if row.get("TeamName")}
    wanted = {rank: board[rank] for rank in ranks if rank in board}
    return wanted, by_name, len(rows)


def pick_submission(team_id, board_score):
    """The submission whose public reading matches the team's board score.

    The board row scores the team's best submission, so the closest publicScore is the artifact that
    earned the rating; picking the newest instead would sample a package still converging.
    """
    done = cli("competitions", "team-submissions", str(team_id), "--csv")
    rows = csv_rows(done.stdout if isinstance(done.stdout, str) else
                    done.stdout.decode("utf-8", "replace"), "id")
    scored = [(abs(float(row["publicScore"]) - board_score), int(row["id"]))
              for row in rows if row.get("publicScore")]
    return min(scored)[1] if scored else None


def completed_episodes(submission_id, limit):
    done = cli("competitions", "episodes", str(submission_id), "--format", "json", "-q")
    text = done.stdout if isinstance(done.stdout, str) else done.stdout.decode("utf-8", "replace")
    if done.returncode or not text.strip():
        return []
    body = json.JSONDecoder().raw_decode(text.lstrip())[0]
    rows = [row for row in (body if isinstance(body, list) else [])
            if row.get("state") == "EpisodeState.COMPLETED"]
    rows.sort(key=lambda row: row["id"], reverse=True)
    return rows[:limit]


def extract(episode_id):
    """Both seats' identity and final cash from one episode, then delete the 36 MB file."""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    path = SCRATCH / ("episode-%s-replay.json" % episode_id)
    done = cli("competitions", "replay", str(episode_id), "-p", str(SCRATCH), "-q")
    if done.returncode or not path.exists():
        return None
    try:
        with path.open(encoding="utf-8") as handle:
            body = json.load(handle)
        teams = (body.get("info") or {}).get("TeamNames") or []
        if len(teams) != 2:
            return {"skip": "not two seats"}
        return {"episode_id": episode_id, "teams": teams,
                "rewards": [float(value) for value in (body.get("rewards") or [])[:2]],
                "statuses": (body.get("statuses") or [])[:2],
                "steps": len(body.get("steps") or [])}
    finally:
        if path.exists():
            path.unlink()


def collect(only_ranks=None, episodes_per_team=EPISODES_PER_TEAM):
    done_ids = set()
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding="utf-8").splitlines():
            if line.strip():
                done_ids.add(json.loads(line)["episode_id"])
    ladder, by_name, board_rows = board_ladder(only_ranks or LADDER_RANKS)
    TEAMS.write_text(json.dumps({"captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                                 "board_rows": board_rows,
                                 "ladder": {str(rank): ladder[rank] for rank in ladder}},
                                ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("board rows %d; sampling %d ranks" % (board_rows, len(ladder)), flush=True)
    for rank, row in sorted(ladder.items()):
        submission_id = pick_submission(row["TeamId"], float(row["Score"]))
        if not submission_id:
            print("rank %d %s: no readable submission" % (rank, row["TeamName"]), flush=True)
            continue
        for episode in completed_episodes(submission_id, episodes_per_team):
            if episode["id"] in done_ids:
                continue
            record = extract(episode["id"])
            if not record or record.get("skip"):
                print("skip episode %s (%s)" % (episode["id"], record), flush=True)
                continue
            record.update(rank=rank, team=row["TeamName"], submission_id=submission_id,
                          created_at=episode.get("createTime"))
            with LEDGER.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            done_ids.add(episode["id"])
            own = record["rewards"][record["teams"].index(row["TeamName"])] \
                if row["TeamName"] in record["teams"] else float("nan")
            other = record["rewards"][1 - record["teams"].index(row["TeamName"])] \
                if row["TeamName"] in record["teams"] else float("nan")
            print("rank %-5d %-26s own %8.0f opponent %8.0f margin %+8.0f" % (
                rank, row["TeamName"], own, other, own - other), flush=True)


def analyse(by_name):
    rows = [json.loads(line) for line in LEDGER.read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [row for row in rows if row["statuses"] == ["DONE", "DONE"] and row["steps"] == 720]
    pairs = []
    for row in rows:
        teams = row["teams"]
        # The sampled team is not necessarily seat zero, so orient on its name rather than on order.
        if row["team"] not in teams:
            continue
        our_seat = teams.index(row["team"])
        other_seat = 1 - our_seat
        other = teams[other_seat]
        if row["team"] not in by_name or other not in by_name:
            continue
        pairs.append({"rank": row["rank"], "team": row["team"],
                      "seat": our_seat,
                      "opponent": other,
                      "rating_gap": by_name[row["team"]] - by_name[other],
                      "cash_gap": row["rewards"][our_seat] - row["rewards"][other_seat],
                      "team_cash": row["rewards"][our_seat],
                      "opponent_cash": row["rewards"][other_seat],
                      # Share is pool-invariant to first order: a team that banks more because it was
                      # paired into richer tables does not raise this, a team that out-earns its own
                      # opponent does.
                      "cash_share": row["rewards"][our_seat]
                                    / (row["rewards"][our_seat] + row["rewards"][other_seat])})
    return rows, pairs


def fit_coins_per_rating_point(pairs):
    """Slope of cash gap on rating gap through the origin, plus how loose it is.

    Origin-forced because the same game read from the other seat flips both signs: an intercept
    would just measure which seat the listing happened to put first.
    """
    if len(pairs) < 20:
        return {"skipped": "joined %d games" % len(pairs)}
    numerator = sum(p["rating_gap"] * p["cash_gap"] for p in pairs)
    denominator = sum(p["rating_gap"] ** 2 for p in pairs)
    slope = numerator / denominator
    residuals = [p["cash_gap"] - slope * p["rating_gap"] for p in pairs]
    mean_square = statistics.fmean([value ** 2 for value in residuals])
    slope_standard_error = math.sqrt(mean_square / denominator)
    variance_of_gaps = statistics.pvariance([p["cash_gap"] for p in pairs])
    level_sd = statistics.pstdev([p["cash_gap"] for p in pairs])
    out = {"games_joined": len(pairs),
           "coins_per_rating_point": round(slope, 1),
           "slope_standard_error": round(slope_standard_error, 1),
           "residual_sd_coins": round(math.sqrt(mean_square)),
           "share_of_cash_gap_variance_explained":
               round(1 - mean_square / variance_of_gaps, 3) if variance_of_gaps else None}
    # The slope is estimated inside games, and inside a game it answers a different question than
    # the one the leaderboard asks, so refuse to turn it into a coin price for a ranking gap.
    out["why_it_must_not_be_scaled_to_a_ranking_gap"] = (
        "This is a matchup slope: in one shared table, how much more the better-rated seat banks "
        "than the worse-rated one, which includes the weaker seat being crowded out, not just the "
        "stronger one producing more. Multiplying it by a ranking gap therefore double-counts. "
        "Check the `rank_versus_cash_level` figure before reading any cash level as a ranking: if "
        "sampled rank barely predicts per-game cash while rating gaps predict within-game gaps, the "
        "two questions are separate and only the second one is measured by this slope.")
    return out


def rank_of_sampled_team(pairs):
    ranked = {}
    for pair in pairs:
        ranked[pair["team"]] = min(ranked.get(pair["team"], 10 ** 9), pair["rank"])
    return ranked


def _rank_cash_correlation(points):
    """Pearson correlation of (board rank number, mean cash) over (rank, cash) pairs."""
    if len(points) < 3:
        return None
    ranks = [rank for rank, _ in points]
    cash = [value for _, value in points]
    mean_rank, mean_cash = statistics.fmean(ranks), statistics.fmean(cash)
    denominator = math.sqrt(sum((r - mean_rank) ** 2 for r in ranks)
                            * sum((c - mean_cash) ** 2 for c in cash))
    return (sum((r - mean_rank) * (c - mean_cash) for r, c in points) / denominator
            if denominator else None)


def rank_versus_cash_level(per_team, rank_of_team):
    """Does a better board rank come with more cash per game? If not, level is not a ranking signal."""
    points = [(rank_of_team[team], stats["mean_own_cash"]) for team, stats in per_team.items()
              if team in rank_of_team and stats["games"]]
    if len(points) < 4:
        return {"skipped": "sampled %d teams" % len(points)}
    correlation = _rank_cash_correlation(points)
    richest = max(points, key=lambda point: point[1])
    poorest = min(points, key=lambda point: point[1])
    upper = [point for point in points if point[0] <= UPPER_FIELD_RANK]
    upper_correlation = _rank_cash_correlation(upper)
    return {"teams_sampled": len(points),
            "correlation_between_rank_and_mean_cash": round(correlation, 3) if correlation is not None else None,
            "sign_note": "A negative value here is the expected direction: rank one is the smallest"
                         " number and banks the most, so the sign carries no information by itself."
                         " What matters is whether the rungs are ordered, which the upper-field"
                         " restriction below tests.",
            "upper_field_only": {
                "rank_cutoff": UPPER_FIELD_RANK,
                "teams": len(upper),
                "correlation": round(upper_correlation, 3) if upper_correlation is not None else None,
                "spread_of_mean_cash": (max(cash for _, cash in upper) - min(cash for _, cash in upper)
                                        if upper else None),
            },
            "highest_mean_cash": {"rank": richest[0], "mean_cash": richest[1]},
            "lowest_mean_cash": {"rank": poorest[0], "mean_cash": poorest[1]},
            "reading": (
                "Read the whole-board correlation and the upper-field correlation as different"
                " questions. The whole board is dominated by the bottom rungs, whose teams are simply"
                " out-produced, so its correlation mostly restates 'the last place teams earn less'."
                " Inside the upper field, %d teams spread over %d coins of mean cash with correlation"
                " %s against rank: level does not order the top of the board, so per-team cash cannot"
                " be read as skill there, and the within-game margin is the usable outcome proxy."
                % (len(upper), (max(cash for _, cash in upper) - min(cash for _, cash in upper))
                   if upper else 0,
                   round(upper_correlation, 3) if upper_correlation is not None else "not estimable"))}


def against_our_recorded_cash(per_team, by_name, rank_of_team,
                              our_ledger=ROOT / ".research" / "live_field" / "episodes.jsonl"):
    """The regression number next to the model-free one, because they should agree.

    Slope times rating gap is an inference; comparing what the rank-one team earns in its own games
    with what we earn in ours is a measurement. When they disagree the measurement is the one to
    believe, and the disagreement itself is the finding.
    """
    if not our_ledger.exists():
        return {"skipped": "our own live-field ledger is not on disk yet"}
    rows = [json.loads(line) for line in our_ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        return {"skipped": "our own ledger is empty"}
    our_cash = statistics.fmean([row["our_reward"] for row in rows])
    our_score = by_name.get("OnlyFarms")
    out = {
        "our_mean_final_cash_in_our_episodes": round(our_cash),
        "our_own_games": len(rows),
        "our_board_score": our_score,
    }
    sampled_rank_one = min(rank_of_team, key=lambda team: rank_of_team[team]) if rank_of_team else None
    if sampled_rank_one and per_team[sampled_rank_one]["games"]:
        out["best_ranked_team_sampled"] = {"team": sampled_rank_one,
                                           "sampled_rank": rank_of_team[sampled_rank_one],
                                           "board_score": by_name.get(sampled_rank_one),
                                           "mean_final_cash_in_their_episodes":
                                               per_team[sampled_rank_one]["mean_own_cash"],
                                           "mean_margin_in_their_episodes":
                                               per_team[sampled_rank_one]["mean_margin"],
                                           "games": per_team[sampled_rank_one]["games"]}
        out["cash_level_difference_vs_us"] = (per_team[sampled_rank_one]["mean_own_cash"]
                                              - round(our_cash))
        out["margin_difference_vs_us"] = round((per_team[sampled_rank_one]["mean_margin"]
                                                - report_our_margin(rows)))
    return out


def report_our_margin(rows):
    margins = [row["our_reward"] - row["opponent_reward"] for row in rows]
    return statistics.fmean(margins)


def reconciled_with_our_position(fit, by_name):
    """The two halves side by side: what a rating point is worth in coins, and what that implies.

    Pooling games between teams of very different ratings is what makes this identifiable at all -
    our own episodes only ever span a narrow rating gap because Kaggle pairs us near our own band,
    which is why the same arithmetic on our ledger alone came back NOT IDENTIFIED.
    """
    if "coins_per_rating_point" not in fit or "OnlyFarms" not in by_name:
        return {"skipped": "no slope or our row missing from the export"}
    our_score = by_name["OnlyFarms"]
    leader_score = max(by_name.values())
    gap = leader_score - our_score
    slope = fit["coins_per_rating_point"]
    error = fit["slope_standard_error"]
    return {
        "our_board_score": our_score,
        "leader_board_score": leader_score,
        "rating_points_between": round(gap, 1),
        "coins_implied_by_the_slope": round(slope * gap),
        "ninety_five_percent_band": [round((slope - 1.96 * error) * gap),
                                     round((slope + 1.96 * error) * gap)],
        "share_of_a_season_bankroll": round(slope * gap / 100000.0, 2),
        "verdict": "NOT USABLE AS A PRICE FOR RANK ONE - see "
                   "why_it_must_not_be_scaled_to_a_ranking_gap in coins_per_rating_point; the "
                   "arithmetic is kept so the rejection can be audited, not quoted.",
        "caveat": "The slope is estimated on games this instrument sampled, whose pairs span the "
                  "whole board; applying it to our own gap assumes the relation is linear over that "
                  "range, which the residual spread here does not test. Compare it against the "
                  "directly measured cash difference in against_our_recorded_cash rather than "
                  "preferring it.",
    }


def margins_by_level(pairs):
    """How thin a decisive margin is at each rung, which is the question the funding line answers."""
    buckets = {}
    for pair in pairs:
        low = int(pair["rank"] // 100) * 100
        buckets.setdefault((low, low + 100), []).append(pair)
    out = {}
    for (low, high), group in sorted(buckets.items()):
        gaps = [abs(p["cash_gap"]) for p in group]
        out["ranks_%d_to_%d" % (low, high)] = {
            "games": len(group),
            "mean_team_cash": round(statistics.fmean([p["team_cash"] for p in group])),
            "mean_opponent_cash": round(statistics.fmean([p["opponent_cash"] for p in group])),
            "median_abs_margin": round(statistics.median(gaps)),
            "mean_cash_share": round(statistics.fmean([p["cash_share"] for p in group]), 4),
            "share_under_2000": round(sum(1 for g in gaps if g < 2000) / len(gaps), 2),
            "win_rate_of_the_higher_rated_seat":
                round(sum(1 for p in group if (p["rating_gap"] > 0) == (p["cash_gap"] > 0)) / len(group), 2),
        }
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ranks", type=int, nargs="*", default=None)
    parser.add_argument("--episodes-per-team", type=int, default=EPISODES_PER_TEAM)
    parser.add_argument("--analyse-only", action="store_true")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not args.analyse_only:
        collect(args.ranks, args.episodes_per_team)
    ladder = json.loads(TEAMS.read_text(encoding="utf-8"))
    by_name = _names_from_ladder()
    rows, pairs = analyse(by_name)
    report = {
        "kind": "field cash ladder",
        "captured_at": ladder["captured_at"],
        "source": " ".join([Path(sys.executable).name, *sys.argv]),
        "games_recorded": len(rows),
        "games_joined_to_board_scores": len(pairs),
        "coins_per_rating_point": fit_coins_per_rating_point(pairs),
        "margins_by_board_level": margins_by_level(pairs),
        "per_sampled_team": {
            str(team): {"games": len(group),
                        "mean_own_cash": round(statistics.fmean([g["team_cash"] for g in group])),
                        "mean_opponent_cash": round(statistics.fmean([g["opponent_cash"] for g in group])),
                        "mean_margin": round(statistics.fmean([g["cash_gap"] for g in group])),
                        "mean_cash_share": round(statistics.fmean([g["cash_share"] for g in group]), 4),
                        "wins": sum(1 for g in group if g["cash_gap"] > 0)}
            for team, group in _group_by_team(pairs).items()},
        "against_our_recorded_cash": None,
        "rejected_coins_to_the_top_by_pooled_slope": None,
        "limits": [
            "A team's cash level is partly a property of whom it is paired with: two heavy sellers on "
            "the same board depress each other's prices, so cross-team cash comparisons carry the "
            "pool, not only the policy.",
            "Episodes are the most recent ones per submission, and a submission that left the slots "
            "stops producing games, so late-season sampling is uneven by construction.",
            "Only identities and final cash are read. Opponent code, logs and in-game decisions are "
            "not part of this instrument and are not recoverable from these files.",
        ],
    }
    report["against_our_recorded_cash"] = against_our_recorded_cash(
        report["per_sampled_team"], by_name, rank_of_sampled_team(pairs))
    report["rank_versus_cash_level"] = rank_versus_cash_level(
        report["per_sampled_team"], rank_of_sampled_team(pairs))
    report["rejected_coins_to_the_top_by_pooled_slope"] = reconciled_with_our_position(
        report["coins_per_rating_point"], by_name)
    print(json.dumps(report, ensure_ascii=False, indent=1))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print("\nwrote", args.out)


def _names_from_ladder():
    """Team name to board score, from the export already on disk (no second download)."""
    archive = sorted(glob.glob(str(SCRATCH / "*.zip")))[-1]
    with zipfile.ZipFile(archive) as package:
        with package.open(package.namelist()[0]) as handle:
            rows = csv_rows(handle.read().decode("utf-8-sig"), "Rank")
    return {row["TeamName"]: float(row["Score"]) for row in rows if row.get("TeamName") and row.get("Score")}


def _group_by_team(pairs):
    grouped = {}
    for pair in pairs:
        grouped.setdefault(pair["team"], []).append(pair)
    return grouped


if __name__ == "__main__":
    main()
