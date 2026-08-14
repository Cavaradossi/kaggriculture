import json, glob, os
from collections import defaultdict, Counter

def load(p):
    with open(p) as f:
        return json.load(f)

def episode_metrics(ep_path):
    d = load(ep_path)
    info = d.get("info", {})
    agents = [a["Name"] if isinstance(a, dict) else a for a in info.get("Agents", info.get("TeamNames", []))]
    teams = info.get("TeamNames", agents)
    steps = d.get("steps", [])
    if not steps:
        return {}, teams, agents
    last = steps[-1]
    out = {}
    for seat in range(len(last)):
        rec = last[seat]
        obs = rec["observation"]
        farm = obs["farms"][seat]
        tiles = farm.get("tiles", [])
        planted = locked = 0
        crop_counts = Counter(); animal_counts = Counter()
        for row in tiles:
            if not isinstance(row, list):
                continue
            for c in row:
                if c is None:
                    continue
                if isinstance(c, str):
                    if c == "LOCKED":
                        locked += 1
                    continue
                if not isinstance(c, dict):
                    continue
                if "crop" in c:
                    planted += 1; crop_counts[c.get("crop")] += 1
                elif "animal" in c:
                    planted += 1; animal_counts[c.get("animal")] += 1
        name = agents[seat] if seat < len(agents) else f"seat{seat}"
        out[name] = {
            "balance": farm.get("money"), "planted": planted, "locked": locked,
            "total": 100, "crop_counts": crop_counts, "animal_counts": animal_counts,
        }
    return out, teams, agents

def aggregate_by_name(files):
    agg = defaultdict(lambda: {"n":0,"balances":[],"planted":[],"locked":[],"util":[],
                               "crop":Counter(),"animal":Counter(),"wins":0,"games":0})
    for f in files:
        try:
            m, teams, agents = episode_metrics(f)
        except Exception as e:
            print("ERR", f, repr(e)); continue
        names = list(m.keys())
        if len(names) < 2:
            continue
        b = [m[n]["balance"] for n in names]
        for name, s in m.items():
            a = agg[name]; a["n"] += 1; a["games"] += 1
            a["balances"].append(s["balance"] or 0)
            a["planted"].append(s["planted"]); a["locked"].append(s["locked"])
            plantable = (s["total"] - s["locked"]) or 1
            a["util"].append(s["planted"]/plantable)
            a["crop"].update(s["crop_counts"]); a["animal"].update(s["animal_counts"])
        if b[0] is not None and b[1] is not None:
            if b[0] > b[1]: agg[names[0]]["wins"] += 1
            elif b[1] > b[0]: agg[names[1]]["wins"] += 1
    return agg

def print_agg(agg, label, topn=None):
    print(f"\n===== {label} =====  ({len(agg)} distinct agents)")
    rows = []
    for name, a in agg.items():
        if a["n"] == 0: continue
        avg = sum(a["balances"])/a["n"]
        med = sorted(a["balances"])[a["n"]//2]
        util = sum(a["util"])/a["n"]*100
        plant = sum(a["planted"])/a["n"]
        winp = a["wins"]/a["n"]*100
        rows.append((name, a["n"], avg, med, util, plant, winp, a["crop"], a["animal"]))
    rows.sort(key=lambda r: -r[2])
    print(f"{'Agent':<26}{'n':>4}{'avgBal':>9}{'medBal':>9}{'util%':>7}{'plant':>7}{'win%':>7}")
    for r in (rows[:topn] if topn else rows):
        name,n,avg,med,util,plant,winp,crop,animal = r
        print(f"{name:<26}{n:>4}{avg:>9.0f}{med:>9.0f}{util:>7.1f}{plant:>7.1f}{winp:>7.1f}")
    print("  crop / animal mix (by avg balance):")
    for r in (rows[:topn] if topn else rows):
        name,n,avg,med,util,plant,winp,crop,animal = r
        ctot=sum(crop.values()) or 1; atot=sum(animal.values()) or 1
        cmix=", ".join(f"{k}:{v/ctot*100:.0f}%" for k,v in crop.most_common())
        amix=", ".join(f"{k}:{v/atot*100:.0f}%" for k,v in animal.most_common()) if animal else "none"
        print(f"   {name:<24} crop[{cmix}] animal[{amix}]")

# ---- OUR submission: isolate our seat (team == Hoo Woo) per episode via catalog ----
OUR_SUB = "55498624"
cat = load(f"replay_catalog/submissions/{OUR_SUB}.json")
ep_map = {e["episode_id"]: e for e in cat.get("episodes", [])}
selfplay = sum(1 for e in cat["episodes"] if e["teams"]==["Hoo Woo","Hoo Woo"])
print(f"OUR submission {OUR_SUB}: {len(cat['episodes'])} episodes, self-play={selfplay}, vs-opponent={len(cat['episodes'])-selfplay}")

our_files = sorted(glob.glob(f"replay/submissions/{OUR_SUB}/episodes/*.json"))
our_agg = defaultdict(lambda: {"n":0,"balances":[],"planted":[],"locked":[],"util":[],
                               "crop":Counter(),"animal":Counter(),"wins":0,"games":0})
for f in our_files:
    eid = int(os.path.basename(f).replace("episode-","").replace("-replay.json",""))
    ent = ep_map.get(eid, {})
    our_seats = ent.get("our_seats") or []
    m, teams, agents = episode_metrics(f)
    names = list(m.keys())
    if len(names) < 2: continue
    # opponent seats = seats not in our_seats
    opp_seats = [i for i in range(len(names)) if i not in our_seats]
    our_bal = max((m[names[i]]["balance"] or 0) for i in our_seats) if our_seats else None
    opp_bal = max((m[names[i]]["balance"] or 0) for i in opp_seats) if opp_seats else None
    for i in our_seats:
        s = m[names[i]]
        a = our_agg["OUR_POLICY"]
        a["n"] += 1; a["games"] += 1
        a["balances"].append(s["balance"] or 0)
        a["planted"].append(s["planted"]); a["locked"].append(s["locked"])
        a["util"].append(s["planted"]/((s["total"]-s["locked"]) or 1))
        a["crop"].update(s["crop_counts"]); a["animal"].update(s["animal_counts"])
    if our_bal is not None and opp_bal is not None:
        our_agg["OUR_POLICY"]["games"] += 0
        if our_bal > opp_bal: our_agg["OUR_POLICY"]["wins"] += 1
print_agg({"OUR_POLICY": our_agg["OUR_POLICY"]}, f"OUR POLICY ({OUR_SUB}, our seat only)", topn=1)
a = our_agg["OUR_POLICY"]
bs = sorted(a["balances"])
ng = a["games"]
print(f"   balance min={bs[0]:.0f} p25={bs[len(bs)//4]:.0f} median={bs[len(bs)//2]:.0f} p75={bs[3*len(bs)//4]:.0f} max={bs[-1]:.0f} n={len(bs)}")
print(f"   external-win rate = {a['wins']}/{ng} = {a['wins']/ng*100:.1f}%")

# ---- reference pools ----
for label, pattern in [
    ("TOP-LIVE", "replay/reference/top-live/*/episodes/*.json"),
    ("TOP", "replay/reference/top/*.json"),
    ("TOP1-LIVE", "replay/reference/top1-live/episodes/*.json"),
    ("FROZEN-POOL", "replay/reference/frozen-pool/*.json"),
]:
    files = sorted(glob.glob(pattern))
    if not files:
        print(f"\n===== {label} ===== (no files)"); continue
    agg = aggregate_by_name(files)
    print_agg(agg, label)
