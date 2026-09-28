"""Join the live leaderboard to the competition's published kernels.

The leaderboard export carries every team's member user names and the kernel listing
carries the author prefix of every published notebook, so the two can be joined without
guessing. This tool is the gate G0 census of the recruitment card: it says which of the
teams at the top of the board have actually released something we could try to run.

Nothing here plays a game. Ranked strength still has to come from the paired panel.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.kaggle_cli import run_kaggle  # noqa: E402

MIN_ROWS_BEFORE_PARSER_IS_SUSPECT = 500


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def read_leaderboard(zip_path: Path) -> list:
    with zipfile.ZipFile(zip_path) as archive:
        name = archive.namelist()[0]
        raw = archive.read(name).decode("utf-8-sig")
    rows = [row for row in csv.DictReader(io.StringIO(raw)) if row.get("Score")]
    if len(rows) < MIN_ROWS_BEFORE_PARSER_IS_SUSPECT:
        raise ValueError(
            "only %d scored rows parsed from %s; the export has %d members, so this is a "
            "parser problem and not an empty board"
            % (len(rows), name, len(zipfile.ZipFile(zip_path).namelist())))
    return rows


LISTING_SORTS = ("dateRun", "scoreDescending", "voteCount")
MAX_LISTING_PAGES = 40
EFFECTIVE_PAGE_SIZE = 100
"""Measured 2026-09-28: `kernels list` returns 100 rows whether `--page-size` says 100, 200, 1000
or 2000. Asking for more does not raise -- it returns a short page, and a short page is what
`exhaustive_listing` reads as the end. Clamped so a `--page-size 200` run cannot call 100 rows a
census of 608."""


def clamp_page_size(page_size):
    """Return the page size the API will actually honour, refusing to trust a larger request."""
    if page_size > EFFECTIVE_PAGE_SIZE:
        print("clamping --page-size %d to the measured API cap %d; asking for more returns a "
              "short page and would read as the end of the listing"
              % (page_size, EFFECTIVE_PAGE_SIZE), file=sys.stderr)
        return EFFECTIVE_PAGE_SIZE
    return max(1, page_size)


def listing_page(sort, page, page_size):
    """Fetch one page of the competition kernel listing and return its rows."""
    done = run_kaggle("kernels", "list", "--competition", "kaggriculture",
                      "--sort-by", sort, "--page-size", str(page_size),
                      "--page", str(page), "--csv", check=False)
    if done.returncode:
        raise ValueError("kernel listing failed for %s page %d: %s"
                         % (sort, page, str(done.stderr)[:200]))
    text = done.stdout if isinstance(done.stdout, str) else done.stdout.decode("utf-8", "replace")
    lines = [line for line in text.splitlines() if line.strip()]
    start = next((i for i, line in enumerate(lines)
                  if line.split(",")[0].strip() == "ref"), None)
    if start is None:
        raise ValueError("no ref column in the %s page %d listing; refusing to read it as empty"
                         % (sort, page))
    return [row for row in csv.DictReader(io.StringIO("\n".join(lines[start:])))
            if row.get("ref")]


def exhaustive_listing(page_size, sorts=LISTING_SORTS, page_reader=listing_page,
                       max_pages=MAX_LISTING_PAGES):
    """Page each sort to its end. Returns (rows per sort, coverage per sort).

    The listing is capped near 100 rows per call while the competition holds 618 kernels, so
    reading one page used to report a ceiling over a quarter of the publishing authors.
    """
    listings, coverage = {}, {}
    page_size = clamp_page_size(page_size)
    for sort in sorts:
        rows, seen, reached_end, pages = [], set(), False, 0
        for page in range(1, max_pages + 1):
            pages = page
            batch = page_reader(sort, page, page_size)
            for row in batch:
                if row["ref"] not in seen:
                    seen.add(row["ref"])
                    rows.append(row)
            if len(batch) < page_size:
                reached_end = True
                break
        listings[sort] = rows
        coverage[sort] = {"pages": pages, "rows": len(rows), "reached_end": reached_end}
        if not reached_end:
            raise ValueError(
                "%s did not exhaust within %d pages of %d rows (%d unique so far); a ceiling "
                "read off a truncated listing is not a ceiling"
                % (sort, max_pages, page_size, len(rows)))
    if not any(listings.values()):
        raise ValueError("every kernel listing came back empty; that is not a real answer")
    return listings, coverage


def read_kernel_listing(page_size, sorts=LISTING_SORTS, page_reader=listing_page,
                        max_pages=MAX_LISTING_PAGES):
    listings, _ = exhaustive_listing(page_size, sorts=sorts, page_reader=page_reader,
                                     max_pages=max_pages)
    return listings


def author_of(ref: str) -> str:
    return ref.split("/", 1)[0].strip().lower()


def already_held(ref: str, title: str, known_tokens: list) -> bool:
    """Cheap name-level overlap with what we already carry. Real exclusion is by hash."""
    haystack = (ref + " " + title).lower()
    return any(token and token in haystack for token in known_tokens)


def group_kernels_by_author(listings: dict) -> dict:
    grouped = {}
    for sort, rows in listings.items():
        for row in rows:
            grouped.setdefault(author_of(row["ref"]), []).append(
                {"ref": row["ref"], "title": row.get("title"),
                 "last_run_time": row.get("lastRunTime"),
                 "total_votes": row.get("totalVotes"), "listed_by": sort})
    for author, entries in grouped.items():
        merged = {}
        for entry in entries:
            merged[entry["ref"]] = entry
        grouped[author] = sorted(merged.values(), key=lambda item: item["ref"])
    return grouped


def position_of_authors(board: list, authors) -> dict:
    """Where each publishing author actually stands, by their best placed team row."""
    rank_of_member = {}
    for row in board:
        for member in (row.get("TeamMemberUserNames") or "").split(","):
            member = member.strip().lower()
            if not member:
                continue
            entry = (int(row["Rank"]), float(row["Score"]), row["TeamName"])
            if member not in rank_of_member or entry[0] < rank_of_member[member][0]:
                rank_of_member[member] = entry
    positions = {}
    for author in authors:
        place = rank_of_member.get(author.lower())
        positions[author] = {"best_rank": place[0] if place else None,
                             "score": place[1] if place else None,
                             "team_name": place[2] if place else None}
    return positions


def rows_with_releases(board: list, kernels_by_author: dict, top: int,
                       known_tokens: list) -> list:
    """Board rows in the top ``top`` whose members appear among the listed authors."""
    rows = []
    for row in board:
        if int(row["Rank"]) > top:
            continue
        members = [name.strip().lower() for name in
                   (row.get("TeamMemberUserNames") or "").split(",") if name.strip()]
        hits = []
        for member in members:
            for entry in kernels_by_author.get(member, []):
                hits.append(dict(entry, matched_member=member,
                                 already_held_by_name=already_held(
                                     entry["ref"], entry.get("title") or "", known_tokens)))
        rows.append({"rank": int(row["Rank"]), "team_id": row["TeamId"],
                     "team_name": row["TeamName"], "score": row["Score"],
                     "last_submission_date": row.get("LastSubmissionDate"),
                     "submission_count": row.get("SubmissionCount"),
                     "member_user_names": members,
                     "published_kernels": sorted(hits, key=lambda item: item["ref"]),
                     "kernel_count": len({item["ref"] for item in hits})})
    return sorted(rows, key=lambda item: item["rank"])


RANK_BANDS = ((50, "1-50"), (250, "51-250"), (500, "251-500"), (1000, "501-1000"),
              (None, "1001+"))


def rank_band_counts(positions: dict) -> dict:
    """How many publishing authors sit in each placement band of this board."""
    counts = {label: 0 for _, label in RANK_BANDS}
    unplaced = 0
    for position in positions.values():
        rank = position.get("best_rank")
        if rank is None:
            unplaced += 1
            continue
        for ceiling, label in RANK_BANDS:
            if ceiling is None or rank <= ceiling:
                counts[label] += 1
                break
    counts["unplaced"] = unplaced
    return counts


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--leaderboard-zip", required=True)
    parser.add_argument("--snapshot-out", required=True)
    parser.add_argument("--census-out", required=True)
    parser.add_argument("--top", type=int, default=50)
    parser.add_argument("--band", type=int, default=500,
                        help="also list every publishing author placed inside this rank, "
                             "which is how the unscreened part of the pool becomes visible")
    parser.add_argument("--page-size", type=int, default=100)
    parser.add_argument("--known-token", action="append", default=[],
                        help="a slug or title fragment we already carry, repeatable")
    parser.add_argument("--our-team-id", default="16658365")
    args = parser.parse_args(argv)

    zip_path = Path(args.leaderboard_zip)
    if not zip_path.is_absolute():
        zip_path = ROOT / zip_path
    board = read_leaderboard(zip_path)
    listings, listing_coverage = exhaustive_listing(args.page_size)
    kernels_by_author = group_kernels_by_author(listings)
    released_rows = rows_with_releases(board, kernels_by_author, args.top, args.known_token)

    ours = [row for row in board if row["TeamId"] == args.our_team_id]
    scores = sorted((float(row["Score"]) for row in board), reverse=True)
    our_score = float(ours[0]["Score"]) if ours else None

    # Where each publishing author actually stands. This is the sentence that decides
    # whether the released pool can help at all: a kernel title saying "2945" is not a
    # placement, the author's own row on this snapshot is.
    author_positions = position_of_authors(board, kernels_by_author)
    for author, position in author_positions.items():
        position["kernel_count"] = len(kernels_by_author[author])
        position["kernels"] = [entry["ref"] for entry in kernels_by_author[author]]
        position["kernels_held_by_name_hint"] = [
            already_held(entry["ref"], entry.get("title") or "", args.known_token)
            for entry in kernels_by_author[author]]
    ranked_authors = sorted((position for position in author_positions.values()
                             if position["best_rank"] is not None),
                            key=lambda position: position["best_rank"])

    census = {
        "kind": "leaderboard_kernel_join_census",
        "captured_at": utc_now(),
        # AGENTS.md rule 1 asks for one `source` naming the call that produced the file; the two
        # component sources below name where each input came from, but neither is this command.
        # Not sys.argv[0]: that is pytest's __main__ under a test run and `python -m ...` in a
        # shell, so it records a command line that would not reproduce the file.
        "source": ("python tools/top_tier_kernel_census.py " + " ".join(sys.argv[1:])),
        "leaderboard_source": ("kaggle competitions leaderboard kaggriculture --download "
                               "-p <dir>, file %s sha256 %s"
                               % (zip_path.name,
                                  hashlib.sha256(zip_path.read_bytes()).hexdigest()[:16])),
        "kernel_source": ("tools.top_tier_kernel_census.exhaustive_listing -> "
                          "run_kaggle('kernels','list','--competition','kaggriculture',"
                          "'--sort-by',<sort>,'--page-size',%d,'--page',<n>,'--csv') for sort "
                          "in %s, paged until each sort returns a short page"
                          % (args.page_size, ", ".join(LISTING_SORTS))),
        "kernel_listing_coverage": listing_coverage,
        "card_note": "This is gate G0 census output. A score here is the opponent's public "
                     "Bradley-Terry reading at capture time; it selects what to measure and "
                     "is never the measurement. The listing is now read to exhaustion, so an "
                     "author absent here publishes nothing; a team that publishes nothing at "
                     "all is still invisible to this join.",
        "board_size": len(board),
        "teams_above_us": (sum(1 for value in scores if value > our_score)
                           if our_score is not None else None),
        "score_at_top": scores[0],
        "score_at_rank": {str(step): scores[step - 1] for step in (10, 25, 50, 100, 250, 500)
                          if len(scores) >= step},
        "our_team": (ours[0] if ours else None),
        "released_pool_ceiling": {
            "publishing_authors": len(author_positions),
            "publishing_authors_by_best_rank_band": rank_band_counts(author_positions),
            "best_rank_among_publishing_authors": (ranked_authors[0] if ranked_authors
                                                   else None),
            "publishing_authors_inside_top_fifty": [
                position for position in ranked_authors if position["best_rank"] <= 50],
            "publishing_authors_inside_band": [
                position for position in ranked_authors if position["best_rank"] <= args.band],
            "band_used": args.band,
            "publishing_authors_by_best_rank": ranked_authors[:20],
        },
        "top_rows_with_released_kernels": [row for row in released_rows
                                           if row["kernel_count"]],

        "top_rows_without_released_kernels": [
            {"rank": row["rank"], "team_name": row["team_name"], "score": row["score"],
             "member_user_names": row["member_user_names"]}
            for row in released_rows if not row["kernel_count"]],
        "listed_authors_count": len(kernels_by_author),
    }
    out = Path(args.census_out)
    if not out.is_absolute():
        out = ROOT / out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(census, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    snapshot = Path(args.snapshot_out)
    if not snapshot.is_absolute():
        snapshot = ROOT / snapshot
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    snapshot.write_text(json.dumps({
        "kind": "kaggle_cli_leaderboard_snapshot",
        "captured_at": census["captured_at"],
        "source": census["leaderboard_source"],
        "competition": "kaggriculture",
        "row_count": len(board),
        "columns": list(board[0].keys()),
        "rows": board[:args.top],
        "our_row": (ours[0] if ours else None),
        "caveats": [
            "publicScore is dynamic; the earlier dated snapshot stays its own file and is "
            "not overwritten",
            "team member user names come from the export itself and are the only join key "
            "to kernel authors available offline",
        ],
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({"board_size": census["board_size"],
                      "our_row": census["our_team"],
                      "teams_above_us": census["teams_above_us"],
                      "top_teams_with_releases": [
                          (row["rank"], row["team_name"], row["score"], row["kernel_count"])
                          for row in census["top_rows_with_released_kernels"]]},
                     indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
