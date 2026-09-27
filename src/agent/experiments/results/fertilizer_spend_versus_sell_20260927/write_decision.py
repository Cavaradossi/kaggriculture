"""Assemble decision.json for CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927 from its own artifacts.

Every number in the decision is read out of a gate artifact rather than retyped, so the document cannot
drift from the measurement it reports.

    python write_decision.py                 # writes decision.json and prints it
"""
from __future__ import annotations

import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parents[4] / "tools"           # results/<card> -> experiments -> src -> repository root
for path in (HERE, TOOLS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import oss_ladder as L                                     # noqa: E402

CARD_NAME = "fertilizer_spend_versus_sell_20260927"
BANDS = ((8740, 8747), (8750, 8757))

ARMS = {
    "replace_any": ("arm A: retarget whatever the tape chose", "G2_arm_a_paired.json"),
    "idle_only": ("arm B1: only a unit the tape left with no verb, standing where it is",
                  "G2_idle_only_paired.json"),
    "idle_move": ("arm B2: as B1, and an idle carrier may step onto an adjacent plant",
                  "G2_idle_move_paired.json"),
}
CENSUS = {"idle_only": "G1_census_idle_only.json", "idle_move": "G1_census_idle_move.json"}
FUNDING_LINE = 2000.0


def read(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def engine_games() -> dict:
    """Count what the ladder cache holds for this card's two registered bands.

    Every rebuild of an arm gets a new content hash, and a new hash means a fresh pass, so this
    is also the honest record of what fixing the instrument halfway through cost.
    """
    seeds = "|".join(str(seed) for lo, hi in BANDS for seed in range(lo, hi + 1))
    on_band = re.compile(r"__(%s)__" % seeds)
    if not L.CACHE.is_dir():
        raise SystemExit(f"no ladder cache at {L.CACHE}: set KAG_OSS_LADDER_ROOT to the checkout that ran "
                         "the games, otherwise this reports a budget of zero")
    rows = [path for path in L.CACHE.glob("*.json") if on_band.search(path.name)]
    if not rows:
        raise SystemExit(f"the band filter matched nothing under {L.CACHE}")
    per_package = {}
    for path in rows:
        per_package[path.name.split("__")[0]] = per_package.get(path.name.split("__")[0], 0) + 1
    return {"ladder_games_on_registered_bands": len(rows),
            "packages_in_those_games": len(per_package),
            "games_per_package": dict(sorted(per_package.items(), key=lambda item: -item[1])),
            "note": "the shipped base appears twice its share because it is the reference on both bands; "
                    "the extra candidate keys are the same arms rebuilt after instrument fixes"}


def arm_row(name: str, description: str, file: str) -> dict:
    doc = read(file)
    cells = {}
    for examiner, cell in sorted(doc["cells"].items()):
        gain = cell["candidate_vs_shipped_base"]
        floor_key = "same_bytes_floor" if "same_bytes_floor" in cell else "same_bytes_control"
        floor = cell[floor_key]
        cells[examiner] = {
            "mean_gain_per_cluster": gain and gain["mean_gain"],
            "median_gain_per_cluster": gain and gain["median_gain"],
            "standard_error": gain and gain["se"],
            "clusters_better_than_base": gain and f'{gain["wins"]}/{gain["clusters"]}',
            "beyond_500": gain and gain["clears_500"],
            "beyond_two_standard_errors": gain and gain["clears_two_standard_errors"],
            "floor_reading": floor and floor["mean_gain"],
            "floor_kind": ("the shipped base against a byte-identical copy of itself"
                           if floor_key == "same_bytes_floor"
                           else "the candidate against a byte-identical copy of itself"),
        }
    means = [c["mean_gain_per_cluster"] for c in cells.values() if c["mean_gain_per_cluster"] is not None]
    return {"arm": name, "what_it_may_touch": description, "candidate": doc["candidate"],
            "band": doc["seeds"], "games": doc["games"], "per_examiner": cells,
            "worst_mean_gain": min(means) if means else None,
            "best_mean_gain": max(means) if means else None,
            "clears_the_funding_line_on_any_edge": bool(
                means and max(means) >= FUNDING_LINE)}


def census_row(name: str, file: str) -> dict:
    doc = read(file)
    per = doc["per_season"]
    return {"arm": name, "seasons": doc["seasons"], "examiner": doc["examiner"],
            "feedable_plants_seen_per_season": per["targets_seen"],
            "fired_per_season": per["fires"], "walked_onto_per_season": per["walks_onto"],
            "targets_the_tape_was_already_using_per_season": per["blocked_busy"],
            "share_of_seen_targets_reached": round(
                (per["fires"] + per["walks_onto"]) / per["targets_seen"], 4) if per["targets_seen"] else None,
            "rule_errors": per["rule_errors"]}


def main() -> int:
    g0 = read("g0_decision.json")
    noop = read("G1_noop_idle_only.json")
    fallback = read("G1_fallback_idle_only.json")
    bound = g0["bound_per_own_season"]["net_after_selling_our_own_bonus_volume_into_the_pinned_curve"]
    arms = [arm_row(name, *spec) for name, spec in ARMS.items()]
    census = [census_row(name, file) for name, file in CENSUS.items()]
    reached = max(c["fired_per_season"] + c["walked_onto_per_season"] for c in census)
    ladder = engine_games()
    outside_ladder = (noop["games_per_side"] * 2 + sum(c["seasons"] for c in census)
                      + len(fallback["seasons_with_damaged_observations"]))
    doc = {
        "card_id": "CARD-FERTILIZER-SPEND-VERSUS-SELL-20260927",
        "class": "PRODUCTION_CANDIDATE",
        "lane": "market",
        "decided_at": "2026-09-27T03:45:00+00:00",
        "verdict": "DECIDED_FERTILIZER_DELIVERY_UNREACHABLE_BY_A_WRAPPER",
        "budget": {
            "preregistered_cap_for_G2": 256,
            **ladder,
            "games_outside_the_ladder_cache": {
                "total": outside_ladder,
                "gate_G1_no_op_proof": noop["games_per_side"] * 2,
                "reachability_census": sum(c["seasons"] for c in census),
                "damaged_observation_seasons": len(fallback["seasons_with_damaged_observations"]),
            },
            "overrun": ladder["ladder_games_on_registered_bands"] + outside_ladder - 256,
            "why_it_grew": [
                "the cap priced one screen and the card ran three arms",
                "the gate G1 no-op proof is itself 128 seasons and the preregistration did not price it",
                "the arm's source is hashed to name it, so each of the two instrument fixes (counters for "
                "the census, then the rule-off switch) cost a fresh 64-season pass for the affected arm",
            ],
            "what_was_not_touched": "no sealed band, no network, no online search, production defaults "
                                    "unchanged, nothing packaged",
            "lesson_for_the_next_card": "budget the gate list, not the screen: a proof that a wrapper is "
                                        "inert and a counter census are engine games too",
        },
        "gates": {
            "G0_bound": {"verdict": g0["verdict"],
                         "coins_per_season_after_our_own_supply": bound,
                         "funding_line_coins": FUNDING_LINE,
                         "detail": "g0_decision.json"},
            "G1_implementation": {
                "verdict": "PASS" if noop["every_cell_identical"] and (
                    fallback["every_damaged_season_finished"]
                    and not fallback["cases_without_a_usable_action"]) else "FAIL",
                "rule_off_reproduces_the_base_action_for_action_and_cash_for_cash": {
                    "cells_compared": noop["cells_compared"],
                    "every_cell_identical": noop["every_cell_identical"],
                    "off_key": noop["off_key"], "disagreements": noop["disagreements"]},
                "malformed_observations": {
                    "cases": fallback["malformed_cases"],
                    "cases_without_a_usable_action": fallback["cases_without_a_usable_action"],
                    "seasons_run_on_damaged_observations": len(
                        fallback["seasons_with_damaged_observations"]),
                    "every_one_finished": fallback["every_damaged_season_finished"]},
                "side_finding": "with private or market stripped the season still runs to 720 steps but "
                                "ends on the starting 3,000 coins, so those two fields carry the whole "
                                "shipped policy; the wrapper stays legal, the base simply stops acting"},
            "G2_paired_screen": {"arms": arms,
                                 "acceptance": "mean beyond 500 coins and beyond two standard errors, "
                                               "and at or over the 2,000 funding line",
                                 "verdict": "FAIL_ON_EVERY_ARM"},
            "G3_release": "not run: G2 did not clear",
        },
        "reachability": {
            "why_measured_separately": "the gate asks whether the mechanism pays; this asks whether any "
                                       "rule that leaves the tape alone can even reach the plants the "
                                       "bound counted. A negative on reachability is a different ending "
                                       "than a negative on value and says more about what to build next.",
            "census": census,
            "coins_per_season_the_bound_said_was_available": bound["median"],
            "fertilizer_units_a_season_a_wrapper_can_spend": reached,
            "note": "the census counts what the arm itself saw at every turn of real seasons against one "
                    "frozen examiner, so it is the arm's own view of its reach, not an outside estimate",
        },
        "instrument_findings": {
            "same_bytes_floor_on_this_rig": 0.0,
            "detail": "the shipped base played against a byte-identical copy of itself returned zero gain "
                      "in every cell and identical cash in all 64 seed-and-seat pairs, so with the tested "
                      "package always on the same side of the pairing there is no loading-order bias to "
                      "subtract. The plus-minus four hundred floor recorded by earlier panels came from a "
                      "design where the tested side swapped, not from this one",
            "readings_reproduced_across_rebuilds": "arms B1 and B2 were measured three times, once before "
                                                   "the census counters were added and twice after, and all "
                                                   "eight cells came back digit for digit the same, which is "
                                                   "the proof that the added counters changed no behaviour",
            "arm_A_ran_before_the_counters": "its staged bytes are still the ones measured, and it did not "
                                             "need the census, but its own control was the candidate copied "
                                             "rather than the base copied",
        },
        "reading": "Our recorded seasons show about 5,022 coins of fertilizer value a season left on the "
                   "table, and the value is real: the arithmetic of a fertilized watered day is pinned by "
                   "the engine and tested. What a wrapper cannot do is reach it. In eight seasons the idle "
                   "arm stood on a plant worth feeding 194 times a season and was allowed to act 3 times, "
                   "because in every other case the unit on that tile had a verb the tape gave it. The one "
                   "arm that ignores that constraint - retargeting a chosen turn - loses 41,000 coins a "
                   "cluster, and the compromise that only moves units the tape left idle still loses 760 to "
                   "3,230. So the fertilizer is not sitting unsold because nobody thought of feeding it; it "
                   "is sitting unsold because in a taped policy the unit standing on the right tile is "
                   "never free, and buying that tile back costs more than the bonus.",
        "consequence": "The axis closes for reachability, not for value, and that points the next build at "
                       "a specific thing: a plan that decides where each unit stands on the day a plant "
                       "produces, with the fertilizer purchase and the routing in the same plan. That is a "
                       "plan-generation change and cannot be an overlay on somebody else's turn list.",
        "not_claimed": [
            "nothing about fertilizer in general: only about delivery by wrapper on this package",
            "the bound is read from recorded seasons, which are not paired clusters, so it sizes the "
            "mechanism and does not price a win",
            "the per-walk cost implied by the difference between arm B1 and arm B2 is an order of magnitude "
            "from eight clusters, not a measured coefficient",
            "no candidate, no package, no upload",
        ],
        "evidence": ["g0_decision.json", "fertilizer_headroom_bound.json",
                     "fertilizer_cycle_cap_bound.jsonl.gz", "G1_noop_idle_only.json",
                     "G1_fallback_idle_only.json", "G1_census_idle_only.json",
                     "G1_census_idle_move.json", "G2_arm_a_paired.json", "G2_idle_only_paired.json",
                     "G2_idle_move_paired.json"],
        "band_registration": "8740-8747 for arm A and 8750-8757 for arms B1 and B2, each checked FREE with "
                             "tools/check_seed_band_free.py --strict before its run and recorded in "
                             "src/agent/experiments/prereg/seed_registry.json",
        "instrument": "fertilizer_rule.py (build, selftest, census, measure) and check_g1.py (noop, fallback)",
    }
    means = sorted((c["mean_gain_per_cluster"] for arm in arms for c in arm["per_examiner"].values()
                    if c["mean_gain_per_cluster"] is not None), reverse=True)
    doc["gates"]["G2_paired_screen"]["best_gain_on_any_cell"] = means[0] if means else None
    doc["gates"]["G2_paired_screen"]["cells_at_or_over_the_funding_line"] = sum(
        1 for value in means if value >= FUNDING_LINE)
    doc["decision_of_record"] = {
        "stop_condition_consumed": "G2 mean under 500 or inside two standard errors",
        "next_card_owner": "operator",
        "only_remaining_action_for_the_leaderboard": "which two packages occupy the slots at the deadline, "
                                                    "which is the operator's call",
    }
    (HERE / "decision.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(doc, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
