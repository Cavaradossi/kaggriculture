"""Which uploaded artifacts could actually be restored right now, and what blocks the rest.

`docs/CLOSED_AXES.md` row 226 closed "an earlier V53/V50 is restorable" on 2026-09-26 with the
reason that most registry rows pointed at a `dist/` archive that no longer exists. The registry has
grown since then and rows have been back-filled, so that row's numbers are stale. This census reads
three sources at once and answers the question per row instead of by memory:

  registry   `replay_catalog/submission_artifacts.json` at a named revision (never a working copy)
  archives   the file the registry's `source` path actually resolves to under `--root`
  guard      `tools/submission_guard.py`'s own fingerprint grammar and hash fields

A row is VERIFIABLE only if the guard could confirm bytes: `package_sha256` present, a canonical
hash present, a `fingerprint_v1` grammar value present, and the named archive on disk. Everything
else is reported under the one field that blocks it, and `restore_eligible` is reported separately
because an unarmed registry blocks every restore even here.

Read-only: nothing is uploaded, and no registry or archive is written.

    python src/agent/experiments/results/restorability_census_20260930/restorability_census.py \
        --registry-revision main --root D:/project/kaggriculture \
        --live-slots <ids read live> --out <census.json>
"""
from __future__ import annotations

import argparse
import json
import pathlib
import subprocess
import sys
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BLOCK_ORDER = ('blocked_no_package_sha256', 'blocked_no_canonical_hash',
               'blocked_fingerprint_not_v1', 'blocked_archive_not_on_disk', 'verifiable')


def registry_at(revision, path='replay_catalog/submission_artifacts.json'):
    """The registry as one named revision holds it, so a stale working copy cannot answer."""
    proc = subprocess.run(['git', 'show', '%s:%s' % (revision, path)],
                          capture_output=True, text=True, encoding='utf-8')
    if proc.returncode:
        raise SystemExit('cannot read the registry at %s: %s' % (revision, proc.stderr.strip()[:200]))
    return json.loads(proc.stdout)


def normalize(source):
    """The registry names a path relative to the repository root, in either slash style."""
    return str(source).replace('\\', '/') if source else None


def classify(row, sources_on_disk):
    from tools.submission_guard import FINGERPRINT_V1
    source = normalize(row.get('source'))
    fingerprint = row.get('behavior_fingerprint_v1') or row.get('behavior_fingerprint')
    if not row.get('package_sha256'):
        return 'blocked_no_package_sha256', source
    if not (row.get('canonical_sha256') or row.get('canonical_sha256_v1')
            or row.get('canonical_sha256_v2') or row.get('canonical_sha256_v3')):
        return 'blocked_no_canonical_hash', source
    if not (fingerprint and FINGERPRINT_V1.match(str(fingerprint))):
        return 'blocked_fingerprint_not_v1', source
    if source not in sources_on_disk:
        return 'blocked_archive_not_on_disk', source
    return 'verifiable', source


def census(document, sources_on_disk, live_slots=()):
    rows, counts = [], {key: 0 for key in BLOCK_ORDER}
    for row in document.get('artifacts', []):
        state, source = classify(row, sources_on_disk)
        counts[state] += 1
        ids = [str(x) for x in (row.get('submission_ids') or [])]
        rows.append({'artifact_id': row.get('artifact_id'), 'source': source, 'state': state,
                     'submission_ids': ids, 'in_latest_two': sorted(set(ids) & set(map(str, live_slots))),
                     'restore_eligible': row.get('restore_eligible'),
                     'canonical_version_stored': next((v for v in ('v3', 'v2', 'v1')
                                                       if row.get('canonical_sha256_' + v)), None)})
    return {'kind': 'restorability_census',
            'captured_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'registry_rows': len(rows), 'counts': counts,
            'incumbent_named': document.get('current_incumbent_artifact_id'),
            'rows_with_restore_eligible_true': sum(1 for r in rows if r['restore_eligible'] is True),
            'live_slots': [str(x) for x in live_slots], 'rows': rows}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--registry-revision', default='main')
    parser.add_argument('--registry', type=pathlib.Path, help='read this file instead of a revision')
    parser.add_argument('--root', type=pathlib.Path, required=True,
                        help='tree the registry-relative `source` paths resolve against')
    parser.add_argument('--live-slots', default='', help='comma list, read live, never copied from prose')
    parser.add_argument('--out', type=pathlib.Path, required=True)
    args = parser.parse_args(argv)

    document = (json.loads(args.registry.read_text(encoding='utf-8')) if args.registry
                else registry_at(args.registry_revision))
    if not args.root.is_dir():
        raise SystemExit('no such root directory: %s' % args.root)
    named = [normalize(row.get('source')) for row in document.get('artifacts', [])]
    sources = {s for s in named if s and (args.root / s).is_file()}
    report = census(document, sources, [s for s in args.live_slots.split(',') if s])
    report['archive_root'] = str(args.root).replace('\\', '/')
    report['caveats'] = [
        'the archive test is `(root / source).is_file()` on the path the registry names; a basename '
        'match in any one directory would read a nested archive as missing',
        'archives are gitignored, so this answer is only true for the machine holding --root',
        'no row is restore-eligible: the census measures byte-verifiability, not the armed switch',
    ]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print(json.dumps({'registry_rows': report['registry_rows'], 'counts': report['counts'],
                      'incumbent_named': report['incumbent_named'],
                      'eligible_true': report['rows_with_restore_eligible_true'],
                      'sources_resolved': len(sources), 'distinct_named_sources': len(
                          {s for s in named if s})}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
