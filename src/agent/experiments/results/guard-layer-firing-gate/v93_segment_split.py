"""Per-fill, per-segment split of the V9-3 win/loss gap: whose units, whose price, and in which days.

The operator's 92-game table reports 3-10x more sold units in losses, but only inside days 20-29, while
the season-wide ledger I ran first shows our volume as flat (ratios 0.87-1.11). Those two readings are
different denominators, not different facts, and they imply opposite fixes: late-season dumping by us
points at the order-size/plan layer, while flat volume in every window points at the opponent's
throughput. So this driver keeps the per-fill rows the recorder already produces, one row per unit,
tagged with the engine step, and aggregates them by window.

Steps convert through the repository's own arithmetic: the engine's observation.day is 0-based and
step = day*24 + hour, so 1-based day 20 is step >= 19*24.

Read-only over recordings. Zero generated games: each episode is replayed with its own recorded actions,
so the engine performs the accounting but chooses nothing. Every episode must reproduce its recorded
rewards, and one that does not is counted and dropped rather than averaged in.
"""
import collections
import json
import pathlib
import statistics
import sys

sys.path.insert(0, "tools")
import recorded_episode_ledger as driver  # noqa: E402  reuse the replay and the proof, do not re-implement

EPISODE_DIR = pathlib.Path("D:/project/kaggriculture/replay/submissions/56662072/episodes")
OUT = pathlib.Path("src/agent/experiments/results/guard-layer-firing-gate/v93_segment_split.json")
WINDOWS = (("days1-19", lambda step: step < 19 * 24), ("days20-29", lambda step: step >= 19 * 24))


def sell_rows(rows, seat):
    """(window, item) -> units, coins for one seat's committed SELL fills."""
    out = collections.defaultdict(lambda: {"units": 0, "coins": 0, "prices": []})
    for step, filled_seat, op, item, coins, committed in rows:
        if filled_seat != seat or op != "SELL" or not committed:
            continue
        for name, in_window in WINDOWS:
            if in_window(step):
                bucket = out[(name, item)]
                bucket["units"] += 1
                bucket["coins"] += coins
                bucket["prices"].append(coins)
    for bucket in out.values():
        bucket["mean_price"] = round(statistics.mean(bucket["prices"]), 2) if bucket["prices"] else None
        bucket["min_price"] = round(min(bucket["prices"]), 1) if bucket["prices"] else None
        del bucket["prices"]
    return out


def main():
    episodes = sorted(EPISODE_DIR.glob("*.json"))
    games, dropped, self_play = [], 0, 0
    for path in episodes:
        replay_dict = driver.load_episode(path)
        environment, rows, _seconds = driver.replay(replay_dict)
        proof = driver.proofs(replay_dict, environment)
        if not all(proof.get("reward_match") or [False, False]):
            dropped += 1
            continue
        teams = (replay_dict.get("info") or {}).get("TeamNames") or ["seat0", "seat1"]
        if len(teams) == 2 and teams[0] == teams[1]:
            self_play += 1
            continue
        ours = next((i for i, name in enumerate(teams) if driver.is_our_team_name(name)), 0)
        recorded = [float(value) for value in replay_dict["rewards"]]
        games.append({"episode_id": (replay_dict.get("info") or {}).get("EpisodeId"),
                      "margin": recorded[ours] - recorded[1 - ours],
                      "engine_margin": (float(environment.state[ours].reward or 0.0)
                                        - float(environment.state[1 - ours].reward or 0.0)),
                      "teams": teams,
                      "ours": sell_rows(rows, ours), "theirs": sell_rows(rows, 1 - ours)})
        sys.stdout.write("\r%d/%d" % (len(games), len(episodes)))
        sys.stdout.flush()
    print()

    cohorts = {"win": [g for g in games if g["margin"] > 0],
               "loss": [g for g in games if g["margin"] < 0],
               "tie": [g for g in games if g["margin"] == 0]}

    def summarise(members):
        table = {}
        for game in members:
            for side in ("ours", "theirs"):
                for (window, item), bucket in game[side].items():
                    row = table.setdefault(item, {})
                    cell = row.setdefault(window, {"our_units": 0, "our_coins": 0,
                                                   "their_units": 0, "their_coins": 0})
                    key = "our" if side == "ours" else "their"
                    cell[key + "_units"] += bucket["units"]
                    cell[key + "_coins"] += bucket["coins"]
        n = len(members) or 1
        for item, windows in table.items():
            for window, cell in windows.items():
                cell["our_units_per_game"] = round(cell["our_units"] / n, 1)
                cell["their_units_per_game"] = round(cell["their_units"] / n, 1)
                cell["our_price"] = round(cell["our_coins"] / cell["our_units"], 2) if cell["our_units"] else None
                cell["their_price"] = (round(cell["their_coins"] / cell["their_units"], 2)
                                       if cell["their_units"] else None)
        return table

    report = {"kind": "v93_sell_split_by_window",
              "source": " ".join([sys.executable, str(pathlib.Path(__file__).relative_to(pathlib.Path.cwd()))]),
              "episodes_read": len(episodes), "usable_games": len(games),
              "self_play_excluded": self_play, "dropped_for_proof": dropped,
              "cohort_sizes": {k: len(v) for k, v in cohorts.items()},
              "mean_margin": {k: (round(statistics.mean([g["margin"] for g in v]), 1) if v else None)
                              for k, v in cohorts.items()},
              "by_window": {k: summarise(v) for k, v in cohorts.items() if v}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("games %d (self-play excluded %d, dropped for proof %d) | cohorts %s | mean margin %s"
          % (len(games), self_play, dropped, report["cohort_sizes"], report["mean_margin"]))
    late = report["by_window"].get("loss", {})
    for window in ("days1-19", "days20-29"):
        print("\n%s   good        ourU/w  ourU/L  ratio |  our$/w  our$/L | theirU/L their$/L" % window)
        rows = sorted({item for cohort in ("win", "loss") for item in report["by_window"].get(cohort, {})})
        for item in sorted(rows, key=lambda k: -(report["by_window"].get("loss", {}).get(k, {})
                                                 .get(window, {}).get("our_units_per_game", 0))):
            w = report["by_window"].get("win", {}).get(item, {}).get(window, {})
            l = report["by_window"].get("loss", {}).get(item, {}).get(window, {})
            if not (w or l):
                continue
            ow, ol = w.get("our_units_per_game", 0), l.get("our_units_per_game", 0)
            ratio = round(ol / ow, 2) if ow else None
            print("   %-12s %6s %6s %6s | %7s %7s | %8s %8s"
                  % (item, ow, ol, ratio, w.get("our_price"), l.get("our_price"),
                     l.get("their_units_per_game"), l.get("their_price")))
    print("\nwritten:", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
