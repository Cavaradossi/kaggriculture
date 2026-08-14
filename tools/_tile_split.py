import json, glob, os
from collections import defaultdict, Counter

def load(p):
    with open(p) as f: return json.load(f)

def episode_tiles(ep_path, seat):
    d = load(ep_path)
    agents = [a["Name"] for a in d["info"]["Agents"]]
    last = d["steps"][-1][seat]
    farm = last["observation"]["farms"][seat]
    crop = Counter(); animal = Counter(); locked = 0; total = 0
    for row in farm["tiles"]:
        if not isinstance(row, list): continue
        for c in row:
            total += 1
            if c is None: continue
            if isinstance(c, str):
                if c == "LOCKED": locked += 1
                continue
            if not isinstance(c, dict): continue
            if "crop" in c: crop[c["crop"]] += 1
            elif "animal" in c: animal[c["animal"]] += 1
    return farm["money"], crop, animal, locked, total

# OUR policy absolute split
cat = load("replay_catalog/submissions/55498624.json")
ep_map = {e["episode_id"]: e for e in cat["episodes"]}
crop_tot = Counter(); animal_tot = Counter(); bal = []
for f in sorted(glob.glob("replay/submissions/55498624/episodes/*.json")):
    eid = int(os.path.basename(f).replace("episode-","").replace("-replay.json",""))
    our_seats = ep_map[eid].get("our_seats") or []
    for s in our_seats:
        m, c, a, lk, tt = episode_tiles(f, s)
        bal.append(m); crop_tot.update(c); animal_tot.update(a)
ct = sum(crop_tot.values()); at = sum(animal_tot.values())
print("=== OUR POLICY (55498624) absolute tiles (final state, all our seats) ===")
print(f"  episodes/seats n={len(bal)} avgBal={sum(bal)/len(bal):.0f} median={sorted(bal)[len(bal)//2]:.0f}")
print(f"  CROP tiles total={ct}  -> {dict(crop_tot)}")
print(f"  ANIMAL tiles total={at} -> {dict(animal_tot)}")
print(f"  => crop:animal tile ratio = {ct/max(at,1):.2f}  (crop tiles per animal tile)")

# top agents absolute split (pick representative episodes)
targets = {"researchstudio.site":None, "カワシギ":None, "THUNDER THUNDER":None, "Suda":None}
seen = defaultdict(list)
for f in sorted(glob.glob("replay/reference/top-live/*/episodes/*.json")):
    d = load(f); ags = [a["Name"] for a in d["info"]["Agents"]]
    for t in targets:
        if t in ags and len(seen[t]) < 3:
            seat = ags.index(t)
            m, c, a, lk, tt = episode_tiles(f, seat)
            seen[t].append((m, c, a))
print("\n=== TOP AGENTS absolute tile split (final state) ===")
for t, lst in seen.items():
    if not lst: continue
    bs=[]; cc=Counter(); aa=Counter()
    for m,c,a in lst:
        bs.append(m); cc.update(c); aa.update(a)
    ct=sum(cc.values()); at=sum(aa.values())
    print(f"  {t:<22} n={len(bs)} avgBal={sum(bs)/len(bs):.0f} cropTiles={ct} {dict(cc)} animalTiles={at} {dict(aa)} ratio={ct/max(at,1):.2f}")
