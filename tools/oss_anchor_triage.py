"""Triage newly ingested public agents against three source-locked anchors.

This tool is a cheap locator for incremental public-code intake. It is not an
upload gate and does not claim an online leaderboard order.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.public_candidate_screen import display_path, summarize_games, worker_count  # noqa: E402
from tools.winrate_gate import run_file_games  # noqa: E402

ANCHOR_ROLES = ("high", "middle", "weak")


def build_kaggle_search_command(kaggle_executable: str = "kaggle") -> list[str]:
    """Return the required high-signal public-code discovery command."""
    return [
        kaggle_executable,
        "kernels",
        "list",
        "--competition",
        "kaggriculture",
        "--search",
        "kaggriculture",
        "--sort-by",
        "dateRun",
        "--csv",
    ]


def validate_kaggle_search_command(command: list[str]) -> None:
    """Require the competition and search filters used by the intake workflow."""
    if "--search" not in command:
        raise ValueError("Kaggle code search must include --search kaggriculture")
    search_index = command.index("--search")
    try:
        search_value = command[search_index + 1]
    except IndexError as exc:
        raise ValueError("--search must be followed by kaggriculture") from exc
    if search_value != "kaggriculture":
        raise ValueError("Kaggle code search must include --search kaggriculture")
    if "--competition" not in command or "kaggriculture" not in command:
        raise ValueError("Kaggle code search must be scoped to the kaggriculture competition")


def parse_named_path(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("expected NAME=PATH")
    name, path = value.split("=", 1)
    name = name.strip()
    path = path.strip()
    if not name or not path:
        raise argparse.ArgumentTypeError("expected non-empty NAME=PATH")
    return name, path


def parse_anchor(value: str) -> dict:
    parts = value.split("=", 2)
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("expected ROLE=NAME=PATH")
    role, name, path = (part.strip() for part in parts)
    if role not in ANCHOR_ROLES:
        raise argparse.ArgumentTypeError(
            f"anchor role must be one of {', '.join(ANCHOR_ROLES)}"
        )
    if not name or not path:
        raise argparse.ArgumentTypeError("expected non-empty ROLE=NAME=PATH")
    return {"role": role, "name": name, "path": path}


def parse_named_sha256(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("expected NAME=SHA256")
    name, digest = value.split("=", 1)
    name = name.strip()
    digest = digest.strip().lower()
    if not name or len(digest) != 64:
        raise argparse.ArgumentTypeError("expected NAME=64-character SHA256")
    try:
        int(digest, 16)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("SHA256 must be hexadecimal") from exc
    return name, digest


def parse_seed_list(value: str) -> list[int]:
    seeds = []
    for item in value.split(","):
        item = item.strip()
        if item:
            seeds.append(int(item))
    if not seeds:
        raise argparse.ArgumentTypeError("seeds must contain at least one integer")
    if len(set(seeds)) != len(seeds):
        raise argparse.ArgumentTypeError("seeds must be unique")
    return seeds


def resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_source_hashes(
    candidates: list[dict],
    declared_hashes: list[tuple[str, str]] | None,
) -> dict[str, str]:
    if not declared_hashes:
        raise ValueError("candidate source SHA256 values are required")
    expected = dict(declared_hashes)
    candidate_names = {candidate["name"] for candidate in candidates}
    if set(expected) != candidate_names:
        missing = sorted(candidate_names - set(expected))
        extra = sorted(set(expected) - candidate_names)
        raise ValueError(
            "candidate source hashes must cover exactly the candidates; "
            f"missing={missing}, extra={extra}"
        )
    return expected


def validate_candidates(
    candidates: list[dict],
    declared_hashes: list[tuple[str, str]] | None,
) -> list[dict]:
    expected = _require_source_hashes(candidates, declared_hashes)
    names = set()
    source_hashes = set()
    validated = []
    for candidate in candidates:
        name = candidate["name"]
        if name in names:
            raise ValueError(f"duplicate candidate name: {name}")
        names.add(name)
        path = candidate["path"]
        if not path.is_file():
            raise FileNotFoundError(f"candidate {name}: {path}")
        digest = sha256_file(path)
        if digest != expected[name]:
            raise ValueError(
                f"candidate {name} source SHA256 mismatch: "
                f"expected {expected[name]}, got {digest}"
            )
        if digest in source_hashes:
            raise ValueError(f"duplicate candidate source bytes: {name}")
        source_hashes.add(digest)
        validated.append(candidate | {"source_sha256": digest})
    return validated


def validate_anchors(anchors: list[dict]) -> list[dict]:
    roles = [anchor["role"] for anchor in anchors]
    if sorted(roles) != sorted(ANCHOR_ROLES):
        raise ValueError("anchor set must contain exactly high, middle, and weak")
    names = set()
    paths = set()
    validated = []
    for anchor in anchors:
        name = anchor["name"]
        path = anchor["path"]
        if not isinstance(path, Path):
            path = resolve_path(str(path))
        if name in names:
            raise ValueError(f"duplicate anchor name: {name}")
        names.add(name)
        if not path.is_file():
            raise FileNotFoundError(f"anchor {name}: {path}")
        digest = sha256_file(path)
        if digest in paths:
            raise ValueError(f"duplicate anchor source bytes: {name}")
        paths.add(digest)
        validated.append(anchor | {"source_sha256": digest})
    return sorted(validated, key=lambda anchor: ANCHOR_ROLES.index(anchor["role"]))


def _outcome(candidate_reward: float, anchor_reward: float) -> str:
    if candidate_reward > anchor_reward:
        return "W"
    if candidate_reward < anchor_reward:
        return "L"
    return "D"


def _run_pair(job: tuple[dict, dict, list[int]]) -> list[dict]:
    candidate, anchor, seeds = job
    raw_games = run_file_games(
        str(anchor["path"]),
        str(candidate["path"]),
        seeds,
        [True, False],
    )
    rows = []
    for index, (seed, candidate_reward, anchor_reward, status) in enumerate(raw_games):
        candidate_value = float(candidate_reward or 0.0)
        anchor_value = float(anchor_reward or 0.0)
        rows.append(
            {
                "candidate": candidate["name"],
                "candidate_path": display_path(candidate["path"]),
                "candidate_source_sha256": candidate["source_sha256"],
                "anchor": anchor["name"],
                "anchor_role": anchor["role"],
                "anchor_path": display_path(anchor["path"]),
                "anchor_source_sha256": anchor["source_sha256"],
                "seed": seed,
                "candidate_first": index % 2 == 0,
                "candidate_reward": candidate_value,
                "anchor_reward": anchor_value,
                "status": status,
                "outcome": _outcome(candidate_value, anchor_value),
            }
        )
    return rows


def effective_worker_count(requested: int, pair_count: int) -> int:
    if pair_count < 1:
        raise ValueError("at least one candidate-anchor pair is required")
    return min(requested, pair_count)


def run_anchor_jobs(
    candidates: list[dict],
    anchors: list[dict],
    seeds: list[int],
    workers: int,
) -> tuple[list[dict], int]:
    jobs = [
        (candidate, anchor, seeds)
        for candidate in candidates
        for anchor in anchors
    ]
    actual_workers = effective_worker_count(workers, len(jobs))
    if actual_workers == 1:
        grouped_rows = [_run_pair(job) for job in jobs]
    else:
        with concurrent.futures.ProcessPoolExecutor(
            max_workers=actual_workers
        ) as executor:
            grouped_rows = list(executor.map(_run_pair, jobs))
    return [row for rows in grouped_rows for row in rows], actual_workers


def _pair_summary(rows: list[dict]) -> dict:
    return summarize_games(
        [
            {
                "seed": row["seed"],
                "candidate_reward": row["candidate_reward"],
                "opponent_reward": row["anchor_reward"],
                "status": row["status"],
            }
            for row in rows
        ]
    )


def relation_to_anchor(pair_summary: dict) -> str:
    score = pair_summary["seed_clusters"]["paired_score"]
    if score > 0.5:
        return "ABOVE"
    if score < 0.5:
        return "BELOW"
    return "TIED"


def anchor_pair_is_saturated(pair_summary: dict) -> bool:
    seed_clusters = pair_summary["seed_clusters"]
    return (
        seed_clusters["losses"] == 0
        or seed_clusters["paired_score"] >= 1.0
        or seed_clusters["ci_low"] >= 1.0
    )


def classify_candidate(pair_summaries: dict[str, dict]) -> str:
    if all(anchor_pair_is_saturated(pair_summaries[role]) for role in ANCHOR_ROLES):
        return "SATURATED_NO_RESOLUTION"
    high = relation_to_anchor(pair_summaries["high"])
    middle = relation_to_anchor(pair_summaries["middle"])
    weak = relation_to_anchor(pair_summaries["weak"])
    if high == "ABOVE":
        return "ABOVE_HIGH_ANCHOR"
    if middle == "ABOVE":
        return "BETWEEN_HIGH_AND_MIDDLE_ANCHORS"
    if weak == "ABOVE":
        return "BETWEEN_MIDDLE_AND_WEAK_ANCHORS"
    if weak == "TIED":
        return "AROUND_WEAK_ANCHOR"
    return "BELOW_WEAK_ANCHOR"


def build_bt_ready_records(rows: list[dict]) -> list[dict]:
    records = []
    for row in rows:
        if row["status"] != "DONE":
            continue
        if row["candidate_reward"] == row["anchor_reward"]:
            score = 0.5
        elif row["candidate_reward"] > row["anchor_reward"]:
            score = 1.0
        else:
            score = 0.0
        records.append(
            {
                "player_a": row["candidate"],
                "player_b": row["anchor"],
                "score_a": score,
                "seed": row["seed"],
                "candidate_first": row["candidate_first"],
            }
        )
    return records


def build_summary(
    candidates: list[dict],
    anchors: list[dict],
    seeds: list[int],
    requested_workers: int,
    effective_workers: int,
    rows: list[dict],
) -> dict:
    pair_summaries = {}
    placements = {}
    for candidate in candidates:
        by_role = {}
        for anchor in anchors:
            pair_rows = [
                row
                for row in rows
                if row["candidate"] == candidate["name"]
                and row["anchor_role"] == anchor["role"]
            ]
            summary = _pair_summary(pair_rows)
            by_role[anchor["role"]] = summary
            pair_summaries[f"{candidate['name']}__vs__{anchor['role']}__{anchor['name']}"] = summary
        placements[candidate["name"]] = {
            "placement": classify_candidate(by_role),
            "relations": {
                role: relation_to_anchor(by_role[role])
                for role in ANCHOR_ROLES
            },
            "panel_resolution": (
                "SATURATED_NO_RESOLUTION"
                if all(anchor_pair_is_saturated(by_role[role]) for role in ANCHOR_ROLES)
                else "RESOLVED"
            ),
        }
    return {
        "schema": "oss_anchor_triage_v1",
        "purpose": "cheap incremental locator for newly ingested public code; not an upload gate",
        "seeds": seeds,
        "seats": ["candidate_first", "candidate_second"],
        "requested_workers": requested_workers,
        "effective_workers": effective_workers,
        "workers_note": "workers are candidate-anchor pair concurrency; keep workers <= pair count and start low on Windows",
        "candidates": [
            {
                "name": candidate["name"],
                "path": display_path(candidate["path"]),
                "source_sha256": candidate["source_sha256"],
            }
            for candidate in candidates
        ],
        "anchors": [
            {
                "role": anchor["role"],
                "name": anchor["name"],
                "path": display_path(anchor["path"]),
                "source_sha256": anchor["source_sha256"],
            }
            for anchor in anchors
        ],
        "pairs": pair_summaries,
        "placements": placements,
        "bt_ready_records": build_bt_ready_records(rows),
        "notes": [
            "Search intake must use --search kaggriculture before source ingest.",
            "Candidates with duplicate source bytes are rejected before execution.",
            "Each candidate-anchor pair runs both seats for every seed.",
            "A saturated same-family cluster is retained for diagnosis but not ranked.",
            "Anchor triage decides whether a candidate deserves a wider ladder or closed-loop card; it never authorizes upload.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append", type=parse_named_path)
    parser.add_argument("--candidate-sha256", action="append", type=parse_named_sha256)
    parser.add_argument("--anchor", action="append", type=parse_anchor)
    parser.add_argument("--seeds", type=parse_seed_list)
    parser.add_argument("--out-jsonl", type=Path)
    parser.add_argument("--out-summary", type=Path)
    parser.add_argument(
        "--workers",
        type=worker_count,
        default=1,
        help=(
            "maximum concurrent candidate-anchor pairs; clamped to pair count. "
            "For a 1x3 triage start at 1-2 on Windows."
        ),
    )
    parser.add_argument(
        "--print-search-command",
        action="store_true",
        help="print the required Kaggle public-code search command and exit",
    )
    args = parser.parse_args()

    if args.print_search_command:
        command = build_kaggle_search_command()
        validate_kaggle_search_command(command)
        print(" ".join(command))
        return 0

    required_arguments = {
        "--candidate": args.candidate,
        "--candidate-sha256": args.candidate_sha256,
        "--anchor": args.anchor,
        "--seeds": args.seeds,
        "--out-jsonl": args.out_jsonl,
        "--out-summary": args.out_summary,
    }
    missing = [name for name, value in required_arguments.items() if not value]
    if missing:
        parser.error("missing required arguments: " + ", ".join(missing))

    candidates = [
        {"name": name, "path": resolve_path(path)}
        for name, path in args.candidate
    ]
    anchors = [
        anchor | {"path": resolve_path(anchor["path"])}
        for anchor in args.anchor
    ]
    candidates = validate_candidates(candidates, args.candidate_sha256)
    anchors = validate_anchors(anchors)
    rows, actual_workers = run_anchor_jobs(candidates, anchors, args.seeds, args.workers)

    out_jsonl = args.out_jsonl if args.out_jsonl.is_absolute() else ROOT / args.out_jsonl
    out_summary = args.out_summary if args.out_summary.is_absolute() else ROOT / args.out_summary
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with out_jsonl.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")

    summary = build_summary(
        candidates,
        anchors,
        args.seeds,
        args.workers,
        actual_workers,
        rows,
    )
    out_summary.parent.mkdir(parents=True, exist_ok=True)
    out_summary.write_text(
        json.dumps(summary, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "placements": summary["placements"],
                "games": len(rows),
                "requested_workers": args.workers,
                "effective_workers": actual_workers,
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
