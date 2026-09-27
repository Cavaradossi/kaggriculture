import copy
import random

import numpy as np
import pytest
torch = pytest.importorskip('torch')
pytest.importorskip('scipy')

from tools.late_value_learning.acquire import safe_load
from tools.late_value_learning.data import split_groups, duplicate_groups, collate, Scaler
from tools.late_value_learning.features import encode, history, public_row, remaining_margin, extract_episode, PRODUCTS, ITEMS, CROPS
from tools.late_value_learning.model import ValueModel, optimizer
from tools.late_value_learning.training import Sampler, metrics, fit_ridge, ridge_predict


def observation(step=480, seat=0):
    farm = dict(money=3000., hands=[], farmer=[4,4], hires_today=0, unlocked_quadrants=['NW'],
                tiles=[[None if x<5 and y<5 else 'LOCKED' for x in range(10)] for y in range(10)])
    return dict(step=step, day=step//24,hour=step%24,player=seat,farms=[copy.deepcopy(farm),copy.deepcopy(farm)],
                market=dict(prices=dict(zip(PRODUCTS,[25,35,60,120,250,50,160,200,100])),
                            inventory=dict.fromkeys(PRODUCTS,10000)),town=dict(unlocked_shops=[]),
                private=dict(shed={},seeds={},inventories=[{}]))


def sample():
    s=encode(observation())
    s.update(history=np.zeros((16,26),np.float32),target=100.,meta=np.array([20,0,0]))
    return s


def test_sealed_refused_before_file_open(monkeypatch):
    monkeypatch.setattr('tools.replay_io.load_episode',lambda _: pytest.fail('opened sealed raw'))
    with pytest.raises(ValueError,match='SEALED'):
        safe_load('nonexistent',123,{123})


def test_group_split_reproducible_and_date_balanced():
    groups=[[dict(episode_id=d*1000+i,date=f'2026-09-{24+d}')] for d in range(3) for i in range(128)]
    a,counts=split_groups(groups,dict(train=256,tune=64,validation=64))
    b,_=split_groups(list(reversed(groups)),dict(train=256,tune=64,validation=64))
    assert a==b
    for count in counts.values():
        assert max(count.values())-min(count.values())<=1
    assert sorted(sum(c.values()) for c in counts.values())==[64,64,256]


def test_near_duplicate_cross_date_and_indivisible_group():
    rows=[dict(episode_id=i,date=f'2026-09-{24+i%3}',sha256=str(i),
               trajectory=[list(map(str,range(100 if i<2 else 200,200 if i<2 else 300))),[]]) for i in range(3)]
    groups=duplicate_groups(rows)
    assert sorted(map(len,groups))==[1,2]
    split,_=split_groups(groups,dict(train=2,tune=.5,validation=.5))
    assert next(r for r in split if r['episode_id']==0)['split']==next(r for r in split if r['episode_id']==1)['split']


def test_tiles_live_animals_empty_barns_units_and_seat():
    o=observation()
    o['farms'][0]['tiles'][0][:5]=[dict(kind='WEED'),dict(kind='COOP'),dict(kind='PASTURE',animal=None),
        dict(kind='PLANT',crop='MELON',planted_day=18,watered_today=True,consecutive_unwatered=0,
             max_lifespan_step=-1,fertilized_until_day=21,yield_units=4),
        dict(kind='PASTURE',animal='COW',placed_day=18,consecutive_unfed=1,fed_today=False,cared_today=True,
             fertilizer_available=True,yield_units=3)]
    o['private']['inventories'][0]['COW']=2
    o['farms'][0]['hands']=[[1,2]]*150
    o['private']['inventories'] += [{} for _ in range(150)]
    s=encode(o)
    assert s['global_'].shape==(75,)
    assert s['tiles'].shape==(2,100,34)
    assert np.all(s['tiles'][:,:,6:12].sum(-1)==1)
    assert s['bags'].shape==(151,16)
    assert s['bags'][0,14]==pytest.approx(.02)
    assert s['global_'][72]==pytest.approx(.02)
    o['player']=1
    o['private']=dict(shed={},seeds={},inventories=[{}])
    other=encode(o)
    assert np.array_equal(s['tiles'][0],other['tiles'][1])


@pytest.mark.parametrize('mutation',[lambda o:o.pop('private'),lambda o:o['farms'][0].update(tiles=[]),
    lambda o:o['private']['shed'].update(COW=float('nan')),lambda o:o.update(hour=5),
    lambda o:o['farms'][0]['tiles'][0].__setitem__(0,dict(kind='UNKNOWN'))])
def test_bad_observation_rejected(mutation):
    o=observation();mutation(o)
    with pytest.raises((ValueError,KeyError)):
        encode(o)


