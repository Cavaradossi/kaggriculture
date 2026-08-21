#!/usr/bin/env python3
"""Production-EV gap trace: per-day BOTH seats' money/land/animals/yield/shed while
our production agent plays vs tetsuya replay. Goal: locate WHERE the EV gap comes
from - animal-loop capital sink (wheat feed + animal purchase + fert hoard) vs
crop-strategy output. Pure verification; no production change.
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
# 4 losing + 1 winning for contrast
SEEDS = [79121154, 959074148, 283295489, 1477989158, 745845701]
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
# animals are stored as tiles with kind PASTURE/COOP (constants.py:268), crop=None
ANIMAL_KINDS = ("PASTURE", "COOP")


def seat_metrics(env, player):
    obs = env.state[player].observation
    farms = obs["farms"]
    f = farms[player]
    tiles = f.get("tiles") or []
    flat = []
    for row in tiles:
        if isinstance(row, list): flat.extend(row)
        else: flat.append(row)
    by_crop = {c: 0 for c in CROPS}
    fert_tiles = 0
    yield_units = 0
    day = int(obs.get("day", 0))
    animals = 0
    for t in flat:
        if not isinstance(t, dict): continue
        crop = t.get("crop")
        kind = t.get("kind")
        if crop in by_crop: by_crop[crop] += 1
        elif kind in ANIMAL_KINDS: animals += 1
        if int(t.get("fertilized_until_day", 0) or 0) >= day: fert_tiles += 1
        yield_units += int(t.get("yield_units", 0) or 0)
    priv = (obs.get("private") if isinstance(obs, dict) else getattr(obs, "private", None)) or {}
    shed = priv.get("shed") or {}
    return {
        "money": round(float(f.get("money", 0) if isinstance(f, dict) else getattr(f, "money", 0)), 0),
        "by_crop": by_crop, "fert_tiles": fert_tiles, "animals": animals,
        "yield": yield_units,
        "shed_wheat": shed.get("WHEAT", 0), "shed_fert": shed.get("FERTILIZER", 0),
        "shed_straw": shed.get("STRAWBERRY", 0), "shed_melon": shed.get("MELON", 0),
        "crop_tiles": sum(by_crop.values()),
    }


def run_seed(seed, game):
    set_run_mode(RunMode.LOCAL_DEV); reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)}); env.reset()
    opp = file_replay_agent(game["replay_path"], int(game["replay_seat"]))
    our = 1; last = -1; traj = []; step = 0
    while not env.done:
        o0, o1 = env.state[0].observation, env.state[1].observation
        cfg = env.configuration
        a0 = opp(o0, cfg)
        a1 = act_with_intent(o1, cfg, {}, player=our)
        env.step([a0, a1]); step += 1
        ob1 = env.state[our].observation
        day = int(ob1.get("day", 0) if isinstance(ob1, dict) else getattr(ob1, "day", 0))
        if day != last:
            last = day
            m0 = seat_metrics(env, 0)   # tetsuya seat (replay_seat)
            m1 = seat_metrics(env, our) # our seat
            traj.append({"day": day, "tet": m0, "our": m1,
                         "margin": m1["money"] - m0["money"]})
    from tools.obs_codec import terminal_rewards
    r = terminal_rewards(env)
    return {"seed": seed, "trajectory": traj,
            "final_margin": float(r[our] - r[1 - our]),
            "our_terminal": float(r[our]), "tet_terminal": float(r[1 - our]),
            "steps": step}


def main():
    src = json.load(open(SRC)); games = {g["replay_seed"]: g for g in src["games"]}
    out = {}
    for seed in SEEDS:
        g = games.get(seed)
        if not g: print("NO GAME", seed); continue
        t0 = datetime.datetime.now()
        res = run_seed(seed, g)
        dt = (datetime.datetime.now() - t0).total_seconds()
        out[str(seed)] = res
        print("seed %d margin=%.0f (our=%.0f tet=%.0f) %.1fs"
              % (seed, res["final_margin"], res["our_terminal"], res["tet_terminal"], dt))
        with open(os.path.join(OUTDIR, "probe_ev_%d.json" % seed), "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=1, ensure_ascii=False)
    # print compact comparison for losing seeds (mid + terminal)
    print("\n=== EV gap trace (sample days) ===")
    for seed in SEEDS[:4]:
        tr = out[str(seed)]["trajectory"]
        print("\n--- seed %d (margin %.0f) ---" % (seed, out[str(seed)]["final_margin"]))
        print(" day | our$    tet$    | ourAnim tetAnim | ourYld tetYld | ourFertSh tetFertSh | ourCropT tetCropT")
        for d in [1, 6, 12, 18, 24, 29]:
            row = next((t for t in tr if t["day"] == d), None)
            if not row: continue
            o, t = row["our"], row["tet"]
            print(" %3d | %7.0f %7.0f | %6d %7d | %6d %6d | %9d %10d | %8d %8d"
                  % (d, o["money"], t["money"], o["animals"], t["animals"],
                     o["yield"], t["yield"], o["shed_fert"], t["shed_fert"],
                     o["crop_tiles"], t["crop_tiles"]))
    json.dump(out, open(os.path.join(OUTDIR, "probe_ev_summary.json"), "w"), indent=1)
    print("\nwrote probe_ev_summary.json")


if __name__ == "__main__":
    raise SystemExit(main())
