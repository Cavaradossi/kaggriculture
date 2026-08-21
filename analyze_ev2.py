#!/usr/bin/env python3
"""Quantify the wheat-surplus gap: per seat, cumulative wheat FEED demand
(sum of animal_count, 1 wheat/animal/day) vs implied wheat PRODUCTION
(final shed_wheat + feed, since we sell ~0 wheat). Plus the wheat:animal
tile ratio (mid-game day 24) vs tetsuya, to size how many more wheat tiles
(or fewer animals) unlock sellable surplus.
"""
import json, os
ROOT = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier")
S = json.load(open(os.path.join(OUTDIR, "probe_ev_summary.json")))

print("seed        | OUR feedΣ  OUR wheatProd  OUR shed29 | TET feedΣ  TET wheatProd  TET shed29")
print("-" * 92)
for seed, v in S.items():
    tr = v["trajectory"]
    our_feed = sum(t["our"]["animals"] for t in tr)
    tet_feed = sum(t["tet"]["animals"] for t in tr)
    our_shed29 = next((t["our"]["shed_wheat"] for t in tr if t["day"] == 29), 0)
    tet_shed29 = next((t["tet"]["shed_wheat"] for t in tr if t["day"] == 29), 0)
    our_wprod = our_feed + our_shed29
    tet_wprod = tet_feed + tet_shed29
    print("%-12s | %8d %12d %11d | %8d %12d %11d" %
          (seed, our_feed, our_wprod, our_shed29, tet_feed, tet_wprod, tet_shed29))

print("\nwheat:animal tile ratio @ day24 (mid-game) + surplus-gap sizing:")
print("seed        | OUR w24 a24  ratio | TET w24 a24  ratio | needW(=tetR*ourA) gapW  | redA(=ourW/tetR)")
print("-" * 100)
for seed, v in S.items():
    tr = v["trajectory"]
    def at(d, who):
        row = next((t for t in tr if t["day"] == d), None)
        if not row: return (0, 0)
        w = row[who]["by_crop"]["WHEAT"]; a = row[who]["animals"]
        return (w, a)
    ow, oa = at(24, "our"); tw, ta = at(24, "tet")
    ourR = ow / oa if oa else 0
    tetR = tw / ta if ta else 0
    needW = round(tetR * oa)
    gapW = needW - ow
    redA = round(ow / tetR) if tetR else 0
    red = oa - redA
    print("%-12s | %4d %3d  %5.2f | %4d %3d  %5.2f | %5d %5d | %4d" %
          (seed, ow, oa, ourR, tw, ta, tetR, needW, gapW, red))
