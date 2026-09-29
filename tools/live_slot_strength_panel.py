"""Rank our own live submissions by the win rate they are currently holding.

Why this exists: the official leaderboard score of a submission is a Bradley-Terry estimate that
keeps moving while the submission plays, and the final ranking is produced by one tournament over
the episodes the last-two submissions collect after the deadline (docs/COMPETITION_OVERVIEW.md
sections 1 and 4). So the number that informs a slot choice is not a frozen score reading but the
win rate a package is holding against the pool it is currently matched into. Under rating-based
matchmaking a package that wins more than half its games is rated below its strength and will climb,
and one that wins less than half will fall. The whole-life win rate is reported only as a reference:
the sentence this file used to carry ("a fresh package is matched easy at first") was measured on
2026-09-29 against the opponents' final cash and came back unsupported - the fresh copy met a pool
that was not weaker than the mature copy of the same bytes, so what decays in a fresh package's win
rate is not explained by opponent cash level (docs/RESEARCH.md 4.64).

Inputs are two files produced by read-only Kaggle calls:
  * the CSV dump of `kaggle competitions submissions --competition=kaggriculture --csv`
  * a snapshot from tools/submission_episode_snapshot.py (public episodes, own-seat games excluded)

Outputs one JSON document carrying captured_at (the snapshot's time), panel_built_at (this run's
time), built_from (which commit and branch of this repository ran the tool), source and kind,
plus a table on stdout. This tool
never touches the network and decides nothing: the slot choice belongs to the operator.

Run:  python tools/live_slot_strength_panel.py --submissions <list.csv> --snapshot <snapshot.json>
          --out replay_catalog/references/live_slot_strength_panel_<stamp>.json
          [--dist <dir with the uploaded tarballs>] [--min-public-games 40]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def built_from(root=ROOT):
    """Which checkout's code produced this document.

    A tool run from a linked worktree or from a main checkout that is parked on an experiment branch
    writes a file indistinguishable from a main run, so the reading has to name its own source.
    """

    def git(*args):
        try:
            done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=20)
        except Exception:
            return ""
        return done.stdout.strip() if done.returncode == 0 else ""

    return {"commit": git("rev-parse", "HEAD") or "unknown",
            "branch": git("rev-parse", "--abbrev-ref", "HEAD") or "unknown",
            "worktree": str(root)}
CONVERGED_WINDOW = 40


def parse_time(value):
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    for pattern in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text[:26], pattern).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def read_submission_list(path: Path):
    """Parse the submission-list CSV dump into {submission_id: metadata}."""
    lines = [line for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    header = next(index for index, line in enumerate(lines) if line.startswith("ref,"))
    rows = {}
    for row in csv.DictReader(lines[header:]):
        key = (row.get("ref") or "").strip()
        if not key.isdigit():
            continue
        score = (row.get("publicScore") or "").strip()
        rows[key] = {
            "file_name": (row.get("fileName") or "").strip(),
            "uploaded_at": (row.get("date") or "").strip(),
            "status": (row.get("status") or "").strip().replace("SubmissionStatus.", ""),
            "public_score": float(score) if score else None,
            "description": (row.get("description") or "").strip(),
        }
    return rows


def read_registry(path: Path):
    """Map submission id -> the registry row that says which artifact it was."""
    if not path.is_file():
        return {}
    payload = json.loads(path.read_text(encoding="utf-8"))
    registry = {}
    for artifact in payload.get("artifacts", []):
        for submission_id in artifact.get("submission_ids", []):
            registry[str(submission_id)] = {
                "artifact_id": artifact.get("artifact_id"),
                "artifact_status": artifact.get("status"),
                "restore_eligible": artifact.get("restore_eligible"),
                "package_source": artifact.get("source"),
            }
    return registry


def package_on_disk(recorded: str, dist: Path) -> bool:
    """Whether the tarball the registry names is present, under a checkout-independent rule.

    Registry rows store either 'dist/<file>' or a bare path, and some keep a subdirectory under dist/,
    so both the recorded layout and a flat layout are accepted: a missing file here only means the
    actionability flag stays off, never that the package was never uploaded.
    """
    if not recorded:
        return False
    recorded_path = Path(recorded.replace("\\", "/"))
    candidates = [dist / recorded_path.name, dist.parent / recorded_path]
    if recorded_path.is_absolute():
        candidates.insert(0, recorded_path)
    return any(candidate.is_file() for candidate in candidates)
def win_rate(rows):
    decided = [row for row in rows if row.get("outcome") in ("W", "D", "L")]
    if not decided:
        return None, 0
    value = sum(1.0 if row["outcome"] == "W" else 0.5 if row["outcome"] == "D" else 0.0 for row in decided)
    return value / len(decided), len(decided)


POOL_MIN_GAMES = 8
MEDIAN_SE_FACTOR = 1.2533  # sqrt(pi / 2): the standard error of a sample median under a normal assumption


def pool_summary(rows) -> dict:
    """How much the opponents in these games actually earned - the control a win rate needs.

    Both seats share one market, so a weak opponent raises our coin margin and our win rate at the
    same time. That means two packages' held win rates may only be ranked after their pools have
    been shown to be the same size; before this column the panel could print a ranking and had no
    way to say whether it meant anything.
    """
    coins = [row.get("opponent_reward") for row in rows if isinstance(row.get("opponent_reward"),
                                                                     (int, float))]
    if not coins:
        return {"median_opponent_coins": None, "median_standard_error": None, "games_measured": 0}
    return {
        "median_opponent_coins": statistics.median(coins),
        "median_standard_error": (round(MEDIAN_SE_FACTOR * statistics.stdev(coins) / math.sqrt(len(coins)), 2)
                                  if len(coins) > 1 else None),
        "games_measured": len(coins),
    }


def pools_comparable(left: dict, right: dict) -> str:
    """`comparable`, `different` or `unmeasured`, by the repository's own 2xSE rule."""
    if min(left.get("games_measured") or 0, right.get("games_measured") or 0) < POOL_MIN_GAMES:
        return "unmeasured"
    if not left.get("median_standard_error") or not right.get("median_standard_error"):
        return "unmeasured"
    difference = left["median_opponent_coins"] - right["median_opponent_coins"]
    standard_error = math.sqrt(left["median_standard_error"] ** 2 + right["median_standard_error"] ** 2)
    return "different" if abs(difference) > 2 * standard_error else "comparable"


