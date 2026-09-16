#!/usr/bin/env python3
"""Build and evaluate the preregistered bounded Pipe7 bundle swap."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import pipe7_joint_terminal_assignment as joint


MARKER = "# SELF-DEVELOPED PIPE7 JOINT TERMINAL ASSIGNMENT"


def build_candidate(parent: Path, output: Path, expected_sha: str) -> dict:
    parent_bytes = joint.canonical_bytes(parent)
    actual = joint.sha256_bytes(parent_bytes)
    if actual != expected_sha:
        raise ValueError(f"parent SHA-256 mismatch: {actual} != {expected_sha}")
    payload = (
        parent_bytes + b"\n" + joint._SUFFIX.lstrip().encode("utf-8") +
        b"\n" + _CRITICAL_SWAP_SUFFIX.lstrip().encode("utf-8")
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(payload)
    return {
        "parent_sha256": actual,
        "candidate_sha256": joint.file_sha256(output),
        "output": str(output),
    }


def instrumentation_summary(rows: list[dict]) -> dict:
    summary = joint.summarize_instrumentation(rows)
    telemetry = [row.get("telemetry") or {} for row in rows]
    summary.update({
        "cbs_candidates_constructed": sum(int(row.get("cbs_candidates_constructed", 0))
                                          for row in telemetry),
        "cbs_bound_violations": sum(int(row.get("cbs_bound_violations", 0))
                                    for row in telemetry),
        "cbs_max_workers": max((int(row.get("cbs_max_workers", 0))
                                for row in telemetry), default=0),
        "cbs_max_candidates_per_call": max((int(row.get("cbs_max_candidates_per_call", 0))
                                            for row in telemetry), default=0),
    })
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_critical_bundle_swap.json")
    build.add_argument("--output", required=True)
    instrument = sub.add_parser("instrument")
    instrument.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_critical_bundle_swap.json")
    instrument.add_argument("--candidate", required=True)
    instrument.add_argument("--output", default="src/agent/experiments/results/pipe7_critical_bundle_swap/instrumentation.json")
    stage = sub.add_parser("stage")
    stage.add_argument("--prereg", default="src/agent/experiments/prereg/pipe7_critical_bundle_swap.json")
    stage.add_argument("--candidate", required=True)
    stage.add_argument("--block", choices=("stage_p_train", "stage_p_validation", "stage_s_holdout"), required=True)
    stage.add_argument("--output", required=True)
    args = parser.parse_args()

    prereg = json.loads((ROOT / args.prereg).read_text(encoding="utf-8"))
    parent = prereg["controls"]["mechanism_control"]
    if args.command == "build":
        print(json.dumps(build_candidate(ROOT / parent["source"], ROOT / args.output,
                                         parent["source_sha256"]), indent=2))
        return

    candidate = ROOT / args.candidate
    source = candidate.read_text(encoding="utf-8")
    marker = source.find(MARKER)
    if marker < 0:
        raise SystemExit("candidate parent marker missing")
    parent_text = source[:marker].rstrip("\n") + "\n"
    if joint.sha256_bytes(parent_text.encode()) != parent["source_sha256"]:
        raise SystemExit("compiled parent identity mismatch")
    opponents = joint.resolve_opponents(prereg)
    if args.command == "instrument":
        seeds = prereg["data"]["instrumentation_seeds"]
        rows, elapsed = joint.run_games(candidate, opponents, seeds)
        summary = instrumentation_summary(rows)
        kind = "pipe7_critical_bundle_swap_instrumentation"
        document = {
            "schema_version": 1, "kind": kind,
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_critical_bundle_swap.py instrument --candidate <sha256:{joint.file_sha256(candidate)}>",
            "candidate_sha256": joint.file_sha256(candidate),
            "parent_sha256": parent["source_sha256"], "seeds": seeds,
            "opponents": prereg["data"]["heterogeneous_opponents"],
            "wall_seconds": elapsed, "summary": summary, "rows": rows,
        }
    else:
        seeds = prereg["data"][f"{args.block}_seeds"]
        candidate_rows, candidate_elapsed = joint.run_games(candidate, opponents, seeds)
        parent_rows, parent_elapsed = joint.run_games(ROOT / parent["source"], opponents, seeds)
        summary = joint.summarize_stage(candidate_rows, parent_rows)
        kind = "pipe7_critical_bundle_swap_stage"
        document = {
            "schema_version": 1, "kind": kind,
            "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "source": f"python tools/pipe7_critical_bundle_swap.py stage --candidate <sha256:{joint.file_sha256(candidate)}> --block {args.block}",
            "block": args.block, "candidate_sha256": joint.file_sha256(candidate),
            "parent_sha256": parent["source_sha256"], "seeds": seeds,
            "opponents": prereg["data"]["heterogeneous_opponents"],
            "wall_seconds": candidate_elapsed + parent_elapsed,
            "candidate_rows": candidate_rows, "parent_rows": parent_rows,
            "summary": summary,
        }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


_CRITICAL_SWAP_SUFFIX = r'''
# SELF-DEVELOPED PIPE7 CRITICAL BUNDLE SWAP
_JT_REPORT.update(cbs_candidates_constructed=0, cbs_bound_violations=0,
                  cbs_max_workers=0, cbs_max_candidates_per_call=0)


def _cbs_route(position, bundle):
    route = (_PLANNER_NS['_walk'](position, bundle['xy']) +
             [list(op) for op in bundle['operations']] +
             _PLANNER_NS['_return'](bundle['xy']))
    if len(route) > 7:
        return None
    return route + [['PASS']] * (7 - len(route))


def _cbs_critical_by_actor(obs):
    farm, _ = _PLANNER_NS['physical_state'](obs)
    positions = [tuple(farm['farmer']), *map(tuple, farm['hands'])]
    bundles = _jt_bundles(obs)
    selected = {}
    for actor, position in enumerate(positions):
        choices = []
        for bundle in bundles:
            route = _cbs_route(position, bundle)
            if route is None:
                continue
            used = sum(command != ['PASS'] for command in route)
            slack = 7 - used
            key = (slack, -int(bundle['value']), bundle['xy'],
                   tuple(tuple(op) for op in bundle['operations']))
            choices.append((key, bundle, route))
        if choices:
            choices.sort(key=lambda item: item[0])
            _, bundle, route = choices[0]
            selected[actor] = (bundle, route)
    return positions, selected


def _cbs_plan_terminal(obs, config, baseline_remaining, **kwargs):
    begun = _PLANNER_NS['perf_counter']()
    parent_plan = _JT_ORIGINAL_PLAN_TERMINAL(obs, config, baseline_remaining, **kwargs)
    try:
        _JT_REPORT['jt_calls'] += 1
        parent_actions = (parent_plan.get('actions') if parent_plan.get('accepted')
                          else _PLANNER_NS['_clone_schedule'](baseline_remaining))
        if parent_plan.get('accepted'):
            _JT_REPORT['jt_parent_plan_accepted'] += 1
        base = _PLANNER_NS['simulate'](
            obs, config, parent_actions, final_liquidate=True, detailed=True)
        n = len(base['private']['inventories'])
        positions, selected = _cbs_critical_by_actor(obs)
        candidates = []
        for first in range(n):
            for second in range(first + 1, n):
                if first not in selected or second not in selected:
                    continue
                left = selected[first][0]
                right = selected[second][0]
                if left['xy'] == right['xy']:
                    continue
                first_route = _cbs_route(positions[first], right)
                second_route = _cbs_route(positions[second], left)
                if first_route is None or second_route is None:
                    continue
                trial = _jt_commands(parent_actions, first, first_route, n)
                trial = _jt_commands(trial, second, second_route, n)
                if trial == parent_actions:
                    continue
                key = (first, second, left['xy'], right['xy'], repr(trial))
                candidates.append((key, first, second, left, right, trial))
        candidates.sort(key=lambda item: item[0])
        bound = n * (n - 1) // 2
        _JT_REPORT['jt_legal_schedules'] += len(candidates)
        _JT_REPORT['cbs_candidates_constructed'] += len(candidates)
        _JT_REPORT['cbs_max_workers'] = max(_JT_REPORT['cbs_max_workers'], n)
        _JT_REPORT['cbs_max_candidates_per_call'] = max(
            _JT_REPORT['cbs_max_candidates_per_call'], len(candidates))
        if len(candidates) > bound:
            _JT_REPORT['cbs_bound_violations'] += 1
            return parent_plan
        winners = []
        for _, first, second, left, right, trial in candidates:
            if (_PLANNER_NS['perf_counter']() - begun) * 1000.0 >= 80.0:
                _JT_REPORT['jt_timeout_declines'] += 1
                break
            evaluated = _PLANNER_NS['simulate'](
                obs, config, trial, final_liquidate=True, detailed=True)
            _JT_REPORT['jt_simulations'] += 1
            delta = _jt_certify(base, evaluated, {first, second})
            if delta is None:
                continue
            _JT_REPORT['jt_certified'] += 1
            gain_units = sum(delta.values())
            gain_value = sum(delta[item] * int(obs['market']['prices'].get(item, 0))
                             for item in _JT_PRODUCTS)
            changed = sum(
                _PLANNER_NS['_commands'](new, n) != _PLANNER_NS['_commands'](old, n)
                for new, old in zip(evaluated['actions'], parent_actions))
            key = (-gain_units, -gain_value, changed, first, second,
                   left['xy'], right['xy'], repr(evaluated['actions']))
            winners.append((key, evaluated, delta, first, second, left, right, changed))
        if not winners:
            return parent_plan
        winners.sort(key=lambda item: item[0])
        _, best, delta, first, second, left, right, changed = winners[0]
        guard_baseline = (parent_plan.get('baseline') if parent_plan.get('accepted')
                          else _PLANNER_NS['_clone_schedule'](baseline_remaining))
        witness = {'workers': [first, second],
                   'original_targets': [left['xy'], right['xy']],
                   'swapped_targets': [right['xy'], left['xy']],
                   'sold_unit_delta': delta, 'changed_worker_steps': changed,
                   'baseline_overflow': base['overflow_units'],
                   'candidate_overflow': best['overflow_units']}
        result = dict(parent_plan)
        result.update(accepted=True, reason='critical bundle swap dominance',
                      actions=best['actions'], baseline=guard_baseline,
                      expected_states=best['states'][:-1], abandoned=False,
                      deviated=False, joint_parent_actions=parent_actions,
                      joint_witness=witness,
                      certificate={'sold_unit_delta': delta,
                                   'baseline_overflow': base['overflow_units'],
                                   'candidate_overflow': best['overflow_units'],
                                   'complete_wrapper_parent': True,
                                   'shared_prices_simulated': False})
        _JT_REPORT['jt_accepted'] += 1
        _JT_REPORT['jt_witnesses'].append(witness)
        return result
    except Exception:
        _JT_REPORT['jt_errors'] += 1
        return parent_plan
    finally:
        elapsed = (_PLANNER_NS['perf_counter']() - begun) * 1000.0
        _JT_REPORT['jt_max_ms'] = max(float(_JT_REPORT.get('jt_max_ms', 0.0)), elapsed)


_PLANNER_NS['plan_terminal'] = _cbs_plan_terminal
'''


if __name__ == "__main__":
    main()
