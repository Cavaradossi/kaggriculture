"""Gates G1 and G2 of CARD-ONLINE-LOSS-REPLAY-SCALE-20260927: group every paired quantity by outcome.

The unit is one recorded game, and within that game both seats share the board, the market inventory and
the town sequence, so ours-minus-theirs is paired by construction. Two questions are answered separately
because they are easily confused:

1. Does a quantity differ between the games we won and the games we lost? That describes our results and
   is easy to pass for a handle.
2. Does the same winner-minus-loser signature appear in games we were not in? If it does, the quantity
   tells us what winning looks like, not what we could change.

Both standard errors are reported. The naive one treats every game as its own sample; the opponent-clustered
one treats all games against one opponent as one sample, which is the conservative reading because our
opponent pool is small and repeats. A quantity counts as separating only past two of those standard errors,
and its size is then read against the +2,000-coin funding line.

Run: python summarise_scale.py [--in episode_features.jsonl] [--out scale_report.json]
"""
from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from statistics import mean, pstdev

FUNDING_LINE = 2000.0
SE_MULTIPLE = 2.0
DAYS = 30
MARGIN_DAY = 26


def units(mapping):
    return float(sum((mapping or {}).values()))


def crop_group(mapping, test):
    return float(sum(value for key, value in (mapping or {}).items()
                     if key.startswith("plant_") and test(key)))


def seat(row, key, side):
    """One seat's reading of a mirrored quantity: the extractor writes every quantity twice, our_ and their_."""
    return row[("our_" if side == "our" else "their_") + key]


QUANTITIES = {
    "gain_last_day": lambda row, side: seat(row, "gain_last_day", side),
    "gain_last_two_days": lambda row, side: seat(row, "gain_last_two_days", side),
    "gain_last_four_days": lambda row, side: (
        seat(row, "cash", side) - seat(row, "cash_by_day", side)[MARGIN_DAY]),
    "gain_days0_to_26": lambda row, side: seat(row, "cash_by_day", side)[MARGIN_DAY]
        - seat(row, "cash_by_day", side)[0],
    "lead_at_day26": lambda row, side: row["our_lead_at_day26"] * (1 if side == "our" else -1),
    "final_cash": lambda row, side: seat(row, "cash", side),
    "workers_at_dusk": lambda row, side: float(seat(row, "workers", side)),
    "quadrants": lambda row, side: float(len(seat(row, "quadrants", side))),
    "shed_units_at_dusk": lambda row, side: units(seat(row, "shed", side)),
    "planted_cells": lambda row, side: crop_group(seat(row, "crops", side), lambda key: True),
    "planted_premium_cells": lambda row, side: crop_group(
        seat(row, "crops", side), lambda key: key[6:] in ("STRAWBERRY", "MELON", "TOMATO")),
    "weeds_at_dusk": lambda row, side: float((seat(row, "crops", side) or {}).get("weed", 0)),
    "empty_owned_cells": lambda row, side: float(
        (seat(row, "crops", side) or {}).get("empty_owned_cell", 0)),
    "sold_units_total": lambda row, side: units(seat(row, "sold", side)),
    "sold_units_last_two_days": lambda row, side: units(seat(row, "sold_late", side)),
    "sell_orders_total": lambda row, side: units(seat(row, "sold_orders", side)),
    "sell_orders_last_two_days": lambda row, side: units(seat(row, "sold_orders_late", side)),
    "bought_orders_total": lambda row, side: units(seat(row, "bought", side)),
    "field_verbs_total": lambda row, side: units(seat(row, "verbs", side)),
}

# Several packages write one huge number meaning "sell everything", so the unit totals read the order cap,
# not the flow. They stay in the table for completeness and are kept out of the decision lists.
CAP_SATURATED = {"sold_units_total", "sold_units_last_two_days"}


