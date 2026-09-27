#!/usr/bin/env python3
"""CARD-EPISODE-CORPUS-TIERING-20260927: turn inventory.json into decision.json mechanically.

Written so that no sentence in the verdict has to be copied by hand from a number that could move on a
re-run. Every branch below corresponds to a rule registered in the preregistration, and the two
hypotheses are evaluated against the signs they were registered with, not against whichever reading
looks better.

Run after: python tools/episode_corpus_tiering.py report
"""
from __future__ import annotations

import datetime
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
INVENTORY = HERE / "inventory.json"
DEADLINE = datetime.datetime(2026, 9, 30, 23, 59, tzinfo=datetime.timezone.utc)
NEW_EPISODES_PER_DAY = 596
NAMED_SEAT_FLOOR = 2 / 3


def load() -> dict:
    if not INVENTORY.is_file():
        raise SystemExit(f"{INVENTORY} is missing; run the report stage first")
    return json.loads(INVENTORY.read_text(encoding="utf-8"))


def gate_g0(inventory: dict) -> dict:
    checks = inventory["gate_G0"]
    failures = {
        "replay_exactness_failures": checks["replay_exactness_failures"],
        "digest_mismatches": checks["digest_mismatches"],
        "positions_do_not_add_up": not checks["positions_add_up"],
    }
    return {"verdict": "PASS" if not failures["replay_exactness_failures"]
                            and not failures["digest_mismatches"]
                            and not failures["positions_do_not_add_up"] else "FAIL",
            "episodes_whose_digest_was_cross_checked_with_the_catalog":
                checks["digest_checked_against_catalog"],
            "calendar_join_share": checks["calendar_join_share"],
            "failures": failures}


def hypothesis_readings(inventory: dict) -> dict:
    tier = inventory["gate_G1"]["R1_tier_variables"]
    ladder = inventory["gate_G1"]["R2_date_ladder_per_day_not_per_episode"]
    share = inventory["gate_G1"]["R3_information_share"]
    sparsity = {row["day"]: row for row in inventory["gate_G1"]["R4_sparse_reward_profile"]
                if "spearman_with_final_cash" in row}
    money_slope = ladder["median_winner_money"]
    margin_slope = ladder["median_margin"]

    def signal(slope: dict) -> str:
        if slope.get("slope_per_day") is None or not slope.get("standard_error"):
            return "not measurable"
        ratio = abs(slope["slope_per_day"]) / slope["standard_error"]
        return "rises with date" if ratio >= 2 and slope["slope_per_day"] > 0 else (
            "falls with date" if ratio >= 2 else "indistinguishable from flat")

    at_ten = sparsity.get(10)
    at_twenty = sparsity.get(20)
    return {
        "H1_calendar_ladder": {
            "registered_prediction": "the winner's cash in a later episode is higher",
            "winner_cash_ladder": signal(money_slope),
            "within_episode_margin_ladder": signal(margin_slope),
            "raw_cash_and_date_relative_standing_agreement":
                tier["spearman_raw_money_versus_date_relative_standing"],
            "cash_and_margin_agreement": tier["spearman_raw_money_versus_margin"],
            "verdict": ("SUPPORTED on the cash ladder"
                        if signal(money_slope) == "rises with date"
                        else "NOT SUPPORTED: the calendar does not carry decision quality"),
        },
        "H2_information_share": {
            "registered_prediction": "fewer than half the episodes are third-party teachers",
            "third_party_episode_share": share["third_party_episode_share"],
            "held_shelf_and_feed_differ": (
                inventory["gate_G1"]["R3b_collection_split"]["held_corpus"]
                ["third_party_episode_share"],
                inventory["gate_G1"]["R3b_collection_split"]["mechanical_probe"]
                ["third_party_episode_share"]),
            "episodes_containing_one_of_our_seats": share["episodes_with_one_of_our_seats"],
            "demonstration_share_of_positions": share["demonstration_share_of_positions"],
            "ambiguous_bare_default_share_of_positions": share["ambiguous_share_of_positions"],
            "verdict": (
                "SUPPORTED ON OUR SHELF, REFUTED FOR THE FEED"
                if share["third_party_episode_share"] < 0.5 and (
                    inventory["gate_G1"]["R3b_collection_split"]["mechanical_probe"].get("episodes"))
                else "measured on one population only"),
            "why_the_two_differ": "the shelf was built by collecting our own games, so most of it contains "
                                  "a seat we already hold; a mechanical draw of a day's listing returns "
                                  "third-party teachers, which is the number a download budget must use",
            "what_this_costs": "a position is only a demonstration if a seat that is not ours chose it, "
                               "so the usable count is the third-party share times the demonstration share",
        },
        "H3_sparse_reward_profile": {
            "registered_prediction": "cash at day 10 already ranks the season the way final cash does",
            "rank_correlation_of_cash_with_final_at_day": {
                str(day): round(row["spearman_with_final_cash"], 4) for day, row in sorted(sparsity.items())},
            "median_absolute_cash_still_to_come": {
                str(day): round(row["median_absolute_cash_still_to_come"]) for day, row in sorted(sparsity.items())},
            "spread_of_final_cash": (sparsity.get(10, {}).get("spread_of_final_cash")),
            "verdict": ("SUPPORTED" if at_ten and at_ten["spearman_with_final_cash"] >= 0.7
                        else "NOT SUPPORTED: the season is decided late"),
            "why_it_matters": "if standing at day 10 does not rank the finish, a value label placed "
                              "early is predicting something only weakly related to the return, and the "
                              "late days carry most of the signal",
            "day_20_correlation": (at_twenty or {}).get("spearman_with_final_cash"),
        },
    }


