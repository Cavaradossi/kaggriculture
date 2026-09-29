"""Arm the restore chain for one named artifact: two registry fields, and nothing else.

The fail-closed submission guard refuses an `incumbent_restore` unless the registry itself names a
`current_incumbent_artifact_id` and that row does not carry `restore_eligible: false`. Both fields
are operator-owned, so this tool defaults to a dry run that prints the exact two-field change and the
one guard command it would then unlock. `--apply` writes the registry; the archive is never touched,
no upload happens, and the guard still refuses while the bytes are already in the slots.

Run::

    python tools/arm_restore_chain.py --artifact-id ART-SELF-V9-3-IG-AGENT-ONTO-V39-20260929
    python tools/arm_restore_chain.py --artifact-id ... --apply --latest-two 56683565 56682503
"""
from __future__ import annotations

import argparse
import copy
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = ROOT / 'replay_catalog' / 'submission_artifacts.json'


def _row(document: dict, artifact_id: str) -> dict:
    for row in document.get('artifacts', []):
        if row.get('artifact_id') == artifact_id:
            return row
    raise SystemExit('artifact %s is not in the registry' % artifact_id)


def armed_registry(document: dict, artifact_id: str) -> dict:
    """A copy of the registry with the incumbent named and that one row made restore-eligible.

    Refuses rows a restore could not be byte-verified against, so an armed chain is never a chain
    that passes on a missing hash.
    """
    armed = copy.deepcopy(document)
    row = _row(armed, artifact_id)
    if row.get('status') == 'RETIRED_LEGACY':
        raise SystemExit('%s is RETIRED_LEGACY: a retired lineage must never be armed' % artifact_id)
    if not row.get('package_sha256'):
        raise SystemExit('%s has no package_sha256, so a restore of it cannot be byte-verified '
                         'and must not be armed' % artifact_id)
    if not (row.get('canonical_sha256_v3') or row.get('canonical_sha256')):
        raise SystemExit('%s has no canonical hash to freeze as the incumbent' % artifact_id)
    armed['current_incumbent_artifact_id'] = artifact_id
    row['restore_eligible'] = True
    return armed


def guard_command(document: dict, artifact_id: str, live_latest_two=(),
                  archive: str = None) -> str:
    """The command the armed registry unlocks, with the frozen values read from the row itself.

    `--num-allowed-now` is deliberately absent: the guard then queries the limits live instead of
    trusting a number copied from an earlier minute. `--archive` overrides the row's `source`
    because `dist/` is gitignored, so the relative path only resolves in the checkout that built it.
    """
    row = _row(document, artifact_id)
    incumbent = row.get('canonical_sha256_v3') or row.get('canonical_sha256')
    parts = ['python tools/submission_guard.py %s' % (archive or row['source']),
             '--role incumbent_restore', '--artifact-id ' + artifact_id,
             '--incumbent-id ' + artifact_id, '--incumbent-sha256 ' + incumbent,
             '--incumbent-sha256-version v3']
    if row.get('behavior_fingerprint'):
        parts.append('--behavior-fingerprint ' + row['behavior_fingerprint'])
    slots = ' '.join(live_latest_two) if live_latest_two else '<run kaggle competitions submissions first>'
    parts.append('--latest-two ' + slots)
    parts.append('--confirm-restore   # the irreversible step is the upload this authorises, not this check')
    return ' '.join(parts)


def apply(path: pathlib.Path, artifact_id: str) -> dict:
    """Write the armed registry, reporting whether anything changed. Idempotent."""
    document = json.loads(path.read_text(encoding='utf-8'))
    armed = armed_registry(document, artifact_id)
    changed = armed != document
    if changed:
        path.write_text(json.dumps(armed, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return {'registry': str(path), 'artifact_id': artifact_id, 'changed': changed,
            'rows': len(armed['artifacts'])}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--artifact-id', required=True)
    parser.add_argument('--registry', type=pathlib.Path, default=DEFAULT_REGISTRY)
    parser.add_argument('--latest-two', nargs='*', default=[],
                        help='the submission ids currently in the slots, read live')
    parser.add_argument('--archive', help='path of the packaged archive to name in the guard command, '
                                          'when the registry\'s relative dist/ path does not resolve here')
    parser.add_argument('--apply', action='store_true',
                        help='write the two fields; without this the registry is not touched')
    args = parser.parse_args(argv)

    document = json.loads(args.registry.read_text(encoding='utf-8'))
    armed = armed_registry(document, args.artifact_id)
    before = {'current_incumbent_artifact_id': document.get('current_incumbent_artifact_id'),
              'restore_eligible': _row(document, args.artifact_id).get('restore_eligible')}
    after = {'current_incumbent_artifact_id': args.artifact_id, 'restore_eligible': True}
    result = {'artifact_id': args.artifact_id, 'registry': str(args.registry),
              'fields_before': before, 'fields_after': after,
              'written': bool(args.apply and before != after),
              'guard_command': guard_command(armed, args.artifact_id, args.latest_two,
                                             archive=args.archive)}
    if args.apply:
        result['apply'] = apply(args.registry, args.artifact_id)
    else:
        result['note'] = 'dry run: nothing was written. Re-run with --apply to arm the restore chain.'
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
