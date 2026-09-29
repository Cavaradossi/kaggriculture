"""Split the V9-3 loss gap into units and price, per good, per cohort, from the replayed ledger.

The operator's 92-game table says the same actions carry 3-10x more sold units in losses. That is
compatible with two opposite stories, and they ask for opposite fixes:
  (A) we flood - our own order size pushes our realised price down, so the fix is the plan/order layer;
  (B) we liquidate - we dump because we are already behind, so touching the sell side cannot help.
The discriminator available inside a recording is that both seats see ONE price path: within the same
episode, if our per-unit price is below the opponent's for the same good while our volume is higher,
the crash is attributable to our own supply, not to the market being crowded per se.

Reads `.scratch/v93_price_split.json` produced by tools/recorded_episode_ledger.py --batch over
replay/submissions/56662072/episodes (92 games, every coin attributed to the unit that moved it).
Self-play games (both seats are us) are excluded, and the sign convention is checked against the
engine's own rewards rather than assumed.
"""
import json
import statistics
import pathlib
import sys

LEDGER = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".scratch/v93_price_split.json")
OUT = pathlib.Path("src/agent/experiments/results/guard-layer-firing-gate/v93_units_or_price.json")

data = json.loads(LEDGER.read_text(encoding="utf-8"))
episodes = data["episodes"]

usable, self_play, bad_proof = [], 0, 0
for episode in episodes:
    teams = episode.get("teams") or []
    proof = episode.get("proofs") or {}
    if not proof.get("reward_match") or all(proof.get("reward_match") or []) is False:
        bad_proof += 1
        continue
    if len(teams) == 2 and teams[0] == teams[1]:
        self_play += 1
        continue
    usable.append(episode)

# margin is our cash minus their cash (checked below against recorded_reward); confirm, don't assume.
first = usable[0]
rewards = first["proofs"]["recorded_reward"]
seat = first["our_seat"]
implied = rewards[seat] - rewards[1 - seat]
assert abs(implied - first["margin"]) < 1.0, (
    "margin sign convention changed: recorded %s vs ledger %s" % (implied, first["margin"]))

cohorts = {"win": [], "loss": [], "tie": []}
for episode in usable:
    key = "win" if episode["margin"] > 0 else ("loss" if episode["margin"] < 0 else "tie")
    cohorts[key].append(episode)


def per_good(members):
    table = {}
    for episode in members:
        for row in episode["margin_split"]:
            bucket = table.setdefault(row["item"], {"episodes": 0, "our_units": 0, "their_units": 0,
                                                    "our_coins": 0, "their_coins": 0,
                                                    "ours_cheaper_eps": 0, "both_sold_eps": 0,
                                                    "units_term": 0, "price_term": 0, "interaction": 0})
            bucket["episodes"] += 1
            for field in ("our_units", "their_units", "our_coins", "their_coins",
                          "units_term", "price_term", "interaction"):
                bucket[field] += row[field]
            if row["our_units"] and row["their_units"]:
                bucket["both_sold_eps"] += 1
                if row["our_coins_per_unit"] < row["their_coins_per_unit"]:
                    bucket["ours_cheaper_eps"] += 1
    for item, bucket in table.items():
        bucket["our_price"] = round(bucket["our_coins"] / bucket["our_units"], 2) if bucket["our_units"] else None
        bucket["their_price"] = round(bucket["their_coins"] / bucket["their_units"], 2) if bucket["their_units"] else None
        bucket["our_units_per_episode"] = round(bucket["our_units"] / bucket["episodes"], 1)
        bucket["their_units_per_episode"] = round(bucket["their_units"] / bucket["episodes"], 1)
        bucket["share_of_episodes_we_sold_cheaper"] = (
            round(bucket["ours_cheaper_eps"] / bucket["both_sold_eps"], 3) if bucket["both_sold_eps"] else None)
    return table


report = {
    "kind": "v93_units_or_price_split",
    "source": " ".join([sys.executable, "src/agent/experiments/results/guard-layer-firing-gate/"
                                        "v93_units_or_price_split.py", str(LEDGER)]),
    "games_in_file": len(episodes), "self_play_excluded": self_play,
    "excluded_for_proof": bad_proof, "usable": len(usable),
    "cohort_sizes": {name: len(members) for name, members in cohorts.items()},
    "mean_margin_by_cohort": {name: round(statistics.mean([e["margin"] for e in members]), 1)
                              if members else None for name, members in cohorts.items()},
    "per_good": {name: per_good(members) for name, members in cohorts.items() if members},
}

margin_items = report["per_good"].get("loss", {})
print("games %d | self-play excluded %d | usable %d | win %d loss %d tie %d"
      % (len(episodes), self_play, len(usable), len(cohorts["win"]), len(cohorts["loss"]),
         len(cohorts["tie"])))
header = "%-12s %8s %8s %8s %8s %8s %8s" % ("good", "ourU/w", "ourU/L", "our$/w", "our$/L",
                                             "their$/L", "cheaper?")
print(header)
for item in sorted(margin_items, key=lambda k: -margin_items[k]["our_units"])[:12]:
    win = report["per_good"]["win"].get(item, {})
    loss = margin_items[item]
    print("%-12s %8s %8s %8s %8s %8s %8s"
          % (item, win.get("our_units_per_episode", "-"), loss["our_units_per_episode"],
             win.get("our_price", "-"), loss["our_price"], loss["their_price"],
             loss["share_of_episodes_we_sold_cheaper"]))
print("\nloss-cohort decomposition, coins per episode:")
for item in sorted(margin_items, key=lambda k: -margin_items[k]["our_units"])[:10]:
    loss = margin_items[item]
    print("  %-12s units_term %8.1f  price_term %8.1f  interaction %8.1f  (per episode, theirs minus ours)"
          % (item, loss["units_term"] / loss["episodes"], loss["price_term"] / loss["episodes"],
             loss["interaction"] / loss["episodes"]))
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("\nwritten:", OUT)
