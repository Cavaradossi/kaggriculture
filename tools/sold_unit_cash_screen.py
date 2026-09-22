"""Gate G2 of CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923: does the extra wheat pay for itself?

Gate G1 certified one arm that delivers at least as many units of every product and strictly more
WHEAT than the parent, on four of ten clusters. Units are not money. The engine commits a sale at the
price the shared pool offers at that moment, so putting six more wheat units into the same market can
lower the price of every unit that follows them, including our own. This screen asks that question and
nothing else: paired terminal cash, candidate minus parent, on clusters no earlier gate has read.

The pairing is inside one world. For each examiner and each seed the candidate is played once in each
seat and the parent is played once in each seat against the same examiner on the same seed, and the
cell's statistic is the difference between the two farms' terminal cash in that seat. The engine sets
a seat's reward to that farm's money (``kaggriculture.py:963``), which is the quantity the leaderboard
scores, so no conversion step is invented here.

The examiner set is not a command-line choice. It is read from preregistration amendment A2 and each
examiner's committed blob is hash-checked against the pin that amendment recorded, so the screen
cannot be run against an examiner the card did not freeze. Amendment A2 exists because the two
examiners this card originally registered are not in the repository at all; read it before quoting a
number from here.

Three modes, because the game budget is the thing being spent: ``--run`` plays clusters and appends
them to a partial file so a long screen can be resumed, ``--probe`` plays the reverse ablation and the
checkpoint proof, and ``--summarize`` plays nothing and writes the report.

Offline evaluation only; nothing in this file ships.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import statistics
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import delivered_units_recorder as recorder  # noqa: E402
from tools import dominance_arm_enumerator as arms  # noqa: E402

CARD = "CARD-SOLD-UNIT-DOMINANCE-CENSUS-20260923"
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "sold_unit_dominance_census_20260923.json"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "sold_unit_dominance_census_20260923"
ONE_SIDED_Z = 1.6449  # 95 percent one-sided normal quantile, stated rather than hidden
CELLS_PER_CLUSTER = 4  # two examiners x two seats; each cell is two games
GAMES_PER_CLUSTER = CELLS_PER_CLUSTER * 2
GAME_CEILING = 320
DEFAULT_SEED_SPAN = "2000256-2000270"  # 15 clusters: what the ceiling affords once the defects below pay
# One cluster played end to end on the instrument seed while the cells were being wired (8 games), plus
# a four-game probe that asked whether the two seatings are really two observations (4 games). Both
# happened before any registered G2 seed was read, and both are counted against the card's ceiling.
WIRING_GAMES_SPENT_BEFORE_THE_RUN = 12
# The revenue-attribution probe reads two already-recorded worlds at four games a seed, so its games are
# counted here rather than left out of the ceiling.
DECOMPOSITION_GAMES = 8
# A first version of --run queued every remaining cluster into one pool and, when its time budget fired,
# left that pool draining: the episodes ran and their results were thrown away. Fixed by submitting a
# bounded number of clusters per call. The waste is counted against the ceiling rather than ignored; it is
# bounded from the recorded clock stamps (about 520 s of drain plus about 120 s of the next segment) at the
# fastest game rate this engine has shown in this repository, 4.8 seconds a game.
SEGMENTATION_DEFECT_GAMES_UPPER_BOUND = (520 + 120) * 10 // 48
PIN_PATTERN = re.compile(r"([a-z0-9][a-z0-9-]*) \(committed blob sha256 ([0-9a-f]{64})\)")


def committed_blob_sha256(relative_path: str) -> str:
    """Hash the bytes a fresh clone would get, not the working copy on this machine."""
    blob = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", "HEAD:" + relative_path],
                          capture_output=True, check=True).stdout
    return hashlib.sha256(blob).hexdigest()


def frozen_examiners(prereg_path: pathlib.Path = PREREG) -> list[dict]:
    """The examiner set registered by amendment A2, each verified against its pinned blob."""
    amendment = json.loads(prereg_path.read_text(encoding="utf-8"))["preregistration_amendments"]
    registered = next(row for row in amendment if row["id"] == "A2")["what"]
    examiners = []
    for name, pinned in PIN_PATTERN.findall(registered):
        relative = "tests/fixtures/opponents/%s/main.py" % name
        actual = committed_blob_sha256(relative)
        if actual != pinned:
            raise SystemExit("examiner %s bytes drifted from the registered pin: %s != %s"
                             % (name, actual[:12], pinned[:12]))
        examiners.append({"name": name, "path": ROOT / relative, "committed_blob_sha256": actual})
    if len(examiners) < 2:
        raise SystemExit("amendment A2 pins fewer than two examiners, refusing to guess the rest")
    return examiners


def survivor_arm(entry: pathlib.Path, arm_id: str) -> dict:
    """The one arm G1 certified, re-derived from the registered vocabulary rather than pasted in."""
    match = [arm for arm in arms.registered_arms(entry) if arm["id"] == arm_id]
    if len(match) != 1:
        raise SystemExit("arm %s is not a single registered arm (%d matches)" % (arm_id, len(match)))
    return match[0]


def play_side(entry: pathlib.Path, examiner: pathlib.Path, seat: int, seed: int) -> dict:
    """One season, read at the seat the policy under test occupies."""
    played = (recorder.play(entry, examiner, seed) if seat == 0
              else recorder.play(examiner, entry, seed))
    own = played["seats"][str(seat)]
    return {"cash": own["terminal_cash"], "delivered": own["delivered"],
            "delivered_revenue": sum(item["revenue"] for item in own["delivered"].values()),
            "statuses": played["statuses"], "action_stream_sha256": played["action_stream_sha256"],
            "coin_reconciliation_gap": own["reconciliation"]["gap"]}


def run_cell(entry: pathlib.Path, arm: dict, workspace: pathlib.Path,
             examiner: dict, seat: int, seed: int) -> dict:
    """Candidate and parent in one seat against one examiner on one seed."""
    candidate_entry, touched = arms.build_candidate(entry, workspace, arm["moves"])
    candidate = play_side(candidate_entry, examiner["path"], seat, seed)
    parent = play_side(entry, examiner["path"], seat, seed)
    revenue_difference = round(candidate["delivered_revenue"] - parent["delivered_revenue"], 6)
    cash_difference = round(candidate["cash"] - parent["cash"], 6)
    return {"examiner": examiner["name"], "seat": seat, "seed": seed,
            "candidate_cash": candidate["cash"], "parent_cash": parent["cash"],
            "paired_cash_difference": cash_difference,
            "delivered_revenue_difference": revenue_difference,
            "implied_spend_difference": round(revenue_difference - cash_difference, 6),
            "wheat_units_delivered_candidate": candidate["delivered"].get("WHEAT", {}).get("units", 0),
            "wheat_units_delivered_parent": parent["delivered"].get("WHEAT", {}).get("units", 0),
            "statuses": candidate["statuses"],
            "coin_reconciliation_gaps": [candidate["coin_reconciliation_gap"],
                                         parent["coin_reconciliation_gap"]],
            "candidate_stream_equals_parent_stream":
                candidate["action_stream_sha256"] == parent["action_stream_sha256"],
            "touched_orders_built": touched}


def run_cluster(entry: pathlib.Path, arm: dict, examiners: list[dict], seed: int,
                workdir: pathlib.Path) -> dict:
    cells = [run_cell(entry, arm, workdir / ("%s_seat%d" % (examiner["name"], seat)),
                      examiner, seat, seed)
             for examiner in examiners for seat in (0, 1)]
    differences = [cell["paired_cash_difference"] for cell in cells]
    return {"seed": seed, "cells": cells,
            "cluster_mean_paired_cash_difference": round(statistics.fmean(differences), 3),
            "all_cells_ran": len(cells) == CELLS_PER_CLUSTER,
            "every_status_done": all(status == "DONE" for cell in cells for status in cell["statuses"]),
            "worst_coin_reconciliation_gap":
                max(abs(gap) for cell in cells for gap in cell["coin_reconciliation_gaps"])}


def edit_manifest(entry: pathlib.Path, arm: dict) -> dict:
    """Which orders the arm actually changes, read off the two tapes without playing anything."""
    parent_tapes, _sidecar = arms.load_tapes(entry)
    edited_tapes, _touched = arms.apply_moves(parent_tapes, arm["moves"])
    changed = []
    for tape_index, (parent_tape, edited_tape) in enumerate(zip(parent_tapes, edited_tapes)):
        for step, (parent_row, edited_row) in enumerate(zip(parent_tape, edited_tape)):
            for slot, (parent_order, edited_order) in enumerate(
                    zip(parent_row.get("market") or [], edited_row.get("market") or [])):
                if parent_order != edited_order:
                    changed.append({"tape": tape_index, "step": step, "day": step // 24,
                                    "slot": slot, "verb": parent_order[0], "item": parent_order[1],
                                    "parent_quantity": parent_order[2],
                                    "candidate_quantity": edited_order[2]})
    return {"orders_changed": len(changed),
            "days_touched": sorted({row["day"] for row in changed}),
            "verbs_touched": sorted({row["verb"] for row in changed}),
            "first_five": changed[:5]}


def reverse_ablation(entry: pathlib.Path, arm: dict, examiners: list[dict], seed: int,
                     workdir: pathlib.Path) -> dict:
    """Take the edit away and the difference must go with it.

    The reverted build edits no rows, so its tape has to serialize back to the parent's; this checks
    that claim on the file the entry actually loads and then plays it, requiring the paired cash
    difference to be exactly zero and the action stream to be the parent's own.
    """
    reverted_entry, touched = arms.build_candidate(entry, workdir / "reverted", [])
    parent_tapes, _sidecar = arms.load_tapes(entry)
    sidecar = reverted_entry.parent / "actions.json"
    reverted = play_side(reverted_entry, examiners[0]["path"], 0, seed)
    parent = play_side(entry, examiners[0]["path"], 0, seed)
    return {"seed": seed, "examiner": examiners[0]["name"], "edited_orders_after_reverting": touched,
            "tape_serializes_back_to_parent":
                json.loads(sidecar.read_text(encoding="utf-8")) == parent_tapes,
            "paired_cash_difference": round(reverted["cash"] - parent["cash"], 6),
            "action_stream_equals_parent_stream":
                reverted["action_stream_sha256"] == parent["action_stream_sha256"],
            "games": 2}


def checkpoint_proof(entry: pathlib.Path, arm: dict, examiners: list[dict], seed: int,
                     stored: dict, workdir: pathlib.Path) -> dict:
    """Re-play one recorded cell in the resumed process and demand the same digits.

    Each cluster is independent, so the resume position is the seed list rather than carried-over
    state; what still needs proving is that a new process sees the same world, which is what this does.
    """
    original = next(cell for cell in stored["cells"]
                    if cell["examiner"] == examiners[0]["name"] and cell["seat"] == 0)
    replayed = run_cell(entry, arm, workdir / "proof", examiners[0], 0, seed)
    return {"seed": seed, "stored": original, "replayed": replayed,
            "identical": json.dumps(replayed, sort_keys=True) == json.dumps(original, sort_keys=True),
            "games": 2}


def cluster_differences(clusters: list[dict]) -> list[float]:
    return [cluster["cluster_mean_paired_cash_difference"] for cluster in clusters
            if cluster["all_cells_ran"]]


def money_split(clusters: list[dict]) -> dict:
    """Where the coin went: what the extra sales paid versus what the extra buying cost.

    The engine moves money through a handful of operations, so the spend difference is read out as
    the residual between the revenue the deliveries actually earned and the cash the farm ended with.
    """
    cells = [cell for cluster in clusters for cell in cluster["cells"]]
    if not cells:
        return {"cells": 0}
    return {"cells": len(cells),
            "mean_paired_cash_difference": round(
                statistics.fmean(cell["paired_cash_difference"] for cell in cells), 1),
            "mean_delivered_revenue_difference": round(
                statistics.fmean(cell["delivered_revenue_difference"] for cell in cells), 1),
            "mean_implied_spend_difference": round(
                statistics.fmean(cell["implied_spend_difference"] for cell in cells), 1),
            "mean_wheat_unit_difference": round(
                statistics.fmean(cell["wheat_units_delivered_candidate"]
                                 - cell["wheat_units_delivered_parent"] for cell in cells), 2)}


def seat_symmetry(clusters: list[dict]) -> dict:
    """Do the two seatings of one examiner and one seed give the same pair of farms?

    The preregistration runs both seats on the grounds that seat position changes the world. Measured
    here rather than assumed, because if the swap turns out to be a relabeling then the second seating
    is a determinism check and not a second observation.
    """
    pairs = []
    for cluster in clusters:
        by_examiner = {}
        for cell in cluster["cells"]:
            by_examiner.setdefault(cell["examiner"], {})[cell["seat"]] = cell
        for per_seat in by_examiner.values():
            if 0 in per_seat and 1 in per_seat:
                pairs.append((per_seat[0], per_seat[1]))
    agreeing = sum(1 for first, second in pairs
                   if (first["candidate_cash"], first["parent_cash"])
                   == (second["candidate_cash"], second["parent_cash"]))
    return {"seat_pairs": len(pairs), "pairs_that_agree_to_the_coin": agreeing,
            "seating_carries_independent_information": agreeing != len(pairs)}


def paired_statistics(differences: list[float]) -> dict:
    count = len(differences)
    if count == 0:
        return {"clusters": 0}
    mean = statistics.fmean(differences)
    spread = statistics.stdev(differences) if count > 1 else 0.0
    standard_error = spread / count ** 0.5 if count > 1 else 0.0
    return {"clusters": count,
            "mean_paired_cash_difference": round(mean, 1),
            "cluster_standard_deviation": round(spread, 1),
            "standard_error": round(standard_error, 1),
            "one_sided_95_lower_bound": round(mean - ONE_SIDED_Z * standard_error, 1),
            "positive_on_clusters": sum(1 for value in differences if value > 0),
            "exactly_zero_on_clusters": sum(1 for value in differences if value == 0),
            "negative_on_clusters": sum(1 for value in differences if value < 0),
            "differences": [round(value, 1) for value in differences]}


def per_cell_statistics(clusters: list[dict]) -> dict:
    """Where the difference lives, examiner by examiner, with each examiner's own resolution.

    The two examiners turned out to disagree in sign, so a single pooled bound is not the reading. Only
    one seating enters each examiner's statistic: the seat symmetry block shows the two seatings give the
    same pair of farms, and counting both would halve the spread without adding one world.
    """
    by_examiner = {}
    for cluster in clusters:
        for cell in cluster["cells"]:
            if cell["seat"] == 0:
                by_examiner.setdefault(cell["examiner"], []).append(cell["paired_cash_difference"])
    summary = {"seating_used": "seat 0 only, because the seatings proved identical",
               "examiners": {}}
    for examiner, values in sorted(by_examiner.items()):
        stats = paired_statistics(values)
        mean = stats["mean_paired_cash_difference"]
        standard_error = stats["standard_error"]
        stats["one_sided_95_upper_bound"] = round(mean + ONE_SIDED_Z * standard_error, 1)
        stats["resolves_negative"] = stats["one_sided_95_upper_bound"] < 0
        stats["resolves_positive"] = stats["one_sided_95_lower_bound"] > 0
        summary["examiners"][examiner] = stats
    return summary


def read_partial(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_clusters(directory: pathlib.Path) -> list[dict]:
    """Every cluster recorded so far, including the part-files written by a parallel resume.

    A seed may appear once. Two processes that both played one seed would quietly double a cluster, so
    this refuses instead of averaging it away.
    """
    clusters = []
    for path in sorted(directory.glob("g2_clusters*.jsonl")):
        clusters.extend(read_partial(path))
    by_seed = {}
    for cluster in clusters:
        if cluster["seed"] in by_seed and by_seed[cluster["seed"]] != cluster:
            raise SystemExit("seed %d was recorded twice with different numbers; the segmentation is "
                             "wrong, fix it before reading another cluster" % cluster["seed"])
        by_seed[cluster["seed"]] = cluster
    return [by_seed[seed] for seed in sorted(by_seed)]


def parse_seed_span(text: str) -> list[int]:
    first, _, last = text.partition("-")
    return list(range(int(first), int(last) + 1)) if last else [int(first)]


def instrument_checks(clusters: list[dict], probe: dict) -> dict:
    return {
        "worst_coin_reconciliation_gap_over_all_clusters":
            max((cluster["worst_coin_reconciliation_gap"] for cluster in clusters), default=None),
        "clusters_where_any_cell_stream_equalled_the_parent":
            sorted({cluster["seed"] for cluster in clusters for cell in cluster["cells"]
                    if cell["candidate_stream_equals_parent_stream"]}),
        "clusters_with_a_non_done_status":
            sorted(cluster["seed"] for cluster in clusters if not cluster["every_status_done"]),
        "checkpoint_proof": probe.get("checkpoint_proof"),
        "reverse_ablation": probe.get("reverse_ablation"),
    }


def write_report(path: pathlib.Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", default=str(ROOT / "main.py"))
    parser.add_argument("--arm", default="single_days_1_5_x20",
                        help="the arm G1 certified; it must be a registered arm, not an ad hoc edit")
    parser.add_argument("--seeds", default=DEFAULT_SEED_SPAN,
                        help="inclusive span of the registered G2 band")
    parser.add_argument("--partial", type=pathlib.Path, default=RESULTS / "g2_clusters.jsonl")
    parser.add_argument("--probe-out", type=pathlib.Path, default=RESULTS / "g2_probe.json")
    parser.add_argument("--out", type=pathlib.Path, default=RESULTS / "g2_screen.json")
    parser.add_argument("--run", action="store_true", help="play the clusters still missing")
    parser.add_argument("--probe", action="store_true",
                        help="play the reverse ablation and, with --proof-seed, the checkpoint proof")
    parser.add_argument("--proof-seed", type=int,
                        help="cluster already in the partial file to re-play one cell of")
    parser.add_argument("--max-clusters", type=int, default=0,
                        help="play at most this many of the still-missing clusters and return; 0 plays "
                             "them all. Segmentation is by count, never by clock, because a cluster is "
                             "the unit of both the design and the budget")
    args = parser.parse_args()

    entry = pathlib.Path(args.entry)
    examiners = frozen_examiners()
    arm = survivor_arm(entry, args.arm)
    workdir = args.partial.parent / "g2_workspaces"
    workdir.mkdir(parents=True, exist_ok=True)

    if args.run:
        done = {cluster["seed"] for cluster in read_clusters(args.partial.parent)}
        pending = [seed for seed in parse_seed_span(args.seeds) if seed not in done]
        if args.max_clusters:
            pending = pending[:args.max_clusters]
        for seed in pending:
            cluster = run_cluster(entry, arm, examiners, seed, workdir)
            with args.partial.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(cluster, ensure_ascii=False) + "\n")
            print(json.dumps({"seed": cluster["seed"],
                              "mean_paired_cash": cluster["cluster_mean_paired_cash_difference"],
                              "worst_gap": cluster["worst_coin_reconciliation_gap"]}), flush=True)
        print(json.dumps({"clusters_recorded": len(read_clusters(args.partial.parent)),
                          "played_this_call": len(pending),
                          "next": "run --probe, then re-run with no flag to write the report"}),
              flush=True)
        return 0

    if args.probe:
        clusters = read_clusters(args.partial.parent)
        probe = {"captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                 "reverse_ablation": reverse_ablation(entry, arm, examiners,
                                                      clusters[0]["seed"], workdir)}
        if args.proof_seed is not None:
            stored = next((cluster for cluster in clusters if cluster["seed"] == args.proof_seed), None)
            if stored is None:
                raise SystemExit("--proof-seed must name a cluster already in the partial file")
            probe["checkpoint_proof"] = checkpoint_proof(entry, arm, examiners, args.proof_seed,
                                                         stored, workdir)
            if not probe["checkpoint_proof"]["identical"]:
                write_report(args.probe_out, probe)
                raise SystemExit("the resumed process did not reproduce the earlier segment; find out "
                                 "why before reading another cluster")
        write_report(args.probe_out, probe)
        print(json.dumps({"reverse_ablation": probe["reverse_ablation"],
                          "checkpoint_proof_identical":
                              probe.get("checkpoint_proof", {}).get("identical")}), flush=True)
        return 0

    clusters = read_clusters(args.partial.parent)
    probe = (json.loads(args.probe_out.read_text(encoding="utf-8"))
             if args.probe_out.exists() else {"reverse_ablation": None, "checkpoint_proof": None})
    statistics_block = paired_statistics(cluster_differences(clusters))
    games = GAMES_PER_CLUSTER * len(clusters) + sum(
        block["games"] for block in probe.values() if isinstance(block, dict) and "games" in block)
    report = {
        "schema_version": 1, "kind": "sold_unit_paired_cash_screen", "card": CARD,
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/sold_unit_cash_screen.py --arm %s --seeds %s" % (args.arm, args.seeds),
        "arm": arm["id"], "arm_moves": arm["moves"],
        "entry": str(entry),
        "examiners": [{key: str(value) for key, value in examiner.items()} for examiner in examiners],
        "examiner_provenance": "pinned by preregistration amendment A2 and hash-checked at run time",
        "seed_band": {"run": {"lo": min(parse_seed_span(args.seeds)),
                              "hi": max(parse_seed_span(args.seeds))},
                      "registered_for_g2": {"lo": 2000256, "hi": 2000511}},
        "design": "one cell = candidate and parent, same examiner, same seat, same seed, cell value = "
                  "candidate terminal cash minus parent's; one cluster = the mean of its four cells, so "
                  "two seats of one season stay one observation",
        "statistics": statistics_block, "per_cell_breakdown": per_cell_statistics(clusters),
        "money_split": money_split(clusters), "seat_symmetry": seat_symmetry(clusters),
        "edit_manifest": edit_manifest(entry, arm),
        "instrument_checks": instrument_checks(clusters, probe),
        "decision_rule": "the preregistration asks whether a survivor pairs positive; read in its "
                         "strict form, the arm passes only when the one-sided 95 percent lower bound of "
                         "the cluster differences is above zero, every cluster ran, and nothing crashed",
        "passes_the_screen": bool(statistics_block.get("clusters"))
        and statistics_block["one_sided_95_lower_bound"] > 0
        and statistics_block["clusters"] == len(clusters)
        and not instrument_checks(clusters, probe)["clusters_with_a_non_done_status"]
        and bool(probe.get("reverse_ablation", {}) and
                 probe["reverse_ablation"]["paired_cash_difference"] == 0
                 and probe["reverse_ablation"]["tape_serializes_back_to_parent"]),
        "budget": {"clusters_recorded": len(clusters),
                   "games_in_clusters": GAMES_PER_CLUSTER * len(clusters),
                   "games_in_probes": games - GAMES_PER_CLUSTER * len(clusters),
                   "games_spent_wiring_the_cells": WIRING_GAMES_SPENT_BEFORE_THE_RUN,
                   "wiring_evidence": "g2_wiring_dryrun_seed2000000.jsonl and the seat_symmetry block",
                   "games_spent_by_the_revenue_probe": DECOMPOSITION_GAMES,
                   "games_lost_to_the_first_segmentation_defect":
                       SEGMENTATION_DEFECT_GAMES_UPPER_BOUND,
                   "defect_note": "the first --run queued every remaining cluster and left the pool "
                                  "draining after its clock budget fired, so episodes ran whose results "
                                  "were discarded. Fixed by segmenting on cluster count. The number above "
                                  "is an upper bound from the recorded clock stamps at this engine's "
                                  "fastest game rate, not a measured count.",
                   "games_total": games + WIRING_GAMES_SPENT_BEFORE_THE_RUN + DECOMPOSITION_GAMES
                   + SEGMENTATION_DEFECT_GAMES_UPPER_BOUND,
                   "registered_ceiling": GAME_CEILING,
                   "within_ceiling": games + WIRING_GAMES_SPENT_BEFORE_THE_RUN + DECOMPOSITION_GAMES
                   + SEGMENTATION_DEFECT_GAMES_UPPER_BOUND <= GAME_CEILING,
                   "unread_g2_seeds_left": len(
                       [seed for seed in parse_seed_span("2000256-2000511")
                        if seed not in {cluster["seed"] for cluster in clusters}])},
        "clusters": clusters,
    }
    write_report(args.out, report)
    shutil.rmtree(workdir, ignore_errors=True)
    print(json.dumps({"clusters": statistics_block.get("clusters", 0),
                      "mean": statistics_block.get("mean_paired_cash_difference"),
                      "lower_bound": statistics_block.get("one_sided_95_lower_bound"),
                      "positive_clusters": statistics_block.get("positive_on_clusters"),
                      "passes": report["passes_the_screen"],
                      "games": report["budget"]["games_total"], "out": str(args.out)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
