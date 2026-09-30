"""Prove the entry guard is transparent on real observations before anyone calls it a safety-only change.

`probe_incumbent.json` / `probe_candidate.json` show the error path. This file answers the other half of
the stop condition in `CARD-ENTRY-GUARD-WRAPS-POLICY-CALL-20260930`: on observations the engine actually
produces, the guarded build must return exactly what the incumbent returned, and it must finish a full
720-step season legally inside the turn budget. If the guard changed any action, it is a strategy edit and
the card stops.

Three checks, all on the same recorded stream:
  1. record seat 0's observation sequence by running the incumbent against `pass` for one seed;
  2. replay that recorded stream through both entries and compare the action dict at every step;
  3. run a fresh episode with the guarded build on the same seed and compare the terminal rewards.

Writes one JSON. Nothing is uploaded and no Git-tracked file is touched.

    python src/agent/experiments/results/entry_guard_wrapper_20260930/transparency_probe.py \
        --incumbent D:/project/kaggriculture/dist/candidate-v9-3-36812d632b18.tar.gz \
        --candidate D:/project/kaggriculture/dist/candidate-v9-3-entry-guard-e34f8b7e43ac.tar.gz \
        --seed 424242 --out src/agent/experiments/results/entry_guard_wrapper_20260930/transparency.json
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import pathlib
import shutil
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def load_entry(archive, name):
    """Import one submission archive the way the platform does and return its last callable entry."""
    work = pathlib.Path(tempfile.mkdtemp())
    with tarfile.open(archive) as tar:
        members = [m for m in tar.getmembers() if m.name.endswith('main.py')]
        if len(members) != 1:
            raise SystemExit('expected one main.py in %s' % archive)
        tar.extractall(work)
    spec = importlib.util.spec_from_file_location(name, str(work / 'main.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    callables = [value for value in vars(module).values()
                 if callable(value) and getattr(value, '__module__', None) == module.__name__]
    bound = callables[-1]
    return module, bound, work


def episode(agent_path_entry, seed):
    """Run one season against `pass`, recording every observation the agent was shown."""
    from kaggle_environments import make
    seen = []
    timings = []

    def recording(observation, configuration=None):
        started = time.perf_counter()
        action = agent_path_entry(copy.deepcopy(dict(observation)), configuration)
        timings.append((time.perf_counter() - started) * 1000.0)
        seen.append(copy.deepcopy(dict(observation)))
        return action

    env = make('kaggriculture', configuration={'seed': seed})
    env.run([recording, 'pass'])
    return {'rewards': [state.reward for state in env.state],
            'statuses': [state.status for state in env.state],
            'steps': len(env.steps),
            'worst_turn_ms': round(max(timings), 1) if timings else None,
            'median_turn_ms': round(sorted(timings)[len(timings) // 2], 2) if timings else None}, seen


def replay(entry, observations, configuration):
    """Return the action list plus the step indices where the entry raised instead of answering."""
    actions, raised = [], []
    for index, observation in enumerate(observations):
        try:
            actions.append(entry(copy.deepcopy(observation), configuration))
        except BaseException as error:
            actions.append(None)
            raised.append({'step': index, 'exception': type(error).__name__,
                           'detail': str(error)[:120]})
    return actions, raised


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--incumbent', type=pathlib.Path, required=True)
    parser.add_argument('--candidate', type=pathlib.Path, required=True)
    parser.add_argument('--seed', type=int, default=424242)
    parser.add_argument('--out', type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    inc_module, inc_entry, inc_dir = load_entry(args.incumbent, 'transparency_incumbent')
    cand_module, cand_entry, cand_dir = load_entry(args.candidate, 'transparency_candidate')
    try:
        recorded, observations = episode(inc_entry, args.seed)
        configuration = {'stepTimeout': 2, 'actTimeout': 1}
        incumbent_actions, incumbent_raised = replay(inc_entry, observations, configuration)
        candidate_actions, candidate_raised = replay(cand_entry, observations, configuration)
        mismatched = [index for index, (left, right) in enumerate(zip(incumbent_actions, candidate_actions))
                      if left != right]
        # The fallback is a bare all-PASS action, and the policy legitimately returns that shape on real
        # steps, so "looks like the fallback" proves nothing. What proves the guard never overrode the
        # policy is: the parent raised nowhere on this stream, and the two action lists are equal.
        same_shape_as_fallback = [index for index, observation in enumerate(observations)
                                  if candidate_actions[index] == cand_module._guard_fallback(
                                      copy.deepcopy(observation))]
        guarded, guarded_observations = episode(cand_entry, args.seed)
        report = {
            'kind': 'entry_guard_transparency_probe',
            'captured_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'source': ' '.join(sys.argv).replace('\\', '/'),
            'seed': args.seed,
            'incumbent': {'archive': str(args.incumbent).replace('\\', '/'),
                          'sha256': hashlib.sha256(args.incumbent.read_bytes()).hexdigest(),
                          'bound_entry_name': getattr(inc_entry, '__name__', None),
                          'episode': recorded},
            'candidate': {'archive': str(args.candidate).replace('\\', '/'),
                          'sha256': hashlib.sha256(args.candidate.read_bytes()).hexdigest(),
                          'bound_entry_name': getattr(cand_entry, '__name__', None),
                          'episode': guarded},
            'replayed_steps': len(observations),
            'action_mismatches': len(mismatched),
            'first_mismatch_step': mismatched[0] if mismatched else None,
            'parent_exceptions_on_the_recorded_stream': len(incumbent_raised),
            'guard_exceptions_on_the_recorded_stream': len(candidate_raised),
            'steps_shaped_like_the_fallback': len(same_shape_as_fallback),
            'terminal_rewards_identical': recorded['rewards'] == guarded['rewards'],
        }
        report['verdict'] = ('TRANSPARENT' if report['action_mismatches'] == 0
                             and report['terminal_rewards_identical']
                             and report['parent_exceptions_on_the_recorded_stream'] == 0
                             else 'NOT_TRANSPARENT')
    finally:
        for directory in (inc_dir, cand_dir):
            shutil.rmtree(directory, ignore_errors=True)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes((json.dumps(report, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    print(json.dumps({key: report[key] for key in
                      ('verdict', 'replayed_steps', 'action_mismatches', 'terminal_rewards_identical',
                       'parent_exceptions_on_the_recorded_stream',
                       'guard_exceptions_on_the_recorded_stream',
                       'steps_shaped_like_the_fallback')}, ensure_ascii=False))
    print(json.dumps({'incumbent_episode': recorded, 'candidate_episode': guarded}, ensure_ascii=False))
    return 0 if report['verdict'] == 'TRANSPARENT' else 1


if __name__ == '__main__':
    raise SystemExit(main())
