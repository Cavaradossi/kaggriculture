"""Screen isolated public candidate files against frozen file opponents."""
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

from tools.winrate_gate import cvar10, run_file_games, seed_cluster_summary  # noqa: E402


def parse_named_path(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("expected NAME=PATH")
    name, path = value.split("=", 1)
    name = name.strip()
    path = path.strip()
    if not name or not path:
        raise argparse.ArgumentTypeError("expected non-empty NAME=PATH")
    return name, path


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


def resolve_path(path: str) -> Path:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    return candidate


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def verify_candidate_sources(
    candidates: list[tuple[str, Path]],
    declared_hashes: list[tuple[str, str]],
) -> dict[str, str]:
    if not declared_hashes:
        return {}
    expected = dict(declared_hashes)
    candidate_names = {name for name, _path in candidates}
    if set(expected) != candidate_names:
        missing = sorted(candidate_names - set(expected))
        extra = sorted(set(expected) - candidate_names)
        raise ValueError(
            "candidate source hashes must cover exactly the candidates; "
            f"missing={missing}, extra={extra}"
        )
    actual = {}
    for name, path in candidates:
        digest = sha256_file(path)
        actual[name] = digest
        if digest != expected[name]:
            raise ValueError(
                f"candidate {name} source SHA256 mismatch: "
                f"expected {expected[name]}, got {digest}"
            )
    return actual


def _game_outcome(candidate_reward: float, opponent_reward: float) -> str:
    if candidate_reward > opponent_reward:
        return "W"
    if candidate_reward < opponent_reward:
        return "L"
    return "D"


def summarize_games(games: list[dict]) -> dict:
    gate_games = [
        (row["seed"], row["candidate_reward"], row["opponent_reward"], row["status"])
        for row in games
    ]
    clusters = seed_cluster_summary(gate_games)
    rewards = [row["candidate_reward"] for row in games]
    margins = [row["candidate_reward"] - row["opponent_reward"] for row in games]
    outcomes = [_game_outcome(row["candidate_reward"], row["opponent_reward"]) for row in games]
    return {
        "games": len(games),
        "game_wdl": {
            "W": outcomes.count("W"),
            "D": outcomes.count("D"),
            "L": outcomes.count("L"),
        },
        "seed_clusters": {
            key: clusters[key]
            for key in ("n", "wins", "draws", "losses", "paired_score", "ci_low", "ci_high")
        },
        "mean_reward": sum(rewards) / len(rewards) if rewards else 0.0,
        "min_reward": min(rewards) if rewards else 0.0,
        "cvar10_reward": cvar10(rewards),
        "mean_margin": sum(margins) / len(margins) if margins else 0.0,
        "crashes": sum(1 for row in games if row["status"] != "DONE"),
    }


def _opponent_panel_is_saturated(pair_summary: dict) -> bool:
    """Return whether this opponent supplies no losing observation."""
    seed_clusters = pair_summary["seed_clusters"]
    return (
        seed_clusters["losses"] == 0
        or seed_clusters["paired_score"] >= 1.0
        or seed_clusters["ci_low"] >= 1.0
    )


def classify_panel_resolution(
    pair_summaries: dict[str, dict],
    opponent_names: list[str],
) -> str:
    """Classify whether every opponent can still distinguish a candidate."""
    if opponent_names and all(
        _opponent_panel_is_saturated(pair_summaries[name])
        for name in opponent_names
    ):
        return "SATURATED_NO_RESOLUTION"
    return "RESOLVED"


def worker_count(value: str) -> int:
    try:
        count = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("workers must be a positive integer") from exc
    if count < 1:
        raise argparse.ArgumentTypeError("workers must be a positive integer")
    return count


def _run_pair(job: tuple) -> list[dict]:
    (
        candidate_name,
        candidate_path,
        candidate_sha256,
        opponent_name,
        opponent_path,
        seeds,
    ) = job
    raw_games = run_file_games(
        str(opponent_path),
        str(candidate_path),
        seeds,
        [True, False],
    )
    rows = []
    for index, (seed, candidate_reward, opponent_reward, status) in enumerate(raw_games):
        candidate_value = float(candidate_reward or 0.0)
        opponent_value = float(opponent_reward or 0.0)
        rows.append({
            "candidate": candidate_name,
            "candidate_path": display_path(candidate_path),
            "candidate_sha256": candidate_sha256,
            "opponent": opponent_name,
            "opponent_path": display_path(opponent_path),
            "seed": seed,
            "candidate_first": index % 2 == 0,
            "candidate_reward": candidate_value,
            "opponent_reward": opponent_value,
            "status": status,
            "outcome": _game_outcome(candidate_value, opponent_value),
        })
    return rows


def run_pair_jobs(
    candidates: list[tuple[str, Path]],
    opponents: list[tuple[str, Path]],
    seeds: list[int],
    candidate_hashes: dict[str, str],
    workers: int,
) -> list[dict]:
    jobs = [
        (
            candidate_name,
            candidate_path,
            candidate_hashes.get(candidate_name),
            opponent_name,
            opponent_path,
            seeds,
        )
        for candidate_name, candidate_path in candidates
        for opponent_name, opponent_path in opponents
    ]
    if workers <= 1:
        grouped_rows = [_run_pair(job) for job in jobs]
    else:
        with concurrent.futures.ProcessPoolExecutor(
            max_workers=min(workers, len(jobs))
        ) as executor:
            grouped_rows = list(executor.map(_run_pair, jobs))
    return [row for rows in grouped_rows for row in rows]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", action="append", type=parse_named_path, required=True)
    parser.add_argument("--candidate-sha256", action="append", type=parse_named_sha256)
    parser.add_argument("--opponent", action="append", type=parse_named_path, required=True)
    parser.add_argument("--seeds", required=True)
    parser.add_argument("--out-jsonl", type=Path, required=True)
    parser.add_argument("--out-summary", type=Path, required=True)
    parser.add_argument(
        "--workers",
        type=worker_count,
        default=1,
        help="parallel candidate/opponent pairs; 1 preserves serial execution",
    )
    args = parser.parse_args()

    seeds = [int(item) for item in args.seeds.split(",") if item]
    candidates = [(name, resolve_path(path)) for name, path in args.candidate]
    opponents = [(name, resolve_path(path)) for name, path in args.opponent]
    candidate_hashes = verify_candidate_sources(candidates, args.candidate_sha256 or [])

    for label, items in (("candidate", candidates), ("opponent", opponents)):
        for name, path in items:
            if not path.is_file():
                raise FileNotFoundError(f"{label} {name}: {path}")

    args.out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    rows = run_pair_jobs(candidates, opponents, seeds, candidate_hashes, args.workers)
    with args.out_jsonl.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")

    by_pair: dict[str, dict] = {}
    by_candidate: dict[str, list[dict]] = {}
    for candidate_name, _candidate_path in candidates:
        candidate_rows = [row for row in rows if row["candidate"] == candidate_name]
        by_candidate[candidate_name] = candidate_rows
        for opponent_name, _opponent_path in opponents:
            pair_rows = [
                row for row in candidate_rows
                if row["opponent"] == opponent_name
            ]
            by_pair[f"{candidate_name}__vs__{opponent_name}"] = summarize_games(pair_rows)

    candidate_summary = {
        name: summarize_games(candidate_rows)
        for name, candidate_rows in by_candidate.items()
    }
    panel_resolution = {
        candidate_name: classify_panel_resolution(
            {
                opponent_name: by_pair[f"{candidate_name}__vs__{opponent_name}"]
                for opponent_name, _opponent_path in opponents
            },
            [opponent_name for opponent_name, _opponent_path in opponents],
        )
        for candidate_name, _candidate_path in candidates
    }
    ranking = []
    if "SATURATED_NO_RESOLUTION" not in panel_resolution.values():
        ranking = sorted(
            candidate_summary,
            key=lambda name: (
                candidate_summary[name]["seed_clusters"]["paired_score"],
                candidate_summary[name]["mean_margin"],
                candidate_summary[name]["cvar10_reward"],
            ),
            reverse=True,
        )
    summary = {
        "schema": "public_candidate_screen_v1",
        "seeds": seeds,
        "seats": ["candidate_first", "candidate_second"],
        "candidates": [name for name, _path in candidates],
        "candidate_sha256": candidate_hashes,
        "opponents": [name for name, _path in opponents],
        "workers": args.workers,
        "pairs": by_pair,
        "candidates_summary": candidate_summary,
        "panel_resolution": panel_resolution,
        "ranking": ranking,
        "notes": [
            "This is a train screen, not an upload gate.",
            "Wilson n is the number of seed clusters per candidate/opponent.",
            "Public notebook author scores are not used.",
            "A candidate with no losing observation against every opponent is "
            "SATURATED_NO_RESOLUTION; the panel cannot rank or accept it.",
        ],
    }
    args.out_summary.parent.mkdir(parents=True, exist_ok=True)
    args.out_summary.write_text(json.dumps(summary, indent=2, sort_keys=True), encoding="utf-8")
    print(
        json.dumps(
            {
                "ranking": ranking,
                "panel_resolution": panel_resolution,
                "games": len(rows),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
