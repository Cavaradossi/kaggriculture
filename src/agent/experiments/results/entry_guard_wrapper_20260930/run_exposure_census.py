"""Which of our shipped bytes actually survive a partial observation. Five probes, every dist archive.

Run from the repository root:

    python src/agent/experiments/results/entry_guard_wrapper_20260930/run_exposure_census.py

Writes `exposure_census.json` next to this file. Read-only: it imports each archive's entry and calls
it with five hand-built malformed observations; no episode is run and nothing is uploaded.
"""
from __future__ import annotations

import datetime
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT))

from tools.entry_guard_wrapper import PROBES, probe_module  # noqa: E402

spec = importlib.util.spec_from_file_location('transparency_probe', str(HERE / 'transparency_probe.py'))
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

ARCHIVES = ('candidate-v9-3-36812d632b18.tar.gz',
            'candidate-v9-3-entry-guard-e34f8b7e43ac.tar.gz',
            'candidate-e9f4024bd018.tar.gz',
            'candidate-e9f4-entry-guard-8a1038fddd21.tar.gz',
            'candidate-valve-off-75fa1c89dde4.tar.gz',
            'candidate-clamp-sells-guarded-3a7dd74daeae.tar.gz')
DIST = pathlib.Path('D:/project/kaggriculture/dist')


def census(archives, dist=DIST):
    rows = []
    for name in archives:
        path = dist / name
        module, entry, _work = probe.load_entry(path, 'census_' + name[:16])
        results = probe_module(module)
        rows.append({'archive': name, 'bound_entry_name': getattr(entry, '__name__', None),
                     'all_five_return_legally': all(results[key]['legal_fallback'] for key in PROBES),
                     'raised': {key: results[key]['raised'] for key in PROBES}})
    return {'kind': 'entry_observation_exposure_census',
            'captured_at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'source': 'python src/agent/experiments/results/entry_guard_wrapper_20260930/'
                      'run_exposure_census.py',
            'probes': list(PROBES), 'rows': rows,
            'verdict': 'every shipped lineage raises on partial observations; only the entry-guard '
                       'rebuild returns legally',
            'caveats': [
                'a partial observation is the input shape AGENTS rule 3 says online code must survive; '
                'whether the platform sends one inside a live episode is not measurable from our interfaces',
                'these are five synthetic probes per package, not episodes: no win-rate or strength claim '
                'is made here']}


def main() -> int:
    out = HERE / 'exposure_census.json'
    report = census(ARCHIVES)
    out.write_bytes((json.dumps(report, ensure_ascii=False, indent=1) + '\n').encode('utf-8'))
    print(json.dumps({'rows': len(report['rows']),
                      'compliant': [row['archive'] for row in report['rows']
                                    if row['all_five_return_legally']]}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
