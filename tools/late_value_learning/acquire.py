"""Resumable official file acquisition. Never opens an excluded episode."""
from __future__ import annotations

import csv
import io
import random
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from tools.kaggle_cli import run_kaggle, repository_roots
from tools import replay_io
from .common import DATES, ROOT, WORK, RESULTS, digest, evidence, read, write


def query(args):
    result = run_kaggle(*args, timeout=60)
    return evidence('official_cli_response', 'kaggle ' + ' '.join(args), stdout=result.stdout)


def exclusion_ids():
    # Metadata only, including older registries. Never scan raw payloads for split labels.
    ids = set()
    sources = []
    def walk(value, sealed=False):
        if isinstance(value, dict):
            sealed = sealed or value.get('split') in ('holdout', 'sealed', 'test')
            if sealed and value.get('episode_id') is not None:
                ids.add(int(value['episode_id']))
            for key, child in value.items():
                flag = sealed or 'holdout' in key.lower() or 'sealed' in key.lower()
                if flag and isinstance(child, list) and 'id' in key.lower():
                    ids.update(int(x) for x in child if str(x).isdigit() and int(x) > 100000000)
                walk(child, flag)
        elif isinstance(value, list):
            for child in value:
                walk(child, sealed)
    paths = list((ROOT / 'src/agent/experiments/prereg').glob('*.json'))
    paths += list((ROOT / 'replay_catalog').rglob('*.json'))
    paths += list((ROOT / 'src/agent/experiments/results').glob('*/collection_manifest.json'))
    for path in sorted(paths):
        value = read(path)
        before = set(ids)
        walk(value)
        if ids != before:
            sources.append(dict(path=str(path.relative_to(ROOT)), sha256=digest(value)))
    return evidence('sealed_episode_exclusions', 'metadata-only recursive split/holdout ID extraction',
                    ids=sorted(ids), sources=sources)


def freeze():
    target = RESULTS / 'sources.json'
    if target.exists():
        return read(target)
    top = query(['competitions', 'leaderboard', 'kaggriculture', '--show', '--page-size', '50', '--csv'])
    lines = top['stdout'].splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith('teamId,'))
    rows = list(csv.DictReader(io.StringIO('\n'.join(x for x in lines[start:]
                                                    if x and not x.startswith('Next Page')))))
    rows = [r for r in rows if r.get('teamId', '').isdigit()]
    if len(rows) != 50 or len({r['teamId'] for r in rows}) != 50:
        raise ValueError('incomplete top-50 response')
    if len({r['teamName'] for r in rows}) != 50:
        raise ValueError('ambiguous team-name mapping')
    top['teams'] = rows
    top['sha256'] = digest(top['stdout'])
    listings = {}
    for date in DATES:
        pages, files, token, visited = [], [], '', set()
        while True:
            args = ['datasets', 'files', 'kaggle/kaggriculture-episodes-' + date, '--csv', '--page-size', '200']
            if token:
                args += ['--page-token', token]
            page = query(args)
            pages.append(page)
            for line in page['stdout'].splitlines():
                m = re.match(r'^(\d+)\.json,(\d+),', line)
                if m:
                    files.append(dict(episode_id=int(m[1]), bytes=int(m[2]), date=date))
            tokens = re.findall(r'^Next Page Token = (\S+)', page['stdout'], re.M)
            token = tokens[-1] if tokens else ''
            if not token:
                break
            if token in visited:
                raise ValueError('pagination loop')
            visited.add(token)
        if not files or len({r['episode_id'] for r in files}) != len(files):
            raise ValueError('empty/duplicate listing')
        listings[date] = dict(pages=pages, files=files, complete=True, sha256=digest(files))
    result = evidence('frozen_teacher_and_official_listings', 'python -m tools.late_value_learning.acquire freeze',
                      top50=top, listings=listings, exclusions=exclusion_ids())
    result['sha256'] = digest(result)
    write(target, result)
    return result


