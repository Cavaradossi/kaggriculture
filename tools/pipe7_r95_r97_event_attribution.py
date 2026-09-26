#!/usr/bin/env python3
"""Trace the already-seen Pipe7 R95-to-R97 event relationship without rewards."""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import sys
import time
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kaggle_environments import make
from tools import pipe7_joint_terminal_assignment as common
from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent
from tools.pinned_source_identity import match_raw_pin

PARENT_LINE = "        result=_r95_replenish(observation,result)"
ABLATION_LINE = "        result=result  # SELF-DEVELOPED PIPE7 R95 ABLATION"
ATTRIBUTION_LINE = "        result=_join_hypothetical_r95(observation,result)"
MARKER = "# SELF-DEVELOPED PIPE7 R95-R97 EVENT ATTRIBUTION"


def _source_identity(path: Path) -> dict:
    return {
        "raw_sha256": common.file_sha256(path),
        "canonical_sha256": common.sha256_bytes(common.canonical_bytes(path)),
    }


def check_registered_identity(label: str, registered: dict, root: Path) -> str:
    """Bind a control to its registration, and say which byte form carries the registered raw hash.

    The canonical hash is the one that must match: it is line-ending independent, and it is what the
    transform checks below compare against, so nothing runs that was not registered. The raw hash was
    recorded from a working copy, and on this repository Git may hand a checked-out text file back with
    CRLF while the commit stores LF, so the raw pin is accepted from the working copy, from the
    committed bytes, or from their CRLF image -- and refused against anything else.
    """
    relative = registered["source"]
    path = root / relative
    here = _source_identity(path)
    if here["canonical_sha256"] != registered["canonical_sha256"]:
        raise ValueError(f"{label} canonical identity mismatch: {here['canonical_sha256']} "
                         f"!= registered {registered['canonical_sha256']}")
    return match_raw_pin(relative, registered["raw_sha256"], worktree_path=path)


def build_sources(prereg: dict, parent_output: Path, ablation_output: Path) -> dict:
    parent = ROOT / prereg["controls"]["pipe7_parent"]["source"]
    ablation = ROOT / prereg["controls"]["r95_ablation"]["source"]
    parent_form = check_registered_identity("pipe7_parent", prereg["controls"]["pipe7_parent"], ROOT)
    ablation_form = check_registered_identity("r95_ablation", prereg["controls"]["r95_ablation"], ROOT)
    parent_identity = _source_identity(parent)
    ablation_identity = _source_identity(ablation)
    print(f"registered controls verified: parent via {parent_form}, ablation via {ablation_form}")

    parent_bytes = common.canonical_bytes(parent)
    parent_source = parent_bytes.decode("utf-8")
    if parent_source.count(PARENT_LINE) != 1:
        raise ValueError("parent R95 call identity is not unique")
    expected_ablation = parent_source.replace(PARENT_LINE, ABLATION_LINE).encode("utf-8")
    if common.sha256_bytes(expected_ablation) != ablation_identity["canonical_sha256"]:
        raise ValueError("frozen ablation is not the exact registered transform")

    parent_output.parent.mkdir(parents=True, exist_ok=True)
    ablation_output.parent.mkdir(parents=True, exist_ok=True)
    parent_instrumented = parent_bytes + b"\n" + _suffix("parent").lstrip().encode("utf-8")
    ablation_prefix = parent_source.replace(PARENT_LINE, ATTRIBUTION_LINE).encode("utf-8")
    ablation_instrumented = ablation_prefix + b"\n" + _suffix("ablation").lstrip().encode("utf-8")
    parent_output.write_bytes(parent_instrumented)
    ablation_output.write_bytes(ablation_instrumented)
    compile(parent_output.read_text(encoding="utf-8"), str(parent_output), "exec")
    compile(ablation_output.read_text(encoding="utf-8"), str(ablation_output), "exec")
    return {
        "parent": {"path": str(parent_output), **_source_identity(parent_output)},
        "ablation": {"path": str(ablation_output), **_source_identity(ablation_output)},
        "frozen_parent": parent_identity,
        "frozen_ablation": ablation_identity,
    }


