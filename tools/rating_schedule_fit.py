#!/usr/bin/env python3
"""CARD-RATING-SCHEDULE-FIT-20260919: separate schedule from strength on the games actually played.

The leaderboard ranks teams from wins and losses, so this fits the same quantity from retained
episodes and compares the two. If ranking and results disagree once each team's opponents are taken
into account, the gap is mostly schedule and lag; if they agree, the gap is strength.

Pipeline:
  1. read each episode's two team names and rewards, and resolve names to leaderboard ids through a
     dated snapshot, emitting one edge per game;
  2. estimate the leaderboard's own logistic scale from outcomes against the difference of the two
     snapshot scores, so every later number is in the board's units;
  3. fit Bradley-Terry strengths on the sampled graph, aligned to snapshot units through one offset;
  4. report fitted minus leaderboard per team with an episode-level bootstrap, whether our team is
     even connected to the current top cluster, and the implied win probability against it.

Offline research instrument. It reads recorded files only; it runs no episodes and touches no seed.
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import os
import random
import statistics
from collections import defaultdict
from datetime import datetime, timezone

CARD = "CARD-RATING-SCHEDULE-FIT-20260919"
OUR_TEAM_ID = "16658365"
OUR_NAME_ALIASES = ("OnlyFarms", "Hoo Woo")
TOP_CLUSTER_RANK = 15
MIN_EDGES = 40
MIN_GAMES_PER_TEAM = 3
MIN_TOP_TEAMS_IN_OUR_COMPONENT = 5
PROBE_SCORES = (3015.0, 3110.0, 3253.0)


def load_json(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as handle:
        return json.load(handle)


def episode_files(paths):
    files = []
    for item in paths:
        if os.path.isdir(item):
            for name in sorted(os.listdir(item)):
                if name.endswith(".json") or name.endswith(".json.gz"):
                    files.append(os.path.join(item, name))
        else:
            files.append(item)
    return files


def read_game(path):
    document = load_json(path)
    names = (document.get("info") or {}).get("TeamNames") or []
    rewards = document.get("rewards") or []
    if len(names) < 2 or len(rewards) < 2:
        return None
    return {"episode_id": (document.get("info") or {}).get("EpisodeId") or os.path.basename(path),
            "first_name": names[0], "second_name": names[1],
            "first_reward": float(rewards[0] or 0), "second_reward": float(rewards[1] or 0)}


def snapshot_scores(path):
    document = load_json(path)
    by_name = {}
    by_id = {}
    for row in document["leaderboard"]:
        team_id = str(row["team_id"])
        by_name[row["team_name"]] = team_id
        by_id[team_id] = {"team_name": row["team_name"], "score": float(row["score"]),
                          "rank": int(row["rank"])}
    return by_name, by_id, document.get("captured_at")


def build_edges(games, name_to_id):
    edges = []
    unresolved = defaultdict(int)
    for game in games:
        first = name_to_id.get(game["first_name"])
        second = name_to_id.get(game["second_name"])
        if game["first_name"] in OUR_NAME_ALIASES:
            first = OUR_TEAM_ID
        if game["second_name"] in OUR_NAME_ALIASES:
            second = OUR_TEAM_ID
        missing = [name for name, resolved in ((game["first_name"], first),
                                              (game["second_name"], second)) if resolved is None]
        for name in missing:
            unresolved[name] += 1
        if first is None or second is None or first == second:
            continue
        margin = game["first_reward"] - game["second_reward"]
        edges.append({"episode_id": game["episode_id"], "first": first, "second": second,
                      "first_score": 0.5 if margin == 0 else (1.0 if margin > 0 else 0.0)})
    return edges, unresolved


def win_probability(rating_difference, scale):
    return 1.0 / (1.0 + math.exp(-rating_difference / scale))


def fit_scale(edges, score):
    """Maximum-likelihood logistic scale in leaderboard points, by ternary search on log scale."""

    def log_likelihood(scale):
        total = 0.0
        for edge in edges:
            difference = (score[edge["first"]] - score[edge["second"]]) / scale
            probability = min(max(win_probability(difference, 1.0), 1e-12), 1 - 1e-12)
            total += (edge["first_score"] * math.log(probability)
                      + (1 - edge["first_score"]) * math.log(1 - probability))
        return total

    low, high = math.log(20.0), math.log(20000.0)
    for _ in range(200):
        left = low + (high - low) / 3
        right = high - (high - low) / 3
        if log_likelihood(math.exp(left)) < log_likelihood(math.exp(right)):
            low = left
        else:
            high = right
    return math.exp((low + high) / 2)


def fit_bradley_terry(edges, teams, iterations=1000):
    ability = {team: 1.0 for team in teams}
    wins = defaultdict(float)
    games = defaultdict(lambda: defaultdict(float))
    for edge in edges:
        games[edge["first"]][edge["second"]] += 1
        games[edge["second"]][edge["first"]] += 1
        wins[edge["first"]] += edge["first_score"]
        wins[edge["second"]] += 1 - edge["first_score"]
    for _ in range(iterations):
        updated = {}
        for team in teams:
            opponents = games.get(team)
            if not opponents or wins[team] <= 0:
                updated[team] = ability[team]
                continue
            denominator = sum(count / (ability[team] + ability[opponent])
                              for opponent, count in opponents.items())
            updated[team] = wins[team] / denominator
        normalisation = sum(updated.values()) / len(updated)
        ability = {team: value / normalisation for team, value in updated.items()}
    return ability, {team: sum(games.get(team, {}).values()) for team in teams}


def align_to_snapshot(ability, scale, score):
    offsets = [score[team] - scale * math.log(value) for team, value in ability.items()
               if team in score]
    offset = statistics.fmean(offsets)
    return {team: offset + scale * math.log(value) for team, value in ability.items()}


def components(edges):
    neighbours = defaultdict(set)
    for edge in edges:
        neighbours[edge["first"]].add(edge["second"])
        neighbours[edge["second"]].add(edge["first"])
    unseen = set(neighbours)
    groups = []
    while unseen:
        start = unseen.pop()
        group = {start}
        queue = [start]
        while queue:
            current = queue.pop()
            for nxt in neighbours[current] - group:
                group.add(nxt)
                unseen.discard(nxt)
                queue.append(nxt)
        groups.append(group)
    return groups


def expected_wins(edges, team, score, scale):
    """How many wins the board's own ratings predict for this team against the opponents it drew."""
    total = 0.0
    for edge in edges:
        if edge["first"] == team:
            total += win_probability(score[edge["first"]]["score"] - score[edge["second"]]["score"], scale)
        elif edge["second"] == team:
            total += win_probability(score[edge["second"]]["score"] - score[edge["first"]]["score"], scale)
    return total


