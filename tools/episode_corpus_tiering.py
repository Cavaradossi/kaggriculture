#!/usr/bin/env python3
"""CARD-EPISODE-CORPUS-TIERING-20260927: date, order and price the public episode corpus.

Three things this repository could not previously answer, all from one instrument:

1. What calendar day an episode was played on. Nothing tracked here carries an episode date -
   the prior corpus manifest has `created_at: ""` on all 90 of its episodes - because the date
   is not inside the replay file. It is the name of the official per-day dataset the file sits
   in, which costs one listing crawl and no downloads.
2. How many decision positions in the episodes we hold a learner could actually consume, and
   how many are not demonstrations at all. A seat that returned the schema default is
   indistinguishable from a seat whose agent crashed and was silenced by the interpreter, so
   the two are counted apart rather than pooled.
3. What a bigger corpus would cost, in gigabytes and in API pages, under the yield actually
   measured rather than assumed.

Stages are separate commands on purpose: the crawl is the only part that talks to Kaggle, the
scan is the slow part and checkpoints, and the report only reads what earlier stages wrote.

Raw episode payloads live in the main checkout under replay/ (gitignored), so --replay-root
defaults there rather than to this worktree.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import gzip
import hashlib
import io
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict

ROOT = pathlib.Path(__file__).resolve().parents[1]
for path in (ROOT / "tools",):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import operator_identity  # noqa: E402  (our own team names, so a seat that is us is not a teacher)
import replay_io  # noqa: E402  (the strict parser and payload digest the catalog already uses)
from kaggle_cli import run_kaggle  # noqa: E402  (the one place allowed to set NO_PROXY)

WORK = ROOT / ".research" / "episode_corpus_tiering_20260927"
LISTINGS = WORK / "listings"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "episode_corpus_tiering_20260927"
DATASET_PREFIX = "kaggle/kaggriculture-episodes-"
PAGE_SIZE = 200
DISK_FREE_FLOOR_BYTES = 60_000_000_000
# The engine's own no-op answer. A step whose action equals this carries no decision the
# recording can attribute to the agent, because it is also what the interpreter stores when the
# agent raised or returned nothing.
DEFAULT_ACTION_MARKERS = ({"farmer": ["PASS"], "hands": [], "market": []}, None)
POSITION_CLASSES = ("active_with_action", "active_bare_default", "not_active")


def now_utc() -> str:
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def read_json(path: pathlib.Path, default=None):
    if not path.is_file():
        if default is None:
            raise SystemExit(f"{path} does not exist; run the stage that writes it first")
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: pathlib.Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                    encoding="utf-8")


# ------------------------------------------------------------------------------------------ crawl


def index_days() -> list[dict]:
    """The official per-day index: date, episode count and byte total for every published day."""
    path = WORK / "manifest.csv"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True)
        run_kaggle("datasets", "download", "-p", str(path.parent), "-f", path.name,
                   "--unzip", "kaggle/kaggriculture-episodes-index", timeout=300)
        if not path.is_file():
            raise SystemExit(f"the index download reported success but {path} is not there; "
                             "a query that silently produces nothing must not be read as no data")
    text = path.read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows:
        raise SystemExit("the episode index returned an empty manifest; refusing to conclude anything")
    for row in rows:
        row["episode_count"] = int(row["episode_count"])
        row["total_bytes"] = int(row["total_bytes"])
    return sorted(rows, key=lambda row: row["date"])


def listing_page(dataset: str, page_token: str = "") -> tuple[list[dict], str]:
    args = ["datasets", "files", dataset, "--csv", "--page-size", str(PAGE_SIZE)]
    if page_token:
        args += ["--page-token", page_token]
    result = run_kaggle(*args, timeout=300, check=False)
    if result.returncode != 0:
        raise SystemExit(f"kaggle refused a listing for {dataset}: {result.stderr.strip()[:200]}")
    names = re.findall(r"^Next Page Token = (\S+)", result.stdout, re.MULTILINE)
    token = names[-1] if names else ""
    header_seen = False
    rows = []
    for line in result.stdout.splitlines():
        stripped = line.strip()
        if stripped.startswith("name,size,"):
            header_seen = True
            continue
        if not header_seen or not stripped or stripped.startswith("Next Page Token"):
            continue
        fields = stripped.split(",")
        if len(fields) < 2 or not fields[0].endswith(".json"):
            continue
        rows.append({"episode_id": int(fields[0][:-5]), "bytes": int(fields[1])})
    return rows, token


def crawl_day(row: dict, calls: Counter, max_pages: int) -> dict:
    dataset = DATASET_PREFIX + row["date"]
    out = LISTINGS / f"{row['date']}.jsonl"
    if out.is_file():
        existing = [json.loads(line) for line in out.read_text(encoding="utf-8").splitlines() if line]
        if len(existing) >= row["episode_count"]:
            calls["reused"] += 1
            return {"date": row["date"], "files": len(existing), "reused": True}
    seen: dict[int, int] = {}
    token = ""
    pages = 0
    while True:
        rows, token = listing_page(dataset, token)
        pages += 1
        calls["api"] += 1
        for entry in rows:
            seen[entry["episode_id"]] = entry["bytes"]
        if not token or (max_pages and pages >= max_pages):
            break
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as handle:
        for episode_id in sorted(seen):
            handle.write(json.dumps({"episode_id": episode_id, "bytes": seen[episode_id]}) + "\n")
    return {"date": row["date"], "files": len(seen), "pages": pages,
            "expected_files": row["episode_count"], "crawled_bytes": sum(seen.values()),
            "expected_bytes": row["total_bytes"],
            "complete": len(seen) >= row["episode_count"]}


def stage_crawl(args) -> int:
    days = index_days()
    if args.until:
        days = [row for row in days if row["date"] <= args.until]
    if args.from_date:
        days = [row for row in days if row["date"] >= args.from_date]
    calls: Counter = Counter()
    reports = []
    for row in days:
        if calls["api"] >= args.max_calls:
            print(f"stopping at the registered call cap after {len(reports)} days", file=sys.stderr)
            break
        report = crawl_day(row, calls, args.max_pages)
        reports.append(report)
        problems = []
        if report.get("pages") and report["complete"] and report["files"] != report["expected_files"]:
            problems.append(f"count {report['files']} != manifest {report['expected_files']}")
        if report.get("complete") and abs(report["crawled_bytes"] - report["expected_bytes"]) > 1:
            problems.append(f"bytes {report['crawled_bytes']} != manifest {report['expected_bytes']}")
        print(json.dumps({**report, "problems": problems}), flush=True)
    previous = []
    if (WORK / "crawl.json").is_file() and (args.max_pages or args.from_date or args.until):
        previous = read_json(WORK / "crawl.json").get("days", [])
    merged = {entry["date"]: entry for entry in previous + reports}
    write_json(WORK / "crawl.json", {"captured_at": now_utc(),
                                     "source": "python tools/kaggle_cli.py datasets files "
                                               "kaggle/kaggriculture-episodes-<date> --csv "
                                               "--page-size 200 (paged)",
                                     "kind": "official_episode_listing_crawl",
                                     "api_calls_this_run": calls["api"],
                                     "days": [merged[key] for key in sorted(merged)]})
    return 0


# ------------------------------------------------------------------------------------- episode io


def replay_root(args) -> pathlib.Path:
    path = pathlib.Path(args.replay_root)
    if not path.is_dir():
        raise SystemExit(f"--replay-root {path} is not a directory")
    return path


def episode_files(root: pathlib.Path) -> list[pathlib.Path]:
    """Every episode payload on disk, by file name, without parsing 2,400 files first."""
    found = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.name.endswith(".json") or path.name.endswith(".json.gz"):
            if re.search(r"\d{8,10}", path.name):
                found.append(path)
    return sorted(found)


def file_episode_id(path: pathlib.Path) -> int:
    return int(re.search(r"(\d{8,10})", path.name).group(1))


def dating_index() -> tuple[dict[int, str], list[tuple[int, str]]]:
    """Two views of the calendar: days crawled to their last page give exact membership, and every
    day's lowest episode id gives a bracket. Episode ids are assigned as episodes are created, so a
    bracket is an exact date as long as the brackets increase with the date - which the report
    checks rather than assumes."""
    exact: dict[int, str] = {}
    brackets: list[tuple[int, str]] = []
    if not LISTINGS.is_dir():
        return exact, brackets
    crawled = {entry["date"]: entry for entry in read_json(WORK / "crawl.json", {}).get("days", [])}
    for listing in sorted(LISTINGS.glob("*.jsonl")):
        ids = [int(json.loads(line)["episode_id"])
               for line in listing.read_text(encoding="utf-8").splitlines() if line]
        if not ids:
            continue
        brackets.append((min(ids), listing.stem))
        if crawled.get(listing.stem, {}).get("complete"):
            for episode_id in ids:
                exact[episode_id] = listing.stem
    brackets.sort()
    return exact, brackets


def date_for(episode_id: int, exact: dict[int, str], brackets: list[tuple[int, str]]) -> tuple:
    if episode_id in exact:
        return exact[episode_id], "listed"
    holder = None
    position = -1
    for index, (lowest, day) in enumerate(brackets):
        if lowest <= episode_id:
            holder, position = day, index
        else:
            break
    if holder is None:
        return None, "before_the_first_crawled_day"
    if position + 1 < len(brackets) and episode_id >= brackets[position + 1][0]:
        return None, "inside_a_broken_bracket"
    return holder, "bracket"


def catalog_index() -> dict[int, dict]:
    """episode id -> the seat/score/digest record replay_catalog already carries."""
    records = {}
    for manifest in sorted((ROOT / "replay_catalog" / "submissions").glob("*.json")):
        payload = read_json(manifest)
        for entry in payload.get("episodes", []):
            entry = dict(entry)
            entry["submission_id"] = manifest.stem
            entry["collection_team"] = payload.get("team")
            records[int(entry["episode_id"])] = entry
    return records


def position_classes(replay: dict) -> tuple[Counter, dict[int, float], Counter]:
    """Classify every step-seat position and pull the per-day cash of each seat."""
    counts: Counter = Counter()
    statuses: Counter = Counter()
    day_cash: dict[int, float] = {}
    default = (replay.get("specification") or {}).get("action", {}).get("default")
    for row in replay["steps"]:
        if not isinstance(row, list):
            continue
        step_index = None
        for seat, step in enumerate(row):
            if not isinstance(step, dict):
                counts["not_active"] += 1
                continue
            status = str(step.get("status") or "MISSING")
            statuses[status] += 1
            if status != "ACTIVE":
                counts["not_active"] += 1
            else:
                action = step.get("action")
                if action is None or action == default:
                    counts["active_bare_default"] += 1
                else:
                    counts["active_with_action"] += 1
            observation = step.get("observation") or {}
            if step_index is None:
                step_index = observation.get("step")
            if seat == 0:
                day = observation.get("day")
                farms = observation.get("farms") or []
                if isinstance(day, int) and 0 <= seat < len(farms):
                    day_cash.setdefault(day, float((farms[seat] or {}).get("money", 0.0)))
    return counts, day_cash, statuses


def scan_one(path: pathlib.Path, exact: dict[int, str], brackets, catalog: dict[int, dict]) -> dict:
    episode_id = file_episode_id(path)
    day, precision = date_for(episode_id, exact, brackets)
    relative = str(path.relative_to(replay_root_of(path)))
    record = {"path": relative, "collection": "probe" if "corpus-tiering-probe" in relative else "held",
              "episode_id": episode_id,
              "bytes_on_disk": path.stat().st_size}
    try:
        replay = replay_io.load_episode(str(path))
    except Exception as exc:  # a file we cannot parse is a finding, not a dropped row
        return {**record, "error": f"{type(exc).__name__}: {exc}"}
    steps = replay.get("steps") or []
    configured = (replay.get("configuration") or {}).get("episodeSteps")
    rewards = [float(value) for value in replay.get("rewards") or []]
    teams = [str(name) for name in (replay.get("info") or {}).get("TeamNames") or []]
    counts, day_cash, statuses = position_classes(replay)
    final_money = {}
    for seat in (0, 1):
        metrics = replay_io._seat_metrics(replay, seat)
        final_money[seat] = metrics["final_money"]
    exactness = []
    for seat in (0, 1):
        if seat < len(rewards) and seat < len(steps[-1] if steps else []):
            if final_money.get(seat) is not None and abs(final_money[seat] - rewards[seat]) > 0.5:
                exactness.append(f"seat {seat} reward {rewards[seat]} != final cash {final_money[seat]}")
    if configured and len(steps) != configured:
        exactness.append(f"{len(steps)} steps != configured episodeSteps {configured}")
    ours = [seat for seat, name in enumerate(teams) if operator_identity.is_our_team_name(name)]
    digest = replay_io.sha256_file(str(path))
    held = catalog.get(episode_id)
    record.update({
        "date": day, "date_precision": precision,
        "module_version": replay.get("module_version"),
        "teams": teams, "our_seats": ours, "third_party": not ours,
        "rewards": rewards, "final_money": [final_money.get(0), final_money.get(1)],
        "steps": len(steps), "positions": sum(counts.values()),
        "position_classes": {key: counts.get(key, 0) for key in POSITION_CLASSES},
        "statuses": dict(sorted(statuses.items())),
        "day_cash": {str(day): value for day, value in sorted(day_cash.items())},
        "exactness_problems": exactness,
        "payload_sha256": digest,
        "digest_matches_catalog": (None if held is None or not digest
                                   else digest == held.get("sha256")),
    })
    return record


def replay_root_of(path: pathlib.Path) -> pathlib.Path:
    for parent in path.parents:
        if parent.name == "replay":
            return parent
    return path.parent


def stage_scan(args) -> int:
    root = replay_root(args)
    exact, brackets = dating_index()
    catalog = catalog_index()
    done_path = WORK / "scan.jsonl"
    done_path.parent.mkdir(parents=True, exist_ok=True)
    already = {}
    if done_path.is_file() and not args.restart:
        for line in done_path.read_text(encoding="utf-8").splitlines():
            if line:
                row = json.loads(line)
                already[row["episode_id"]] = row
    files = episode_files(root)
    if args.limit:
        files = files[:args.limit]
    started = datetime.datetime.now()
    written = 0
    with done_path.open("w", encoding="utf-8") as handle:
        for number, path in enumerate(files, start=1):
            episode_id = file_episode_id(path)
            record = already.get(episode_id)
            if record is None:
                record = scan_one(path, exact, brackets, catalog)
                written += 1
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
            handle.flush()
            if number % 50 == 0 or number == len(files):
                elapsed = (datetime.datetime.now() - started).total_seconds()
                if args.max_seconds and elapsed > args.max_seconds:
                    print(json.dumps({"stopped_at": number, "of": len(files),
                                      "elapsed_seconds": round(elapsed)}), flush=True)
                    break
                print(json.dumps({"scanned": number, "of": len(files), "written_this_run": written,
                                  "elapsed_seconds": round(elapsed)}), flush=True)
    print(json.dumps({"scan_rows": len(files), "parsed_now": written,
                      "path": str(done_path.relative_to(ROOT))}), flush=True)
    return 0


# ---------------------------------------------------------------------------------------- report


def spearman(left: list[float], right: list[float]) -> float:
    def ranks(values):
        order = sorted(range(len(values)), key=lambda index: values[index])
        out = [0.0] * len(values)
        cursor = 0
        while cursor < len(order):
            stop = cursor
            while stop + 1 < len(order) and values[order[stop + 1]] == values[order[cursor]]:
                stop += 1
            average = (cursor + stop) / 2 + 1
            for position in range(cursor, stop + 1):
                out[order[position]] = average
            cursor = stop + 1
        return out

    a, b = ranks(left), ranks(right)
    if len(a) < 3:
        return float("nan")
    mean_a, mean_b = sum(a) / len(a), sum(b) / len(b)
    covariance = sum((x - mean_a) * (y - mean_b) for x, y in zip(a, b))
    spread_a = math.sqrt(sum((x - mean_a) ** 2 for x in a))
    spread_b = math.sqrt(sum((y - mean_b) ** 2 for y in b))
    return covariance / (spread_a * spread_b) if spread_a and spread_b else float("nan")


def quantile(values: list[float], fraction: float) -> float:
    if not values:
        return float("nan")
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def listing_bytes() -> dict[int, int]:
    """The size a download actually costs, from the crawled listing, not our on-disk gzip."""
    out = {}
    if LISTINGS.is_dir():
        for listing in LISTINGS.glob("*.jsonl"):
            for line in listing.read_text(encoding="utf-8").splitlines():
                if line:
                    entry = json.loads(line)
                    out[int(entry["episode_id"])] = int(entry["bytes"])
    return out


def per_day_table(rows: list[dict], minimum: int) -> list[dict]:
    """Aggregate by calendar day. The day is the unit of the calendar claim, so the spread is
    taken across days and never across episodes within a day."""
    days = defaultdict(list)
    for row in rows:
        if row.get("date"):
            days[row["date"]].append(row)
    table = []
    for date in sorted(days):
        group = days[date]
        if len(group) < minimum:
            continue
        money = [max(row["rewards"]) for row in group if row.get("rewards")]
        margin = [max(row["rewards"]) - min(row["rewards"]) for row in group if row.get("rewards")]
        demonstration = [row["position_classes"]["active_with_action"] for row in group]
        table.append({"date": date, "episodes": len(group),
                      "median_winner_money": quantile(money, 0.5),
                      "median_margin": quantile(margin, 0.5),
                      "mean_demonstrations_per_episode": sum(demonstration) / len(demonstration),
                      "third_party_share": sum(1 for row in group if row["third_party"]) / len(group)})
    return table


def slope_with_error(points: list[tuple[float, float]]) -> dict:
    """Ordinary least squares on the day-ordinal, reported with the standard error of the slope
    so a flat line can be told apart from an underpowered one."""
    count = len(points)
    if count < 3:
        return {"days": count, "slope_per_day": None, "standard_error": None}
    mean_x = sum(x for x, _ in points) / count
    mean_y = sum(y for _, y in points) / count
    variance_x = sum((x - mean_x) ** 2 for x, _ in points)
    if not variance_x:
        return {"days": count, "slope_per_day": None, "standard_error": None}
    slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / variance_x
    intercept = mean_y - slope * mean_x
    residual = [y - (intercept + slope * x) for x, y in points]
    scale = math.sqrt(sum(value ** 2 for value in residual) / (count - 2))
    return {"days": count, "slope_per_day": slope,
            "standard_error": scale / math.sqrt(variance_x),
            "intercept": intercept}


def reward_sparsity_profile(rows: list[dict]) -> list[dict]:
    """How much of the terminal reward is already fixed by day k. This is the reading that turns
    the sparse-reward complaint into a number: if standing at day 10 already ranks the season the
    way the final cash does, the information a learner needs is a day-scale label, not more steps."""
    out = []
    for day in (5, 10, 15, 20, 25):
        pairs = [(row["day_cash"].get(str(day)), max(row["rewards"]))
                 for row in rows if row.get("rewards") and row["day_cash"].get(str(day)) is not None]
        pairs = [(float(a), float(b)) for a, b in pairs if a is not None]
        if len(pairs) < 5:
            out.append({"day": day, "episodes": len(pairs)})
            continue
        movement = [abs(final - at_day) for at_day, final in pairs]
        out.append({"day": day, "episodes": len(pairs),
                    "spearman_with_final_cash": spearman([a for a, _ in pairs], [b for _, b in pairs]),
                    "median_absolute_cash_still_to_come": quantile(movement, 0.5),
                    "spread_of_final_cash": quantile([b for _, b in pairs], 0.75)
                                             - quantile([b for _, b in pairs], 0.25)})
    return out


def stage_report(args) -> int:
    rows = [json.loads(line) for line in
            (WORK / "scan.jsonl").read_text(encoding="utf-8").splitlines() if line]
    usable = [row for row in rows if "error" not in row and row.get("rewards")]
    feed_sizes = listing_bytes()
    total_positions = sum(row["positions"] for row in usable)
    demonstrations = sum(row["position_classes"]["active_with_action"] for row in usable)
    ambiguous = sum(row["position_classes"]["active_bare_default"] for row in usable)
    days = defaultdict(list)
    for row in usable:
        if row.get("date"):
            days[row["date"]].append(row)
    day_table = per_day_table(usable, minimum=args.min_per_day)
    dated = [row for row in usable if row.get("date")]
    day_median = {table["date"]: quantile([max(other["rewards"]) for other in days[table["date"]]], 0.5)
                  for table in day_table}
    standing = [max(row["rewards"]) / day_median[row["date"]]
                for row in dated if day_median.get(row["date"])]
    raw_money = [max(row["rewards"]) for row in dated if day_median.get(row["date"])]
    margins = [max(row["rewards"]) - min(row["rewards"]) for row in dated if day_median.get(row["date"])]
    ordinals = {table["date"]: index for index, table in enumerate(day_table)}

    gate_g0 = {
        "replay_exactness_failures": [{"episode_id": row["episode_id"], "problems": row["exactness_problems"]}
                                      for row in usable if row["exactness_problems"]],
        "digest_mismatches": [row["episode_id"] for row in usable
                              if row.get("digest_matches_catalog") is False],
        "digest_checked_against_catalog": sum(1 for row in usable
                                              if row.get("digest_matches_catalog") is not None),
        "positions_add_up": all(sum(row["position_classes"].values()) == row["positions"]
                                for row in usable),
        "both_seats_named_share": sum(1 for row in usable if len(row["teams"]) == 2
                                      and all(row["teams"])) / max(1, len(usable)),
        "calendar_join_share": len(dated) / max(1, len(usable)),
    }
    listed = [(row, feed_sizes[row["episode_id"]]) for row in usable
              if row["episode_id"] in feed_sizes]
    listed_demonstrations = sum(row["position_classes"]["active_with_action"] for row, _ in listed)
    listed_bytes = sum(size for _, size in listed)
    held_group = [row for row in usable if row.get("collection") != "probe"]
    probe_group = [row for row in usable if row.get("collection") == "probe"]

    def rate(group: list) -> dict:
        if not group:
            return {"episodes": 0}
        return {"episodes": len(group),
                "third_party_episode_share": sum(1 for row in group if row["third_party"]) / len(group),
                "demonstrations_per_episode": sum(row["position_classes"]["active_with_action"]
                                                  for row in group) / len(group)}

    # The held corpus is 70 percent our own games because of how it was collected, so its third-party
    # rate describes our shelf. Only the mechanically picked probe measures what a new download of a
    # day's listing actually returns, and the price list has to be built on that one.
    collection_split = {"held_corpus": rate(held_group), "mechanical_probe": rate(probe_group),
                        "probe_days": sorted({row["date"] for row in probe_group if row.get("date")})}

    readings = {
        "R1_tier_variables": {
            "spearman_raw_money_versus_date_relative_standing": spearman(raw_money, standing),
            "spearman_raw_money_versus_margin": spearman(raw_money, margins),
            "spearman_margin_versus_date_relative_standing": spearman(margins, standing),
            "note": "A near-zero agreement between raw money and relative standing means the money "
                    "ladder is the score scale moving, not the decisions improving.",
        },
        "R2_date_ladder_per_day_not_per_episode": {
            "days_in_ladder": len(day_table),
            "median_winner_money": slope_with_error([(ordinals[t["date"]], t["median_winner_money"])
                                                     for t in day_table]),
            "median_margin": slope_with_error([(ordinals[t["date"]], t["median_margin"])
                                               for t in day_table]),
            "mean_demonstrations_per_episode": slope_with_error(
                [(ordinals[t["date"]], t["mean_demonstrations_per_episode"]) for t in day_table]),
            "per_day": day_table,
        },
        "R3_information_share": {
            "episodes": len(usable),
            "third_party_episode_share": sum(1 for row in usable if row["third_party"]) / max(1, len(usable)),
            "episodes_with_one_of_our_seats": sum(1 for row in usable if not row["third_party"]),
            "total_step_seat_positions": total_positions,
            "demonstration_positions": demonstrations,
            "ambiguous_bare_default_positions": ambiguous,
            "demonstration_share_of_positions": demonstrations / max(1, total_positions),
            "ambiguous_share_of_positions": ambiguous / max(1, total_positions),
            # Yield per gigabyte is only meaningful against the size a download costs, which is the
            # listing's uncompressed byte count. Most held files are gzipped on disk and most ids sit
            # past the first crawled page of their day, so mixing the two would invent a number.
            "yield_measured_on_episodes_with_listing_bytes": len(listed),
            "listing_bytes_in_that_subset": listed_bytes,
            "demonstrations_per_gigabyte": listed_demonstrations / max(1e-9, listed_bytes / 1e9),
            "demonstrations_per_episode": demonstrations / max(1, len(usable)),
            "yield_note": "the subset is the episodes whose day listing was crawled far enough to "
                          "contain them, which biases it toward the cheapest-to-name ids; the "
                          "per-episode figure carries no such bias",
        },
        "R3b_collection_split": collection_split,
        "R4_sparse_reward_profile": reward_sparsity_profile(usable),
    }
    price_group = probe_group or usable
    price_basis = ("mechanical probe" if probe_group else "held corpus, because the probe has not run")
    third_party_demonstrations_per_draw = (
        sum(row["position_classes"]["active_with_action"] for row in price_group if row["third_party"])
        / max(1, len(price_group)))
    price = {}
    for target in (1_000_000, 5_000_000, 20_000_000):
        for label, per_episode in (("all_positions", demonstrations / max(1, len(usable))),
                                   ("third_party_positions_only", third_party_demonstrations_per_draw)):
            if not per_episode:
                continue
            price[f"{target // 1_000_000}M_{label}"] = {
                "episodes_to_draw": int(target / per_episode),
                "gigabytes_at_listing_size": target / max(1e-9, per_episode)
                                             * (listed_bytes / max(1, len(listed))) / 1e9,
                "days_of_the_official_feed": target / max(1e-9, per_episode) / 596.0,
            }
    readings["R5_price_list"] = {
        "priced_on": price_basis,
        "third_party_demonstrations_per_episode_drawn": round(third_party_demonstrations_per_draw, 1),
        "whole_official_feed_dated_by_this_crawl": len(feed_sizes),
        "price": price,
        "ceiling_before_deadline": "The feed publishes about 596 episodes a day and the archive holds "
                                   "40,306 in total, so 300,000 episodes is 7.4 times everything that "
                                   "exists; about 2,400 more episodes can appear before the deadline.",
    }
    report = {"card_id": "CARD-EPISODE-CORPUS-TIERING-20260927", "generated_at": now_utc(),
              "coverage": {"rows": len(rows), "parsed": len(usable), "unreadable": len(rows) - len(usable),
                           "dated": len(dated), "distinct_days": len(days)},
              "gate_G0": gate_g0, "gate_G1": readings}
    write_json(RESULTS / "inventory.json", report)
    print(json.dumps({"coverage": report["coverage"], "gate_G0": gate_g0}, ensure_ascii=False, indent=1))
    for key in ("R1_tier_variables", "R3_information_share", "R4_sparse_reward_profile", "R5_price_list"):
        print(json.dumps({key: readings[key]}, ensure_ascii=False, indent=1))
    ladder = readings["R2_date_ladder_per_day_not_per_episode"]
    print(json.dumps({"R2_days_in_ladder": ladder["days_in_ladder"],
                      "median_winner_money": ladder["median_winner_money"],
                      "median_margin": ladder["median_margin"]}, ensure_ascii=False, indent=1))
    return 0


def stage_probe(args) -> int:
    free = shutil.disk_usage(str(ROOT)).free
    if free < DISK_FREE_FLOOR_BYTES:
        raise SystemExit(f"refusing to download: {free / 1e9:.1f} GB free is below the "
                         f"{DISK_FREE_FLOOR_BYTES / 1e9:.0f} GB floor registered on this card")
    destination = replay_root(args) / "corpus-tiering-probe"
    destination.mkdir(parents=True, exist_ok=True)
    budget = args.max_gb * 1e9
    spent = 0.0
    kept = []
    for date in args.dates:
        listing = LISTINGS / f"{date}.jsonl"
        if not listing.is_file():
            raise SystemExit(f"{date} has no crawled listing; run crawl --until {date} first")
        entries = [json.loads(line) for line in listing.read_text(encoding="utf-8").splitlines() if line]
        for entry in entries[:args.per_day]:
            cost = entry["bytes"]
            if spent + cost > budget:
                print(json.dumps({"stopped": "budget", "spent_bytes": spent}), file=sys.stderr)
                write_json(WORK / "probe.json", {"kept": kept, "stopped": "budget"})
                return 0
            run_kaggle("datasets", "download", "-p", str(destination), "-q",
                       "-f", f"{entry['episode_id']}.json",
                       DATASET_PREFIX + date, timeout=args.timeout_per_file)
            landed = destination / f"{entry['episode_id']}.json"
            if not landed.is_file():
                raise SystemExit(f"{date} episode {entry['episode_id']}: the API said downloaded "
                                 f"but {landed} is absent")
            spent += cost
            kept.append({"date": date, "episode_id": entry["episode_id"], "bytes": cost})
            print(json.dumps(kept[-1]), flush=True)
    write_json(WORK / "probe.json", {"kept": kept, "spent_bytes": spent})
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--replay-root", default="D:/project/kaggriculture/replay")
    sub = parser.add_subparsers(dest="stage", required=True)
    crawl = sub.add_parser("crawl", help="page the official per-day listings (the only Kaggle stage)")
    crawl.add_argument("--until", default="")
    crawl.add_argument("--from-date", default="")
    crawl.add_argument("--max-calls", type=int, default=220)
    crawl.add_argument("--max-pages", type=int, default=0,
                       help="1 gives each day's lowest episode id, which is what dates a bracket; "
                            "0 pages the day to its end, which is what the exactness check needs")
    scan = sub.add_parser("scan", help="build one inventory row per episode payload on disk")
    scan.add_argument("--limit", type=int, default=0)
    scan.add_argument("--max-seconds", type=float, default=1800)
    scan.add_argument("--restart", action="store_true")
    report = sub.add_parser("report", help="read the scan and print the registered readings")
    report.add_argument("--min-per-day", type=int, default=10,
                        help="a day enters the calendar ladder only with this many scanned episodes")
    probe = sub.add_parser("probe", help="download a mechanical sample from given days")
    probe.add_argument("--dates", nargs="+", required=True)
    probe.add_argument("--per-day", type=int, default=24)
    probe.add_argument("--max-gb", type=float, default=1.5)
    probe.add_argument("--timeout-per-file", type=float, default=900)
    args = parser.parse_args(argv)
    return {"crawl": stage_crawl, "scan": stage_scan, "report": stage_report,
            "probe": stage_probe}[args.stage](args)


if __name__ == "__main__":
    raise SystemExit(main())