class IdentityShadow:
    def __init__(self, instrumented, frozen):
        self.instrumented = instrumented
        self.frozen = frozen
        self.difference_steps = []
        self.failure = None
        self.step = 0

    def __call__(self, observation, configuration):
        try:
            action = self.instrumented(observation, configuration)
            frozen_action = self.frozen(observation, configuration)
            if action != frozen_action:
                self.difference_steps.append(self.step)
        except BaseException as exc:
            self.failure = repr(exc)
            action = {"farmer": ["PASS"], "hands": [], "market": []}
        self.step += 1
        return action


def _run_batch(job: dict) -> list[dict]:
    rows = []
    with IsolatedFileAgent(job["instrumented"], startup_timeout=120, action_timeout=120,
                           reload_on_reset=True) as instrumented, \
            IsolatedFileAgent(job["frozen"], startup_timeout=120, action_timeout=120,
                              reload_on_reset=True) as frozen, \
            IsolatedFileAgent(job["opponent_path"], startup_timeout=120, action_timeout=120,
                              reload_on_reset=True) as opponent:
        for block, seeds in job["blocks"].items():
            for seed in seeds:
                for first in (True, False):
                    instrumented.reset(); frozen.reset(); opponent.reset()
                    shadow = IdentityShadow(instrumented, frozen)
                    observed_opponent = ObservedAgent(opponent)
                    agents = [shadow, observed_opponent] if first else [observed_opponent, shadow]
                    env = make("kaggriculture", configuration={"seed": seed})
                    env.run(agents)
                    telemetry = instrumented.telemetry()
                    rows.append({
                        "lineage": job["lineage"], "block": block,
                        "opponent": job["opponent"], "seed": seed,
                        "seat": 0 if first else 1,
                        "status": [str(value.status) for value in env.state],
                        "failure": shadow.failure or observed_opponent.failure,
                        "identity_difference_steps": shadow.difference_steps,
                        "base_errors": int(telemetry.get("join_base_errors", 0)),
                        "attribution_errors": int(telemetry.get("join_errors", 0)),
                        "r95_events": telemetry.get("join_r95_events", []),
                        "r97_events": telemetry.get("join_r97_events", []),
                    })
    return rows


