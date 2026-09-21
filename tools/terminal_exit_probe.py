"""Build a self-contained terminal-exit candidate and price it against its own parent.

The candidate has to be a real submission-shaped file: one ``main.py`` that reads its action
tapes from its own folder, no imports of this repository, and the clamp layer inlined. That
is also what a release would ship, so this probe measures the thing that could actually be
uploaded rather than a test-only wrapper.

The control arm is the repository's own entry file, so the only difference between the two
arms is the clamp and the carry-forward of goods that could not be sold.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.winrate_gate import run_file_games  # noqa: E402

ENTRY = ROOT / "main.py"
CLAMP_BLOCK = (ROOT / "tools" / "terminal_exit_clamp.py").read_text(
    encoding="utf-8").split('"""', 2)[2]
CANDIDATE_TAIL = """

_TERMINAL_EXIT_STATE = TerminalExitState()


def agent(observation, configuration=None):
    parent = _parent_agent(observation, configuration)
    return decide(observation, parent, _TERMINAL_EXIT_STATE)
"""


def clamp_block_for_entry():
    """The clamp layer without module preamble that cannot appear mid-file.

    ``from __future__`` must stay at the top of a module and ``copy`` is already imported by
    the production entry, so inlining either verbatim would produce a file Python refuses to
    compile.
    """
    dropped = ("from __future__", "import copy")
    kept = [line for line in CLAMP_BLOCK.splitlines()
            if not line.strip().startswith(dropped)]
    return "\n".join(kept)


def build_candidate(directory):
    """Write a submission-shaped candidate next to a linked copy of the action tapes."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    entry = ENTRY.read_text(encoding="utf-8")
    if entry.count("\ndef agent(observation") != 1:
        raise ValueError("production entry must expose exactly one agent(observation, ...)")
    source = (entry.replace("\ndef agent(observation", "\ndef _parent_agent(observation", 1)
              + "\n\n" + clamp_block_for_entry() + CANDIDATE_TAIL)
    target = directory / "main.py"
    target.write_text(source, encoding="utf-8")
    tapes = directory / "actions.json"
    if not tapes.exists():
        os.link(ROOT / "actions.json", tapes)
    return target


def outcome(candidate_reward, opponent_reward):
    if candidate_reward > opponent_reward:
        return 1.0
    if candidate_reward < opponent_reward:
        return 0.0
    return 0.5


def run_files(examiner, candidate, seeds, seats):
    """Run one arm of the comparison, recording which seat produced each row."""
    rows = []
    for seat in seats:
        for seed, candidate_reward, opponent_reward, status in run_file_games(
                str(examiner), str(candidate), list(seeds), (seat,)):
            rows.append((seed, seat, float(candidate_reward), float(opponent_reward), status))
    return rows


def paired(parent_rows, candidate_rows):
    """Pair the arms on identical seed and seat cells, then cluster by seed."""
    index = {(seed, seat): (reward, opponent, status)
             for seed, seat, reward, opponent, status in candidate_rows}
    clusters = {}
    unusable = 0
    for seed, seat, parent_reward, opponent_reward, status in parent_rows:
        match = index.get((seed, seat))
        if status != "DONE" or match is None or match[2] != "DONE":
            unusable += 1
            continue
        candidate_reward, candidate_opponent, _ = match
        clusters.setdefault(seed, []).append((
            outcome(candidate_reward, candidate_opponent)
            - outcome(parent_reward, opponent_reward),
            (candidate_reward - candidate_opponent) - (parent_reward - opponent_reward)))
    rows = [{"seed": seed,
             "paired_score": sum(cell[0] for cell in cells) / len(cells),
             "margin_delta": round(sum(cell[1] for cell in cells) / len(cells), 2),
             "cells": len(cells)}
            for seed, cells in sorted(clusters.items())]
    return rows, unusable


def wilson_lower(wins, trials, z=1.645):
    if trials == 0:
        return 0.0
    rate = wins / trials
    centre = rate + z * z / (2 * trials)
    spread = z * math.sqrt(rate * (1 - rate) / trials + z * z / (4 * trials * trials))
    return (centre - spread) / (1.0 + z * z / trials)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--examiner", type=Path, required=True)
    parser.add_argument("--band-base", type=int, required=True)
    parser.add_argument("--clusters", type=int, default=8)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    candidate_file = build_candidate(args.out.parent / "candidate")
    seeds = list(range(args.band_base, args.band_base + args.clusters))
    parent_rows = run_files(args.examiner, ENTRY, seeds, (0, 1))
    candidate_rows = run_files(args.examiner, candidate_file, seeds, (0, 1))
    rows, unusable = paired(parent_rows, candidate_rows)
    wins = sum(1 for row in rows if row["paired_score"] > 0.5)
    regressions = sum(1 for row in rows if row["paired_score"] < 0.5)
    report = {
        "kind": "terminal_exit_paired_probe",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/terminal_exit_probe.py --examiner {} --band-base {} "
                  "--clusters {} --out {}".format(args.examiner, args.band_base,
                                                  args.clusters, args.out),
        "parent_entry_sha256": hashlib.sha256(ENTRY.read_bytes()).hexdigest(),
        "candidate_main_sha256": hashlib.sha256(candidate_file.read_bytes()).hexdigest(),
        "examiner_sha256": hashlib.sha256(Path(args.examiner).read_bytes()).hexdigest(),
        "seeds": {"base": args.band_base, "clusters": args.clusters, "seats": [0, 1]},
        "games": {"parent_rows": len(parent_rows), "candidate_rows": len(candidate_rows),
                  "unusable_pairs": unusable},
        "clusters": rows,
        "mean_paired_margin_delta": (
            round(sum(row["margin_delta"] for row in rows) / len(rows), 2) if rows else 0.0),
        "clusters_positive": sum(1 for row in rows if row["margin_delta"] > 0),
        "clusters_evaluated": len(rows),
        "paired_score_wins": wins,
        "paired_score_regressions": regressions,
        "wilson_lower_90_on_wins": round(wilson_lower(wins, len(rows)), 4),
        "reading": "margin deltas are per-seed cash differences between the candidate and its "
                   "own parent on the same seed and seat. A probe this small is a direction "
                   "check, not a promotion gate.",
    }
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    keys = ("mean_paired_margin_delta", "clusters_positive", "clusters_evaluated",
            "paired_score_wins", "paired_score_regressions", "games", "wilson_lower_90_on_wins")
    print(json.dumps({key: report[key] for key in keys}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