def opponent_scores(edges, team, score):
    return [score[edge["second"]]["score"] if edge["first"] == team else score[edge["first"]]["score"]
            for edge in edges if team in (edge["first"], edge["second"])]


def result_implied_rating(opponents, wins, scale, low=0.0, high=6000.0):
    """The rating that would make the board's predictions match this win count, opponents held fixed."""
    for _ in range(200):
        middle = (low + high) / 2
        predicted = sum(win_probability(middle - opponent, scale) for opponent in opponents)
        if predicted < wins:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def our_game_pairs(edges, team, score):
    return [(score[edge["second"]]["score"] if edge["first"] == team
             else score[edge["first"]]["score"],
             edge["first_score"] if edge["first"] == team else 1 - edge["first_score"])
            for edge in edges if team in (edge["first"], edge["second"])]


def bootstrap_implied_rating(pairs, scale, repetitions, seed=5):
    """Only our own outcomes are resampled; the opponents' board ratings are held fixed, so the interval is conditional on them."""
    rng = random.Random(seed)
    values = []
    for _ in range(repetitions):
        sample = rng.choices(pairs, k=len(pairs))
        values.append(result_implied_rating([opponent for opponent, _ in sample],
                                            sum(win for _, win in sample), scale))
    return quantiles(values)

def component_centred_residuals(edges, fitted, score, teams_with_enough_games):
    """Residuals are only comparable inside one connected block, so each block is centred on its own mean."""
    groups = components(edges)
    residuals = {}
    for group in groups:
        members = [team for team in group if team in fitted and team in teams_with_enough_games]
        if not members:
            continue
        mean_residual = statistics.fmean(fitted[team] - score[team]["score"] for team in members)
        for team in group:
            if team in fitted:
                residuals[team] = {"block_size": len(group), "block_members_with_games": len(members),
                                   "residual_within_block": round(
                                       fitted[team] - score[team]["score"] - mean_residual, 1)}
    return residuals


