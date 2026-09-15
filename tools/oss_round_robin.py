"""Run a source-locked round robin over isolated public agent files.

The tool measures local relative strength only. It is not an upload gate.
Each unordered pair is played in both seats for every seed. Wilson n is the
number of pair/seed clusters, not the number of mirrored games.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.public_candidate_screen import (  # noqa: E402
    cvar10,
    display_path,
    summarize_games,
    worker_count,
)
from tools.winrate_gate import seed_cluster_summary  # noqa: E402
from tools.winrate_gate import run_file_games  # noqa: E402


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


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


def _require_digest(value: object, label: str) -> str:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError(f"{label} must be a 64-character SHA256")
    try:
        int(value, 16)
    except ValueError as exc:
        raise ValueError(f"{label} must be hexadecimal") from exc
    return value.lower()


def load_candidate_manifest(path: Path) -> list[dict]:
    """Load and validate the source-locked eligible candidate list."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        entries = payload.get("candidates")
        if entries is None:
            source_manifest = payload.get("source_manifest")
            entries = (
                source_manifest.get("candidate_files")
                if isinstance(source_manifest, dict)
                else None
            )
    else:
        entries = None
    if not isinstance(entries, list) or len(entries) < 2:
        raise ValueError("manifest must contain at least two candidates")

    candidates = []
    names = set()
    source_hashes = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("each candidate must be an object")
        name = entry.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("candidate name must be non-empty")
        name = name.strip()
        if name in names:
            raise ValueError(f"duplicate candidate name: {name}")
        names.add(name)
        if entry.get("eligible", True) is not True:
            raise ValueError(f"ineligible candidate listed for the ladder: {name}")
        source_path = resolve_path(str(entry.get("path", "")))
        if not source_path.is_file():
            raise FileNotFoundError(f"{name}: {source_path}")
        source_sha256 = _require_digest(
            entry.get("source_sha256"), f"{name}.source_sha256"
        )
        actual_sha256 = sha256_file(source_path)
        if actual_sha256 != source_sha256:
            raise ValueError(
                f"{name} source SHA256 mismatch: "
                f"expected {source_sha256}, got {actual_sha256}"
            )
        if actual_sha256 in source_hashes:
            raise ValueError(f"duplicate source bytes are not eligible: {name}")
        source_hashes.add(actual_sha256)
        candidates.append(
            {
                "name": name,
                "path": source_path,
                "source_sha256": actual_sha256,
                "capture_ref": entry.get("capture_ref"),
                "family_id": entry.get("family_id"),
                "behavior_digest": entry.get("behavior_digest"),
                "notes": entry.get("notes"),
            }
        )
    return candidates


def pair_jobs(candidates: list[dict]) -> list[tuple[dict, dict]]:
    """Return unordered pairs in manifest order; self-play is impossible."""
    return [
        (candidates[left], candidates[right])
        for left in range(len(candidates))
        for right in range(left + 1, len(candidates))
    ]


def effective_worker_count(requested: int, pair_count: int) -> int:
    if pair_count < 1:
        raise ValueError("at least one candidate pair is required")
    return min(requested, pair_count)


def _outcome(left_reward: float, right_reward: float) -> str:
    if left_reward > right_reward:
        return "W"
    if left_reward < right_reward:
        return "L"
    return "D"


def _run_pair(job: tuple[dict, dict, list[int]]) -> list[dict]:
    left, right, seeds = job
    raw_games = run_file_games(
        str(right["path"]),
        str(left["path"]),
        seeds,
        [True, False],
    )
    rows = []
    for index, (seed, left_reward, right_reward, status) in enumerate(raw_games):
        left_value = float(left_reward or 0.0)
        right_value = float(right_reward or 0.0)
        rows.append(
            {
                "left": left["name"],
                "right": right["name"],
                "left_path": display_path(left["path"]),
                "right_path": display_path(right["path"]),
                "left_source_sha256": left["source_sha256"],
                "right_source_sha256": right["source_sha256"],
                "seed": seed,
                "left_first": index % 2 == 0,
                "left_reward": left_value,
                "right_reward": right_value,
                "status": status,
                "outcome": _outcome(left_value, right_value),
            }
        )
    return rows


def run_pair_jobs(
    candidates: list[dict], seeds: list[int], workers: int
) -> tuple[list[dict], int]:
    pairs = pair_jobs(candidates)
    actual_workers = effective_worker_count(workers, len(pairs))
    jobs = [(left, right, seeds) for left, right in pairs]
    if actual_workers == 1:
        grouped_rows = [_run_pair(job) for job in jobs]
    else:
        with concurrent.futures.ProcessPoolExecutor(
            max_workers=actual_workers
        ) as executor:
            grouped_rows = list(executor.map(_run_pair, jobs))
    return [row for rows in grouped_rows for row in rows], actual_workers


