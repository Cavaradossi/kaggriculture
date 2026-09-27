"""Frozen tune-based selection, then one validation pass and paired group bootstrap."""
from __future__ import annotations

import time
from collections import Counter

import numpy as np
import torch

from .common import WORK, RESULTS, DATES, read, write, digest, evidence, code_hash
from .data import Corpus,Scaler,matrix
from .model import ValueModel
from .training import setup,metrics,predict,ridge_predict,rho_columns,save_torch


def evaluate():
    target=RESULTS/'evaluation.json'
    if target.exists(): return read(target)
    started=time.monotonic()
    manifest,prep=read(RESULTS/'split.json'),read(RESULTS/'preprocessing.json')
    runs={arch:[read(RESULTS/'runs'/f'{arch}-seed-{seed}.json') for seed in range(3)] for arch in ('static','history')}
    if any(r['status']!='COMPLETE' or len(r['records'])<20 for rs in runs.values() for r in rs):
        raise ValueError('six formal runs have not completed')
    if any(r['manifest']!=manifest['sha256'] or r['preprocessing']!=prep['sha256'] or r['code_hash']!=code_hash()
           for rs in runs.values() for r in rs):
        raise ValueError('formal matrix input/code drift')
    means={arch:float(np.mean([r['best']['spearman'] for r in rs])) for arch,rs in runs.items()}
    selected='history' if means['history']-means['static']>=.01 else 'static'
    import hashlib
    checkpoint_hashes={str(seed):hashlib.sha256((WORK/'checkpoints'/f'{selected}-seed-{seed}.pt').read_bytes()).hexdigest() for seed in range(3)}
    selection=evidence('frozen_model_selection','python -m tools.late_value_learning evaluate',
                       architecture=selected,tune_means=means,split_hash=manifest['sha256'],checkpoints=checkpoint_hashes)
    selection_path=RESULTS/'selection.json'
    if selection_path.exists():
        old=read(selection_path)
        if any(old[k]!=selection[k] for k in ('architecture','tune_means','split_hash','checkpoints')):
            raise ValueError('selection drift after validation lock')
    else: write(selection_path,selection)
    bundle_path=WORK/'frozen_ensemble.pt'
    if not bundle_path.exists():
        states=[]
        for seed in range(3):
            saved=torch.load(WORK/'checkpoints'/f'{selected}-seed-{seed}.pt',weights_only=False,map_location='cpu')
            states.append(saved['best_state'])
        save_torch(bundle_path,dict(architecture=selected,states=states,scaler=prep['scaler'],S=prep['S'],
                                   split_hash=manifest['sha256'],code_hash=code_hash(),label='remaining cash margin',
                                   ensemble='equal average of three independently trained seeds'))
    setup(0)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    corpus,scaler=Corpus(manifest),Scaler(prep['scaler'])
    ids=corpus.ids('validation')
    prediction_path=WORK/'validation_predictions.npz'
    if prediction_path.exists():
        with np.load(prediction_path) as f: y,pred,baseline,clock,meta=[f[k] for k in ('y','pred','baseline','clock','meta')]
    else:
        if (RESULTS/'validation_started.json').exists():
            raise ValueError('validation interrupted before prediction receipt; do not silently rerun')
        write(RESULTS/'validation_started.json',evidence('one_time_validation_lock','python -m tools.late_value_learning evaluate',selection_hash=digest(read(selection_path))))
        x,y,meta=matrix(corpus,ids)
        preds=[]
        for seed in range(3):
            saved=torch.load(WORK/'checkpoints'/f'{selected}-seed-{seed}.pt',weights_only=False,map_location='cpu')
            model=ValueModel(selected=='history').to(device);model.load_state_dict(saved['best_state'])
            preds.append(predict(model,corpus,ids,scaler,prep['S'],device))
        pred=np.mean(preds,axis=0)
        baseline=ridge_predict(prep['structured_ridge'],x)
        clock=ridge_predict(prep['clock_ridge'],x[:,[0,1,44]])
        np.savez_compressed(prediction_path,y=y,pred=pred,baseline=baseline,clock=clock,meta=meta)
    y,pred,baseline,clock=[v.reshape(-1,72) for v in (y,pred,baseline,clock)]
    date_counts=Counter(corpus.rows[eid]['date'] for eid in ids)
    groups={}
    for i,eid in enumerate(ids): groups.setdefault(corpus.rows[eid]['group'],[]).append(i)
    keys=sorted(groups)
    rng=np.random.default_rng(0)
    deltas=[]
    missing_date_draws=0
    while len(deltas)<1000:
        if time.monotonic()-started>=900: raise RuntimeError('EVALUATION_RESOURCE_LIMIT')
        idx=np.asarray([i for key in rng.choice(keys,len(keys),replace=True) for i in groups[key]])
        sampled_counts=Counter(corpus.rows[ids[i]]['date'] for i in idx)
        if set(sampled_counts)!=set(date_counts):
            missing_date_draws+=1
            continue
        weights=np.asarray([date_counts[corpus.rows[ids[i]]['date']]/sampled_counts[corpus.rows[ids[i]]['date']] for i in idx])
        delta=(rho_columns(y[idx],pred[idx],weights)-rho_columns(y[idx],baseline[idx],weights)).mean()
        deltas.append(float(delta))
    interval=np.quantile(deltas,[.025,.975]).tolist()
    by_date={d:metrics(y[[i for i,e in enumerate(ids) if corpus.rows[e]['date']==d]],
                       pred[[i for i,e in enumerate(ids) if corpus.rows[e]['date']==d]]) for d in DATES}
    report=evidence('frozen_validation_result','python -m tools.late_value_learning evaluate',
                    engineering='TRAINING_VALIDATION_COMPLETE',
                    predictive_signal='PREDICTIVE_SIGNAL_SUPPORTED' if interval[0]>0 else 'NOT_DEMONSTRATED',
                    selected=selected,tune_means=means,ensemble=metrics(y,pred),structured_ridge=metrics(y,baseline),
                    clock_ridge=metrics(y,clock),zero=metrics(y,np.zeros_like(y)),by_date=by_date,
                    delta_spearman=metrics(y,pred)['spearman']-metrics(y,baseline)['spearman'],
                    paired_group_bootstrap_95=interval,bootstrap_replicates=1000,groups=len(groups),
                    missing_date_bootstrap_draws=missing_date_draws,
                    date_weights={d:c/len(ids) for d,c in date_counts.items()},
                    validation_teams=sorted({t for eid in ids for t in corpus.rows[eid]['teams']}),
                    seed_tune_spearman={a:[r['best']['spearman'] for r in rs] for a,rs in runs.items()},
                    split_hash=manifest['sha256'],elapsed=time.monotonic()-started,
                    model_bundle=str(bundle_path),model_bundle_sha256=hashlib.sha256(bundle_path.read_bytes()).hexdigest(),
                    scope='recent three-day mixed distribution; no theta effect or promotion claim')
    write(target,report)
    return report
