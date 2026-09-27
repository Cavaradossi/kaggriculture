#!/usr/bin/env python3
"""CARD-SINGLE-STEP-DEVIATION-CEILING-20260927, unregistered diagnostic on the G1 control.

The registered null corrects a node's best gain against the expected maximum of as many draws as the
node had alternatives, taken from the season's whole pool of perturbation gains. That leaves one
channel open: the number of alternatives enters both the statistic and the control, so if nodes with
many alternatives also have a heavier right tail in their gains - which they would, since a market
turn or a free tile offers moves that differ by more than a step north or south - the season-wide
pool under-corrects exactly those nodes. The residue then looks like a visible signal at precisely
the feature that drove the mis-correction.

This script measures that rather than arguing about it. It re-reads the same variant rows and builds
a second control stratified on the alternative count: a node is corrected against the expected
maximum drawn from the gains of the nodes that had the same number of alternatives. If the apparent
separability of the alternative count survives that change it is a property of the world; if it
collapses toward 0.5 it was a property of the control.

Run after write_report.py. Reads the per-season rows, writes nothing the gates depend on.
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import write_report as W  # noqa: E402  (the same season reader and auc the report uses)

MIN_STRATUM = 20


def expected_maximum(pool: list, sample_size: int) -> float:
    return W.expected_maximum(pool, sample_size)


def stratify(rows_by_seed: dict) -> dict:
    """Pool the perturbation gains by alternative count across every season in the read."""
    strata = collections.defaultdict(list)
    for seed, data in rows_by_seed.items():
        for turn, gains in data["gains"].items():
            strata[len(gains)].extend(gain for gain in gains)
    return {count: gains for count, gains in strata.items() if len(gains) >= MIN_STRATUM}


def corrected_gains(data: dict, strata: dict, season_pool: list) -> dict:
    """Per-node best gain under both controls: the registered season-wide pool and the stratified one."""
    out = {}
    for turn, gains in data["gains"].items():
        count = len(gains)
        best = max(gains)
        season_control = expected_maximum(season_pool, count)
        pool = strata.get(count)
        out[turn] = {"alternatives": count, "best": best,
                     "season_corrected": best - season_control,
                     "stratified_corrected": best - expected_maximum(pool, count) if pool else None,
                     "stratum_size": len(pool) if pool else 0}
    return out


def separability_against(entries: dict, data: dict, key: str, top_share: float = 0.1,
                         shared: dict = None) -> dict:
    """The same rank statistic the report uses, recomputed against one chosen control.

    `shared` is an optional curve accumulator: the report pools every node in the read into one
    population, so the per-seed and pooled versions of a comparison have to be built the same way to
    mean anything. Without it each season's top decile is its own, which is a different question.
    """
    usable = {turn: value for turn, value in entries.items() if value[key] is not None}
    if len(usable) < 50:
        return {"nodes": len(usable)}
    ordered = sorted(usable, key=lambda turn: -usable[turn][key])
    flagged = set(ordered[:max(1, int(len(ordered) * top_share))])
    previous_money = None
    curves = shared or {name: {"high": [], "rest": []} for name in W.FEATURES}
    for turn in sorted(data["winner"]):
        if turn not in usable:
            continue
        found = W.features_of(turn, data["winner"][turn], data["nodes"], previous_money)
        previous_money = data["nodes"][turn].get("money")
        found["alternatives_at_node"] = usable[turn]["alternatives"]
        curves["alternatives_at_node"]["high" if turn in flagged else "rest"].append(
            found["alternatives_at_node"])
        for name in W.FEATURES:
            if name != "alternatives_at_node":
                curves[name]["high" if turn in flagged else "rest"].append(found[name])
    if shared is not None:
        return {"nodes": len(usable),
                "median_excess_per_node": statistics.median(value[key] for value in usable.values())}
    return {"nodes": len(usable),
            "median_excess_per_node": statistics.median(value[key] for value in usable.values()),
            "area_under_curve_by_feature": {
                name: W.auc(curves[name]["high"], curves[name]["rest"]) for name in W.FEATURES}}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", default="8800-8811")
    parser.add_argument("--out", default=str(HERE / "control_artefact_check.json"))
    args = parser.parse_args()
    seeds = W.R.parse_band(args.seeds)
    rows_by_seed = {seed: W.season_rows(seed) for seed in seeds}
    strata = stratify(rows_by_seed)
    report = {"diagnostic": "unregistered control check on G1", "seeds": seeds,
              "strata_kept": {str(count): len(gains) for count, gains in sorted(strata.items())},
              "strata_dropped_nodes": sum(1 for data in rows_by_seed.values()
                                          for turn, gains in data["gains"].items()
                                          if len(gains) not in strata)}
    season_wide, stratified = [], []
    pooled_curves = {"season_control": {name: {"high": [], "rest": []} for name in W.FEATURES},
                     "stratified_control": {name: {"high": [], "rest": []} for name in W.FEATURES}}
    pooled_nodes = {"season_control": 0, "stratified_control": 0}
    for seed, data in rows_by_seed.items():
        entries = corrected_gains(data, strata, data["pool"])
        against_season = separability_against(entries, data, "season_corrected")
        against_strata = separability_against(entries, data, "stratified_corrected")
        season_wide.append(against_season)
        stratified.append(against_strata)
        for which, key in (("season_control", "season_corrected"),
                           ("stratified_control", "stratified_corrected")):
            shared = pooled_curves[which]
            separability_against(entries, data, key, shared=shared)
            pooled_nodes[which] += sum(1 for value in entries.values() if value[key] is not None)
        report.setdefault("per_seed", {})[str(seed)] = {
            "season_control": {"median_excess": against_season["median_excess_per_node"],
                               "alternatives_auc": against_season["area_under_curve_by_feature"]
                                                 ["alternatives_at_node"]},
            "stratified_control": {"median_excess": against_strata["median_excess_per_node"],
                                   "alternatives_auc": against_strata["area_under_curve_by_feature"]
                                                     ["alternatives_at_node"]}}
    report["pooled_curves"] = {which: {name: W.auc(curves[name]["high"], curves[name]["rest"])
                                       for name in W.FEATURES}
                               for which, curves in pooled_curves.items()}
    report["pooled_nodes"] = pooled_nodes

    def pooled(runs):
        keys = set(W.FEATURES) | {"alternatives_at_node"}
        return {"median_excess_per_node": statistics.median(run["median_excess_per_node"] for run in runs
                                                             if "median_excess_per_node" in run),
                "alternatives_auc_by_seed": [run["area_under_curve_by_feature"]["alternatives_at_node"]
                                             for run in runs],
                "best_feature_auc": max((value for run in runs for name, value in
                                         run["area_under_curve_by_feature"].items()
                                         if name != "alternatives_at_node" and value is not None),
                                        default=None)}

    report["pooled"] = {"registered_season_wide_control": pooled(season_wide),
                        "stratified_on_alternative_count": pooled(stratified)}
    pathlib.Path(args.out).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report["pooled_curves"], indent=1, ensure_ascii=False))
    print(json.dumps({"pooled_nodes": report["pooled_nodes"],
                      "best_per_control": {which: max((v for v in curves.values() if v is not None),
                                                      default=None)
                                           for which, curves in report["pooled_curves"].items()}},
                     indent=1))
    print(json.dumps(report["pooled"], indent=1, ensure_ascii=False))
    print(json.dumps({"dropped_nodes_below_stratum_floor": report["strata_dropped_nodes"],
                      "kept_strata": len(report["strata_kept"])}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