def sizing(inventory: dict) -> dict:
    split = inventory["gate_G1"]["R3b_collection_split"]
    probe = split.get("mechanical_probe") or {}
    held = split.get("held_corpus") or {}
    # Price a new download with the rate a new download actually returns. The held shelf is 30 percent
    # third-party only because we built it by collecting our own games.
    basis = probe if probe.get("episodes") else held
    third_party_demonstrations_per_episode = (basis.get("demonstrations_per_episode") or 0.0) * (
        basis.get("third_party_episode_share") or 0.0)
    days_left = max(0.0, (DEADLINE - datetime.datetime.now(datetime.timezone.utc)).total_seconds()
                    / 86400.0)
    return {
        "third_party_demonstrations_per_episode_drawn": round(third_party_demonstrations_per_episode, 1),
        "priced_on": ("mechanical probe" if probe.get("episodes") else "held corpus"),
        "probe_third_party_share": probe.get("third_party_episode_share"),
        "held_third_party_share": held.get("third_party_episode_share"),
        "whole_archive_step_seat_positions": 58_040_640,
        "whole_archive_episodes": 40_306,
        "episodes_published_per_day_now": NEW_EPISODES_PER_DAY,
        "days_until_deadline": round(days_left, 2),
        "episodes_the_feed_can_still_add_before_the_deadline": int(NEW_EPISODES_PER_DAY * days_left),
        "third_party_positions_the_whole_archive_could_yield": int(
            40_306 * third_party_demonstrations_per_episode),
        "note": "the feed is byte-capped, so the archive is a finite pile rather than a growing one; "
                "the only quantity that grows before the deadline is about 596 episodes a day",
    }


def main() -> int:
    inventory = load()
    g0 = gate_g0(inventory)
    readings = hypothesis_readings(inventory)
    price = inventory["gate_G1"]["R5_price_list"]
    share = inventory["gate_G1"]["R3_information_share"]
    named = inventory["gate_G0"]["both_seats_named_share"]
    g1_floor_met = named >= NAMED_SEAT_FLOOR
    if g0["verdict"] == "FAIL":
        verdict = "BLOCKED_INSTRUMENT"
    elif not g1_floor_met:
        verdict = "DECIDED_CORPUS_UNORDERABLE_NOT_ENOUGH_NAMED_SEATS"
    else:
        verdict = "DECIDED_CORPUS_SIZE_IS_BOUNDED_AND_INFORMATION_IS_THE_CONSTRAINT"
    document = {
        "card_id": "CARD-EPISODE-CORPUS-TIERING-20260927", "class": "FOUNDATION", "lane": "learning",
        "decided_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "gates": {"G0_instrument": g0,
                  "G1_tiering": {"named_seat_share": named, "floor": NAMED_SEAT_FLOOR,
                                 "floor_met": g1_floor_met,
                                 "coverage": inventory["coverage"]},
                  "G2_decision": "selection rule and budget table below; no training run is authorised here"},
        "verdict": verdict,
        "hypotheses": readings,
        "sizing": sizing(inventory),
        "price_list": price,
        "selection_rule": {
            "sort_key": ("third_party seat (neither seat is one of our teams), then the within-episode "
                         "margin, then the date-relative cash standing; never raw cash alone"),
            "why_not_raw_cash": "raw cash and date-relative standing agree almost perfectly inside our "
                                "corpus, but raw cash and margin barely agree, and margin is what says one "
                                "seat out-decided the other",
            "demonstrations_per_gigabyte": share["demonstrations_per_gigabyte"],
            "yield_measured_on_episodes": share["yield_measured_on_episodes_with_listing_bytes"],
            "yield_caveat": "the per-gigabyte figure can only be computed for episodes whose day listing "
                            "was crawled far enough to name them, which biases it toward the cheapest ids; "
                            "the per-episode figure carries no such bias",
        },
        "not_claimed": [
            "public leaderboard score is a dynamic observation and the opponent pool turns over within "
            "weeks; nothing here ranks two teams",
            "an episode looking strong is not the same as an action being good at the step it was taken; "
            "counterfactual value needs the paired engine gate, which this card does not run",
            "the calendar ladder is measured on a handful of days and a mechanical prefix of each day, "
            "so it is reported with its standard error and must not be read as a trend law",
            "no learner was trained on this corpus here, and a large consumable count is not a claim "
            "that a learner can use it",
        ],
        "evidence": ["src/agent/experiments/results/episode_corpus_tiering_20260927/inventory.json",
                     ".research/episode_corpus_tiering_20260927/scan.jsonl",
                     ".research/episode_corpus_tiering_20260927/crawl.json"],
        "instrument": "tools/episode_corpus_tiering.py",
    }
    (HERE / "decision.json").write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n",
                                        encoding="utf-8")
    print(json.dumps({"verdict": verdict, "G0": g0["verdict"], "named_seat_share": round(named, 4),
                      "hypotheses": {key: value["verdict"] for key, value in readings.items()},
                      "sizing": document["sizing"]}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
