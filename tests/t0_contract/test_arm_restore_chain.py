"""Arming the restore chain must actually unblock `submission_guard`, not just edit JSON.

At 2026-09-29T23:15Z the committed registry has `current_incumbent_artifact_id: null` and 0 of 36
rows with `restore_eligible: true`, so an eviction of the bytes we are relying on cannot be
restored by any command until those two fields are set. This tool only *arms* the path: naming the
incumbent and flipping that one row's flag. Both fields are operator-owned (AGENTS.md rule 17), so
the tool refuses to write unless asked with `--apply`, and its test asserts the guard's real
decision before and after, because a field that does not move the gate is not an arming.
"""
import copy
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools import arm_restore_chain as arm
from tools import submission_guard

STRONG = {
    'artifact_id': 'ART-STRONG', 'status': 'COMPLETE_OBSERVED_NOT_PROMOTED',
    'restore_eligible': False, 'source': 'dist/strong.tar.gz',
    'package_sha256': 'p' * 64, 'canonical_sha256': 'c' * 64,
    'canonical_sha256_v1': '1' * 64, 'canonical_sha256_v2': '2' * 64,
    'canonical_sha256_v3': 'c' * 64,
    'behavior_fingerprint': 'fingerprint_v1:' + 'a' * 16 + ':' + 'b' * 16,
}
SIBLING = {'artifact_id': 'ART-OTHER', 'status': 'COMPLETE_OBSERVED_NOT_PROMOTED',
           'restore_eligible': False, 'package_sha256': 'q' * 64, 'canonical_sha256_v3': 'd' * 64}


def registry():
    return {'schema_version': 1, 'hash_kind': 'canonical_v3',
            'current_incumbent_artifact_id': None,
            'artifacts': [copy.deepcopy(STRONG), copy.deepcopy(SIBLING),
                          {'artifact_id': 'ART-NOHASH', 'status': 'COMPLETE',
                           'restore_eligible': False, 'source': 'dist/other.tar.gz'}]}


def guard_call(document, latest_two):
    """Ask the real gate the same way `submission_guard main()` would, from the armed registry."""
    row = next(r for r in document['artifacts'] if r['artifact_id'] == 'ART-STRONG')
    return submission_guard.submission_plan(
        {'numAllowedNow': 1}, 'incumbent_restore', 'ART-STRONG', row['canonical_sha256'],
        row['behavior_fingerprint'], document['artifacts'], latest_two,
        incumbent_id='ART-STRONG', incumbent_sha256=row['canonical_sha256_v3'],
        canonical_sha256_v1=row['canonical_sha256_v1'],
        canonical_sha256_v2=row['canonical_sha256_v2'], incumbent_sha256_version='v3',
        confirm_restore=True,
        current_incumbent_artifact_id=document['current_incumbent_artifact_id'])


def test_an_unarmed_registry_blocks_the_guard_with_the_two_field_reasons():
    blocked = guard_call(registry(), ['56683565', '56682503'])
    assert not blocked['allowed']
    assert blocked['reason'] == 'restore requires registry current_incumbent_artifact_id'


def test_arming_sets_both_fields_and_the_guard_then_allows_the_restore():
    armed = arm.armed_registry(registry(), 'ART-STRONG')
    assert armed['current_incumbent_artifact_id'] == 'ART-STRONG'
    assert armed['artifacts'][0]['restore_eligible'] is True
    assert armed['artifacts'][1] == registry()['artifacts'][1], 'arming must touch one row only'
    assert guard_call(armed, ['56683565', '56682503'])['allowed'] is True


def test_the_guard_still_refuses_a_restore_of_bytes_that_are_already_in_the_slots():
    armed = arm.armed_registry(registry(), 'ART-STRONG')
    decision = guard_call(armed, ['ART-STRONG', '56682503'])
    assert not decision['allowed']
    assert 'already contains' in decision['reason']


def test_arming_does_not_mutate_the_document_it_was_given():
    source = registry()
    arm.armed_registry(source, 'ART-STRONG')
    assert source == registry()


@pytest.mark.parametrize('artifact_id, phrase', [
    ('ART-NOHASH', 'cannot be byte-verified'),
    ('ART-MISSING', 'not in the registry'),
])
def test_a_row_that_cannot_be_verified_cannot_be_armed(artifact_id, phrase):
    with pytest.raises(SystemExit, match=phrase):
        arm.armed_registry(registry(), artifact_id)


def test_a_retired_line_cannot_be_armed():
    source = registry()
    source['artifacts'][0]['status'] = 'RETIRED_LEGACY'
    with pytest.raises(SystemExit, match='RETIRED_LEGACY'):
        arm.armed_registry(source, 'ART-STRONG')


def test_the_emitted_command_carries_every_flag_the_guard_reads(tmp_path):
    command = arm.guard_command(registry(), 'ART-STRONG', live_latest_two=['56683565'])
    for flag in ('--role incumbent_restore', '--artifact-id ART-STRONG', '--incumbent-id ART-STRONG',
                 '--incumbent-sha256 ' + 'c' * 64, '--incumbent-sha256-version v3',
                 '--confirm-restore', '--latest-two 56683565'):
        assert flag in command, command
    assert 'ART-STRONG' not in command.split('--latest-two')[1], 'restoring what is already in is refused'


def test_the_named_archive_replaces_the_registry_path_but_nothing_else():
    """`dist/` is gitignored, so the row's relative path only exists in one checkout.

    The command must be runnable where the operator actually runs it, which is why the archive is
    the only part `--archive` may swap.
    """
    named = arm.guard_command(registry(), 'ART-STRONG', live_latest_two=['56683565'],
                              archive='D:/project/kaggriculture/dist/strong.tar.gz')
    default = arm.guard_command(registry(), 'ART-STRONG', live_latest_two=['56683565'])
    assert named.startswith('python tools/submission_guard.py '
                            'D:/project/kaggriculture/dist/strong.tar.gz ')
    assert named.replace('D:/project/kaggriculture/dist/strong.tar.gz', 'dist/strong.tar.gz') == default


def test_the_archive_flag_reaches_the_command_the_tool_prints(tmp_path, capsys):
    """The operator types `--archive`, so the dry run must carry it into the emitted command."""
    path = tmp_path / 'submission_artifacts.json'
    path.write_text(json.dumps(registry()), encoding='utf-8')
    code = arm.main(['--artifact-id', 'ART-STRONG', '--registry', str(path),
                     '--archive', 'D:/project/kaggriculture/dist/strong.tar.gz',
                     '--latest-two', '56683565', '56682503'])
    assert code == 0
    report = json.loads(capsys.readouterr().out)
    assert 'D:/project/kaggriculture/dist/strong.tar.gz' in report['guard_command']
    assert report['written'] is False
    assert json.loads(path.read_text(encoding='utf-8')) == registry(), 'a dry run writes nothing'


def test_apply_writes_the_file_once_and_is_idempotent(tmp_path):
    path = tmp_path / 'submission_artifacts.json'
    path.write_text(json.dumps(registry()), encoding='utf-8')
    first = arm.apply(path, 'ART-STRONG')
    written = path.read_bytes()
    second = arm.apply(path, 'ART-STRONG')
    assert first['changed'] is True
    assert second['changed'] is False
    assert path.read_bytes() == written, 'a second apply must not rewrite the file'
    document = json.loads(written.decode('utf-8'))
    assert len(document['artifacts']) == 3, 'arming must not drop or duplicate rows'
    assert document['artifacts'][0]['restore_eligible'] is True
    assert document['artifacts'][1]['restore_eligible'] is False