def candidate_paths():
    from .audit import catalog_hashes
    verified = catalog_hashes()
    found = {}
    for root in repository_roots():
        for path in (Path(root) / 'replay').rglob('*'):
            if path.is_file() and re.search(r'\.json(?:\.gz)?$', path.name):
                match = re.search(r'(\d{8,10})', path.name)
                if match and int(match[1]) in verified:
                    found.setdefault(int(match[1]), path)
    return found


def safe_load(path, episode_id, exclusions):
    if episode_id in exclusions:
        raise ValueError('SEALED_ID_REFUSED_BEFORE_OPEN')
    obj = replay_io.load_episode(str(path))
    if int(obj['info']['EpisodeId']) != episode_id:
        raise ValueError('episode identity mismatch')
    return obj


def collect(max_seconds=60):
    segment_start=time.monotonic()
    from .features import extract_episode
    WORK.mkdir(parents=True, exist_ok=True)
    sources = freeze()
    statepath = WORK / 'acquisition.json'
    state = read(statepath) if statepath.exists() else dict(elapsed=0., charged_bytes=0, rows=[], cursor=0)
    if state.get('source_hash', sources['sha256']) != sources['sha256']:
        raise ValueError('source drift')
    state['source_hash'] = sources['sha256']
    if state.get('finished'):
        print('acquisition already finished', flush=True)
        return
    available = candidate_paths()
    excluded = set(sources['exclusions']['ids'])
    teams = {r['teamName']: int(r['teamId']) for r in sources['top50']['teams']}
    queue = []
    for date in DATES:
        files = list(sources['listings'][date]['files'])
        random.Random(0).shuffle(files)
        queue.append(files)
    # Interleave dates; local cache is used for a selected file, never to bias quality.
    order = [queue[d][i] for i in range(max(map(len, queue))) for d in range(3) if i < len(queue[d])]
    start = segment_start
    downloads = ThreadPoolExecutor(max_workers=4)
    pending = {}
    def download(item):
        path = WORK/'raw'/f"{item['episode_id']}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        args = ['datasets','download','-p',str(path.parent),'-q','-f',path.name,
                'kaggle/kaggriculture-episodes-'+item['date']]
        run_kaggle(*args,timeout=60)
        return path, 'kaggle '+' '.join(args)
    def prefetch(counts):
        # Network I/O overlaps, but raw decoding remains single-episode.
        for entry in order[state['cursor']:state['cursor']+6]:
            eid = entry['episode_id']
            if eid in available or eid in excluded or eid in pending or counts[entry['date']]>=128:
                continue
            path=WORK/'raw'/f'{eid}.json'
            if path.exists() and str(eid) in state.get('completed_downloads',{}):
                continue
            if len(pending)>=4 or state['charged_bytes']+entry['bytes']>30_000_000_000:
                break
            state['charged_bytes']+=entry['bytes']
            write(statepath,state)  # Reservation survives child/process interruption.
            pending[eid]=downloads.submit(download,entry)
    try:
        # Early cached files must have a catalog proof or be verified against a fresh
        # official single-file download. Never silently discard them by outcome.
        from .audit import catalog_hashes
        known=catalog_hashes()
        for cached in state['rows']:
            if not cached.get('source','').startswith('verified local'):
                continue
            eid=cached['episode_id']
            if any(h==cached['sha256'] for h,_ in known.get(eid,[])):
                continue
            if time.monotonic()-start>=max_seconds:
                return
            if state['charged_bytes']+cached['bytes']>30_000_000_000:
                raise RuntimeError('budget cannot verify uncataloged local cache')
            state['charged_bytes']+=cached['bytes']
            write(statepath,state)
            official,source=download(cached)
            try:
                if replay_io.sha256_file(str(official))!=cached['sha256']:
                    raise ValueError(f'official/local payload mismatch {eid}')
                cached.update(source=source,local_cache_reverified=True)
            finally:
                if official.exists(): official.unlink()
            write(statepath,state)
        while state['cursor'] < len(order):
            counts = {d: sum(r.get('accepted', False) and r['date'] == d for r in state['rows']) for d in DATES}
            if min(counts.values()) >= 128:
                state.update(finished=True, stop='TARGET_REACHED')
                break
            elapsed = state['elapsed'] + time.monotonic() - start
            if elapsed >= 7200 or state['charged_bytes'] >= 30_000_000_000 or shutil.disk_usage(WORK).free < 60_000_000_000:
                state.update(finished=True, stop='RESOURCE_LIMIT')
                break
            if time.monotonic() - start >= max_seconds:
                break
            prefetch(counts)
            item = order[state['cursor']]
            eid, date = item['episode_id'], item['date']
            if counts[date] >= 128:
                state['cursor'] += 1
                continue
            row = dict(item, accepted=False)
            owned_path = None
            try:
                if eid in excluded:
                    raise ValueError('SEALED_ID_REFUSED_BEFORE_OPEN')
                path = available.get(eid)
                source = 'verified local cache, official membership from sources.json'
                if path is not None:
                    from .audit import catalog_hashes
                    if replay_io.sha256_file(str(path)) not in {h for h,_ in catalog_hashes().get(eid,[])}:
                        raise ValueError('local catalog hash drift')
                if path is None:
                    path = WORK / 'raw' / f'{eid}.json'
                    owned_path = path
                    if eid in pending:
                        path,source=pending.pop(eid).result()
                    elif path.exists() and str(eid) in state.get('completed_downloads',{}):
                        source=state['completed_downloads'].pop(str(eid))
                    else:
                        if state['charged_bytes']+item['bytes']>30_000_000_000:
                            state.update(finished=True,stop='DOWNLOAD_LIMIT')
                            break
                        state['charged_bytes']+=item['bytes']
                        write(statepath,state)
                        path,source=download(item)
                obj = safe_load(path, eid, excluded)
                names = obj['info']['TeamNames']
                if len(names) != 2 or any(n not in teams for n in names):
                    raise ValueError('NOT_BOTH_FROZEN_TOP50')
                tids = [teams[n] for n in names]
                if len(set(tids)) != 2 or 16658365 in tids:
                    raise ValueError('SELF_OR_OWN_TEAM')
                data, trajectory = extract_episode(obj)
                import numpy as np
                shard = WORK / 'features' / f'{eid}.npz'
                shard.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(shard, **data)
                row.update(accepted=True, teams=tids, names=names, sha256=replay_io.sha256_file(str(path)),
                           shard=str(shard), shard_sha256=__import__('hashlib').sha256(shard.read_bytes()).hexdigest(),
                           trajectory=trajectory, source=source, captured_at=evidence('', '')['captured_at'],
                           kind='validated_official_episode', raw_path=str(path), rows=72)
            except Exception as exc:
                row['reason'] = type(exc).__name__ + ': ' + str(exc)[:400]
            finally:
                # Only task-owned downloads; source cache never touched.
                if owned_path is not None and owned_path.exists():
                    owned_path.unlink()
            state['rows'].append(row)
            state['cursor'] += 1
            write(statepath, state)
            print(dict(episode=eid, date=date, accepted=row['accepted'], reason=row.get('reason'), counts=counts), flush=True)
        else:
            state.update(finished=True, stop='LISTINGS_EXHAUSTED')
    finally:
        for eid,future in pending.items():
            try:
                _,source=future.result()
                state.setdefault('completed_downloads',{})[str(eid)]=source
            except Exception as exc:
                state.setdefault('prefetch_failures',[]).append(dict(episode_id=eid,error=str(exc)[:200]))
        downloads.shutdown(wait=True)
        state['elapsed'] += time.monotonic() - start
        write(statepath, state)
        write(RESULTS / 'acquisition.json', evidence('acquisition_audit',
              f'python -m tools.late_value_learning.acquire collect --max-seconds {max_seconds}', **state))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('stage', choices=['freeze', 'collect'])
    parser.add_argument('--max-seconds', type=float, default=60)
    args = parser.parse_args()
    if args.stage == 'freeze':
        result = freeze()
        print({d: len(result['listings'][d]['files']) for d in DATES})
        print('excluded IDs', len(result['exclusions']['ids']))
    else:
        collect(args.max_seconds)
