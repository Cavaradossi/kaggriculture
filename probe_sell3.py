#!/usr/bin/env python3
"""Bound the FERTILIZER-monetization lever: fert-only sell with reserve fractions
{0.0,0.25,0.5,0.75}. Grain-selling already proven harmful; here we find the MAX
capturable cash from fert surplus so we know the lever's ceiling.
"""
from __future__ import annotations
import json, os, sys, datetime
ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path: sys.path.insert(0, ROOT)
from kaggle_environments import make
from src.agent.contracts import RunMode, set_run_mode
from src.agent.policy import reset_sessions
from tools.day_boundary_compiler import act_with_intent
from tools.teacher_vs_replay import file_replay_agent

SRC = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/falsify_yarn14_vs_tetsuya8.json")
OUTDIR = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier")
SEEDS = [79121154, 959074148, 283295489, 1477989158]
MAX_ORDERS = 10

def get_money(env, p):
    f = env.state[0].observation["farms"][p]
    return float(f.get("money",0) if isinstance(f,dict) else getattr(f,"money",0))

def augment(action, obs, frac):
    a = dict(action); mkt = list(a.get("market") or [])
    priv = obs.get("private") if isinstance(obs,dict) else getattr(obs,"private",None)
    shed = (priv or {}).get("shed") or {}
    q = int(shed.get("FERTILIZER",0) or 0)
    if q>0:
        sell = q - int(q*frac)
        if sell>0 and len(mkt)+1<=MAX_ORDERS:
            mkt.append(["SELL","FERTILIZER",sell])
    a["market"]=mkt; return a

def run(seed, game, frac):
    set_run_mode(RunMode.LOCAL_DEV); reset_sessions()
    env = make("kaggriculture", configuration={"seed":int(seed)}); env.reset()
    opp = file_replay_agent(game["replay_path"], int(game["replay_seat"]))
    our=1; last=-1; traj=[]
    while not env.done:
        o0,o1 = env.state[0].observation, env.state[1].observation
        cfg=env.configuration
        a0=opp(o0,cfg); a1=act_with_intent(o1,cfg,{},player=our)
        if frac is not None: a1=augment(a1,o1,frac)
        env.step([a0,a1])
        ob=env.state[our].observation
        d=int(ob.get("day",0) if isinstance(ob,dict) else getattr(ob,"day",0))
        if d!=last:
            last=d; traj.append({"day":d,"our":round(get_money(env,our),0)})
    from tools.obs_codec import terminal_rewards
    r=terminal_rewards(env)
    return {"margin":float(r[our]-r[1-our]),"traj":traj}

FRACS=[None,0.0,0.25,0.5,0.75]
def main():
    src=json.load(open(SRC)); games={g["replay_seed"]:g for g in src["games"]}
    out={}
    print("%-12s "%"seed"+" ".join("%14s"%("pure" if f is None else "fert_r%.2f"%f) for f in FRACS))
    for seed in SEEDS:
        g=games[seed]; row={}
        for f in FRACS:
            row[f]=run(seed,g,f)["margin"]
        out[str(seed)]={("pure" if f is None else "fert_r%.2f"%f):row[f] for f in FRACS}
        best=max((row[f] for f in FRACS if f is not None), default=row[None])
        print("%-12d "%seed+" ".join("%14.0f"%row[f] for f in FRACS)+"  best_fert=%.0f"%best)
    json.dump(out, open(os.path.join(OUTDIR,"probe_sell3_summary.json"),"w"), indent=1)
    print("wrote probe_sell3_summary.json")
if __name__=="__main__":
    raise SystemExit(main())