def _left_summary(rows: list[dict]) -> dict:
    return summarize_games(
        [
            {
                "seed": row["seed"],
                "candidate_reward": row["left_reward"],
                "opponent_reward": row["right_reward"],
                "status": row["status"],
            }
            for row in rows
        ]
    )


def _candidate_rows(
    candidate: dict, rows: list[dict], side: str
) -> list[dict]:
    result = []
    for row in rows:
        if row[side] != candidate["name"]:
            continue
        other_side = "right" if side == "left" else "left"
        result.append(
            {
                "seed": f"{row[other_side]}::{row['seed']}",
                "candidate_reward": row[f"{side}_reward"],
                "opponent_reward": row[f"{other_side}_reward"],
                "status": row["status"],
            }
        )
    return result


def build_summary(
    manifest_path: Path,
    manifest: dict,
    candidates: list[dict],
    seeds: list[int],
    requested_workers: int,
    actual_workers: int,
    rows: list[dict],
) -> dict:
    pair_summaries = {}
    for left, right in pair_jobs(candidates):
        pair_rows = [
            row
            for row in rows
            if row["left"] == left["name"] and row["right"] == right["name"]
        ]
        pair_summaries[f"{left['name']}__vs__{right['name']}"] = _left_summary(
            pair_rows
        )

    candidate_summaries = {}
    for candidate in candidates:
        left_rows = _candidate_rows(candidate, rows, "left")
        right_rows = _candidate_rows(candidate, rows, "right")
        all_rows = left_rows + right_rows
        summary = summarize_games(all_rows)
        summary["pair_count"] = sum(
            1
            for left, right in pair_jobs(candidates)
            if candidate["name"] in (left["name"], right["name"])
        )
        candidate_summaries[candidate["name"]] = summary

    ranking = sorted(
        candidate_summaries,
        key=lambda name: (
            candidate_summaries[name]["seed_clusters"]["paired_score"],
            candidate_summaries[name]["mean_margin"],
            candidate_summaries[name]["cvar10_reward"],
            -candidate_summaries[name]["crashes"],
        ),
        reverse=True,
    )
    candidate_metadata = []
    for candidate in candidates:
        candidate_metadata.append(
            {
                key: value
                for key, value in candidate.items()
                if key != "path"
            }
            | {"path": display_path(candidate["path"])}
        )
    return {
        "schema": "oss_round_robin_v1",
        "manifest": display_path(manifest_path),
        "manifest_metadata": {
            key: value for key, value in manifest.items() if key != "candidates"
        },
        "seeds": seeds,
        "seats": ["left_first", "right_first"],
        "candidates": candidate_metadata,
        "pair_count": len(pair_jobs(candidates)),
        "requested_workers": requested_workers,
        "effective_workers": actual_workers,
        "pairs": pair_summaries,
        "candidates_summary": candidate_summaries,
        "ranking": ranking,
        "notes": [
            "This ladder reports local relative order only; it is not an upload gate.",
            "Each unordered pair uses both seats for every seed.",
            "Wilson n is the number of candidate/opponent/seed clusters.",
            "Candidates with the same source bytes are rejected before execution.",
            "A future incremental screen may use the current top candidate for "
            "triage, but that assumption must be measured before becoming policy.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--seeds", type=parse_seed_list, required=True)
    parser.add_argument("--out-jsonl", type=Path, required=True)
    parser.add_argument("--out-summary", type=Path, required=True)
    parser.add_argument(
        "--workers",
        type=worker_count,
        default=1,
        help=(
            "maximum concurrent candidate pairs; clamped to pair count. "
            "Each pair worker owns two isolated agent children; on Windows "
            "start at 2 and raise only after a memory probe."
        ),
    )
    args = parser.parse_args()

    manifest_path = args.manifest
    if not manifest_path.is_absolute():
        manifest_path = ROOT / manifest_path
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    candidates = load_candidate_manifest(manifest_path)
    rows, actual_workers = run_pair_jobs(candidates, args.seeds, args.workers)

    args.out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    with args.out_jsonl.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")

    summary = build_summary(
        manifest_path,
        manifest,
        candidates,
        args.seeds,
        args.workers,
        actual_workers,
        rows,
    )
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)
    args.out_summary.write_text(
        json.dumps(summary, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "ranking": summary["ranking"],
                "pair_count": summary["pair_count"],
                "games": len(rows),
                "requested_workers": args.workers,
                "effective_workers": actual_workers,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
