"""Real-data overfit, process-restart equivalence and two-model workflow smoke."""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import time

import numpy as np
import torch

from .common import WORK, RESULTS, evidence, read, write, code_hash
from .data import Corpus, Scaler, collate
from .model import ValueModel, optimizer
from .training import setup, Sampler, step, checkpoint, save_torch, restore_rng, train, predict


def resume_worker(architecture, phase):
    manifest,prep=read(RESULTS/'split.json'),read(RESULTS/'preprocessing.json')
    setup(0)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    corpus,scaler=Corpus(manifest),Scaler(prep['scaler'])
    ids=corpus.ids('train')[:16]
    model=ValueModel(architecture=='history').to(device)
    opt,sampler=optimizer(model),Sampler(ids,0)
    identity=dict(split=manifest['sha256'],prep=prep['sha256'],architecture=architecture)
    path=WORK/'smoke'/f'{architecture}-{phase}.pt'
    losses,selections=[],[]
    count=32 if phase=='continuous' else 16
    if phase=='resumed':
        saved=torch.load(WORK/'smoke'/f'{architecture}-half.pt',weights_only=False,map_location='cpu')
        if saved['identity']!=identity: raise ValueError('resume input drift')
        model.load_state_dict(saved['model']);opt.load_state_dict(saved['optimizer'])
        sampler.restore(saved['sampler']);restore_rng(saved['rng'])
        losses,selections=saved['losses'],saved['selections']
    for _ in range(count):
        loss,selection=step(model,opt,corpus,sampler,scaler,prep['S'],device)
        losses.append(loss);selections.append(selection)
    save_torch(path,checkpoint(model,opt,sampler,identity,losses=losses,selections=selections))


def run():
    path=RESULTS/'smoke.json'
    if path.exists() and read(path).get('passed') and read(path).get('code_hash')==code_hash():
        return read(path)
    started=time.monotonic()
    manifest,prep=read(RESULTS/'split.json'),read(RESULTS/'preprocessing.json')
    corpus,scaler=Corpus(manifest),Scaler(prep['scaler'])
    if len(corpus.ids('train'))<16 or len(corpus.ids('tune'))<8:
        report=evidence('training_smoke','python -m tools.late_value_learning smoke',passed=False,status='DATA_INSUFFICIENT')
        write(path,report);return report
    setup(0)
    device='cuda' if torch.cuda.is_available() else 'cpu'
    results=[]
    # These are frozen train rows, never validation or a data-dependent selection.
    samples=[corpus.sample(eid,0) for eid in corpus.ids('train')[:16]]
    batch=collate(samples,scaler,device)
    for architecture in ('static','history'):
        setup(0)
        model=ValueModel(architecture=='history',dropout=0).to(device)
        opt=optimizer(model,lr=1e-3,weight_decay=0)
        initial=None
        for iteration in range(500):
            if time.monotonic()-started>=900: raise RuntimeError('SMOKE_RESOURCE_LIMIT')
            opt.zero_grad(set_to_none=True)
            loss=torch.nn.functional.smooth_l1_loss(model(batch),batch['target']/prep['S'])
            if initial is None: initial=float(loss.detach())
            loss.backward();torch.nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True);opt.step()
            with torch.no_grad():
                final=float(torch.nn.functional.smooth_l1_loss(model(batch),batch['target']/prep['S']))
            if final<=initial*.2: break
        if final>initial*.2: raise ValueError(f'{architecture} failed real micro-overfit')
        for phase in ('continuous','half','resumed'):
            subprocess.run([sys.executable,'-m','tools.late_value_learning','resume-worker','--architecture',architecture,'--phase',phase],
                           check=True,timeout=max(1,900-(time.monotonic()-started)),env=os.environ.copy())
        a=torch.load(WORK/'smoke'/f'{architecture}-continuous.pt',weights_only=False,map_location='cpu')
        b=torch.load(WORK/'smoke'/f'{architecture}-resumed.pt',weights_only=False,map_location='cpu')
        exact=(a['losses']==b['losses'] and a['selections']==b['selections'] and
               all(torch.equal(a['model'][k],b['model'][k]) for k in a['model']))
        if not exact: raise ValueError('process restart is not bit-exact')
        report=train(architecture,0,max_seconds=max(1,900-(time.monotonic()-started)),smoke=True)
        if report['status']!='COMPLETE': raise RuntimeError('workflow smoke incomplete')
        saved=torch.load(WORK/'checkpoints'/f'smoke-{architecture}-seed-0.pt',weights_only=False,map_location='cpu')
        model=ValueModel(architecture=='history').to(device);model.load_state_dict(saved['best_state'])
        one=predict(model,corpus,corpus.ids('tune')[:8],scaler,prep['S'],device)
        reload_model=ValueModel(architecture=='history').to(device);reload_model.load_state_dict(saved['best_state'])
        two=predict(reload_model,corpus,corpus.ids('tune')[:8],scaler,prep['S'],device)
        if not np.array_equal(one,two): raise ValueError('reload prediction mismatch')
        results.append(dict(architecture=architecture,micro_initial=initial,micro_final=final,steps=iteration+1,
                            process_resume_bit_exact=exact,reload_exact=True,workflow_epochs=len(report['records'])))
    report=evidence('training_smoke','python -m tools.late_value_learning smoke',passed=True,
                    results=results,elapsed=time.monotonic()-started,split_hash=manifest['sha256'],preprocessing_hash=prep['sha256'],code_hash=code_hash())
    write(path,report)
    return report
