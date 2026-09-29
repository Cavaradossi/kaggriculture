"""Registered §4.55 follow-up: does the OPPONENT's early deviation from the field's standard opening
predict whether we win, given that our own first 144 steps are constant?

Read-only over the per-game action cache written by tools/replay_action_fixedness.py --dump-actions.
Zero engine games. The decision gate is written into docs/RESEARCH.md section 4.55 BEFORE this runs:
both strata need >=40 games and the score-rate difference needs to be >=10 percentage points, and no
substitute variable is allowed to rescue a miss.
"""
import collections
import json
import pathlib
import statistics

WINDOW = 144
OURS = "OnlyFarms"

rows = [json.loads(line) for line in open(".scratch/replay_actions.jsonl", encoding="utf-8")]
by_episode = collections.defaultdict(dict)
for row in rows:
    by_episode[row["episode"]][row["seat"]] = row

games = []
for episode, seats in by_episode.items():
    if len(seats) != 2:
        continue
    for seat in (0, 1):
        if seats[seat]["player"] == OURS:
            games.append((episode, seats[seat], seats[1 - seat]))

decided = [game for game in games if game[1]["margin_coins"] is not None]
print("games with us: %d, with a recorded margin: %d" % (len(games), len(decided)))

field = [collections.Counter() for _ in range(WINDOW)]
for _episode, _mine, opponent in decided:
    for index in range(WINDOW):
        field[index][opponent["actions"][index]] += 1
modal = [counts.most_common(1)[0][0] for counts in field]
share = [statistics.mean([1 if opponent["actions"][index] == modal[index] else 0
                          for _e, _m, opponent in decided]) for index in (0, 23, 71, 143)]
print("field agreement with its own modal opening action at steps 1/24/72/144: %s"
      % ["%.3f" % value for value in share])

strata = {"conventional": [], "deviating": []}
for _episode, mine, opponent in decided:
    deviations = sum(1 for index in range(WINDOW) if opponent["actions"][index] != modal[index])
    outcome = 1.0 if mine["margin_coins"] > 0 else (0.5 if mine["margin_coins"] == 0 else 0.0)
    strata["conventional" if deviations <= 10 else "deviating"].append(outcome)

summary = {name: {"games": len(values),
                  "score_rate": round(sum(values) / len(values), 4) if values else None}
           for name, values in strata.items()}
difference = (summary["conventional"]["score_rate"] or 0.0) - (summary["deviating"]["score_rate"] or 0.0)
enough = min(summary["conventional"]["games"], summary["deviating"]["games"]) >= 40
print(json.dumps(summary, indent=1))
print("difference %+.4f pp, both strata >=40 games: %s => build the reactive-opening card: %s"
      % (100 * difference, enough, bool(enough and abs(difference) >= 0.10)))

pathlib.Path("src/agent/experiments/results/opening-quality-census").mkdir(parents=True, exist_ok=True)
pathlib.Path("src/agent/experiments/results/opening-quality-census/"
             "early_deviation_stratification.json").write_text(json.dumps({
    "kind": "early_deviation_stratification",
    "window_steps": WINDOW,
    "our_games_with_margin": len(decided),
    "field_modal_agreement_at_steps": {"1": round(share[0], 4), "24": round(share[1], 4),
                                       "72": round(share[2], 4), "144": round(share[3], 4)},
    "strata": summary,
    "score_rate_difference": round(difference, 4),
    "gate_both_strata_40_games_and_10pp": bool(enough and abs(difference) >= 0.10),
    "note": "ties count 0.5; our own early actions are constant by construction, so the grouping "
            "variable describes the opponent, not us",
}, indent=1) + "\n", encoding="utf-8")
print("written: src/agent/experiments/results/opening-quality-census/early_deviation_stratification.json")
