import json, os, sys, traceback
sys.path.insert(0, os.getcwd())
from src.agent.contracts import RunMode, set_run_mode
import src.agent.policy as policy
set_run_mode(RunMode.LOCAL_DEV)

cat = json.load(open("replay_catalog/submissions/55498624.json"))
# pick an episode where our_seat == 0 (has 'step' field)
target = None
for e in cat["episodes"]:
    if (e.get("our_seats") or [None])[0] == 0:
        target = e; break
eid = target["episode_id"]; our_seat = 0
f = f"replay/submissions/55498624/episodes/episode-{eid}-replay.json"
d = json.load(open(f)); steps = d["steps"]
print(f"episode {eid} seat {our_seat} steps {len(steps)}")

fails = []; distinct = {}
for t in range(len(steps)):
    obs = steps[t][our_seat]["observation"]
    try:
        act = policy.agent(obs, {})
    except Exception as e:
        fails.append((t, repr(e))); continue
    fa = tuple(act.get("farmer") or ["PASS"]) if isinstance(act, dict) else ("BAD",)
    distinct[fa] = distinct.get(fa, 0) + 1
    if t in (0,1,50,200,500):
        print(f"  t={t} farmer={act.get('farmer')} hands={len(act.get('hands',[]))} market={len(act.get('market',[]))}")
print("FAILURES:", len(fails))
for t,e in fails[:5]: print("  ", t, e)
top = sorted(distinct.items(), key=lambda kv: -kv[1])[:12]
print("top farmer-actions:", top)
print("total distinct farmer actions:", len(distinct))