def test_history_day_reset_and_future_opponent_private_isolation():
    obs=[[observation(t,s) for s in (0,1)] for t in range(481)]
    for t,pair in enumerate(obs):
        for o in pair:
            o['farms'][0]['money']=3000+t*2
            o['farms'][1]['money']=3000+t
    h=history(obs,480,0)
    original=encode(obs[480][0])
    obs[480][1]['private']['inventories'][0]['COW']=10000
    obs += [[observation(481,s) for s in (0,1)]]
    assert np.array_equal(h,history(obs,480,0))
    assert np.array_equal(original['global_'],encode(obs[480][0])['global_'])
    assert h[-1,-1]==1 and h[-2,-1]==0
    assert h[-1,0]==pytest.approx(.0002)


def test_shared_public_reconstruction_only_same_row():
    row=[dict(observation=observation(480,s)) for s in (0,1)]
    del row[1]['observation']['farms']
    pair=public_row(row,480)
    assert pair[1]['player']==1 and pair[1]['farms']==pair[0]['farms']
    row[1]['observation']['day']=21
    with pytest.raises(ValueError): public_row(row,480)


@pytest.mark.parametrize('hist,count',[(False,14679),(True,17847)])
def test_network_shapes_updates_padding_and_eval(hist,count):
    torch.set_num_threads(2)
    torch.manual_seed(0)
    model=ValueModel(hist)
    assert sum(p.numel() for p in model.parameters())==count
    b=collate([sample(),sample()])
    model.eval()
    out=model(b)
    assert out.shape==(2,) and torch.isfinite(out).all()
    assert torch.equal(out,model(b))
    padded=dict(b)
    for k in ('own_units','opp_units','bags'):
        padded[k]=torch.cat([b[k],torch.ones((2,3,b[k].shape[-1]))*999],1)
        padded[k+'_mask']=torch.cat([b[k+'_mask'],torch.zeros((2,3),dtype=torch.bool)],1)
    assert torch.allclose(out,model(padded),atol=1e-6)
    opt=optimizer(model)
    old=model.head[-1].weight.detach().clone()
    (model(b)**2).mean().backward();opt.step()
    assert not torch.equal(old,model.head[-1].weight)


def test_scaler_preserves_inapplicable_fields():
    s=sample()
    scaled=Scaler({'tiles':{'20':[3.,2.]},'bags':{'4':[1.,2.]}}).apply(s)
    assert (scaled['tiles'][...,20]==0).all()
    assert np.array_equal(scaled['tiles'][...,:20],s['tiles'][...,:20])


def test_sampler_resume_and_episode_balancing():
    a=Sampler(list(range(35)),0)
    a.next();state=a.state()
    expected=a.next()
    b=Sampler(list(range(35)),99);b.restore(state)
    assert expected==b.next()
    for i in range(0,len(expected),4):
        assert len({eid for eid,_ in expected[i:i+4]})==1
        assert expected[i][1]//2==expected[i+1][1]//2


def test_ridge_and_metric_known_answers():
    rng=np.random.default_rng(1)
    x=rng.normal(size=(300,3));y=x[:,0]*3+x[:,2]*20
    pred=ridge_predict(fit_ridge(x,y),x)
    assert np.mean(abs(pred-y))<.1
    y=np.arange(5*72).reshape(5,72)
    assert metrics(y,y)['spearman']==pytest.approx(1)
    assert metrics(y,-y)['spearman']==pytest.approx(-1)
    assert metrics(y,np.zeros_like(y))['spearman']==0


def test_remaining_margin_exact_and_antisymmetric():
    current,final=[101.125,73.5],[999.25,1031.875]
    assert remaining_margin(current,final,0)==-60.25
    assert remaining_margin(current,final,1)==60.25
    assert remaining_margin(final,final,0)==0


def test_complete_episode_labels_and_cash_mismatch():
    steps=[]
    for t in range(720):
        row=[]
        for seat in (0,1):
            obs=observation(t,seat)
            obs['farms'][0]['money']=3000+t*2
            obs['farms'][1]['money']=3000+t
            row.append(dict(observation=obs,action={'farmer':['PASS'],'hands':[],'market':[]}))
        steps.append(row)
    episode=dict(steps=steps,statuses=['DONE','DONE'],configuration={},rewards=[4438,3719])
    data,trajectory=extract_episode(episode)
    assert data['target'][0]==239 and data['target'][1]==-239
    assert data['meta'][0].tolist()==[20,0,0]
    assert not any(trajectory)
    episode['rewards'][0]+=.0001
    with pytest.raises(ValueError,match='terminal cash'):
        extract_episode(episode)


def test_atomic_json_retries_windows_reader_lock(tmp_path,monkeypatch):
    from tools.late_value_learning import common
    original=common.os.replace
    calls=[]
    def intermittent(src,dst):
        calls.append(1)
        if len(calls)<3: raise PermissionError('transient reader lock')
        original(src,dst)
    monkeypatch.setattr(common.os,'replace',intermittent)
    common.write(tmp_path/'state.json',{'cursor':12})
    assert common.read(tmp_path/'state.json')=={'cursor':12}
    assert len(calls)==3
