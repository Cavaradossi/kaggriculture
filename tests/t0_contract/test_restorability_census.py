"""A restorability census must count a row as verifiable only on the four things the guard checks.

The 2026-09-26 row in `docs/CLOSED_AXES.md` closed "an earlier V53/V50 is restorable" on the count
of missing archives. That count is now stale and the block is often a different field, so the census
has to say *which* field blocks each row and must never let a row that cannot be byte-verified read
as restorable.
"""
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

MODULE = (ROOT / 'src/agent/experiments/results/restorability_census_20260930'
          / 'restorability_census.py')
spec = importlib.util.spec_from_file_location('restorability_census', MODULE)
census_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(census_module)

SHA = 'a' * 64
FINGERPRINT = 'fingerprint_v1:' + 'b' * 16 + ':' + 'c' * 16


def row(artifact_id='ART-ONE', **over):
    value = {'artifact_id': artifact_id, 'source': 'dist/one.tar.gz', 'package_sha256': SHA,
             'canonical_sha256_v3': SHA, 'behavior_fingerprint': FINGERPRINT,
             'submission_ids': ['56683565'], 'restore_eligible': False}
    value.update(over)
    return value


def document(*rows):
    return {'schema_version': 1, 'hash_kind': 'canonical_v3',
            'current_incumbent_artifact_id': None, 'artifacts': list(rows)}


def report(*rows, live=('56683565',), sources=('dist/one.tar.gz',)):
    return census_module.census(document(*rows), set(sources), list(live))


def test_a_complete_row_is_verifiable_and_says_which_slot_it_holds():
    result = report(row())
    assert result['counts']['verifiable'] == 1
    line = result['rows'][0]
    assert line['state'] == 'verifiable' and line['in_latest_two'] == ['56683565']
    assert line['canonical_version_stored'] == 'v3'


def test_a_row_without_the_package_hash_is_blocked_even_with_the_archive_on_disk():
    result = report(row(package_sha256=None))
    assert result['counts']['verifiable'] == 0
    assert result['rows'][0]['state'] == 'blocked_no_package_sha256'


def test_a_missing_archive_is_named_as_the_block_and_not_reported_as_restorable():
    result = report(row(), sources=())
    assert result['rows'][0]['state'] == 'blocked_archive_not_on_disk'
    assert result['counts']['verifiable'] == 0


def test_the_relative_path_the_registry_names_is_what_is_measured():
    """Nine rows name `dist/<campaign>/x.tar.gz`; a one-directory glob reads those as missing."""
    nested = row(artifact_id='ART-NESTED', source='dist/oss-refresh-20260922/farmer-wheat.tar.gz')
    assert report(nested, sources=('dist/oss-refresh-20260922/farmer-wheat.tar.gz',)
                 )['rows'][0]['state'] == 'verifiable'
    assert report(nested, sources=('dist/farmer-wheat.tar.gz',))['rows'][0]['state'] == \
        'blocked_archive_not_on_disk'


def test_a_row_that_names_no_path_at_all_is_blocked_on_the_archive_field():
    assert report(row(source=None), sources=())['rows'][0]['state'] == 'blocked_archive_not_on_disk'
    assert report(row(source=None), sources=('dist/one.tar.gz',))['rows'][0]['state'] == \
        'blocked_archive_not_on_disk'


def test_a_pre_fingerprint_v1_value_is_a_grammar_block_not_a_bad_archive():
    """A bare hex probe proves nothing about behaviour, so it must not read as verifiable."""
    result = report(row(behavior_fingerprint='0123456789abcdef0123456789abcdef01234567'))
    assert result['rows'][0]['state'] == 'blocked_fingerprint_not_v1'


def test_the_field_that_blocks_is_the_first_one_the_guard_would_reach():
    """A row missing both the package hash and the archive must report the hash, not the archive."""
    result = report(row(package_sha256=None), sources=())
    assert result['rows'][0]['state'] == 'blocked_no_package_sha256'


def test_an_unarmed_registry_is_counted_separately_from_the_per_row_blocks():
    """`restore_eligible` is a top-level switch; conflating it with a row block hides what to arm."""
    result = report(row(), row(artifact_id='ART-TWO', restore_eligible=True))
    assert result['incumbent_named'] is None
    assert result['rows_with_restore_eligible_true'] == 1
    assert all(line['state'] == 'verifiable' for line in result['rows'])


def test_the_census_reads_the_document_it_was_handed_not_a_working_copy():
    """A linked worktree can sit on a stale branch, so the caller decides where the rows come from."""
    handed = document(row(artifact_id='ART-FROM-REVISION'))
    result = census_module.census(handed, {'dist/one.tar.gz'}, [])
    assert [line['artifact_id'] for line in result['rows']] == ['ART-FROM-REVISION']


def test_the_command_line_resolves_the_named_path_under_the_given_root(tmp_path):
    """The first version globbed one directory non-recursively and mis-called nested archives missing."""
    (tmp_path / 'dist' / 'campaign').mkdir(parents=True)
    (tmp_path / 'dist' / 'campaign' / 'two.tar.gz').write_bytes(b'bytes')
    registry = tmp_path / 'registry.json'
    registry.write_text(json.dumps(document(
        row(artifact_id='ART-NESTED', source='dist/campaign/two.tar.gz'),
        row(artifact_id='ART-ABSENT', source='dist/gone.tar.gz'))), encoding='utf-8')
    out = tmp_path / 'census.json'
    assert census_module.main(['--registry', str(registry), '--root', str(tmp_path),
                               '--out', str(out)]) == 0
    result = json.loads(out.read_text(encoding='utf-8'))
    assert result['counts']['verifiable'] == 1
    assert result['counts']['blocked_archive_not_on_disk'] == 1
    assert result['archive_root'] == str(tmp_path).replace('\\', '/')