def clustered_stats(rows, name):
    """Mean paired difference for one quantity, with the naive and the opponent-clustered standard error.

    The two one-sided means are reported next to the difference: a paired gap of +2 cells can come from us
    filling in two cells or from the opponent leaving two idle, and those are different findings.
    """
    values = []
    our_values = []
    their_values = []
    by_opponent = defaultdict(list)
    for row in rows:
        try:
            ours = QUANTITIES[name](row, "our")
            theirs = QUANTITIES[name](row, "their")
            delta = ours - theirs
        except (KeyError, TypeError):
            continue
        values.append(delta)
        our_values.append(ours)
        their_values.append(theirs)
        by_opponent[row["opponent_team"]].append(delta)
    n = len(values)
    if n < 3:
        return None
    group_means = [mean(group) for group in by_opponent.values()]
    se_iid = pstdev(values) / math.sqrt(n) if n > 1 else 0.0
    se_opponent = (pstdev(group_means) / math.sqrt(len(group_means))) if len(group_means) > 1 else 0.0
    ordered = sorted(values)
    return {
        "games": n,
        "opponents": len(group_means),
        "mean_our_value": round(mean(our_values), 1),
        "mean_their_value": round(mean(their_values), 1),
        "mean_our_minus_theirs": round(mean(values), 1),
        "median_our_minus_theirs": round(ordered[n // 2], 1),
        "sd": round(pstdev(values), 1),
        "se_iid": round(se_iid, 1),
        "se_by_opponent": round(se_opponent, 1),
        "se_used": round(max(se_iid, se_opponent), 1),
    }


def compare(winning, losing, name):
    """Does the winner signature differ between our wins and our losses by more than the spread allows?"""
    ours = clustered_stats(winning, name)
    theirs = clustered_stats(losing, name)
    if not ours or not theirs:
        return None
    gap = ours["mean_our_minus_theirs"] - theirs["mean_our_minus_theirs"]
    se = math.sqrt(ours["se_used"] ** 2 + theirs["se_used"] ** 2)
    return {
        "quantity": name,
        "in_wins": ours,
        "in_losses": theirs,
        "win_minus_loss": round(gap, 1),
        "se": round(se, 1),
        "ratio": round(gap / se, 2) if se else None,
        "separates": bool(se and abs(gap) > SE_MULTIPLE * se),
        "reaches_funding_line": bool(abs(gap) >= FUNDING_LINE),
        "order_cap_saturated": name in CAP_SATURATED,
    }


def trajectory(rows):
    """Mean lead at each dusk, so the day a game is decided is visible rather than inferred."""
    curves = [[row["our_cash_by_day"][day] - row["their_cash_by_day"][day] for day in range(DAYS)]
              for row in rows]
    if not curves:
        return None
    return [round(mean([curve[day] for curve in curves]), 1) for day in range(DAYS)]


def seasons_by_result(rows, winner):
    """Each game's winning (or losing) season, whichever seat it happened to be on."""
    out = []
    for row in rows:
        if row["outcome"] not in ("W", "L"):
            continue
        our_side_won = row["outcome"] == "W"
        is_winner = our_side_won == winner
        key = "our" if is_winner else "their"
        curve = row["%s_cash_by_day" % key]
        final = row["%s_cash" % key]
        if final and final > 0:
            out.append((curve, final))
    return out


def conversion_share_seasons(seasons):
    """Mean fraction of a season's cash earned on each day.

    Absolute cash cannot be compared between our games and the top-tier games: the same measure swings by
    tens of thousands with the board and the era. A share of that season's own money is scale-free, which is
    what makes the top tier's timing usable as a reference for ours.
    """
    if not seasons:
        return None
    profiles = []
    for curve, final in seasons:
        gains = [curve[0]] + [curve[day] - curve[day - 1] for day in range(1, DAYS)]
        profiles.append([gain / final for gain in gains])
    return [round(mean([profile[day] for profile in profiles]), 4) for day in range(DAYS)]


def cumulative_share(season_profile):
    if season_profile is None:
        return None
    total = sum(season_profile) or 1.0
    running, out = 0.0, []
    for share in season_profile:
        running += share
        out.append(round(running / total, 3))
    return out


def per_commodity(rows, our_key, their_key):
    gaps = defaultdict(list)
    for row in rows:
        for key in set(row.get(our_key) or {}) | set(row.get(their_key) or {}):
            gaps[key].append(float((row.get(our_key) or {}).get(key, 0))
                             - float((row.get(their_key) or {}).get(key, 0)))
    return {key: {"games": len(values), "mean_units_our_minus_theirs": round(mean(values), 2)}
            for key, values in sorted(gaps.items()) if len(values) >= 20}


def mean_per_key(rows, key, label):
    """Mean count of every name that appears in one dictionary field, for one side of a set of games.

    Levels, not the paired difference. How many tiles are in each state at dusk and how many times each
    field verb was issued do not depend on which pool a game came from the way cash does, so the top tier's
    own levels are a usable reference for ours. Keys absent from a row count as zero, which is what they
    physically mean.
    """
    if not rows:
        return None
    names = set()
    for row in rows:
        names |= set(row.get(key) or {})
    return {"games": len(rows), label: {
        name: round(mean(float((row.get(key) or {}).get(name, 0)) for row in rows), 1)
        for name in sorted(names)}}


def usable(row):
    return (row.get("outcome") in ("W", "L", "D") and len(row.get("our_cash_by_day") or []) == DAYS
            and len(row.get("their_cash_by_day") or []) == DAYS)


def group_mean(rows, key):
    return round(mean([row[key] for row in rows]), 1) if rows else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="source", default="episode_features.jsonl")
    parser.add_argument("--out", default="scale_report.json")
    args = parser.parse_args()

    rows, unreadable = [], []
    for line in open(args.source, encoding="utf-8"):
        try:
            row = json.loads(line)
        except ValueError:
            unreadable.append({"raw": line[:80]})
            continue
        (rows if usable(row) else unreadable).append(row)

    def dedupe(candidates):
        seen = set()
        kept = []
        for row in candidates:
            if row["path"] not in seen:
                seen.add(row["path"])
                kept.append(row)
        return kept

    own = dedupe([row for row in rows if row["kind"] == "own"])
    self_play = dedupe([row for row in rows if row["kind"] == "self_play"])
    top_live = dedupe([row for row in rows if row.get("pool") == "top_live"])
    admitted = dedupe([row for row in rows if row.get("pool") == "admitted"])
    external = top_live + admitted

    wins = [row for row in own if row["outcome"] == "W"]
    losses = [row for row in own if row["outcome"] == "L"]
    draws = [row for row in own if row["outcome"] == "D"]
    top_wins = [row for row in top_live if row["outcome"] == "W"]
    top_losses = [row for row in top_live if row["outcome"] == "L"]
    admitted_wins = [row for row in admitted if row["outcome"] == "W"]
    admitted_losses = [row for row in admitted if row["outcome"] == "L"]

    report = {
        "card_id": "CARD-ONLINE-LOSS-REPLAY-SCALE-20260927",
        "g1_coverage": {
            "usable_games": len(rows),
            "games_with_our_seat": len(own), "our_wins": len(wins), "our_losses": len(losses),
            "our_draws": len(draws), "self_play_games": len(self_play),
            "top_tier_games": len(top_live), "older_third_party_games": len(admitted),
            "unreadable_rows": len(unreadable),
            "unreadable_reasons": dict(Counter(str(row.get("unreadable"))[:60] for row in unreadable)),
            "problem_flags": dict(Counter(flag for row in rows for flag in row.get("problems") or [])),
            "rows_by_submission": dict(Counter(row["submission"] for row in rows).most_common()),
            "top_tier_teams": dict(Counter(row["subject_team"] for row in top_live).most_common(20)),
            "games_by_opponent": dict(Counter(row["opponent_team"] for row in own).most_common(40)),
        },
        "g2_our_wins_versus_our_losses": {},
        "g2_top_tier_winner_versus_loser_baseline": {},
        "g2_older_third_party_winner_versus_loser_baseline": {},
        "g2_windows": {},
    }
    for name in QUANTITIES:
        report["g2_our_wins_versus_our_losses"][name] = compare(wins, losses, name)
        report["g2_top_tier_winner_versus_loser_baseline"][name] = compare(
            top_wins, top_losses, name)
        report["g2_older_third_party_winner_versus_loser_baseline"][name] = compare(
            admitted_wins, admitted_losses, name)

    comebacks = [row for row in losses if row["our_lead_at_day26"] > 0]
    rallies = [row for row in wins if row["our_lead_at_day26"] < 0]
    our_profile_wins = conversion_share_seasons(seasons_by_result(wins, winner=True))
    our_profile_losses = conversion_share_seasons(seasons_by_result(losses, winner=False))
    top_profile_winners = conversion_share_seasons(seasons_by_result(top_live, winner=True))
    top_profile_losers = conversion_share_seasons(seasons_by_result(top_live, winner=False))
    report["g2_windows"] = {
        "lead_curve_in_wins": trajectory(wins),
        "lead_curve_in_losses": trajectory(losses),
        "lead_curve_in_top_tier_games": trajectory(top_live),
        "conversion_share_by_day": {
            "our_wins": our_profile_wins,
            "our_losses": our_profile_losses,
            "top_tier_winners": top_profile_winners,
            "top_tier_losers": top_profile_losers,
        },
        "cumulative_conversion_share": {
            "our_wins": cumulative_share(our_profile_wins),
            "our_losses": cumulative_share(our_profile_losses),
            "top_tier_winners": cumulative_share(top_profile_winners),
            "top_tier_losers": cumulative_share(top_profile_losers),
        },
        "sold_orders_attempted_by_commodity_in_wins": per_commodity(
            wins, "our_sold_orders", "their_sold_orders"),
        "sold_orders_attempted_by_commodity_in_losses": per_commodity(
            losses, "our_sold_orders", "their_sold_orders"),
        "sold_units_attempted_by_commodity_in_losses": per_commodity(
            losses, "our_sold", "their_sold"),
        "bought_orders_by_kind_in_losses": per_commodity(losses, "our_bought", "their_bought"),
        "led_at_day26_but_lost": {
            "games": len(comebacks),
            "mean_lead_at_day26": group_mean(comebacks, "our_lead_at_day26"),
            "mean_final_margin": group_mean(comebacks, "margin"),
            "mean_our_gain_last_day": group_mean(comebacks, "our_gain_last_day"),
            "mean_their_gain_last_day": group_mean(comebacks, "their_gain_last_day"),
        },
        "trailed_at_day26_but_won": {
            "games": len(rallies),
            "mean_lead_at_day26": group_mean(rallies, "our_lead_at_day26"),
            "mean_final_margin": group_mean(rallies, "margin"),
            "mean_our_gain_last_day": group_mean(rallies, "our_gain_last_day"),
            "mean_their_gain_last_day": group_mean(rallies, "their_gain_last_day"),
        },
    }

    report["g1_pool_census"] = {}
    for pool in sorted({row["pool"] for row in own}):
        games = [row for row in own if row["pool"] == pool]
        report["g1_pool_census"][pool] = {
            "games": len(games),
            "wins": sum(1 for row in games if row["outcome"] == "W"),
            "losses": sum(1 for row in games if row["outcome"] == "L"),
            "draws": sum(1 for row in games if row["outcome"] == "D"),
            "mean_final_cash": group_mean(games, "our_cash"),
            "opponents": sorted({row["opponent_team"] for row in games})[:12],
            "dusk_tiles": mean_per_key(games, "our_crops", "cells"),
        }

    report["g3_tier_levels"] = {
        "dusk_tiles": {
            "our_games_we_won": mean_per_key(wins, "our_crops", "cells"),
            "our_games_we_lost": mean_per_key(losses, "our_crops", "cells"),
            "the_teams_we_played": mean_per_key(own, "their_crops", "cells"),
            "top_tier_winners": mean_per_key(top_wins, "our_crops", "cells"),
            "top_tier_losers": mean_per_key(top_losses, "our_crops", "cells"),
        },
        "field_actions_per_season": {
            "our_games_we_won": mean_per_key(wins, "our_verbs", "actions"),
            "our_games_we_lost": mean_per_key(losses, "our_verbs", "actions"),
            "the_teams_we_played": mean_per_key(own, "their_verbs", "actions"),
            "top_tier_seat_zero": mean_per_key(top_live, "our_verbs", "actions"),
        },
        "market_orders_per_season": {
            "our_games_we_won": mean_per_key(wins, "our_sold_orders", "orders"),
            "our_games_we_lost": mean_per_key(losses, "our_sold_orders", "orders"),
            "the_teams_we_played": mean_per_key(own, "their_sold_orders", "orders"),
            "top_tier_seat_zero": mean_per_key(top_live, "our_sold_orders", "orders"),
        },
        "purchases_per_season": {
            "our_games_we_won": mean_per_key(wins, "our_bought", "orders"),
            "our_games_we_lost": mean_per_key(losses, "our_bought", "orders"),
            "the_teams_we_played": mean_per_key(own, "their_bought", "orders"),
            "top_tier_seat_zero": mean_per_key(top_live, "our_bought", "orders"),
        },
        "why_levels_are_used_here": "These count tiles, issued verbs and issued orders, not coins. Cash "
                                    "levels are not comparable between pools, tile and verb counts are.",
    }

    separating = [entry for entry in report["g2_our_wins_versus_our_losses"].values() if entry
                  and entry["separates"] and not entry["order_cap_saturated"]]
    baseline = report["g2_top_tier_winner_versus_loser_baseline"]
    report["decision"] = {
        "quantities_separating_our_wins_from_our_losses": sorted(
            ({"quantity": entry["quantity"], "win_minus_loss": entry["win_minus_loss"],
              "se": entry["se"], "ratio": entry["ratio"],
              "top_tier_baseline_win_minus_loss":
                  (baseline.get(entry["quantity"]) or {}).get("win_minus_loss"),
              "top_tier_baseline_also_separates":
                  bool((baseline.get(entry["quantity"]) or {}).get("separates"))}
             for entry in separating),
            key=lambda item: -abs(item["win_minus_loss"])),
        "separating_for_us_and_not_for_the_top_tier": sorted(
            ({"quantity": entry["quantity"], "win_minus_loss": entry["win_minus_loss"]}
             for entry in separating
             if baseline.get(entry["quantity"]) and not baseline[entry["quantity"]]["separates"]),
            key=lambda item: -abs(item["win_minus_loss"])),
        "H1_separable_quantity_found": bool(separating),
        "H2_no_separable_quantity": not separating,
        "lead_to_price_on_a_separate_card": {
            "quantity": "FERTILIZE issued per season, beside COLLECT_FERTILIZER",
            "levels": {group: {name: (report["g3_tier_levels"]["field_actions_per_season"][group] or {})
                                     .get("actions", {}).get(name)
                               for name in ("FERTILIZE", "COLLECT_FERTILIZER", "PLANT", "WATER", "HARVEST")}
                       for group in ("our_games_we_won", "our_games_we_lost", "the_teams_we_played",
                                     "top_tier_seat_zero")},
            "engine_rule_pinned": "kaggle_environments 1.32.7 kaggriculture.py L475-482 and L796-803: one "
                                  "FERTILIZER unit spent on a plant tile sets fertilized_until_day to day+2, "
                                  "and on each watered day inside that window the tile gains 2 units instead "
                                  "of 1, capped at the crop's max_yield.",
            "why_this_is_only_a_lead": "A level difference between pools is not a paired effect. It says the "
                                       "leaders turn collected fertilizer into crop units about 1.8 times as "
                                       "often as we do and sell the rest, on the same unlocked land and the "
                                       "same workforce. It does not show that doing the same would raise our "
                                       "cash: the extra units exist only where a watered plant still has "
                                       "max_yield headroom, and each unit applied is a unit not sold.",
            "bound_the_next_card_must_compute": "Over our own recorded seasons, count watered plant-days with "
                                                "max_yield headroom by crop, take the marginal price actually "
                                                "realised on the fertilizer we did sell, and report the "
                                                "sell-versus-apply difference per season. If that bound is "
                                                "under 2,000 coins per cluster the axis closes without a "
                                                "production card.",
        },
        "note": "This card is DIAGNOSTIC and funds nothing. A separating quantity is a lead for a later "
                "intervention card; within-episode contrast cannot show that changing it would change the "
                "outcome, and one recorded game is not one replay cluster, so the +2,000 line is a size "
                "reference here rather than the promotion gate.",
    }
    text = json.dumps(report, indent=1, ensure_ascii=False)
    with open(args.out, "w", encoding="utf-8") as handle:
        handle.write(text + "\n")
    print("games: ours %d (W %d / L %d / D %d), top tier %d, older third party %d"
          % (len(own), len(wins), len(losses), len(draws), len(top_live), len(admitted)))
    for entry in report["decision"]["quantities_separating_our_wins_from_our_losses"]:
        print("%-26s win-minus-loss %10.1f  se %8.1f  ratio %5.2f  top tier %9s%s"
              % (entry["quantity"], entry["win_minus_loss"], entry["se"], entry["ratio"],
                 entry["top_tier_baseline_win_minus_loss"],
                 "  [also in top tier]" if entry["top_tier_baseline_also_separates"] else ""))
    print("cumulative share of the season's cash reached by day (0-indexed):")
    for label, curve in report["g2_windows"]["cumulative_conversion_share"].items():
        if curve:
            print("  %-18s %s" % (label, [curve[day] for day in (3, 7, 11, 15, 19, 23, 26, 29)]))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