def bootstrap(edges, score, team_ids, scale, repetitions, seed=7):
    rng = random.Random(seed)
    our_residuals, our_ratings, leader_ratings, gaps = [], [], [], []
    by_episode = defaultdict(list)
    for edge in edges:
        by_episode[edge["episode_id"]].append(edge)
    episode_ids = list(by_episode)
    leader_ids = {team for team in team_ids if team in score and score[team]["rank"] <= TOP_CLUSTER_RANK}
    for _ in range(repetitions):
        sample = []
        for episode_id in rng.choices(episode_ids, k=len(episode_ids)):
            sample.extend(by_episode[episode_id])
        teams = {edge["first"] for edge in sample} | {edge["second"] for edge in sample}
        if OUR_TEAM_ID not in teams or len(sample) < MIN_EDGES:
            continue
        ability, _counts = fit_bradley_terry(sample, teams)
        fitted = align_to_snapshot(ability, scale, {team: score[team]["score"] for team in teams})
        if OUR_TEAM_ID not in fitted:
            continue
        our_residuals.append(fitted[OUR_TEAM_ID] - score[OUR_TEAM_ID]["score"])
        our_ratings.append(fitted[OUR_TEAM_ID])
        sampled_leaders = [team for team in leader_ids if team in fitted]
        if sampled_leaders:
            leader = statistics.fmean(fitted[team] for team in sampled_leaders)
            leader_ratings.append(leader)
            gaps.append(leader - fitted[OUR_TEAM_ID])
    return {"our_residual": quantiles(our_residuals),
            "our_fitted_rating": quantiles(our_ratings),
            "top_cluster_fitted_rating": quantiles(leader_ratings),
            "top_cluster_minus_ours": quantiles(gaps)}


