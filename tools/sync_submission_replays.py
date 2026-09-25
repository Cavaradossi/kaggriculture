#!/usr/bin/env python3
"""Incrementally download a submission's episodes and rebuild its catalog."""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import io
import json
import os
import subprocess
import sys


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.kaggle_cli import kaggle_env, kaggle_executable  # noqa: E402
from tools.operator_identity import team_name_aliases  # noqa: E402
from tools.replay_catalog import manifest, write_manifest  # noqa: E402
from tools.replay_io import ReplayError  # noqa: E402
from tools.replay_budget import budget_ok  # noqa: E402


def team_spec(value):
    """Resolve ``--team`` into the tuple of names that count as ours.

    Defaults to every name in ``replay_catalog/references/operator-identity.json``
    (current ``OnlyFarms`` plus former ``Hoo Woo``). A single explicit name still
    means exactly that name, which is only correct for a submission whose whole
    local window predates the rename.

    Called twice on purpose: argparse applies ``type`` only to a *string*
    default, so a ``None`` default arrives unresolved and must be resolved again
    after parsing. Passing a resolved tuple through is a no-op.
    """
    if value is None:
        return team_name_aliases()
    if isinstance(value, (tuple, list)):
        return tuple(value)
    names = tuple(part.strip() for part in str(value).split(",") if part.strip())
    if not names:
        raise argparse.ArgumentTypeError("--team needs at least one name")
    return names


def run_cli(*args, attempts=4, base_backoff=1.5, max_backoff=20.0):
    """Run a Kaggle CLI command, retrying transient failures with backoff (E3).

    Kaggle's API intermittently returns 5xx / network errors that abort the
    whole sync. We retry idempotent read/list commands with exponential backoff
    and a small jitter, giving up only after ``attempts`` tries. A non-zero exit
    that is NOT a transient error (e.g. auth failure) is surfaced immediately on
    the last attempt.
    """
    import time
    last = None
    for attempt in range(1, attempts + 1):
        try:
            result = subprocess.run(
                [kaggle_executable(), *map(str, args)], cwd=ROOT,
                text=True, capture_output=True, check=True,
                encoding="utf-8", errors="replace",
                env=kaggle_env(),
            )
            return result.stdout
        except subprocess.CalledProcessError as exc:  # noqa: PERF401 - need exc
            last = exc
            if attempt >= attempts:
                break
            # Transient if the server replied 5xx or the process was killed /
            # timed out. Auth/usage errors (4xx) are not worth retrying.
            out = (exc.stderr or "") + (exc.stdout or "")
            transient = ("500" in out or "502" in out or "503" in out
                         or "504" in out or "timed out" in out.lower()
                         or "reset by peer" in out.lower()
                         or "connection" in out.lower())
            if not transient:
                raise
            sleep_for = min(max_backoff, base_backoff * (2 ** (attempt - 1)))
            # deterministic-ish jitter without importing random at module top
            sleep_for += (attempt * 0.137)
            time.sleep(sleep_for)
    raise last


def csv_rows(output, id_field):
    rows = []
    for row in csv.DictReader(io.StringIO(output)):
        value = str(row.get(id_field, ""))
        if value.isdigit():
            rows.append(row)
    return rows


def submission_snapshot(submission_id):
    rows = csv_rows(
        run_cli("competitions", "submissions", "-c", "kaggriculture", "--csv"),
        "ref",
    )
    row = next((item for item in rows if int(item["ref"]) == int(submission_id)), None)
    if row is None:
        raise ValueError(f"submission {submission_id} not found")
    score = row.get("publicScore")
    return {
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "description": row.get("description"),
        "submitted_at": row.get("date"),
        "status": row.get("status"),
        "public_score": float(score) if score not in (None, "") else None,
    }


def episode_listing(submission_id):
    rows = csv_rows(
        run_cli("competitions", "episodes", submission_id, "-v"), "id"
    )
    return sorted(rows, key=lambda row: int(row["id"]))


def _parse_episode_time(value):
    if not value:
        return None
    return dt.datetime.strptime(value, "%Y-%m-%d %H:%M:%S.%f")


def episode_window_summary(submission_id, listing):
    """Count the API's current episode window without pulling a byte of replay.

    Upload discipline asks for public episode counts, and the cheapest honest answer is
    this listing. It cannot answer self-play exclusion: the endpoint names no teams, and
    the two-seat team fields only exist inside the raw replays.
    """
    types = collections.Counter(row.get("type", "") for row in listing)
    states = collections.Counter(row.get("state", "") for row in listing)
    ends = sorted(stamp for row in listing if (stamp := _parse_episode_time(row.get("endTime"))))
    hours = round((ends[-1] - ends[0]).total_seconds() / 3600, 2) if len(ends) > 1 else 0.0
    public = types.get("EpisodeType.EPISODE_TYPE_PUBLIC", 0)
    return {
        "submission_id": int(submission_id),
        "kind": "kaggle_episode_window_listing",
        "episodes_in_window": len(listing),
        "types": {key.split(".")[-1]: count for key, count in sorted(types.items())},
        "states": {key.split(".")[-1]: count for key, count in sorted(states.items())},
        "first_episode_end_utc": ends[0].isoformat() + "Z" if ends else None,
        "last_episode_end_utc": ends[-1].isoformat() + "Z" if ends else None,
        "window_hours": hours,
        "public_episodes_per_hour": round(public / hours, 2) if hours > 0 else None,
        "self_play_excluded": None,
        "self_play_note": "the episodes endpoint returns no team names; this listing "
                          "cannot say whether any episode paired two of our own submissions",
    }