def rates_comparable(left: dict, right: dict) -> str:
    """`same`, `different` or `undifferentiated` for two held win rates, by the same 2xSE rule.

    A 40-game held window resolves a win rate to about 0.08, so two packages 0.175 apart are not
    separated by it. Without this verdict the panel's sort order invites the reader to rank bytes
    on noise, which this repository did once already on 2026-09-25.
    """
    first, second = left.get("win_rate_held"), right.get("win_rate_held")
    games = (left.get("held_games") or 0, right.get("held_games") or 0)
    if first is None or second is None or min(games) < 2:
        return "unmeasured"
    if first == second:
        return "same"
    standard_error = math.sqrt(first * (1 - first) / games[0] + second * (1 - second) / games[1])
    return "different" if abs(first - second) > 2 * standard_error else "undifferentiated"


def submission_stats(rows, uploaded_at, captured_at, held_window=CONVERGED_WINDOW) -> dict:
    """One submission's public-game record: lifetime rate, held rate, and how fresh it is.

    `held_window` is a parameter rather than the constant because the record keeps growing while a
    package stays in a slot: the same 40-game window that was all of a challenger's life is a narrow
    slice of a byte that has been live for two days, and the width of the window decides how small a
    win-rate gap it can separate.
    """
    public = sorted((row for row in rows
                     if row.get("episode_type") == "public" and row.get("outcome") in ("W", "D", "L")),
                    key=lambda row: row.get("create_time") or "")
    life, _ = win_rate(public)
    tail = public[-held_window:]
    tail_rate, tail_games = win_rate(tail)
    previous = public[-2 * held_window:-held_window]
    previous_rate, previous_games = win_rate(previous)
    # The label follows the repository's own 2xSE rule instead of a fixed band, because the two windows
    # are rarely the same size: a package with 77 public games has a 40-game held window and a 37-game
    # previous one, and calling a fixed 0.05 meaningful there would be a guess about the sample.
    trend = "unknown"
    trend_standard_error = None
    if tail_rate is not None and previous_rate is not None and previous_games:
        trend_standard_error = math.sqrt(tail_rate * (1 - tail_rate) / tail_games
                                         + previous_rate * (1 - previous_rate) / previous_games)
        delta = tail_rate - previous_rate
        if delta == 0.0 or trend_standard_error == 0.0:
            trend = "level" if delta == 0.0 else ("improving" if delta > 0 else "declining")
        elif abs(delta) > 2 * trend_standard_error:
            trend = "improving" if delta > 0 else "declining"
        else:
            trend = "level"
    times = [time for time in (parse_time(row.get("create_time")) for row in public) if time]
    games_per_hour = last_episode = hours_since = span_start = None
    if times:
        last_episode = max(times)
        hours_since = round((captured_at - last_episode).total_seconds() / 3600.0, 2)
        first = min(filter(None, [parse_time(uploaded_at), min(times)]))
        span_start = first
        games_per_hour = len(public) / max((last_episode - first).total_seconds() / 3600.0, 1e-9)
    margins = [row["margin"] for row in tail if row.get("margin") is not None]
    held_pool = pool_summary(tail)
    held_se = (math.sqrt(tail_rate * (1 - tail_rate) / tail_games)
               if tail_rate is not None and tail_games > 1 else None)
    return {
        "public_games": len(public),
        "win_rate_life": life,
        "win_rate_held": tail_rate,
        "held_games": tail_games,
        "win_rate_previous_window": previous_rate,
        "previous_window_games": previous_games,
        "trend_delta_held_minus_previous": (round(tail_rate - previous_rate, 4)
                                            if tail_rate is not None and previous_rate is not None
                                            else None),
        "win_rate_trend": trend,
        "trend_standard_error": (round(trend_standard_error, 4) if trend_standard_error is not None else None),
        "held_standard_error": held_se,
        "held_win_rate_two_se": (round(2 * held_se, 4) if held_se is not None else None),
        "median_margin_held": statistics.median(margins) if margins else None,
        "median_opponent_coins_held": held_pool["median_opponent_coins"],
        "opponent_pool_standard_error_held": held_pool["median_standard_error"],
        "opponent_games_measured_held": held_pool["games_measured"],
        "games_per_hour": games_per_hour,
        "held_window_start": span_start.isoformat() if span_start else None,
        "last_public_episode": last_episode.isoformat() if last_episode else None,
        "hours_since_last_episode": hours_since,
    }


