#!/usr/bin/env python3
"""CARD-MARKET-ORDER-POLICY-LAYER-20260921: learn a market-order policy over the shipped tape.

Stages, in the preregistered order (see the prereg json for gates and stop conditions):

  g0_parity  shipped package vs patched package with an empty table: identical cash AND
             identical submitted-action digest on both seats; reports act-time p50/p99.
  g1_train   coordinate ascent on the train band (label consumption declared in the prereg):
             the behaviour clone is the empty table, then sequence-rule arms, then a pass per
             product x day-quartile block choosing a quantity arm by mean paired gain.
  g2_screen  compiled table vs control on fresh screen clusters, king examiner, dual seat.
  g3_confirm fresh confirm clusters, tschinkel examiner; only confirmation authorises packaging.

Episodes are deterministic (PYTHONHASHSEED=0, pinned engine) so the jsonl ledger is resumable
and a cached table never reruns: one episode is keyed by (table hash, seed, seat, examiner sha).
Offline tooling; never imported by online code.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

CARD = "CARD-MARKET-ORDER-POLICY-LAYER-20260921"
PREREG = "src/agent/experiments/prereg/market_order_policy_layer_20260921.json"
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "market_order_policy_layer_20260921")
VARIANTS = os.path.join(RESULTS, "packages")
TRAIN_BAND = list(range(1050000, 1050016))
SCREEN_BAND = list(range(1050016, 1050032))
CONFIRM_BAND = list(range(1050032, 1050064))
ONE_SIDED_Z = 1.6449
FUNDING_MEAN = 2000.0
MIN_POSITIVE_CLUSTERS = 11
SEAT_PAIR = (0, 1)
QUANTITY_ARMS = ("shed_capped", "half", "hold")
SEQUENCE_ALTERNATIVES = ("value_desc", "quantity_asc", "in_stock_first")
PRODUCTS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
            "EGG", "MILK", "WOOL", "FERTILIZER")
DAY_QUARTILES = ("d0", "d1", "d2", "d3")
PRICE_BUCKETS = ("low", "mid", "high", "unknown")
INVENTORY_BUCKETS = ("thirsty", "normal", "saturated", "unknown")

TRUNCATION_LINE = '        action["market"] = action["market"][:MAX_ORDERS]'


def digest(path):
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def table_id(table):
    return "t" + hashlib.sha256(json.dumps(table, sort_keys=True).encode()).hexdigest()[:10]


def empty_table():
    return {"sequence_rule": "shipped", "quantity_arms": {}}


def _overlay_body():
    """The overlay module text without its future import, for inlining into a package copy."""
    source = open(os.path.join(ROOT, "tools", "market_order_overlay.py"),
                  encoding="utf-8").read()
    lines = [line for line in source.splitlines() if not line.startswith("from __future__")]
    return "\n".join(lines)


def build_package(name, table, census=False):
    """A folder the shipped entry can run from, with the overlay and this table compiled in."""
    import shutil
    source = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    if source.count(TRUNCATION_LINE) != 1:
        raise SystemExit("market truncation line moved; the overlay compiler refuses to patch blind")
    patched = source.replace(
        TRUNCATION_LINE,
        '        action["market"] = compose_market_orders(\n'
        '            action["market"], step, view.prices,\n'
        '            (observation.get("market") or {}).get("inventory") or {},\n'
        '            projected_shed(action, view), _MARKET_ORDER_TABLE, _ORDER_CENSUS)\n'
        + TRUNCATION_LINE)
    injected = (_overlay_body()
                + "\n\n_MARKET_ORDER_TABLE = " + json.dumps(table, sort_keys=True)
                + "\n_ORDER_CENSUS = {} if " + repr(bool(census)) + " else None\n")
    patched = patched.replace("class FarmView:", injected + "\n\nclass FarmView:", 1)
    folder = os.path.join(VARIANTS, name)
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "actions.json"), os.path.join(folder, "actions.json"))
    with open(os.path.join(folder, "main.py"), "w", encoding="utf-8") as handle:
        handle.write(patched)
    return folder


def control_package():
    """A verbatim copy of the shipped entry; the promotion control."""
    import shutil
    folder = os.path.join(VARIANTS, "control_shipped")
    os.makedirs(folder, exist_ok=True)
    shutil.copyfile(os.path.join(ROOT, "main.py"), os.path.join(folder, "main.py"))
    shutil.copyfile(os.path.join(ROOT, "actions.json"), os.path.join(folder, "actions.json"))
    return folder


def cache_key(identifier, seed, seat, examiner_sha):
    return "%s|%d|%d|%s" % (identifier, int(seed), int(seat), examiner_sha[:12])


def play_one(job):
    """One episode: our package folder against the examiner at seed/seat. Runs in a pool worker."""
    folder, seed, seat, examiner_path, with_digest, collect_census = job
    from kaggle_environments import make
    from tools.isolated_file_agent import IsolatedFileAgent

    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "market_package_%s_%d_%d" % (os.getpid(), int(seed), int(seat)),
        os.path.join(folder, "main.py"))
    entry = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(entry)
    policy = entry.Policy(folder)

    calls = []

    def ours(observation, configuration=None):
        started = time.perf_counter()
        action = policy.act(observation)
        calls.append((time.perf_counter() - started,
                      json.dumps(action, sort_keys=True, separators=(",", ":"))))
        return action

    started = time.time()
    note = ""
    cash = 0.0
    try:
        with IsolatedFileAgent(examiner_path, reload_on_reset=True) as examiner:
            environment = make("kaggriculture", configuration={"seed": int(seed)})
            if seat == 0:
                environment.run([ours, examiner])
                own = 0
            else:
                environment.run([examiner, ours])
                own = 1
        last = environment.steps[-1][own]
        observation = last.get("observation") if isinstance(last, dict) else last.observation
        cash = float(observation["farms"][own]["money"])
    except Exception as error:
        cash, note = 0.0, "%s: %s" % (type(error).__name__, error)
    times = sorted(delta for delta, _ in calls)
    census = getattr(entry, "_ORDER_CENSUS", None) if collect_census else None
    return {"folder": folder, "seed": int(seed), "seat": int(seat), "cash": cash,
            "seconds": round(time.time() - started, 2), "crash": note,
            "action_digest": (hashlib.sha256(
                "\n".join(payload for _, payload in calls).encode()).hexdigest()
                if with_digest else ""),
            "census": dict(census) if census else None, "pid": os.getpid(),
            "act_p50_ms": round(times[len(times) // 2] * 1000, 3) if times else 0,
            "act_p99_ms": round(times[max(0, int(len(times) * 0.99) - 1)] * 1000, 3) if times else 0,
            "act_max_ms": round(times[-1] * 1000, 3) if times else 0}


def load_ledger(path):
    done = {}
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if line:
                    row = json.loads(line)
                    done[row["cache_key"]] = row
    return done


class EpisodeRunner:
    """Deterministic episode cache with a resumable jsonl ledger."""

    def __init__(self, ledger_path, examiner_path, examiner_sha, workers, log):
        self.ledger_path = ledger_path
        self.examiner_path = examiner_path
        self.examiner_sha = examiner_sha
        self.workers = workers
        self.log = log
        self.done = load_ledger(ledger_path)
        self.run_count = 0

    def values(self, identifier, folder, seeds, with_digest=False, collect_census=False):
        jobs, keys = [], []
        for seed in seeds:
            for seat in SEAT_PAIR:
                key = cache_key(identifier, seed, seat, self.examiner_sha)
                if key in self.done:
                    continue
                jobs.append((folder, seed, seat, self.examiner_path, with_digest, collect_census))
                keys.append(key)
        if jobs:
            handle = open(self.ledger_path, "a", encoding="utf-8")
            if self.workers <= 1:
                results = [_guard(job) for job in jobs]
            else:
                with ProcessPoolExecutor(
                        max_workers=self.workers,
                        mp_context=multiprocessing.get_context("spawn")) as pool:
                    results = list(pool.map(_guard, jobs, chunksize=1))
            for key, result in zip(keys, results):
                result = dict(result, cache_key=key)
                handle.write(json.dumps(result) + "\n")
                self.done[key] = result
            handle.flush()
            handle.close()
            self.run_count += len(jobs)
            self.log("ran %d episodes (cumulative %d this stage)" % (len(jobs), self.run_count))
        values = {}
        for seed in seeds:
            seats = [self.done[cache_key(identifier, seed, seat, self.examiner_sha)]
                     for seat in SEAT_PAIR]
            values[seed] = sum(row["cash"] for row in seats) / len(seats)
        return values

    def census_rows(self, identifier, seeds):
        rows = []
        for seed in seeds:
            for seat in SEAT_PAIR:
                row = self.done.get(cache_key(identifier, seed, seat, self.examiner_sha))
                if row and row.get("census"):
                    rows.append(row["census"])
        return rows

    def crashes(self, identifier, seeds):
        out = []
        for seed in seeds:
            for seat in SEAT_PAIR:
                row = self.done.get(cache_key(identifier, seed, seat, self.examiner_sha))
                if row and row.get("crash"):
                    out.append({"seed": seed, "seat": seat, "crash": row["crash"]})
        return out


def _guard(job):
    try:
        return play_one(job)
    except Exception as error:
        folder, seed, seat = job[0], job[1], job[2]
        return {"folder": folder, "seed": int(seed), "seat": int(seat), "cash": 0.0,
                "seconds": 0.0, "crash": "worker: %s: %s" % (type(error).__name__, error),
                "action_digest": "", "census": None, "pid": os.getpid(),
                "act_p50_ms": 0, "act_p99_ms": 0, "act_max_ms": 0}


def paired_differences(candidate, control, seeds):
    return [candidate[seed] - control[seed] for seed in seeds]


def paired_stats(differences):
    count = len(differences)
    mean = sum(differences) / count if count else 0.0
    if count > 1:
        spread = (sum((value - mean) ** 2 for value in differences) / (count - 1)) ** 0.5
        standard_error = spread / count ** 0.5
    else:
        spread = standard_error = 0.0
    return {"clusters": count, "mean_paired_cash_difference": round(mean, 1),
            "cluster_standard_deviation": round(spread, 1),
            "standard_error": round(standard_error, 1),
            "one_sided_95_lower_bound": round(mean - ONE_SIDED_Z * standard_error, 1),
            "positive_on_clusters": sum(1 for value in differences if value > 0),
            "exactly_zero_on_clusters": sum(1 for value in differences if value == 0),
            "negative_on_clusters": sum(1 for value in differences if value < 0),
            "differences": [round(value, 1) for value in differences]}


def block_arms(item, quartile, arm):
    return {"%s|%s|%s|%s" % (item, quartile, price, stock): arm
            for price in PRICE_BUCKETS for stock in INVENTORY_BUCKETS}


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def stage_g0(runner, control_folder, seeds, out_path, log):
    parity_folder = build_package("parity_empty_table", empty_table(), census=False)
    parity_id = table_id(empty_table())
    runner.values("control", control_folder, seeds, with_digest=True)
    runner.values(parity_id, parity_folder, seeds, with_digest=True)
    control_rows, parity_rows = {}, {}
    for seed in seeds:
        for seat in SEAT_PAIR:
            control_rows["%d|%d" % (seed, seat)] = runner.done[
                cache_key("control", seed, seat, runner.examiner_sha)]
            parity_rows["%d|%d" % (seed, seat)] = runner.done[
                cache_key(parity_id, seed, seat, runner.examiner_sha)]
    mismatches = [position for position in control_rows
                  if control_rows[position]["action_digest"] != parity_rows[position]["action_digest"]
                  or control_rows[position]["cash"] != parity_rows[position]["cash"]]
    payload = {"stage": "g0_parity", "card": CARD, "prereg": PREREG, "run_at_utc": stamp(),
               "examiner_sha256": runner.examiner_sha, "clusters": seeds,
               "seats": list(SEAT_PAIR), "identity_mismatches": mismatches,
               "crash_rows": [row["crash"] for row in list(control_rows.values())
                              + list(parity_rows.values()) if row["crash"]],
               "act_p99_ms_control": {p: control_rows[p]["act_p99_ms"] for p in control_rows},
               "act_p99_ms_overlay_empty": {p: parity_rows[p]["act_p99_ms"] for p in parity_rows},
               "episodes_run": runner.run_count,
               "verdict": "IDENTITY_PARITY" if not mismatches else "PARITY_BROKEN"}
    json.dump(payload, open(out_path, "w", encoding="utf-8"), indent=1)
    log("g0 %s, mismatches %d" % (payload["verdict"], len(mismatches)))
    return 0 if not mismatches else 1


def stage_g1(runner, control_folder, clusters, out_path, log):
    control_values = runner.values("control", control_folder, clusters)
    report = {"stage": "g1_train", "card": CARD, "prereg": PREREG, "run_at_utc": stamp(),
              "examiner_sha256": runner.examiner_sha, "clusters": clusters,
              "label_consumption": TRAIN_BAND, "sequence_sweep": [], "block_sweeps": [],
              "observations": []}

    def gain_of(table):
        identifier = table_id(table)
        folder = build_package(identifier, table, census=True)
        values = runner.values(identifier, folder, clusters, collect_census=True)
        differences = paired_differences(values, control_values, clusters)
        stats = paired_stats(differences)
        stats["all_clusters_nonnegative"] = all(value >= 0 for value in differences)
        stats["census"] = runner.census_rows(identifier, clusters)
        return values, stats

    # pass one: the sequence rule alone, quantities still behaviour-cloned
    best_table = empty_table()
    best_values = control_values
    sequence_scores = {"shipped": paired_stats(paired_differences(control_values,
                                                                  control_values, clusters))}
    for rule in SEQUENCE_ALTERNATIVES:
        candidate = dict(empty_table(), sequence_rule=rule)
        _values, stats = gain_of(candidate)
        report["sequence_sweep"].append({"arm": rule, "stats": stats})
        sequence_scores[rule] = stats
    best_rule = max(sequence_scores.items(),
                    key=lambda item: item[1]["mean_paired_cash_difference"])[0]
    best_table["sequence_rule"] = best_rule
    best_values = runner.values(table_id(best_table),
                                build_package(table_id(best_table), best_table, census=True),
                                clusters, collect_census=True) \
        if best_rule != "shipped" else control_values
    report["chosen_sequence_rule"] = best_rule
    log("g1 sequence rule chosen: %s" % best_rule)

    # coordinate ascent over product x day-quartile blocks, arms replace the block's contexts
    touched_items = set()
    for sweep in (1, 2):
        blocks = [(item, quartile) for item in PRODUCTS for quartile in DAY_QUARTILES
                  if sweep == 1 or item in touched_items]
        if sweep == 2 and not blocks:
            break
        for item, quartile in blocks:
            current_mean = paired_stats(paired_differences(best_values, control_values,
                                                           clusters))["mean_paired_cash_difference"]
            winner, winner_values = None, None
            for arm in QUANTITY_ARMS:
                candidate = {"sequence_rule": best_table["sequence_rule"],
                             "quantity_arms": dict(best_table["quantity_arms"],
                                                   **block_arms(item, quartile, arm))}
                values, stats = gain_of(candidate)
                report["block_sweeps"].append({"sweep": sweep, "block": "%s|%s" % (item, quartile),
                                               "arm": arm,
                                               "mean_paired_gain_vs_control":
                                                   stats["mean_paired_cash_difference"],
                                               "all_clusters_nonnegative":
                                                   stats["all_clusters_nonnegative"],
                                               "incremental_vs_current": round(
                                                   stats["mean_paired_cash_difference"] - current_mean, 1)})
                # robust rule (estimator only; the registered gate lines are untouched):
                # accept only when the mean rises AND no single training cluster loses
                if stats["all_clusters_nonnegative"] and \
                        stats["mean_paired_cash_difference"] > current_mean and \
                        (winner is None or stats["mean_paired_cash_difference"] > winner[1]):
                    winner = (arm, stats["mean_paired_cash_difference"])
                    winner_values, winner_table = values, candidate
            if winner:
                best_table, best_values = winner_table, winner_values
                touched_items.add(item)
                log("g1 accepted %s|%s -> %s (mean %+.0f)" % (item, quartile, winner[0],
                                                              winner[1]))
    learned_folder = build_package("learned_" + table_id(best_table), best_table, census=True)
    final_values = runner.values(table_id(best_table), learned_folder, clusters,
                                 collect_census=True)
    final = paired_stats(paired_differences(final_values, control_values, clusters))
    report["learned_table"] = best_table
    report["learned_table_sha"] = table_id(best_table)
    report["train_final_stats"] = final
    report["train_final_census"] = runner.census_rows(table_id(best_table), clusters)
    report["episodes_run"] = runner.run_count
    json.dump(report, open(out_path, "w", encoding="utf-8"), indent=1)
    json.dump({"card": CARD, "table": best_table, "table_sha": table_id(best_table),
               "compiled_folder": learned_folder, "run_at_utc": stamp()},
              open(os.path.join(RESULTS, "learned_table.json"), "w", encoding="utf-8"), indent=1)
    log("g1 done: train mean %+0.1f, table keys %d" % (final["mean_paired_cash_difference"],
                                                       len(best_table["quantity_arms"])))
    return 0


def stage_closed_loop(runner, control_folder, stage_name, seeds, out_path, learned,
                      mean_line, positive_line, mean_inclusive, log):
    table = learned["table"]
    identifier = table_id(table)
    folder = build_package(identifier, table, census=(stage_name == "g2_screen"))
    control_values = runner.values("control", control_folder, seeds)
    candidate_values = runner.values(identifier, folder, seeds, collect_census=True)
    stats = paired_stats(paired_differences(candidate_values, control_values, seeds))
    crashes = runner.crashes(identifier, seeds) + runner.crashes("control", seeds)
    mean_ok = (stats["mean_paired_cash_difference"] >= mean_line if mean_inclusive
               else stats["mean_paired_cash_difference"] > mean_line)
    passed = (mean_ok and stats["one_sided_95_lower_bound"] > 0
              and stats["positive_on_clusters"] >= positive_line and not crashes)
    payload = {"stage": stage_name, "card": CARD, "prereg": PREREG, "run_at_utc": stamp(),
               "examiner_sha256": runner.examiner_sha, "seeds": seeds,
               "table_sha": identifier, "table": table, "stats": stats,
               "census_candidate": runner.census_rows(identifier, seeds),
               "crash_rows": crashes,
               "funding_lines": {"mean_at_least": mean_line, "lower_bound_greater_than": 0,
                                 "positive_clusters_at_least": positive_line},
               "act_p99_ms_candidate_max": max(
                   (runner.done[cache_key(identifier, s, seat, runner.examiner_sha)]["act_p99_ms"]
                    for s in seeds for seat in SEAT_PAIR), default=0),
               "episodes_run": runner.run_count,
               "verdict": "PASS" if passed else "FAIL"}
    json.dump(payload, open(out_path, "w", encoding="utf-8"), indent=1)
    log("%s %s: mean %+0.1f lower %+0.1f positive %d/%d crashes %d"
        % (stage_name, payload["verdict"], stats["mean_paired_cash_difference"],
           stats["one_sided_95_lower_bound"], stats["positive_on_clusters"], stats["clusters"],
           len(crashes)))
    return 0 if passed else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True,
                        choices=("g0_parity", "g1_train", "g2_screen", "g3_confirm"))
    parser.add_argument("--examiner", default=os.path.join(
        ROOT, "tests", "fixtures", "opponents", "king-buy30-sell25", "main.py"))
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--clusters", type=int, default=0, help="limit clusters (smoke only)")
    parser.add_argument("--learned", default=os.path.join(RESULTS, "learned_table.json"),
                        help="g1 output consumed by g2/g3")
    parser.add_argument("--ledger-suffix", default="", help="separate ledger for probe reruns")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    if os.environ.get("PYTHONHASHSEED") != "0":
        raise SystemExit("run with PYTHONHASHSEED=0; determinism is the whole design")
    os.makedirs(RESULTS, exist_ok=True)

    def log(message):
        print(message, flush=True)

    examiner_sha = digest(args.examiner)
    log("card %s stage %s, examiner sha %s" % (CARD, args.stage, examiner_sha[:12]))
    runner = EpisodeRunner(os.path.join(RESULTS, "episodes_%s%s.jsonl"
                                        % (args.stage, args.ledger_suffix)),
                           args.examiner, examiner_sha, args.workers, log)
    control_folder = control_package()

    if args.stage == "g0_parity":
        return stage_g0(runner, control_folder, TRAIN_BAND[:args.clusters or 2], args.out, log)
    if args.stage == "g1_train":
        return stage_g1(runner, control_folder, TRAIN_BAND[:args.clusters or 8], args.out, log)
    learned = json.load(open(args.learned, encoding="utf-8"))
    if args.stage == "g2_screen":
        return stage_closed_loop(runner, control_folder, "g2_screen",
                                 SCREEN_BAND[:args.clusters or 16], args.out, learned,
                                 FUNDING_MEAN, MIN_POSITIVE_CLUSTERS, True, log)
    return stage_closed_loop(runner, control_folder, "g3_confirm",
                             CONFIRM_BAND[:args.clusters or 32], args.out, learned,
                             0.0, 0, False, log)


if __name__ == "__main__":
    sys.exit(main())