def summarize(rows: list[dict]) -> tuple[dict, list[dict]]:
    by_key = {}
    for row in rows:
        key = (row["block"], row["opponent"], row["seed"], row["seat"])
        by_key.setdefault(key, {})[row["lineage"]] = row
    paired = []
    for key, pair in sorted(by_key.items()):
        if set(pair) != {"parent", "ablation"}:
            paired.append({"key": list(key), "missing_lineage": True})
            continue
        parent, ablation = pair["parent"], pair["ablation"]
        parent_removed = sum(int(event["units"]) for event in parent["r95_events"])
        hypothetical_removed = sum(int(event["units"]) for event in ablation["r95_events"])
        parent_r97 = sum(int(event["units"]) for event in parent["r97_events"])
        ablation_r97 = sum(int(event["units"]) for event in ablation["r97_events"])
        delta = parent_r97 - ablation_r97
        first_trim = min((int(event["step"]) for event in parent["r95_events"]), default=None)
        positive_steps = [int(event["step"]) for event in parent["r97_events"]]
        temporally_preceded = delta <= 0 or (
            first_trim is not None and bool(positive_steps) and min(positive_steps) > first_trim
        )
        paired.append({
            "block": key[0], "opponent": key[1], "seed": key[2], "seat": key[3],
            "parent_r95_removed_units": parent_removed,
            "ablation_hypothetical_r95_removed_units": hypothetical_removed,
            "parent_r97_added_units": parent_r97,
            "ablation_r97_added_units": ablation_r97,
            "parent_minus_ablation_r97_units": delta,
            "positive_delta_temporally_preceded": temporally_preceded,
        })
    valid_pairs = [row for row in paired if not row.get("missing_lineage")]
    block_deltas = {}
    opponent_deltas = {}
    positive_delta_seed_clusters = set()
    temporal_failures = 0
    for row in valid_pairs:
        block_deltas[row["block"]] = block_deltas.get(row["block"], 0) + row["parent_minus_ablation_r97_units"]
        opponent_deltas[row["opponent"]] = opponent_deltas.get(row["opponent"], 0) + row["parent_minus_ablation_r97_units"]
        if row["parent_minus_ablation_r97_units"] > 0:
            positive_delta_seed_clusters.add(row["seed"])
            temporal_failures += not row["positive_delta_temporally_preceded"]
    hard_failures = sum(
        bool(row["failure"]) or row["status"] != ["DONE", "DONE"]
        or bool(row["identity_difference_steps"]) or row["base_errors"]
        or row["attribution_errors"] for row in rows
    )
    outcome_blocks = ("stage_p_train", "stage_p_validation", "stage_s_holdout")
    supports = (
        hard_failures == 0
        and all(block_deltas.get(block, 0) > 0 for block in outcome_blocks)
        and temporal_failures == 0
        and sum(delta > 0 for delta in opponent_deltas.values()) >= 2
    )
    rejects = (
        hard_failures == 0
        and (not any(block_deltas.get(block, 0) > 0 for block in outcome_blocks)
             or temporal_failures > 0)
    )
    decision = "SUPPORTS_EVENT_LINK" if supports else "REJECTS_EVENT_LINK" if rejects else "MIXED_DIAGNOSTIC"
    summary = {
        "lineage_games": len(rows), "paired_games": len(valid_pairs),
        "done_done": sum(row["status"] == ["DONE", "DONE"] for row in rows),
        "hard_failures": hard_failures,
        "identity_action_differences": sum(len(row["identity_difference_steps"]) for row in rows),
        "missing_pairs": sum(bool(row.get("missing_lineage")) for row in paired),
        "parent_r95_removed_units": sum(row["parent_r95_removed_units"] for row in valid_pairs),
        "ablation_hypothetical_r95_removed_units": sum(
            row["ablation_hypothetical_r95_removed_units"] for row in valid_pairs),
        "parent_r97_added_units": sum(row["parent_r97_added_units"] for row in valid_pairs),
        "ablation_r97_added_units": sum(row["ablation_r97_added_units"] for row in valid_pairs),
        "block_r97_unit_deltas": block_deltas,
        "opponent_r97_unit_deltas": opponent_deltas,
        "positive_delta_seed_clusters": len(positive_delta_seed_clusters),
        "positive_delta_temporal_failures": temporal_failures,
        "decision": decision,
    }
    return summary, paired