def build_panel(snapshot: dict, listed: dict, registry: dict, dist: Path, captured_at,
                live_within_hours: float, min_public_games: int, *,
                held_window: int = CONVERGED_WINDOW) -> list:
    panel = []
    joined = 0
    for raw_id, block in snapshot["submissions"].items():
        # Ids arrive from a file another stage wrote, and a stray carriage return turns a join into a
        # silent miss: the win-rate columns still print, while package, upload time and score go empty.
        submission_id = "".join(character for character in str(raw_id) if character.isdigit())
        meta = listed.get(submission_id, {})
        joined += 1 if meta else 0
        stats = submission_stats(block["rows"], meta.get("uploaded_at"), captured_at,
                                 held_window=held_window)
        held = registry.get(submission_id, {})
        recorded = held.get("package_source") or meta.get("file_name") or ""
        panel.append({
            "submission_id": submission_id,
            "package_file": meta.get("file_name") or "",
            "label": (meta.get("file_name") or "").replace(".tar.gz", ""),
            "uploaded_at": meta.get("uploaded_at"),
            "status": meta.get("status"),
            "public_score_now": meta.get("public_score"),
            "playing_now": stats["hours_since_last_episode"] is not None
                           and stats["hours_since_last_episode"] <= live_within_hours,
            **stats,
            **held,
            "package_on_disk": package_on_disk(recorded, dist),
        })
    if listed and not joined:
        raise SystemExit("not one submission id matched the --submissions list; empty metadata columns "
                         "are a broken join, not missing data")
    ranked = [row for row in panel if row["public_games"] >= min_public_games]
    ranked.sort(key=lambda row: (row["win_rate_held"] is None, -(row["win_rate_held"] or 0.0)))
    attach_pool_verdicts(ranked)
    return ranked


def pool_of(row: dict) -> dict:
    """Rebuild the pool summary a panel row already carries, so verdicts read from the row."""
    return {"median_opponent_coins": row.get("median_opponent_coins_held"),
            "median_standard_error": row.get("opponent_pool_standard_error_held"),
            "games_measured": row.get("opponent_games_measured_held") or 0}


