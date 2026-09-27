"""Before-training source, feature, split and own-tape overlap audit."""
from __future__ import annotations

import hashlib
from functools import lru_cache
from collections import Counter
from pathlib import Path

import numpy as np

from tools import replay_io
from .common import ROOT,WORK,RESULTS,DATES,digest,read,write,evidence
from .features import informative_action


@lru_cache(maxsize=1)
def catalog_hashes():
    result={}
    paths=list((ROOT/'replay_catalog').rglob('*.json'))
    paths+=list((ROOT/'src/agent/experiments/results').glob('*/collection_manifest.json'))
    def visit(value,path):
        if isinstance(value,dict):
            if value.get('episode_id') and value.get('sha256'):
                result.setdefault(int(value['episode_id']),[]).append((value['sha256'],str(path.relative_to(ROOT))))
            for v in value.values(): visit(v,path)
        elif isinstance(value,list):
            for v in value: visit(v,path)
    for path in paths: visit(read(path),path)
    return result


def run(manifest):
    sources=read(RESULTS/'sources.json')
    exclusions=set(sources['exclusions']['ids'])
    membership={int(r['episode_id']):date for date in DATES for r in sources['listings'][date]['files']}
    top={int(r['teamId']) for r in sources['top50']['teams']}
    expected=catalog_hashes()
    group_splits={}
    failures=[]
    local_audits=[]
    for row in manifest['rows']:
        eid=row['episode_id']
        if eid in exclusions: failures.append(f'excluded ID {eid}')
        if membership.get(eid)!=row['date']: failures.append(f'date membership {eid}')
        if len(set(row['teams']))!=2 or not set(row['teams'])<=top or 16658365 in row['teams']:
            failures.append(f'teacher identity {eid}')
        if row['group'] in group_splits and group_splits[row['group']]!=row['split']:
            failures.append(f'split leakage {eid}')
        group_splits[row['group']]=row['split']
        shard=Path(row['shard'])
        if hashlib.sha256(shard.read_bytes()).hexdigest()!=row['shard_sha256']:
            failures.append(f'shard drift {eid}')
        with np.load(shard,allow_pickle=False) as data:
            if data['target'].shape!=(72,) or not np.isfinite(data['target']).all():
                failures.append(f'target shape/finite {eid}')
            if not np.array_equal(data['target'][::2],-data['target'][1::2]):
                failures.append(f'label antisymmetry {eid}')
            expected_meta=np.array([[d,h,s] for d in range(20,29) for h in (0,6,12,18) for s in (0,1)])
            if not np.array_equal(expected_meta,data['meta']): failures.append(f'anchor order {eid}')
        if row['source'].startswith('verified local'):
            proof=[p for h,p in expected.get(eid,[]) if h==row['sha256']]
            if not proof: failures.append(f'unverified local source {eid}')
            local_audits.append(dict(episode_id=eid,catalogs=proof,sha256=row['sha256']))
    # Compare to the frozen production action tapes, without opening historical sealed games.
    own_path=ROOT/'actions.json'
    tapes=read(own_path)
    own=[]
    for tape in tapes:
        hashes=set()
        for start in range(len(tape)-15):
            block=tape[start:start+16]
            if any(informative_action(a) for a in block): hashes.add(digest(block))
        own.append(hashes)
    overlaps=[]
    trajectories={r['episode_id']:r['trajectory'] for r in read(WORK/'acquisition.json')['rows'] if r['accepted']}
    for row in manifest['rows']:
        if digest(trajectories[row['episode_id']])!=row['trajectory_sha256']:
            failures.append(f'trajectory fingerprint drift {row["episode_id"]}')
        for seat,trajectory in enumerate(trajectories[row['episode_id']]):
            hashes=set(trajectory)
            hits=[len(hashes&t) for t in own]
            overlaps.append(dict(episode_id=row['episode_id'],seat=seat,
                                 matched_shingles=max(hits,default=0),shingles=len(hashes)))
    result=evidence('pretraining_corpus_audit','python -m tools.late_value_learning prepare',
                    passed=not failures,failures=failures,episodes=len(manifest['rows']),local_cache_audits=local_audits,
                    excluded_ids=len(exclusions),groups=len(group_splits),split_hash=manifest['sha256'],
                    own_tape_sha256=hashlib.sha256(own_path.read_bytes()).hexdigest(),own_tape_overlap=overlaps,
                    overlap_scope='Exact non-PASS 16-action shingles against 13 production tapes; not a proof of absence of all historical self-derived material.')
    write(RESULTS/'corpus_audit.json',result)
    if failures: raise ValueError('; '.join(failures[:8]))
    return result