def run(prereg: dict, parent_instrumented: Path, ablation_instrumented: Path,
        output: Path, workers: int) -> dict:
    parent_frozen = ROOT / prereg["controls"]["pipe7_parent"]["source"]
    ablation_frozen = ROOT / prereg["controls"]["r95_ablation"]["source"]
    blocks = prereg["data"]["reused_seen_blocks"]
    jobs = []
    for opponent, meta in prereg["data"]["heterogeneous_opponents"].items():
        opponent_path = ROOT / meta["path"]
        if common.sha256_bytes(common.canonical_bytes(opponent_path)) != meta["source_sha256"]:
            raise ValueError(f"opponent identity mismatch: {opponent}")
        for lineage, instrumented, frozen in (
            ("parent", parent_instrumented, parent_frozen),
            ("ablation", ablation_instrumented, ablation_frozen),
        ):
            jobs.append({"lineage": lineage, "instrumented": str(instrumented),
                         "frozen": str(frozen), "opponent": opponent,
                         "opponent_path": str(opponent_path), "blocks": blocks})
    begun = time.perf_counter()
    rows = []
    with concurrent.futures.ProcessPoolExecutor(max_workers=min(workers, len(jobs))) as pool:
        futures = [pool.submit(_run_batch, job) for job in jobs]
        for future in concurrent.futures.as_completed(futures):
            rows.extend(future.result())
    summary, paired = summarize(rows)
    document = {
        "schema_version": 1,
        "kind": "pipe7_r95_r97_event_attribution",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": "python tools/pipe7_r95_r97_event_attribution.py run --workers <n>; rewards deliberately neither read nor stored",
        "parent_instrumented_sha256": common.file_sha256(parent_instrumented),
        "ablation_instrumented_sha256": common.file_sha256(ablation_instrumented),
        "reused_seen_blocks": blocks,
        "opponents": prereg["data"]["heterogeneous_opponents"],
        "reward_retained": False,
        "independent_evidence": False,
        "wall_seconds": time.perf_counter() - begun,
        "summary": summary,
        "paired_rows": paired,
        "lineage_rows": sorted(rows, key=lambda row: (
            row["block"], row["opponent"], row["seed"], row["seat"], row["lineage"])),
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return summary


def _suffix(mode: str) -> str:
    if mode not in {"parent", "ablation"}:
        raise ValueError(mode)
    return _SUFFIX.replace("__JOIN_MODE__", repr(mode))


_SUFFIX = r'''
# SELF-DEVELOPED PIPE7 R95-R97 EVENT ATTRIBUTION
_JOIN_MODE = __JOIN_MODE__
_JOIN_BASE_AGENT = agent
_JOIN_PARENT_R95 = _r95_replenish
_JOIN_PARENT_R97 = _r97_supply
_JOIN_REPORT = dict(join_r95_events=[], join_r97_events=[], join_errors=0,
                    join_base_errors=0)


def _join_wheat_buys(action):
    return sum(max(0, int(order[2])) for order in (action.get('market') or [])
               if len(order) >= 3 and order[:2] == ['BUY_PRODUCT', 'WHEAT'])


def _join_record_r95(obs, before, after, kind):
    removed = _join_wheat_buys(before) - _join_wheat_buys(after)
    if removed > 0:
        _JOIN_REPORT['join_r95_events'].append({
            'step': int(obs['step']), 'units': removed, 'kind': kind,
            'shed_wheat': int(obs['private']['shed'].get('WHEAT', 0)),
            'market_inventory': int(obs['market']['inventory']['WHEAT'])})


if _JOIN_MODE == 'parent':
    def _r95_replenish(obs, action):
        result = _JOIN_PARENT_R95(obs, action)
        try:
            _join_record_r95(obs, action, result, 'actual_parent_trim')
        except Exception:
            _JOIN_REPORT['join_errors'] += 1
        return result
else:
    def _join_hypothetical_r95(obs, action):
        try:
            hypothetical = _JOIN_PARENT_R95(obs, copy.deepcopy(action))
            _join_record_r95(obs, action, hypothetical, 'hypothetical_parent_trim')
        except Exception:
            _JOIN_REPORT['join_errors'] += 1
        return action


def _r97_supply(obs, action):
    result = _JOIN_PARENT_R97(obs, action)
    try:
        added = _join_wheat_buys(result) - _join_wheat_buys(action)
        if added > 0:
            _JOIN_REPORT['join_r97_events'].append({
                'step': int(obs['step']), 'units': added,
                'shed_wheat': int(obs['private']['shed'].get('WHEAT', 0)),
                'market_inventory': int(obs['market']['inventory']['WHEAT'])})
    except Exception:
        _JOIN_REPORT['join_errors'] += 1
    return result


def agent(observation, configuration=None):
    if int(observation.get('step', 0)) == 0:
        _JOIN_REPORT.update(join_r95_events=[], join_r97_events=[], join_errors=0,
                            join_base_errors=0)
    result = _JOIN_BASE_AGENT(observation, configuration)
    _JOIN_REPORT['join_base_errors'] = int(
        getattr(_JOIN_BASE_AGENT, 'telemetry', {}).get('errors', 0))
    return result


agent.telemetry = _JOIN_REPORT
agent = globals().pop('agent')
'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_r95_r97_event_attribution.json")
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--parent-output", required=True)
    build.add_argument("--ablation-output", required=True)
    execute = sub.add_parser("run")
    execute.add_argument("--parent-instrumented", required=True)
    execute.add_argument("--ablation-instrumented", required=True)
    execute.add_argument("--output", default="src/agent/experiments/results/pipe7_r95_r97_event_attribution/event_attribution.json")
    execute.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    if args.command == "build":
        result = build_sources(prereg, ROOT / args.parent_output, ROOT / args.ablation_output)
    else:
        result = run(prereg, ROOT / args.parent_instrumented,
                     ROOT / args.ablation_instrumented, ROOT / args.output, args.workers)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