def attach_pool_verdicts(rows: list) -> None:
    """Say, row by row, whether that package's held win rate shares the top package's opponent pool.

    The panel's whole purpose is to inform which bytes occupy the two live slots, and a win-rate
    ordering across different pools is not evidence (AGENTS rule 27). Attaching the verdict to the
    row means the reader cannot rank two packages without seeing whether the pools let them.
    """
    if not rows:
        return
    reference = pool_of(rows[0])
    for index, row in enumerate(rows):
        pool = pool_of(row)
        both = (pool["median_opponent_coins"] is not None
                and reference["median_opponent_coins"] is not None)
        row["opponent_coins_minus_rank1"] = (
            round(pool["median_opponent_coins"] - reference["median_opponent_coins"], 2) if both else None)
        row["opponent_pool_verdict_vs_rank1"] = (
            "rank1" if index == 0 else pools_comparable(pool, reference))
        row["win_rate_verdict_vs_rank1"] = (
            "rank1" if index == 0 else rates_comparable(row, rows[0]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submissions", type=Path, required=True, help="submission list CSV dump")
    parser.add_argument("--snapshot", type=Path, required=True, help="output of submission_episode_snapshot.py")
    parser.add_argument("--registry", type=Path, default=ROOT / "replay_catalog/submission_artifacts.json")
    parser.add_argument("--dist", type=Path, default=ROOT / "dist",
                        help="directory holding the uploaded tarballs; point it at the main checkout when "
                             "running from a linked worktree, whose own dist/ is empty")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--held-window", type=int, default=CONVERGED_WINDOW,
                        help=f"number of trailing public games each rate is measured over "
                             f"(default {CONVERGED_WINDOW}); the wider it is, the smaller a win-rate "
                             f"gap the panel can separate, and the shorter the record it can still read")
    parser.add_argument("--min-public-games", type=int, default=CONVERGED_WINDOW)
    parser.add_argument("--live-within-hours", type=float, default=12.0)
    args = parser.parse_args()

    def resolve(path: Path) -> Path:
        return path if path.is_absolute() else ROOT / path

    out = resolve(args.out)
    snapshot_path = resolve(args.snapshot)
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    captured_at = parse_time(snapshot.get("captured_at")) or datetime.now(timezone.utc)
    ranked = build_panel(snapshot, read_submission_list(resolve(args.submissions)),
                         read_registry(resolve(args.registry)), resolve(args.dist), captured_at,
                         args.live_within_hours, args.min_public_games, held_window=args.held_window)

    # AGENTS.md rule 1 makes `source` the exact command. The two strings that produced this field
    # before were both wrong: the snapshot command was summarised as "(all own submissions)" however
    # many submissions were actually asked for, and this tool's own flags were rebuilt from four
    # arguments, dropping --registry, --min-public-games and --live-within-hours.
    script = Path(sys.argv[0]).resolve()
    shown = script.relative_to(ROOT).as_posix() if str(script).startswith(str(ROOT)) else script.name
    snapshot_command = snapshot.get("source") or "the snapshot's command was not recorded"

    document = {
        "schema_version": 1,
        "kind": "live_slot_strength_panel",
        "captured_at": snapshot.get("captured_at"),
        "panel_built_at": datetime.now(timezone.utc).isoformat(),
        "built_from": built_from(),
        "source": f"{snapshot_command} ; then " + " ".join(["python", shown] + sys.argv[1:]),
        "team_id": snapshot.get("team_id"),
        "team_name": snapshot.get("team_name"),
        "statistic": {
            "panel_built_at": "when this document was assembled from the snapshot",
            "win_rate_held": f"win rate over the last {args.held_window} public games of that submission "
                             "(draw counts as half). Rating-based matchmaking means this measures the gap "
                             "between the submission's current score and the strength the pool accepts, so "
                             "above 0.5 means the score is still climbing and below 0.5 means it is falling.",
            "win_rate_life": "reported for reference only. This file used to claim a fresh package is "
                             "\"matched easy in its first hours\"; on 2026-09-29 that was measured against "
                             "the opponents' final cash and was not supported (docs/RESEARCH.md 4.64), so "
                             "the sentence is gone and the cause of the decay is an open question",
            "held_win_rate_two_se": "twice the standard error of this row's own held win rate, "
                                    "2 x sqrt(p(1-p)/held_games): the smallest gap this row's window can "
                                    "separate from a coin flip. Two rows are compared by adding their "
                                    "widths in quadrature, which is what the verdict column does for the "
                                    "top row",
            "win_rate_verdict_vs_rank1": f"`same` / `different` / `undifferentiated` for the gap between this "
                                         f"row's held win rate and the top row's, by the 2xSE rule on two "
                                         f"proportions. Two {args.held_window}-game windows separate about "
                                         f"{2 * math.sqrt(0.5 / args.held_window):.3f} of win-rate difference "
                                         f"between two packages, so `undifferentiated` is the expected answer "
                                         f"for our own bytes at the default window and the row order is not a "
                                         f"ranking",
            "median_opponent_coins_held": "the median final cash of the opponents inside the held window, which is "
                                          "the pool that win rate was earned against. Both seats share one market, so "
                                          "a weaker pool raises our cash and our win rate together; ranking two "
                                          "packages' win rates without this column is forbidden (AGENTS rule 27)",
            "opponent_pool_standard_error_held": f"1.2533 x sample sd of those opponent cash values / sqrt(n) "
                                                 f"(the standard error of a median under a normal assumption); "
                                                 f"pools_comparable calls two windows `different` when their "
                                                 f"medians differ by more than 2x that combined error and "
                                                 f"`unmeasured` when either window has fewer than "
                                                 f"{POOL_MIN_GAMES} games with a recorded opponent cash",
            "win_rate_previous_window": f"the {args.held_window} public games before the held window, or null when "
                                        "the record is too short to have one",
            "win_rate_trend": "held minus previous window, labelled improving/declining when that difference "
                              "exceeds 2x its own standard error (both windows reported with their game counts), "
                              "level when it does not, 'unknown' when there is no previous window. This replaces a "
                              "field named on_leaderboard_trajectory that only tested win_rate_held against 0.5, "
                              "which is a level read dressed as a direction",
            "playing_now": f"true when the last public episode is within {args.live_within_hours} hours of captured_at",
            "package_on_disk": f"the tarball named in the registry (or the uploaded file name) exists under {args.dist}; "
                               "an actionability flag, not an identity proof",
            "not_measured": "packages earned their held window on different days and in different rating bands. "
                            "median_opponent_coins_held now measures how far apart those pools were, and two "
                            "packages' win rates may only be ranked when the verdict reads `comparable`; what "
                            "is still not measured is the rating band itself, so the panel ranks drift direction "
                            "plus pool, never absolute strength across pools. It also cannot be compared with "
                            "the local paired fixtures, which the 2026-09-23 panel card showed do not track the "
                            "live board",
        },
        "held_window": args.held_window,
        "min_public_games": args.min_public_games,
        "ranked": ranked,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"captured_at={document['captured_at']} built_at={document['panel_built_at']} "
          f"ranked={len(ranked)} submissions (minimum {args.min_public_games} public games)")
    print(f"{'submission':9} {'games':>5} {'held_wr':>8} {'se':>6} {'life_wr':>8} {'med_mgn':>8} "
          f"{'opp_cash':>9} {'pool_vs_1':>10} {'wr_vs_1':>15} {'score':>7} {'g/h':>5} live trend held package")
    for row in ranked:
        se = f"{row['held_standard_error']:.3f}" if row["held_standard_error"] else "  -  "
        score = f"{row['public_score_now']:.1f}" if row["public_score_now"] is not None else "-"
        pool = (f"{row['median_opponent_coins_held']:9.0f}"
                if row["median_opponent_coins_held"] is not None else "        - ")
        on_disk = {True: "pkg", False: "--", None: "  ?"}[row["package_on_disk"]]
        print(f"{row['submission_id']:9} {row['public_games']:5d} {row['win_rate_held']:8.3f} {se:>6} "
              f"{row['win_rate_life']:8.3f} {row['median_margin_held']:8.0f} {pool} "
              f"{row['opponent_pool_verdict_vs_rank1']:>10} {row['win_rate_verdict_vs_rank1']:>15} {score:>7} "
              f"{row['games_per_hour']:5.1f} {'YES' if row['playing_now'] else '  . '} "
              f"{row['win_rate_trend']:>8} {on_disk:>3}  {row['label'][:30]}")
    print(f"\nwrote {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