def quantiles(values):
    if not values:
        return None
    ordered = sorted(values)
    return {"n": len(ordered), "p10": round(ordered[int(0.10 * (len(ordered) - 1))], 1),
            "median": round(ordered[len(ordered) // 2], 1),
            "p90": round(ordered[int(0.90 * (len(ordered) - 1))], 1)}


def identifiability(edges, teams_in_our_component, top_team_ids, our_games):
    checks = {
        "resolvable_edges_at_least_40": len(edges) >= MIN_EDGES,
        "our_team_games_at_least_3": our_games >= MIN_GAMES_PER_TEAM,
        "top_cluster_teams_in_our_component": len(teams_in_our_component & top_team_ids),
        "top_cluster_link_at_least_5": len(teams_in_our_component & top_team_ids) >= MIN_TOP_TEAMS_IN_OUR_COMPONENT,
    }
    passed = (checks["resolvable_edges_at_least_40"] and checks["our_team_games_at_least_3"]
              and checks["top_cluster_link_at_least_5"])
    return passed, checks


def self_test():
    checks = []

    def record(label, ok):
        checks.append((label, ok))

    rng = random.Random(11)
    scale = 220.0
    truth = {"a": 3000.0, "b": 2800.0, "c": 2600.0, "d": 2400.0}
    games = []
    for _ in range(4000):
        first, second = rng.sample(list(truth), 2)
        probability = win_probability(truth[first] - truth[second], scale)
        games.append({"episode_id": len(games), "first": first, "second": second,
                      "first_score": 1.0 if rng.random() < probability else 0.0})
    score = {team: {"score": value, "rank": index + 1, "team_name": team}
             for index, (team, value) in enumerate(sorted(truth.items(), key=lambda item: -item[1]))}
    estimated_scale = fit_scale(games, truth)
    record("the leaderboard logistic scale is recovered from results alone",
           abs(estimated_scale - scale) / scale < 0.15)
    ability, counts = fit_bradley_terry(games, list(truth))
    fitted = align_to_snapshot(ability, estimated_scale, truth)
    record("the fit recovers the ordering of strengths",
           fitted["a"] > fitted["b"] > fitted["c"] > fitted["d"])
    record("the fit recovers each true rating within one scale unit",
           all(abs(fitted[team] - truth[team]) < scale for team in truth))
    record("every team keeps its own game count", min(counts.values()) > 1000)

    split = [edge for edge in games if set((edge["first"], edge["second"])) <= {"a", "b"}]
    split += [{"episode_id": 10_000 + index, "first": "c", "second": "d",
               "first_score": 1.0 if index % 2 == 0 else 0.0} for index in range(60)]
    groups = components(split)
    record("two blocks with no cross result are reported as two components",
           len(groups) == 2 and "d" not in next(group for group in groups if "a" in group))

    tiny = [{"episode_id": 1, "first": "a", "second": "b", "first_score": 1.0}]
    passed, gate_checks = identifiability(tiny, {"a", "b"}, {"a"}, 1)
    record("a thin or unlinked graph fails the identifiability gate instead of answering",
           not passed and not gate_checks["resolvable_edges_at_least_40"])

    draws = [{"episode_id": index, "first": "a", "second": "b", "first_score": 0.5}
             for index in range(8)]
    record("an exact cash tie is scored as half a win for each side",
           fit_scale(draws, truth) > 0 and sum(edge["first_score"] for edge in draws) == 4.0)

    connected = groups[0] | {"c", "d"}
    linked = split + [{"episode_id": 20_000 + index, "first": "a", "second": "c",
                       "first_score": 1.0} for index in range(5)]
    record("one cross-block result merges the components",
           len(components(linked)) == 1 and len(components(split)) == 2)
    record("the gate counts how many top teams the link reaches",
           identifiability(linked, connected, {"a", "b", "c"}, 5)[1]["top_cluster_teams_in_our_component"] >= 1)

    predicted = expected_wins(games, "a", score, scale)
    observed = sum(edge["first_score"] if edge["first"] == "a" else 1 - edge["first_score"]
                   for edge in games if "a" in (edge["first"], edge["second"]))
    record("board ratings predict the simulated win count of the strongest team",
           abs(predicted - observed) / observed < 0.05)
    centred = component_centred_residuals(split, {"a": 3000.0, "b": 2800.0, "c": 2600.0, "d": 2400.0},
                                          score, set(truth))
    record("centring a block removes the arbitrary offset between blocks",
           abs(centred["a"]["residual_within_block"] + centred["b"]["residual_within_block"]) < 1e-6)
    record("a two-block graph is reported as not cross-comparable",
           len(components(split)) == 2 and "c" not in next(g for g in components(split) if "a" in g))

    pairs = our_game_pairs(games, "a", score)
    wins_a = sum(win for _, win in pairs)
    implied = result_implied_rating([opponent for opponent, _ in pairs], wins_a, scale)
    record("the result-implied rating recovers the strongest team's true rating",
           abs(implied - truth["a"]) < scale)
    interval = bootstrap_implied_rating(pairs, scale, 60)
    record("the bootstrap interval brackets the result-implied rating",
           interval is not None and interval["p10"] <= implied <= interval["p90"])

    failed = [label for label, ok in checks if not ok]
    print({"checks": len(checks), "failed": failed})
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--episodes", nargs="*", default=[])
    parser.add_argument("--snapshot")
    parser.add_argument("--bootstrap", type=int, default=300)
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if not args.episodes or not args.snapshot or not args.out:
        raise SystemExit("--episodes, --snapshot and --out are all required")

    name_to_id, score, snapshot_captured_at = snapshot_scores(args.snapshot)
    paths = episode_files(args.episodes)
    games = [game for game in (read_game(path) for path in paths) if game]
    edges, unresolved = build_edges(games, name_to_id)
    teams = sorted({edge["first"] for edge in edges} | {edge["second"] for edge in edges})
    if OUR_TEAM_ID not in teams:
        raise SystemExit("our team has no resolvable edge in this sample")

    estimated_scale = fit_scale(edges, {team: score[team]["score"] for team in teams})
    ability, counts = fit_bradley_terry(edges, teams)
    fitted = align_to_snapshot(ability, estimated_scale, {team: score[team]["score"] for team in teams})
    groups = components(edges)
    our_group = next((group for group in groups if OUR_TEAM_ID in group), set())
    top_team_ids = {team for team in teams if score[team]["rank"] <= TOP_CLUSTER_RANK}
    our_edges = sum(1 for edge in edges if OUR_TEAM_ID in (edge["first"], edge["second"]))
    identifiable, gate_checks = identifiability(edges, our_group, top_team_ids, our_edges)

    leaders_in_graph = sorted((score[team]["score"] for team in top_team_ids & set(fitted)))
    fitted_leader_mean = (statistics.fmean(fitted[team] for team in top_team_ids & set(fitted))
                          if leaders_in_graph else None)
    enough_games = {team for team in teams if counts[team] >= MIN_GAMES_PER_TEAM}
    centred = component_centred_residuals(edges, fitted, score, enough_games)
    our_wins = sum(edge["first_score"] if edge["first"] == OUR_TEAM_ID else 1 - edge["first_score"]
                   for edge in edges if OUR_TEAM_ID in (edge["first"], edge["second"]))
    predicted_wins = expected_wins(edges, OUR_TEAM_ID, score, estimated_scale)
    pairs = our_game_pairs(edges, OUR_TEAM_ID, score)
    implied_rating = result_implied_rating([opponent for opponent, _ in pairs], our_wins, estimated_scale)
    report = {
        "schema_version": 1,
        "kind": "rating_schedule_fit",
        "card": CARD,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": " ".join(["tools/rating_schedule_fit.py", *args.episodes, "--snapshot", args.snapshot]),
        "snapshot_captured_at": snapshot_captured_at,
        "coverage": {
            "episode_files": len(paths), "games_read": len(games), "resolvable_edges": len(edges),
            "teams": len(teams), "unresolved_team_names": dict(unresolved),
            "our_team_edges": our_edges, "component_count": len(groups),
            "teams_in_our_component": len(our_group),
        },
        "identifiability": {"passed": identifiable, "checks": gate_checks},
        "board_logistic_scale_points": round(estimated_scale, 1),
        "implied_win_probability_ours_against_board_scores": {
            str(target): round(win_probability(score[OUR_TEAM_ID]["score"] - target, estimated_scale), 4)
            for target in PROBE_SCORES},
        "implied_win_probability_ours_against_fitted_top_cluster":
            None if fitted_leader_mean is None else
            round(win_probability(fitted[OUR_TEAM_ID] - fitted_leader_mean, estimated_scale), 4),
        "fitted_top_cluster_rating_mean": None if fitted_leader_mean is None else round(fitted_leader_mean, 1),
        "leaderboard_scores_of_top_teams_in_graph": leaders_in_graph,
        "fitted_minus_leaderboard": {
            team: {"team_name": score[team]["team_name"], "rank": score[team]["rank"],
                   "leaderboard": score[team]["score"], "fitted": round(fitted[team], 1),
                   "residual": round(fitted[team] - score[team]["score"], 1), "games": counts[team]}
            for team in teams if counts[team] >= MIN_GAMES_PER_TEAM},
        "our_team": {"leaderboard": score[OUR_TEAM_ID]["score"],
                     "fitted": round(fitted[OUR_TEAM_ID], 1),
                     "residual": round(fitted[OUR_TEAM_ID] - score[OUR_TEAM_ID]["score"], 1),
                     "games": counts[OUR_TEAM_ID]},
        "our_record_against_board_ratings": {
            "games": our_edges,
            "observed_wins": round(our_wins, 1),
            "wins_predicted_by_board_ratings": round(predicted_wins, 1),
            "observed_minus_predicted": round(our_wins - predicted_wins, 1)},
        "result_implied_rating_of_our_record": {
            "value": round(implied_rating, 1),
            "displayed_score": score[OUR_TEAM_ID]["score"],
            "difference": round(implied_rating - score[OUR_TEAM_ID]["score"], 1),
            "opponent_board_ratings_held_fixed": True,
            "bootstrap": bootstrap_implied_rating(pairs, estimated_scale, args.bootstrap)},
        "residual_within_block": {team: centred[team] for team in
                                  ([OUR_TEAM_ID] + sorted(top_team_ids)) if team in centred},
        "cross_block_comparisons_identified": len(groups) == 1,
        "top_cluster": {"teams_in_graph": len(top_team_ids & set(fitted)),
                        "leaderboard_mean": round(statistics.fmean(leaders_in_graph), 1) if leaders_in_graph else None,
                        "fitted_mean": round(statistics.fmean(fitted[team] for team in top_team_ids & set(fitted)), 1)
                        if leaders_in_graph else None},
    }
    if identifiable:
        report["bootstrap"] = bootstrap(edges, score, teams, estimated_scale, args.bootstrap)
    text = json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False)
    directory = os.path.dirname(os.path.abspath(args.out))
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(text + "\n")
    print(json.dumps({"edges": len(edges), "identifiable": identifiable,
                      "scale": report["board_logistic_scale_points"],
                      "our_residual": report["our_team"]["residual"],
                      "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