def require_listing_coverage(document, listing):
    """Require coverage of the API's current window, not lifecycle equality.

    Kaggle's episodes endpoint returns a bounded recent window.  A catalog may
    legitimately contain older episodes that have fallen out of that window.
    """
    listed_ids = {int(row["id"]) for row in listing}
    cataloged_ids = {record["episode_id"] for record in document["episodes"]}
    if not listed_ids <= cataloged_ids:
        raise ReplayError(
            "episode listing/catalog coverage failure: "
            f"missing={sorted(listed_ids - cataloged_ids)}"
        )


def episode_raw_present(destination, episode_id):
    """True if the episode raw is on disk, compressed by retention or not.

    Retention rewrites cold raw to ``.json.gz``; checking only for ``.json``
    would make every archived episode look absent and re-download ~22 MB we
    already hold.
    """
    path = os.path.join(destination, f"episode-{episode_id}-replay.json")
    return os.path.isfile(path) or os.path.isfile(path + ".gz")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("submission_id", type=int)
    parser.add_argument("--team", type=team_spec,
                        help="Team name(s) that count as ours, comma-separated. "
                             "Default: every alias from operator-identity.json "
                             "(OnlyFarms + former Hoo Woo) — which is what a "
                             "submission that outlived the rename needs.")
    parser.add_argument("--replay-root", default="replay")
    parser.add_argument("--catalog-root", default="replay_catalog")
    parser.add_argument("--git-commit")
    parser.add_argument("--tag")
    parser.add_argument("--build-id")
    parser.add_argument("--package-sha256")
    parser.add_argument("--no-download", action="store_true")
    parser.add_argument("--list-only", action="store_true",
                        help="print the API episode window summary - counts, states, "
                             "rate - and stop. Downloads nothing, writes nothing, and "
                             "cannot answer self-play exclusion.")
    parser.add_argument("--budget-gb", type=float, default=8.0,
                        help="Refuse the sync if replay/ would exceed this "
                             "quota after the incoming episodes (review pt 4). "
                             "Lower it to enforce a tighter cap; --force bypasses.")
    parser.add_argument("--force", action="store_true",
                        help="Bypass the budget guard")
    parser.add_argument("--scope", choices=("api", "local"), default="api",
                        help="api (default): require the catalog to cover the "
                             "whole API listing window. local: build an "
                             "explicitly partial catalog over the locally "
                             "present raw only, skipping episodes whose two-seat "
                             "team names match no alias of ours.")
    args = parser.parse_args()
    # argparse leaves a non-string default untouched, so --team must be resolved
    # here rather than relying on its ``type`` callback.
    args.team = team_spec(args.team)

    if args.list_only:
        print(json.dumps(episode_window_summary(
            args.submission_id, episode_listing(args.submission_id)),
            indent=1, ensure_ascii=False))
        return 0

    destination = os.path.join(
        args.replay_root, "submissions", str(args.submission_id), "episodes"
    )
    os.makedirs(destination, exist_ok=True)
    listing = episode_listing(args.submission_id)
    # Budget guard: estimate incoming bytes from not-yet-present episodes and
    # refuse the download if it would push replay/ past the quota.
    if not args.no_download and not args.force:
        missing = sum(1 for row in listing
                      if not episode_raw_present(destination, int(row["id"])))
        est_incoming = missing * 22_000_000  # ~22 MB per episode
        ok, cur_gb, msg = budget_ok(args.replay_root, args.budget_gb, est_incoming)
        if not ok:
            print(f"[budget] REFUSED: {msg} (use --force to override)",
                  file=sys.stderr)
            raise SystemExit(2)
    for row in listing:
        episode_id = int(row["id"])
        if episode_raw_present(destination, episode_id) or args.no_download:
            continue
        print(f"download episode {episode_id}", flush=True)
        run_cli("competitions", "replay", episode_id, "-p", destination)

    snapshot = submission_snapshot(args.submission_id)
    snapshot["episode_listing_window"] = listing
    local_scope = args.scope == "local"
    snapshot["episode_listing_scope"] = (
        "local_raw_only" if local_scope else "latest_api_window")
    snapshot["episode_listing_count"] = len(listing)
    if local_scope:
        snapshot["coverage_note"] = (
            "PARTIAL BY CONSTRUCTION: this catalog covers only the raw present "
            "on this machine, not the whole API listing window. It exists so "
            "retention can treat the local raw as catalogued; it must not be "
            "read as a complete record of the submission's public episodes."
        )
    # The API does not expose a lifecycle-complete flag or pagination contract.
    snapshot["listing_complete"] = False
    lineage = {key: value for key, value in {
        "git_commit": args.git_commit,
        "tag": args.tag,
        "build_id": args.build_id,
        "package_sha256": args.package_sha256,
    }.items() if value is not None}
    document = manifest(
        destination, "submission", args.submission_id, team=args.team,
        lineage=lineage, snapshot=snapshot,
        skip_unresolvable=local_scope,
    )
    if not local_scope:
        require_listing_coverage(document, listing)
    output = os.path.join(
        args.catalog_root, "submissions", f"{args.submission_id}.json"
    )
    write_manifest(document, output)
    print(f"team aliases: {list(args.team)}")
    print(json.dumps(document["summary"], sort_keys=True))
    if snapshot.get("unresolved_team_count"):
        print(f"[warn] {snapshot['unresolved_team_count']} episode(s) matched no "
              f"alias of ours; see snapshot.unresolved_team_episodes in {output}",
              file=sys.stderr)
    # Kaggle runs exactly one VALIDATION self-play episode per submission, with
    # our name on both seats. More than one means either a re-run or a third
    # party reusing a former name, and the latter would corrupt win rates.
    if document["summary"].get("self_play_episodes", 0) > 1:
        print("[warn] more than one two-seat-ours episode: check for a third "
              "party holding a former team name", file=sys.stderr)
    print(f"catalog: {output}")


if __name__ == "__main__":
    main()
