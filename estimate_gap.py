#!/usr/bin/env python3
"""Path-C counterfactual: how much cash does NOT selling grain+fertilizer
mid-game cost us, vs the teacher's actual Falsify deficit on the 4 losing seeds?

Pure replay parsing (no engine, no code change). Uses the frozen tetsuya
replays + the best day-compiler harness margins.

Convention (kaggle_environments JSON): steps[i][seat] = {observation, action}.
observation.market.prices = prices the action at that step executes at.
So pairing same-index obs+action is correct.
"""
from __future__ import annotations
import json, os

ROOT = r"D:\project\Kaggriculture\.wt_oracle_frontier"
SRC = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/falsify_yarn14_vs_tetsuya8.json")
HARNESS = os.path.join(ROOT, "src/agent/experiments/results/oracle_above_frontier/day_compiler_vs_tetsuya8_one_day_tail_d6_28.json")

GRAIN = ("WHEAT", "CARROT", "TOMATO", "MELON", "STRAWBERRY")
MID_WINDOW = (6, 27)  # mid-game: where we sell ~0 grain, tetsuya sells continuously
# losing seeds are identical across ALL 10 harness variants
LOSING = [79121154, 959074148, 283295489, 1477989158]
ALL_SEEDS = [745845701, 79121154, 959074148, 988256600, 283295489, 737113053, 1477989158, 1101606241]


def tetsuya_sell_cash(game):
    rp = game["replay_path"]
    seat = int(game["replay_seat"])
    d = json.load(open(rp))
    per_day = {}
    all_cash = 0.0
    mid_cash = 0.0
    n_sell_steps = 0
    for step in d["steps"]:
        if not isinstance(step, list) or len(step) <= seat:
            continue
        st = step[seat]
        if not isinstance(st, dict):
            continue
        obs = st.get("observation") or {}
        act = st.get("action") or {}
        day = int(obs.get("day", 0))
        prices = (obs.get("market") or {}).get("prices") or {}
        mkt = act.get("market") or []
        day_cash = 0.0
        for row in mkt:
            if not isinstance(row, list) or len(row) < 3:
                continue
            op, prod, qty = row[0], row[1], int(row[2])
            if op == "SELL" and (prod in GRAIN or prod == "FERTILIZER"):
                price = prices.get(prod, 0)
                day_cash += qty * price
                n_sell_steps += 1
        per_day[day] = per_day.get(day, 0) + day_cash
        all_cash += day_cash
        if MID_WINDOW[0] <= day <= MID_WINDOW[1]:
            mid_cash += day_cash
    return all_cash, mid_cash, per_day, n_sell_steps


def main():
    src = json.load(open(SRC))
    games = {g["replay_seed"]: g for g in src["games"]}
    h = json.load(open(HARNESS))
    hm = {row["episode_id"]: row for row in h.get("games", [])}

    print("=" * 92)
    print("PATH-C COUNTERFACTUAL: forgone cash from not selling grain+fert mid-game")
    print("=" * 92)
    print("harness = one_day_tail_d6_28_v1 (best teacher, 4W/4L, mean %.1f)"
          % h.get("mean_margin", 0.0))
    print("mid-game window = days %d-%d" % MID_WINDOW)
    print("-" * 92)
    print("%-12s %9s %12s %12s %9s %10s" %
          ("seed", "deficit", "tet_all$", "tet_mid$", "mid/def", "covers?"))
    print("-" * 92)

    tot_def = 0.0
    tot_mid = 0.0
    for seed in ALL_SEEDS:
        g = games[seed]
        all_cash, mid_cash, per_day, ns = tetsuya_sell_cash(g)
        ep = g["episode_id"]
        margin = hm.get(ep, {}).get("game_margin")
        deficit = (-margin) if margin is not None else float("nan")
        is_losing = seed in LOSING
        if is_losing:
            tot_def += deficit
            tot_mid += mid_cash
        ratio = (mid_cash / deficit) if (deficit and deficit > 0) else float("nan")
        covers = "YES" if (is_losing and mid_cash >= deficit) else ("--" if not is_losing else "no")
        tag = " LOSE" if is_losing else " win "
        print("%-12d %9.0f %12.0f %12.0f %9.2f %10s%s"
              % (seed, deficit, all_cash, mid_cash, ratio, covers, tag))

    print("-" * 92)
    print("LOSING seeds aggregate: deficit_total=%.0f  tet_mid_cash_total=%.0f  ratio=%.2f"
          % (tot_def, tot_mid, (tot_mid / tot_def if tot_def else 0.0)))
    print("=" * 92)

    # detail one losing seed: per-day tetsuya grain+fert sell cash
    seed = 79121154
    g = games[seed]
    all_cash, mid_cash, per_day, ns = tetsuya_sell_cash(g)
    print("\nPer-day tetsuya grain+FERT sell cash (seed %d):" % seed)
    print("  day : cash   (cumulative)")
    cum = 0.0
    for dd in sorted(per_day):
        cum += per_day[dd]
        flag = "  <-mid" if MID_WINDOW[0] <= dd <= MID_WINDOW[1] else ""
        print("  %3d : %7.0f  %8.0f%s" % (dd, per_day[dd], cum, flag))


if __name__ == "__main__":
    raise SystemExit(main())
