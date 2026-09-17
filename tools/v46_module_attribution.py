#!/usr/bin/env python3
"""Build and run CARD-V46-MODULE-ATTRIBUTION variants."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.public_candidate_screen import (  # noqa: E402
    paired_shifts_vs_control,
    run_pair_jobs,
    summarize_games,
)

PREREG = ROOT / "src/agent/experiments/prereg/v46_module_attribution.json"
OUT_DIR = ROOT / "src/agent/experiments/results/v46_module_attribution"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_prereg() -> dict:
    return json.loads(PREREG.read_text(encoding="utf-8"))


def write_variant(path: Path, source: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    compile(source, str(path), "exec")
    path.write_text(source, encoding="utf-8", newline="\n")
    return sha256_file(path)


def replace_once(source: str, old: str, new: str) -> str:
    count = source.count(old)
    if count != 1:
        raise ValueError(f"expected exactly one occurrence of {old!r}, found {count}")
    return source.replace(old, new, 1)


def build_variants(prereg: dict) -> dict:
    v46_path = ROOT / prereg["controls"]["v46_full"]["path"]
    pipe7_path = ROOT / prereg["controls"]["pipe7_repaired"]["path"]
    if sha256_file(v46_path) != prereg["controls"]["v46_full"]["source_sha256"]:
        raise ValueError("v46 source hash mismatch")
    source = v46_path.read_text(encoding="utf-8")
    generated = OUT_DIR / "generated_candidates"
    variants = {
        "v46_full": source,
        "v46_no_open": replace_once(source, "_ADV_PARENT=agent", "_ADV_PARENT=_OPEN_PARENT"),
        "v46_no_race": replace_once(source, "_OPEN_PARENT=agent", "_OPEN_PARENT=_RACE_PARENT"),
        "v46_no_advance": replace_once(
            replace_once(source, "_ADV_FROM=144", "_ADV_FROM=9999"),
            "_ADV_FRONT=True",
            "_ADV_FRONT=False",
        ),
    }
    built = {}
    for name, variant_source in variants.items():
        path = generated / f"{name}.py"
        built[name] = {"path": str(path.relative_to(ROOT)), "sha256": write_variant(path, variant_source)}
    built["pipe7"] = {"path": str(pipe7_path), "sha256": sha256_file(pipe7_path)}
    inventory = {
        "schema_version": 1,
        "kind": "v46_module_attribution_variant_inventory",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/v46_module_attribution.py build",
        "variants": built,
        "patches": {
            "v46_no_open": "_ADV_PARENT=agent -> _ADV_PARENT=_OPEN_PARENT",
            "v46_no_race": "_OPEN_PARENT=agent -> _OPEN_PARENT=_RACE_PARENT",
            "v46_no_advance": "_ADV_FROM=144 -> _ADV_FROM=9999; _ADV_FRONT=True -> _ADV_FRONT=False"
        }
    }
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "variant_inventory.json").write_text(json.dumps(inventory, indent=2) + "\n", encoding="utf-8")
    return inventory


def run(prereg: dict, workers: int) -> dict:
    inventory = build_variants(prereg)
    seeds = prereg["data"]["diagnostic_seeds"]
    candidates = [
        (name, ROOT / spec["path"])
        for name, spec in inventory["variants"].items()
    ]
    opponents = [
        (name, ROOT / spec["path"])
        for name, spec in prereg["data"]["opponents"].items()
    ]
    rows = run_pair_jobs(
        candidates,
        opponents,
        seeds,
        {name: spec["sha256"] for name, spec in inventory["variants"].items()},
        workers,
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with (OUT_DIR / "rows.jsonl").open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")
    candidate_names = [name for name, _ in candidates]
    opponent_names = [name for name, _ in opponents]
    by_candidate = {
        name: [row for row in rows if row["candidate"] == name]
        for name in candidate_names
    }
    by_pair = {
        f"{candidate}__vs__{opponent}": summarize_games(
            [row for row in by_candidate[candidate] if row["opponent"] == opponent]
        )
        for candidate in candidate_names
        for opponent in opponent_names
    }
    summary = {
        "schema_version": 1,
        "kind": "v46_module_attribution_summary",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": f"python tools/v46_module_attribution.py run --workers {workers}",
        "seeds": seeds,
        "candidates": candidate_names,
        "opponents": opponent_names,
        "variant_inventory": "src/agent/experiments/results/v46_module_attribution/variant_inventory.json",
        "rows": "src/agent/experiments/results/v46_module_attribution/rows.jsonl",
        "pairs": by_pair,
        "candidate_summary": {name: summarize_games(rows) for name, rows in by_candidate.items()},
        "paired_shifts_vs_v46_full": paired_shifts_vs_control(rows, candidate_names, opponent_names),
        "interpretation_boundary": "Diagnostic module attribution only; no upload, promotion, or package ranking conclusion."
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("build", "run"))
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    prereg = read_prereg()
    if args.command == "build":
        document = build_variants(prereg)
    else:
        document = run(prereg, args.workers)
    print(json.dumps({"kind": document["kind"], "candidates": list(document.get("variants", document).keys())}, indent=2))


if __name__ == "__main__":
    main()
