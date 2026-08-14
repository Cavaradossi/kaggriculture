import json, glob, os, sys, traceback
sys.path.insert(0, os.getcwd())
from src.agent.contracts import RunMode, set_run_mode
import src.agent.policy as policy
set_run_mode(RunMode.LOCAL_DEV)

# Pick one of OUR episodes (real env observation structure)
cat = json.load(open("replay_catalog/submissions/55498624.json"))
ep = cat["episodes"][5]
eid = ep["episode_id"]
our_seat = (ep.get("our_seats") or [0])[0]
f = f"replay/submissions/55498624/episodes/episode-{eid}-replay.json"
d = json.load(open(f))
steps = d["steps"]
print(f"episode {eid} seat {our_seat} steps {len(steps)}")

fails = []
actions_seen = set()
for t in range(len(steps)):
    rec = steps[t][our_seat]
    obs = rec["observation"]
    try:
        act = policy.agent(obs, {})
    except Exception as e:
        fails.append((t, repr(e), traceback.format_exc()[-600:]))
        continue
    # validate shape
    if not isinstance(act, dict) or "farmer" not in act or "market" not in act:
        fails.append((t, f"BAD SHAPE {type(act)} {act}", ""))
        continue
    farmer = act.get("farmer")
    actions_seen.add(tuple(farmer) if isinstance(farmer, list) else farmer)

print(f"FAILURES: {len(fails)}")
for t, e, tb in fails[:5]:
    print(f"  step {t}: {e}")
    print(tb)
print("distinct farmer-actions sample:", list(actions_seen)[:10])
print("total distinct farmer actions:", len(actions_seen))
