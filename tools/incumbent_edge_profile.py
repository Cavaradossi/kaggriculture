"""Assemble every cached ladder edge of one byte into a single decision table, playing no games.

The ladder cache already holds thousands of mirrored games for the bytes we have uploaded, but the
repository has never read them as one table for a single byte, so "is there anything in hand that
beats the incumbent" was answered card by card. This tool reads only cache rows and delegates every
seat and margin rule to `oss_ladder.cluster_margins`, because that function's docstring records two
past re-implementations that silently dropped rows.

Nothing runs, writes to the cache, or uploads::

    python tools/incumbent_edge_profile.py --ours 36812d632b18 --out <report.json>
"""
from __future__ import annotations

import argparse
import json
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
DEFAULT_CACHE = ROOT / '.research' / 'oss_reproduce_20260921' / 'ladder'

COIN_FLOOR = 500.0
MIN_CLUSTERS_FOR_FLOOR = 64


def read_rows(cache: pathlib.Path, ours: str) -> dict:
    """Every cached line that names `ours`, grouped by the opponent on the other side."""
    edges = {}
    for path in sorted(cache.glob('*.json')):
        stem = path.stem.split('__')
        if len(stem) < 2 or ours not in stem[:2]:
            continue
        row = json.loads(path.read_text(encoding='utf-8'))
        others = {row.get('left'), row.get('right')} - {ours}
        if len(others) != 1:
            continue
        edges.setdefault(others.pop(), []).append(row)
    return edges


def verdict(median, se, clusters, floor=COIN_FLOOR, minimum=MIN_CLUSTERS_FOR_FLOOR):
    """Three states, never two: below 64 clusters the coin floor may not be quoted at all."""
    if clusters < minimum:
        return 'NOT_JUDGED_BELOW_%d_CLUSTERS' % minimum
    if abs(median) > floor and abs(median) > 2 * se:
        return 'STRICTLY_STRONGER' if median > 0 else 'STRICTLY_WEAKER'
    if abs(median) <= floor:
        return 'INDISTINGUISHABLE'
    return 'UNRESOLVED_NEEDS_MORE_CLUSTERS'


def percentiles(margins):
    """25th and 75th percentile of cluster margins, or blanks below eight clusters."""
    if len(margins) < 8:
        return None, None
    cuts = statistics.quantiles(margins, n=100)
    return round(cuts[24], 1), round(cuts[74], 1)


def edge_summary(rows, ours, rival, require_entry=False):
    """Median-over-clusters margin of `ours` over `rival`, with the spread the gate needs."""
    kept = [row for row in rows if (row.get('entry') or {}).get(rival)] if require_entry else list(rows)
    margins = sorted(cluster_margins_for(kept, ours, rival).values())
    clusters = len(margins)
    if not clusters:
        raise SystemExit('%s has no usable cached rows against %s' % (ours, rival))
    sd = statistics.stdev(margins) if clusters > 1 else 0.0
    se = sd / clusters ** 0.5
    losses = [m for m in margins if m < 0]
    return {'opponent': rival, 'lines': len(kept), 'cluster_count': clusters,
            'rows_without_recorded_entry': sum(1 for row in rows if not (row.get('entry') or {}).get(rival)),
            'median_per_cluster': round(statistics.median(margins), 1),
            'mean_per_cluster': round(statistics.mean(margins), 1),
            'cluster_sd': round(sd, 1), 'cluster_se': round(se, 1), 'two_se': round(2 * se, 1),
            'cluster_win_share': round(sum(1 for m in margins if m > 0) / clusters, 3),
            'cluster_tie_share': round(sum(1 for m in margins if m == 0) / clusters, 3),
            'cluster_loss_share': round(len(losses) / clusters, 3),
            'p25': percentiles(margins)[0], 'p75': percentiles(margins)[1],
            'loss_cluster_median_depth': (round(statistics.median(losses), 1) if losses else None),
            'verdict': verdict(statistics.median(margins), se, clusters)}


def cluster_margins_for(rows, ours, rival):
    from tools.oss_ladder import cluster_margins
    return cluster_margins(rows, ours, rival)


def summarise_cache(cache, ours, rival, require_entry=False):
    rows = read_rows(pathlib.Path(cache), ours).get(rival)
    if not rows:
        raise SystemExit('%s has no cached rows against %s in %s' % (ours, rival, cache))
    return edge_summary(rows, ours, rival, require_entry=require_entry)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--ours', required=True, help='content hash of the byte to read edges for')
    parser.add_argument('--cache', type=pathlib.Path, default=DEFAULT_CACHE)
    parser.add_argument('--rivals', default='', help='comma list; defaults to every cached opponent')
    parser.add_argument('--min-clusters', type=int, default=MIN_CLUSTERS_FOR_FLOOR)
    parser.add_argument('--require-entry', action='store_true',
                        help='drop legacy rows that never recorded which callable was bound')
    parser.add_argument('--out', type=pathlib.Path)
    args = parser.parse_args(argv)

    # Names come from the staged payload tree, which a linked worktree does not carry. Losing the
    # label must not lose the edge table, so the reason goes into the report instead of a traceback.
    try:
        from tools.oss_ladder import build_registry, display_names
        names = display_names(build_registry())
        names_error = None
    except Exception as exc:
        names, names_error = {}, '%s: %s' % (type(exc).__name__, exc)
    edges = read_rows(args.cache, args.ours)
    wanted = [s for s in args.rivals.split(',') if s] or sorted(edges)
    report = {'kind': 'incumbent_edge_profile', 'ours': args.ours, 'ours_name': names.get(args.ours),
              'cache': str(args.cache), 'cache_lines': sum(len(v) for v in edges.values()),
              'coin_floor': COIN_FLOOR, 'min_clusters_for_floor': MIN_CLUSTERS_FOR_FLOOR,
              'require_entry': args.require_entry, 'names_unavailable': names_error, 'edges': []}
    for rival in wanted:
        if rival not in edges:
            raise SystemExit('%s has no cached rows against %s' % (args.ours, rival))
        summary = edge_summary(edges[rival], args.ours, rival, require_entry=args.require_entry)
        if summary['cluster_count'] >= args.min_clusters:
            summary['opponent_name'] = names.get(rival)
            report['edges'].append(summary)
    report['edges'].sort(key=lambda e: -e['median_per_cluster'])
    text = json.dumps(report, ensure_ascii=False, indent=1) + '\n'
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding='utf-8')
    sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
