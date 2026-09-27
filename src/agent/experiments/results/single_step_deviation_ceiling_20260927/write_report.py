"""Gate G1 readout and decision for CARD-SINGLE-STEP-DEVIATION-CEILING-20260927.

Every number is recomputed from the artifacts the pass wrote, so the report cannot drift from the
measurement. Three questions are answered, and the second exists because the first is not
interpretable on its own:

    ceiling        the best single-turn replacement a season contains, in coins
    null           what the best of that many *perturbations* would give if they were drawn from the
                   season's own pool of alternatives anywhere. Selecting the maximum of a hundred and
                   fifty ways to disturb a season is a large number whether or not the season contains
                   a bad decision, because the world re-realises: the opponent tape, the shared market
                   and the per-day random stream that feeds both weeds and shop unlocks all move.
                   The excess over that null is the part a decision can be blamed or credited for.
    separability     can a rule that reads only position, the tape's own verbs and posted prices tell
                   the high-excess nodes from ordinary ones? A ceiling that only exists with hindsight
                   authorises no build.

    python write_report.py        # writes ceiling_summary.json and decision.json, prints both
"""
from __future__ import annotations

import argparse
import collections
import datetime
import gzip
import json
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[4]
for path in (REPO / "tools", REPO / "tools" / "fastsim"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import record_seasons as R                              # noqa: E402  (bulk directory and band helpers)

CARD = "CARD-SINGLE-STEP-DEVIATION-CEILING-20260927"
FUNDING_LINE = 2000.0
SEPARABLE_AT = 0.65
FEATURES = ("day", "hour", "money", "money_delta_from_previous", "hands_at_dusk",
            "alternatives_at_node", "winner_stands_on_plant", "winner_stands_on_empty",
            "winner_is_pass", "winner_touches_market", "hour_is_last_of_day")
_cache = {}


def load(name: str) -> dict:
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def season_rows(seed: int) -> dict:
    """One season's variant rows plus the node states that were visible when each was chosen."""
    if seed in _cache:
        return _cache[seed]
    with gzip.open(R.BULK / f"ceiling_{seed}.jsonl.gz", "rt", encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle]
    with gzip.open(R.BULK / f"nodes_{seed}.json.gz", "rt", encoding="utf-8") as handle:
        nodes = json.load(handle)
    by_node = collections.defaultdict(list)
    winner = {}
    for row in rows:
        if row.get("label") in (None, "as_recorded") or "gain" not in row:
            continue
        turn = row["turn"]
        by_node[turn].append(row["gain"])
        if turn not in winner or row["gain"] > winner[turn]["gain"]:
            winner[turn] = row
    _cache[seed] = {"rows": rows, "nodes": nodes, "gains": {t: list(v) for t, v in by_node.items()},
                    "winner": winner,
                    "pool": [value for values in by_node.values() for value in values]}
    return _cache[seed]


def expected_maximum(gains: list, sample_size: int) -> float:
    """Exact expected maximum of `sample_size` draws from this season's own gain pool.

    With the pool sorted and F_i its cumulative fraction, the maximum of k independent draws equals
    value i with probability F_i ** k - F_(i-1) ** k.
    """
    ordered = sorted(gains)
    total = len(ordered)
    if not total or sample_size < 1:
        return None
    previous, expectation = 0.0, 0.0
    for index, value in enumerate(ordered):
        cumulative = ((index + 1) / total) ** sample_size
        expectation += value * (cumulative - previous)
        previous = cumulative
    return expectation


def ceiling_read(per_seed: list) -> dict:
    """Raw ceiling and the same statistic after the season's own null."""
    read = {}
    for cell in per_seed:
        seed = cell["seed"]
        data = season_rows(seed)
        pool = data["pool"]
        by_size = {}
        for turn, values in data["gains"].items():
            by_size.setdefault(len(values), []).append((turn, max(values)))
        corrected = {}
        expected_by_size = {}
        for size, entries in by_size.items():
            baseline = expected_maximum(pool, size)
            expected_by_size[size] = baseline
            for turn, node_max in entries:
                corrected[turn] = node_max - baseline
        above = [turn for turn, value in corrected.items() if value > FUNDING_LINE]
        read[seed] = {
            "nodes": len(data["gains"]), "variants": len(pool),
            # A reading that names the wrong alternative is worse than no reading, and this exact
            # mistake was made once: the winner row has to be the node's maximum by construction.
            "winner_rows_are_node_maxima": all(
                data["winner"][turn]["gain"] == max(values)
                for turn, values in data["gains"].items() if turn in data["winner"]),
            "pool_spread": {"median": round(statistics.median(pool), 1),
                            "standard_deviation": round(statistics.pstdev(pool), 1),
                            "lowest": min(pool), "highest": max(pool)},
            "best_raw_gain": max(max(values) for values in data["gains"].values()),
            "best_corrected_gain": max(corrected.values()),
            "best_corrected_turn": max(corrected, key=corrected.get),
            "median_corrected_gain": round(statistics.median(corrected.values()), 1),
            "nodes_corrected_above_funding_line": len(above),
            "of_those_in_the_first_two_days": sum(
                1 for turn in above if data["nodes"][turn].get("day") <= 2),
            "expected_maximum_at_150_alternatives": round(expected_by_size.get(150) or 0.0, 1),
            "corrected": corrected,
        }
    return read


def features_of(turn: int, row: dict, nodes: list, previous_money) -> dict:
    """Only what the shipped code can read at that step, never the outcome it leads to."""
    node = nodes[turn]
    units = node.get("units") or []
    label = row["label"]
    slot = int(label[4:label.index(":")]) if label.startswith("unit") else None
    where = (units[slot].get("where") or {}) if slot is not None and slot < len(units) else {}
    tile = where.get("tile")
    return {"day": node.get("day"), "hour": node.get("hour"), "money": node.get("money"),
            "money_delta_from_previous": node.get("money", 0) - (previous_money
                                                                 if previous_money is not None
                                                                 else node.get("money", 0)),
            "hands_at_dusk": max(0, len(units) - 1), "alternatives_at_node": 0,
            "winner_stands_on_plant": 1 if tile == "PLANT" else 0,
            "winner_stands_on_empty": 1 if tile in (None, "EMPTY") else 0,
            "winner_is_pass": 1 if label.endswith(":PASS") or label == "turn:everything_PASS" else 0,
            "winner_touches_market": 1 if label.startswith("market") else 0,
            "hour_is_last_of_day": 1 if node.get("hour") == 23 else 0}


def auc(positive: list, negative: list):
    """Mann-Whitney rank statistic with midranks: the chance a high-excess node outranks the rest."""
    if not positive or not negative:
        return None
    counts = collections.Counter(positive)
    counts.update(negative)
    midrank, position = {}, 0
    for value in sorted(counts):
        count = counts[value]
        midrank[value] = position + (count + 1) / 2
        position += count
    n_pos, n_neg = len(positive), len(negative)
    wins = sum(midrank[value] for value in positive)
    return round((wins - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg), 4)


def strata_pools(per_seed: list, minimum: int = 20) -> dict:
    """Every perturbation gain in the read, grouped by how many alternatives its node had.

    The registered null compares a node's best gain against the expected maximum of that many draws
    from the season's whole pool. The number of draws is then present in both the statistic and its
    control, so a node's excess depends on its alternative count through the control as well as
    through the world - and the separability test, which flags the top decile of that excess, reads
    the dependence back as a visible signal. Grouping the pool by alternative count removes it.
    """
    strata = {}
    for cell in per_seed:
        for values in season_rows(cell["seed"])["gains"].values():
            strata.setdefault(len(values), []).extend(values)
    return {size: values for size, values in strata.items() if len(values) >= minimum}


def size_matched_read(per_seed: list, strata: dict) -> dict:
    """The same ceiling after the size-matched control, per seed and node."""
    out = {}
    for cell in per_seed:
        seed = cell["seed"]
        data = season_rows(seed)
        corrected = {}
        for turn, values in data["gains"].items():
            pool = strata.get(len(values))
            if pool:
                corrected[turn] = max(values) - expected_maximum(pool, len(values))
        out[seed] = corrected
    return out


def separability(per_seed: list, read: dict, top_share: float = 0.1, control: dict = None) -> dict:
    """Do the nodes with real excess stand out to a rule that cannot see the future?"""
    curves = {name: {"high": [], "rest": []} for name in FEATURES}
    high_nodes = []
    for cell in per_seed:
        seed = cell["seed"]
        data = season_rows(seed)
        corrected = control[seed] if control else read[seed]["corrected"]
        ordered = sorted(corrected, key=lambda turn: -corrected[turn])
        cut = max(1, int(len(ordered) * top_share))
        flagged = set(ordered[:cut])
        previous_money = None
        for turn in sorted(data["winner"]):
            row = data["winner"][turn]
            found = features_of(turn, row, data["nodes"], previous_money)
            previous_money = data["nodes"][turn].get("money")
            found["alternatives_at_node"] = len(data["gains"].get(turn, []))
            group = "high" if turn in flagged else "rest"
            for name in FEATURES:
                curves[name][group].append(found[name])
            if turn in flagged:
                high_nodes.append({"seed": seed, "turn": turn, "day": found["day"],
                                   "corrected_gain": round(corrected[turn], 1),
                                   "raw_gain": row["gain"], "label": row["label"]})
    return {"share_treated_as_high": top_share, "high_nodes": len(high_nodes),
            "area_under_curve_by_feature": {
                name: auc(values["high"], values["rest"]) for name, values in curves.items()},
            "highest_excess_nodes": sorted(high_nodes, key=lambda item: -item["corrected_gain"])[:15]}


def day_profile(per_seed: list, read: dict) -> dict:
    """Where inside the season the excess sits. Value concentrated in the first days is a warning: the
    earlier a turn is changed, the more days remain for the shared market and the per-day random stream
    to re-realise the world, so earliness and 'this was a bad decision' are confounded here."""
    buckets = collections.defaultdict(list)
    for cell in per_seed:
        seed = cell["seed"]
        data = season_rows(seed)
        for turn, excess in read[seed]["corrected"].items():
            buckets[data["nodes"][turn].get("day")].append(excess)
    return {str(day): {"nodes": len(values),
                       "median_excess": round(statistics.median(values), 1),
                       "best_excess": round(max(values), 1)}
            for day, values in sorted(buckets.items(), key=lambda item: int(item[0]))}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", default="",
                        help="read these seeds straight from the per-season rows, so a partial pass can "
                             "be interpreted while the rest is still running")
    args = parser.parse_args()
    echo = load("echo.json")
    if args.seeds:
        wanted = R.parse_band(args.seeds)
        per_seed = [{"seed": seed} for seed in wanted
                    if (R.BULK / f"ceiling_{seed}.jsonl.gz").exists()]
        variants = sum(len(season_rows(cell["seed"])["pool"]) for cell in per_seed)
        violations = {str(cell["seed"]): [row for row in season_rows(cell["seed"])["rows"]
                                          if row.get("label") == "as_recorded"
                                          and row.get("gain") != 0.0] for cell in per_seed}
        composition_clean = not any(violations.values())
    else:
        if (HERE / "ceiling_report.json").exists():
            report = load("ceiling_report.json")
            per_seed = report["per_seed"]
            variants = report["variants_evaluated"]
            violations = report["as_recorded_violations"]
            composition_clean = report["clean_composition"]
            rebuilt_from_rows = False
        else:
            # The searcher's parent writes the aggregate only after every season is collected, so a
            # parent that dies mid-collection loses the run's completion marker even though each
            # season artifact is finished and self-certifying. Rebuild from those rather than
            # demanding a second full pass: the same recorded-action control is read from the rows.
            wanted = [seed for seed in echo["echo_exact_seeds"]
                      if (R.BULK / f"ceiling_{seed}.jsonl.gz").exists()]
            per_seed = [{"seed": seed} for seed in wanted]
            variants = sum(len(season_rows(cell["seed"])["pool"]) for cell in per_seed)
            violations = {str(cell["seed"]): [row for row in season_rows(cell["seed"])["rows"]
                                              if row.get("label") == "as_recorded"
                                              and row.get("gain") != 0.0] for cell in per_seed}
            composition_clean = not any(violations.values())
            rebuilt_from_rows = True
    read = ceiling_read(per_seed)
    best_raw = [read[cell["seed"]]["best_raw_gain"] for cell in per_seed]
    best_corrected = [read[cell["seed"]]["best_corrected_gain"] for cell in per_seed]
    median_corrected = [read[cell["seed"]]["median_corrected_gain"] for cell in per_seed]
    summary = {
        "card": CARD, "gate": "G1_ceiling_read",
        "seeds_echoed": len(echo["echo_exact_seeds"]), "seeds_in_read": len(per_seed),
        "aggregate_rebuilt_from_per_season_rows": rebuilt_from_rows,
        "clean_composition": composition_clean,
        "as_recorded_violations": violations,
        "variants_evaluated": variants,
        "raw": {"median_best_gain": statistics.median(best_raw),
                "best_gain_overall": max(best_raw)},
        "against_the_seasons_own_null": {
            "median_best_corrected_gain": statistics.median(best_corrected),
            "best_corrected_gain": max(best_corrected),
            "median_of_median_corrected_gain": statistics.median(median_corrected),
            "nodes_above_funding_line_per_season": {
                str(cell["seed"]): read[cell["seed"]]["nodes_corrected_above_funding_line"]
                for cell in per_seed},
            "funding_line": FUNDING_LINE},
        "per_seed": {str(cell["seed"]): {key: value for key, value in read[cell["seed"]].items()
                                         if key != "corrected"} for cell in per_seed},
        "control_note": "the raw maximum has to be read against expected_maximum for the same number of "
                        "alternatives drawn from the same season's own pool: the perturbation itself "
                        "re-realises the world, so the maximum is large even where no decision was bad",
    }
    calendar = ("day", "hour", "money", "money_delta_from_previous", "hour_is_last_of_day")

    def best_actionable(table: dict):
        return max((abs(value - 0.5) + 0.5 for name, value in table.items()
                    if name not in calendar and value is not None), default=None)

    summary["separability"] = separability(per_seed, read)
    summary["separability"]["distance_from_half_by_feature"] = {
        name: (round(abs(value - 0.5), 4) if value is not None else None)
        for name, value in summary["separability"]["area_under_curve_by_feature"].items()}
    # 'Which day is it' and 'how rich are we' separate the excess strongly, but they are the confound,
    # not a handle: changing a turn earlier leaves more days for the world to re-realise. The gate is
    # therefore read on the features a rule would actually act on - where the unit stands, what the
    # tape issued, what the market is quoting.
    summary["separability"]["best_actionable_auc"] = best_actionable(
        summary["separability"]["area_under_curve_by_feature"])
    # The registered control leaves the alternative count inside the statistic it corrects, so the
    # count appears to predict its own corrected excess. Read the gate against a control that pools
    # gains at equal alternative count, and report both so the difference is visible rather than tacit.
    matched = size_matched_read(per_seed, strata_pools(per_seed))
    summary["separability_under_size_matched_control"] = separability(per_seed, read, control=matched)
    summary["separability_under_size_matched_control"]["best_actionable_auc"] = best_actionable(
        summary["separability_under_size_matched_control"]["area_under_curve_by_feature"])
    summary["control_artefact_check"] = {
        "alternatives_auc_under_registered_control":
            summary["separability"]["area_under_curve_by_feature"]["alternatives_at_node"],
        "alternatives_auc_under_size_matched_control":
            summary["separability_under_size_matched_control"]["area_under_curve_by_feature"]
            ["alternatives_at_node"],
        "reading": "AUC below 0.5 under the registered control means the flagged nodes had fewer "
                   "legal alternatives than the rest, which is the control's own dependence on that "
                   "count rather than a property of the state. Under the size-matched control the same "
                   "feature sits at 0.5, so the separability has to be read from the matched column.",
    }
    summary["day_profile"] = day_profile(per_seed, read)
    clears = summary["against_the_seasons_own_null"]["median_best_corrected_gain"] >= FUNDING_LINE
    best_auc = summary["separability_under_size_matched_control"]["best_actionable_auc"]
    decision = {
        "card_id": CARD, "class": "FOUNDATION", "lane": "learning",
        "decided_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "gates": {
            "G0_instrument": {"verdict": "PASS" if composition_clean else "FAIL",
                              "seeds_echoed": summary["seeds_echoed"],
                              "detail": "echo.json proves the simulator replays each unedited season to "
                                        "the engine's own cash; the recorded action scored exactly zero "
                                        "at every node through the same composition path"},
            "G1_ceiling": {"verdict": "CEILING_CLEAR" if clears else "CEILING_DOES_NOT_CLEAR",
                           "median_best_corrected_gain":
                               summary["against_the_seasons_own_null"]["median_best_corrected_gain"],
                           "raw_median_best_gain": summary["raw"]["median_best_gain"],
                           "funding_line": FUNDING_LINE, "best_visible_feature_auc": best_auc},
            "G2_handoff": "only if the ceiling clears against the null and is separable; this card ships "
                          "no candidate either way",
        },
        "control_respecified_after_first_read": {
            "what_the_preregistration_said": "the maximum over every alternative minus the maximum over "
                                             "four random legal alternatives at the same node",
            "why_that_control_is_degenerate": "four random draws come from the same set the maximum is "
                                              "taken over, so shrinking the sample only shrinks the "
                                              "maximum; it measures nothing about whether the node held a "
                                              "bad decision",
            "what_is_used_instead": "the same season's own pool of perturbation gains: the expected "
                                    "maximum of as many draws as the node had alternatives, which is the "
                                    "value selection alone would have produced anywhere in the season",
            "threshold_unchanged": FUNDING_LINE,
        },
        "separability_control_revised_after_first_read": {
            "what_was_seen_first": "under the registered control the number of legal alternatives at a "
                                   "node separates the flagged decile at area under the curve "
                                   "far from 0.5, which the direction-agnostic reading turns into a "
                                   "pass on the separability bar",
            "why_that_reading_was_unsound": "the registered control subtracts the expected maximum of as "
                                            "many draws from the season pool as the node had alternatives, "
                                            "so the alternative count is inside both the statistic and its "
                                            "own baseline; the count then predicts its own correction, "
                                            "which is a property of the control rather than of the state",
            "what_is_used_now": "the control pools gains at equal alternative count across the read, so a "
                                "node is compared only with nodes that had the same freedom to differ",
            "what_did_not_move": "the funding line of 2000 coins per node, the separability bar, the "
                                 "top-decile share, and which features count as actionable",
            "evidence": "control_artefact_check.json",
        },
        "verdict": None, "reading": None,
        "not_claimed": [
            "a gain measured with the opponent's tape frozen is an attribution, not a win rate",
            "part of any early-turn gain is the world being rebuilt: weeds and shop unlocks draw from one "
            "per-day random stream, so a changed count of empty tiles changes which shops appear days "
            "later, and that channel is not decision quality",
            "this bounds exactly one substituted turn; a design that takes over a window of turns is a "
            "different object with a different bound",
            "no model was trained, nothing packaged, nothing uploaded",
        ],
        "evidence": ["echo.json", "ceiling_report.json", "ceiling_summary.json", "channel_check.json"],
        "instrument": "record_seasons.py, ceiling.py, decompose_channels.py, write_report.py",
    }
    above_line = sum(read[cell["seed"]]["nodes_corrected_above_funding_line"] for cell in per_seed)
    above_line_early = sum(read[cell["seed"]]["of_those_in_the_first_two_days"] for cell in per_seed)
    early_share = round(above_line_early / above_line, 3) if above_line else None
    summary["against_the_seasons_own_null"]["share_of_above_line_nodes_in_days_zero_to_two"] = early_share
    decision["gates"]["G1_ceiling"]["share_of_above_line_nodes_in_days_zero_to_two"] = early_share
    matched_curves = summary["separability_under_size_matched_control"]["area_under_curve_by_feature"]
    decision["gates"]["G1_ceiling"]["best_actionable_feature_auc"] = best_auc
    decision["gates"]["G1_ceiling"]["separability_control"] = (
        "expected maximum drawn from the perturbation gains of nodes with the same number of "
        "alternatives, pooled across the read")
    decision["gates"]["G1_ceiling"]["best_actionable_feature_auc_under_registered_control"] = (
        summary["separability"]["best_actionable_auc"])
    decision["gates"]["G1_ceiling"]["best_calendar_feature_auc"] = max(
        (abs(matched_curves[name] - 0.5) + 0.5 for name in calendar
         if matched_curves[name] is not None), default=None)
    if not clears:
        decision["verdict"] = "DECIDED_SINGLE_STEP_CEILING_BELOW_FUNDING_LINE"
        decision["reading"] = (
            "Against the seasons' own perturbation null, the best single turn is worth "
            f"{summary['against_the_seasons_own_null']['median_best_corrected_gain']:.0f} coins at the "
            f"median season, under the {FUNDING_LINE:.0f} line, so no one-node takeover on this base can "
            "fund itself and the family closes without a build.")
    elif best_auc is not None and best_auc >= SEPARABLE_AT:
        decision["verdict"] = "CEILING_CLEAR_AND_OBSERVABLE_NEXT_CARD_PRODUCTION_CANDIDATE"
        decision["reading"] = (
            f"{summary['against_the_seasons_own_null']['median_best_corrected_gain']:.0f} coins of "
            f"null-corrected excess at the median season, and the fields a rule can act on separate the "
            f"high-excess nodes at area under the curve {best_auc}; the follow-up should name the node "
            "family and go through the unchanged paired gate.")
    elif early_share is not None and early_share > 0.5:
        decision["verdict"] = "DECIDED_CEILING_IS_EARLY_TURN_REBUNDLING_NOT_DECISION_QUALITY"
        decision["reading"] = (
            f"The corrected ceiling looks large - "
            f"{summary['against_the_seasons_own_null']['median_best_corrected_gain']:.0f} coins at the "
            f"median season - but {early_share:.0%} of the nodes above the funding line are on days 0-2, "
            "and nothing a rule could act on separates the rest: best actionable area under the curve "
            f"{best_auc}. Changing a turn that early leaves twenty-seven days for the shared market and "
            "the per-day random stream that feeds both weeds and shop unlocks to re-realise the world, so "
            "what this instrument is ranking is how early it may interfere, not whether the tape decided "
            "badly. The one-node takeover stays unfunded by this measurement, and the honest statement is "
            "that a single-node oracle cannot price this base, not that the base has no headroom.")
    else:
        decision["verdict"] = "DECIDED_CEILING_NOT_OBSERVABLE"
        decision["reading"] = (
            f"Corrected for the season's own perturbation null the best turn is still worth "
            f"{summary['against_the_seasons_own_null']['median_best_corrected_gain']:.0f} coins at the "
            f"median season, but nothing a rule can see at the step separates those nodes from ordinary "
            f"ones: the best actionable area under the curve is {best_auc}. The excess belongs to "
            "hindsight, so it authorises no decider.")
    (HERE / "ceiling_summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False),
                                               encoding="utf-8")
    (HERE / "decision.json").write_text(json.dumps(decision, indent=1, ensure_ascii=False),
                                        encoding="utf-8")
    print(json.dumps({key: value for key, value in summary.items() if key != "separability"},
                     indent=1, ensure_ascii=False)[:2600])
    print(json.dumps(summary["separability"]["area_under_curve_by_feature"], indent=1))
    print(json.dumps({"verdict": decision["verdict"], "gates": decision["gates"]["G1_ceiling"]},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
