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


def _outcome_score(outcome: str) -> float:
    return {"W": 1.0, "D": 0.5, "L": 0.0}[outcome]


def _sign_test_two_sided(improved: int, regressed: int) -> float | None:
    trials = improved + regressed
    if trials == 0:
        return None
    tail = min(improved, regressed)
    probability = 2.0 * sum(math.comb(trials, i) for i in range(tail + 1)) / (2 ** trials)
    return min(1.0, probability)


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


def _seed_label(seed: tuple) -> str:
    return f"{seed[0]}:{seed[1]}"


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2


def summarize_paired_shift(control_rows: list[dict], candidate_rows: list[dict]) -> dict:
    """Compare two candidates on the same opponent/seed/seat cells.

    Two units are reported because they answer different questions. A *cell* is
    one aligned observation (opponent, seed, seat); a *seed cluster* is the unit
    this repository scores with. Cells inside one seed are not independent, so
    the sign test runs on seed clusters while cell counts stay as diagnostics.

    The effect size is reported as a win-margin delta. Our own reward delta is
    kept as well but must not be read as the shift size: the opponent's cash
    moves too, so the own-reward delta overstates it.
    """
    control_by_cell = {
        (row["opponent"], row["seed"], row["candidate_first"]): row
        for row in control_rows
    }
    candidate_by_cell = {
        (row["opponent"], row["seed"], row["candidate_first"]): row
        for row in candidate_rows
    }
    cells = sorted(set(control_by_cell) & set(candidate_by_cell))
    outcome_shifts = {f"{left}->{right}": 0 for left in "WDL" for right in "WDL"}
    outcome_better = outcome_same = outcome_worse = 0
    reward_better = reward_same = reward_worse = 0
    reward_delta_sum = 0.0
    changed_cells = []
    seed_control: dict[tuple, list[float]] = {}
    seed_candidate: dict[tuple, list[float]] = {}
    seed_margin_delta: dict[tuple, float] = {}
    seed_own_delta: dict[tuple, float] = {}
    seed_cells: dict[tuple, int] = {}
    for cell in cells:
        control = control_by_cell[cell]
        candidate = candidate_by_cell[cell]
        control_outcome = control["outcome"]
        candidate_outcome = candidate["outcome"]
        outcome_shifts[f"{control_outcome}->{candidate_outcome}"] += 1
        outcome_delta = _outcome_score(candidate_outcome) - _outcome_score(control_outcome)
        if outcome_delta > 0:
            outcome_better += 1
        elif outcome_delta < 0:
            outcome_worse += 1
        else:
            outcome_same += 1

        reward_delta = candidate["candidate_reward"] - control["candidate_reward"]
        reward_delta_sum += reward_delta
        if reward_delta > 0:
            reward_better += 1
        elif reward_delta < 0:
            reward_worse += 1
        else:
            reward_same += 1
        margin_delta = (
            candidate["candidate_reward"] - candidate["opponent_reward"]
            - (control["candidate_reward"] - control["opponent_reward"])
        )
        if outcome_delta or reward_delta:
            opponent, seed, candidate_first = cell
            changed_cells.append({
                "opponent": opponent,
                "seed": seed,
                "candidate_first": candidate_first,
                "control_outcome": control_outcome,
                "candidate_outcome": candidate_outcome,
                "control_reward": control["candidate_reward"],
                "candidate_reward": candidate["candidate_reward"],
                "reward_delta": reward_delta,
                "margin_delta": margin_delta,
            })

        seed = (cell[0], cell[1])
        seed_control.setdefault(seed, []).append(_outcome_score(control_outcome))
        seed_candidate.setdefault(seed, []).append(_outcome_score(candidate_outcome))
        seed_margin_delta[seed] = seed_margin_delta.get(seed, 0.0) + margin_delta
        seed_own_delta[seed] = seed_own_delta.get(seed, 0.0) + reward_delta
        seed_cells[seed] = seed_cells.get(seed, 0) + 1

    seed_improved = seed_same = seed_regressed = 0
    for seed, control_scores in seed_control.items():
        candidate_scores = seed_candidate[seed]
        control_mean = sum(control_scores) / len(control_scores)
        candidate_mean = sum(candidate_scores) / len(candidate_scores)
        if candidate_mean > control_mean:
            seed_improved += 1
        elif candidate_mean < control_mean:
            seed_regressed += 1
        else:
            seed_same += 1
    ordered_seeds = sorted(seed_control)
    margin_deltas = [
        seed_margin_delta[seed] / seed_cells[seed] for seed in ordered_seeds
    ]
    return {
        "cells": len(cells),
        "seeds": len(ordered_seeds),
        "outcome_better": outcome_better,
        "outcome_same": outcome_same,
        "outcome_worse": outcome_worse,
        "outcome_shifts": {
            key: value for key, value in outcome_shifts.items() if value
        },
        # Seed-cluster view: this is the unit the repository scores with, so the
        # sign test and the non-regression flag are decided here.
        "seed_outcome_better": seed_improved,
        "seed_outcome_same": seed_same,
        "seed_outcome_worse": seed_regressed,
        "strictly_non_regressing_outcome": seed_improved > 0 and seed_regressed == 0,
        "sign_test_two_sided_p": _sign_test_two_sided(seed_improved, seed_regressed),
        "cell_sign_test_two_sided_p": _sign_test_two_sided(outcome_better, outcome_worse),
        "reward_better": reward_better,
        "reward_same": reward_same,
        "reward_worse": reward_worse,
        "reward_identical": reward_better == 0 and reward_worse == 0,
        "mean_reward_delta": reward_delta_sum / len(cells) if cells else 0.0,
        # Effect sizes are per game (the mean over the seed's cells) so they are
        # comparable with `mean_margin`; the raw per-seed sums stay under an
        # explicit `..._sum_...` name, because summing the two seats doubles the
        # number and previously made the unit ambiguous.
        "margin_delta_per_seed": {
            _seed_label(seed): seed_margin_delta[seed] / seed_cells[seed]
            for seed in ordered_seeds
        },
        "margin_delta_sum_by_seed": {
            _seed_label(seed): seed_margin_delta[seed] for seed in ordered_seeds
        },
        "mean_margin_delta_per_seed": (
            sum(margin_deltas) / len(margin_deltas) if margin_deltas else 0.0
        ),
        "median_abs_margin_delta_per_seed": _median([abs(value) for value in margin_deltas]),
        "own_reward_delta_per_seed": {
            _seed_label(seed): seed_own_delta[seed] / seed_cells[seed]
            for seed in ordered_seeds
        },
        "own_reward_delta_sum_by_seed": {
            _seed_label(seed): seed_own_delta[seed] for seed in ordered_seeds
        },
        "changed_cells": changed_cells,
    }


