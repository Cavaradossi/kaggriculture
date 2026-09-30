"""Reading a cached edge must average the mirrored seats and must not judge below 64 clusters.

The incumbent's edge table (docs/RESEARCH.md 4.71) is assembled from rows the ladder cache already
holds, so the only way to be wrong here is to mis-read a row. Each test names the production change
that would make it fail.
"""
import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools import incumbent_edge_profile as iep

OURS = 'aaaa1111aaaa'
RIVAL = 'bbbb2222bbbb'


def row(seed, seat, ours_cash, rival_cash, left=OURS, right=RIVAL, entry=None):
    """One cached game line. `cash` is seat-ordered exactly as the ladder cache writes it."""
    value = {'left': left, 'right': right, 'seed': seed, 'seat': seat,
             'cash': [ours_cash, rival_cash] if seat == 0 else [rival_cash, ours_cash],
             'bad': [], 'error': None}
    if entry is not None:
        value['entry'] = entry
    return value


def write_cache(tmp_path, rows):
    folder = tmp_path / 'ladder'
    folder.mkdir(exist_ok=True)
    for r in rows:
        name = '%s__%s__%d__%d.json' % (r['left'], r['right'], r['seed'], r['seat'])
        (folder / name).write_text(json.dumps(r), encoding='utf-8')
    return folder


def test_identical_bytes_score_exactly_zero_in_every_cluster():
    """Known answer: two names for the same behaviour must give 0.0, never a small positive edge."""
    rows = [row(seed, seat, 1000, 1000) for seed in range(80) for seat in (0, 1)]
    summary = iep.edge_summary(rows, OURS, RIVAL)
    assert summary['median_per_cluster'] == 0.0
    assert summary['cluster_win_share'] == 0.0
    assert summary['cluster_count'] == 80


def test_mirrored_seats_average_into_one_cluster_not_two():
    """Seat 0 and seat 1 of one seed are one cluster: 100 and -20 must average to +40, not sit apart."""
    rows = [row(7, 0, 1100, 1000), row(7, 1, 1000, 1020)]
    summary = iep.edge_summary(rows, OURS, RIVAL)
    assert summary['cluster_count'] == 1
    assert summary['median_per_cluster'] == pytest.approx(40.0)


def test_legacy_rows_without_a_recorded_entry_are_droppable_and_counted():
    """Rows written before the entry fix carry no `entry`, so a reader must be able to exclude them and say how many."""
    rows = [row(1, 0, 2000, 1000, entry={OURS: 'agent', RIVAL: 'agent'}),
            row(1, 1, 2000, 1000, entry={OURS: 'agent', RIVAL: 'agent'}),
            row(2, 0, 2000, 1000), row(2, 1, 2000, 1000)]
    loose = iep.edge_summary(rows, OURS, RIVAL)
    strict = iep.edge_summary(rows, OURS, RIVAL, require_entry=True)
    assert loose['cluster_count'] == 2 and loose['lines'] == 4
    assert strict['cluster_count'] == 1 and strict['lines'] == 2
    assert strict['rows_without_recorded_entry'] == 2, 'the exclusion must stay visible in the report'


def test_a_below_sixty_four_cluster_edge_is_not_judged_against_the_coin_floor():
    """The 500 floor was measured at >=64 clusters; below that the answer is "not judged", never "excluded"."""
    assert 'NOT_JUDGED' in iep.verdict(900.0, 10.0, 32)
    assert iep.verdict(900.0, 10.0, 64) == 'STRICTLY_STRONGER'
    assert iep.verdict(-900.0, 10.0, 64) == 'STRICTLY_WEAKER'
    assert iep.verdict(120.0, 10.0, 64) == 'INDISTINGUISHABLE'
    assert iep.verdict(900.0, 900.0, 64) == 'UNRESOLVED_NEEDS_MORE_CLUSTERS'


def test_loss_depth_only_counts_clusters_that_lost():
    rows = [row(seed, seat, 1050 if seed % 2 == 0 else 950, 1000)
            for seed in range(10) for seat in (0, 1)]
    summary = iep.edge_summary(rows, OURS, RIVAL)
    assert summary['loss_cluster_median_depth'] == -50.0
    assert summary['cluster_win_share'] == 0.5


def test_quartiles_are_the_25th_and_75th_percentile_of_cluster_margins():
    rows = [row(seed, 0, 1000 + seed, 1000) for seed in range(1, 101)]
    summary = iep.edge_summary(rows, OURS, RIVAL)
    assert 24.0 <= summary['p25'] <= 27.0 and 74.0 <= summary['p75'] <= 77.0


def test_an_opponent_with_no_cached_rows_is_refused_rather_than_reported_as_zero(tmp_path):
    cache = write_cache(tmp_path, [row(1, 0, 1000, 900)])
    with pytest.raises(SystemExit, match='no cached rows'):
        iep.summarise_cache(cache, OURS, 'cccc3333cccc')