def paired_shifts_vs_control(
    rows: list[dict],
    candidate_names: list[str],
    opponent_names: list[str],
) -> dict:
    """Report aligned-cell shifts even when the panel cannot rank candidates."""
    if not candidate_names:
        return {}
    control_name = candidate_names[0]
    control_rows = [row for row in rows if row["candidate"] == control_name]
    shifts = {
        "control": control_name,
        "note": (
            "Paired shifts compare aligned opponent/seed/seat cells against the "
            "first candidate. They are diagnostic signals, not acceptance or "
            "promotion conclusions."
        ),
        "candidates": {},
    }
    for candidate_name in candidate_names[1:]:
        candidate_rows = [row for row in rows if row["candidate"] == candidate_name]
        by_opponent = {
            opponent_name: summarize_paired_shift(
                [row for row in control_rows if row["opponent"] == opponent_name],
                [row for row in candidate_rows if row["opponent"] == opponent_name],
            )
            for opponent_name in opponent_names
        }
        shifts["candidates"][candidate_name] = {
            "overall": summarize_paired_shift(control_rows, candidate_rows),
            "by_opponent": by_opponent,
        }
    return shifts


def _opponent_panel_is_saturated(pair_summary: dict) -> bool:
    """Return whether this opponent supplied no losing *game* for the candidate.

    The decision keys on game losses, not on seed-cluster losses. They are not
    the same thing: one win and one loss on the same seed cluster to a draw, so a
    cluster-loss test marked the panel saturated even though losses had been
    observed — and observed losses are exactly what lets a panel still rank or
    reject a candidate. Cluster fields (`paired_score`, `ci_low`) stay in the
    summary for reporting; `paired_score == 1.0` and `ci_low == 1.0` both imply
    zero game losses, so the game-loss test subsumes them.
    """
    return pair_summary["game_wdl"]["L"] == 0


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
        "schema": "public_candidate_screen_v2",
        "seeds": seeds,
        "seats": ["candidate_first", "candidate_second"],
        "candidates": [name for name, _path in candidates],
        "candidate_sha256": candidate_hashes,
        "opponents": [name for name, _path in opponents],
        "workers": args.workers,
        "pairs": by_pair,
        "candidates_summary": candidate_summary,
        "panel_resolution": panel_resolution,
        "paired_shifts_vs_first_candidate": paired_shifts_vs_control(
            rows,
            [name for name, _path in candidates],
            [name for name, _path in opponents],
        ),
        "ranking": ranking,
        "notes": [
            "This is a train screen, not an upload gate.",
            "Wilson n is the number of seed clusters per candidate/opponent.",
            "Public notebook author scores are not used.",
            "An opponent panel is SATURATED_NO_RESOLUTION when the candidate "
            "recorded no losing game against it; the panel then cannot rank or "
            "accept. The test keys on game losses, not seed-cluster losses.",
            "PAIRED_SHIFT diagnostics remain reportable under saturation when "
            "aligned cells move in one direction.",
            "Paired-shift statistics use seed clusters as the independent unit "
            "(`sign_test_two_sided_p`); the cell-level view is kept separately "
            "as `cell_sign_test_two_sided_p`. Effect sizes are per game: the "
            "win-margin delta averaged over the seed's cells "
            "(`margin_delta_per_seed`, `mean_margin_delta_per_seed`); per-seed "
            "sums are `margin_delta_sum_by_seed` / `own_reward_delta_sum_by_seed`. "
            "Our own reward delta overstates the shift, so it must not be quoted "
            "as the effect size.",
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
