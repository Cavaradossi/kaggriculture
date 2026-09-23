"""Identity, runnability and screen stages for the component-integration card.

CARD-OSS-COMPONENT-INTEGRATION-ONTO-LADDER-BASE-20260923. The registered comparison is paired
against the base on the same examiner and the same seed cluster: an arm's cluster cash margin
minus the control's cluster cash margin, both averaged over that cluster's two seats. Both seats
of one seed are one cluster, never two samples.

    python tools/oss_component_screen.py --stage identity
    python tools/oss_component_screen.py --stage runnability
    python tools/oss_component_screen.py --stage screen --clusters 16
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from tools.winrate_gate import run_file_games  # noqa: E402

OVERLAY_DIR = ROOT / "src/agent/experiments/oss_component_overlay"
RESULTS = ROOT / "src/agent/experiments/results/oss_component_integration_onto_ladder_base_20260923"
PREREG = (ROOT / "src/agent/experiments/prereg/"
          "oss_component_integration_onto_ladder_base_20260923.json")
ARM_FILES = {"control": OVERLAY_DIR / "arm_identity.py",
             "herd_swap": OVERLAY_DIR / "arm_herd_swap.py"}
SEATS = (True, False)
Z_ONE_SIDED_95 = 1.6448536
VALID_VERBS = {
    "PASS", "NORTH", "SOUTH", "EAST", "WEST", "PLANT", "WATER", "HARVEST", "FERTILIZE", "DIG",
    "BUILD_COOP", "BUILD_PASTURE", "FEED", "CARE", "COLLECT_FERTILIZER", "PLACE", "PICKUP",
    "DROP", "BUY_LAND",
}
MARKET_VERBS = {"BUY_PRODUCT", "BUY_SEED", "BUY_ANIMAL", "SELL", "HIRE", "BUY_LAND"}
TYPED_ORDER_VERBS = {"BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "SELL"}


def engine_market_order_parser():
    from kaggle_environments.envs.kaggriculture import kaggriculture as environment_module
    return environment_module._parse_order


def engine_market_order_cap():
    from kaggle_environments import make
    return int(make("kaggriculture").configuration["maxMarketOrdersPerTurn"])


PARSE_MARKET_ORDER = engine_market_order_parser()
MAX_MARKET_ORDERS = engine_market_order_cap()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def examiner_file(spec: str) -> Path:
    path = Path(spec)
    if not path.is_absolute():
        path = ROOT / path
    if path.is_dir():
        path = path / "main.py"
    if not path.exists():
        raise SystemExit(f"no examiner agent at {spec}")
    return path


def reading_examiners(prereg):
    """The two frozen reactive examiners that carry the judgement; the regression probe does not."""
    return prereg["examiners"]["reading_examiners"]


def band_seeds(prereg: dict, first: int, clusters: int):
    low = int(prereg["data_split"]["seed_band_request"].split("-")[0])
    return list(range(low + first, low + first + clusters))


def cluster_cash(games):
    """One number per seed: the mean own-minus-opponent cash over that seed's seats."""
    by_seed = {}
    for seed, own, other, status in games:
        if status != "DONE":
            by_seed.setdefault(seed, []).append(None)
        else:
            by_seed.setdefault(seed, []).append(own - other)
    return {seed: (sum(rows) / len(rows) if all(row is not None for row in rows) else None)
            for seed, rows in sorted(by_seed.items())}


def paired_deltas(control, arm):
    clusters = sorted(set(control) & set(arm))
    return [arm[seed] - control[seed] for seed in clusters
            if control[seed] is not None and arm[seed] is not None], clusters


def summarize(deltas):
    n = len(deltas)
    if n == 0:
        return {"clusters": 0, "complete": False}
    mean = sum(deltas) / n
    sd = statistics.stdev(deltas) if n > 1 else 0.0
    standard_error = sd / math.sqrt(n)
    return {
        "clusters": n,
        "complete": True,
        "mean_paired_cash_delta": round(mean, 1),
        "paired_cash_standard_deviation": round(sd, 1),
        "one_sided_95_lower_bound": round(mean - Z_ONE_SIDED_95 * standard_error, 1),
        "resolution_floor_at_this_many_clusters": round(Z_ONE_SIDED_95 * standard_error, 1),
        "clusters_ahead_of_control": sum(1 for delta in deltas if delta > 0),
        "clusters_behind_control": sum(1 for delta in deltas if delta < 0),
        "clusters_level_with_control": sum(1 for delta in deltas if delta == 0),
    }


def action_shape_problems(action):
    """Ask the pinned engine whether each market order parses, rather than guessing a verb list.

    Two shapes the base emits on purpose are not problems: empty order slots (about a hundred a
    season) and `SELL WHEAT 0` style zero-quantity slots. The engine's `_parse_order` returns None
    for both and keeps the later slots' order intact, which is what the zero is for. A verb the
    engine does not know, or a quantity that is present but not an integer, is a problem.
    """
    problems = []
    if not isinstance(action, dict):
        return ["action is not a dict"]
    for slot in [action.get("farmer"), *(action.get("hands") or [])]:
        verb = slot[0] if isinstance(slot, (list, tuple)) and slot else None
        if isinstance(verb, str) and verb and verb not in VALID_VERBS and verb not in MARKET_VERBS:
            problems.append(f"unknown worker verb {verb}")
    orders = action.get("market") or []
    if len(orders) > MAX_MARKET_ORDERS:
        problems.append(f"{len(orders)} market orders, the cap is {MAX_MARKET_ORDERS}")
    for order in orders:
        if not isinstance(order, (list, tuple)) or not order:
            continue
        if len(order) >= 3 and str(order[0]) in TYPED_ORDER_VERBS:
            try:
                if int(order[2]) <= 0:
                    continue
            except (TypeError, ValueError):
                problems.append(f"quantity is not a number: {list(order)}")
                continue
        if PARSE_MARKET_ORDER(list(order)) is None:
            problems.append(f"unparseable market order {list(order)}")
    return problems


def run_pair(arm, examiner, seeds):
    return run_file_games(str(examiner), str(ARM_FILES[arm]), seeds, list(SEATS))


def stage_identity(prereg, clusters):
    examiner = examiner_file(reading_examiners(prereg)[0])
    control = cluster_cash(run_pair("control", examiner, band_seeds(prereg, 0, clusters)))
    base_file = load("oss_component_base_loader", OVERLAY_DIR / "base_loader.py").base_source()
    reference = cluster_cash([
        (seed, own, other, status) for seed, own, other, status in
        run_file_games(str(examiner), str(base_file), band_seeds(prereg, 0, clusters),
                       list(SEATS))])
    deltas, seen = paired_deltas(reference, control)
    return {
        "examiner": examiner.parent.name,
        "clusters": len(seen),
        "all_paired_deltas_exactly_zero": bool(deltas) and all(delta == 0.0 for delta in deltas),
        "nonzero_deltas": [delta for delta in deltas if delta != 0.0],
        "max_abs_float_error": max((abs(delta) for delta in deltas), default=None),
    }


def stage_runnability(prereg):
    """One season per arm against the frozen examiner, with every emitted action shape-checked.

    The engine answers an illegal action by silently truncating the rest of that turn's orders,
    so a DONE status alone would not prove the arm emits legal actions.
    """
    examiner = examiner_file(reading_examiners(prereg)[0])
    seed = band_seeds(prereg, 0, 1)[0]
    report = {}
    for arm, path in ARM_FILES.items():
        problems = []
        statuses = []
        substitution_reports = []
        for seat, candidate_first in enumerate(SEATS):
            module = load(f"oss_component_arm_{arm}", path)
            def agent(observation, configuration, module=module, problems=problems):
                action = module.agent(observation, configuration)
                problems.extend(action_shape_problems(action))
                return action

            from kaggle_environments import make
            environment = make("kaggriculture", configuration={"seed": seed})
            other = str(examiner)
            environment.run([agent, other] if candidate_first else [other, agent])
            own = 0 if candidate_first else 1
            statuses.append(str(environment.state[own].status))
            substitution_reports.append(dict(getattr(module.agent, "report", {})))
        report[arm] = {"seed": seed, "statuses": statuses,
                       "finished_a_season": all(status == "DONE" for status in statuses),
                       "illegal_action_shapes": len(problems),
                       "substitution_counters": substitution_reports,
                       "arm_ever_fired": any(row.get("picked_redirects") or
                                             row.get("place_redirects")
                                             for row in substitution_reports),
                       "examples": problems[:5]}
    report["arm_introduces_no_new_illegal_shapes"] = (
        report["herd_swap"]["illegal_action_shapes"] == report["control"]["illegal_action_shapes"])
    return report


def stage_screen(prereg, clusters, ledger: Path):
    """Run each arm and the control against each examiner, one seat at a time, resumable per row."""
    rows = {}
    if ledger.exists():
        for line in ledger.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            rows[(row["examiner"], row["arm"], row["seed"], row["seat"])] = row
    seeds = band_seeds(prereg, 0, clusters)
    examiners = [(examiner_file(spec), spec) for spec in reading_examiners(prereg)]
    written = []
    for examiner_path, _ in examiners:
        name = examiner_path.parent.name
        for arm in ARM_FILES:
            for seat, candidate_first in enumerate(SEATS):
                missing = [seed for seed in seeds
                           if (name, arm, seed, seat) not in rows]
                if not missing:
                    continue
                games = run_file_games(str(examiner_path), str(ARM_FILES[arm]), missing,
                                       [candidate_first])
                for seed, own, other, status in games:
                    rows[(name, arm, seed, seat)] = {
                        "examiner": name, "arm": arm, "seed": seed, "seat": seat,
                        "own": own, "other": other, "status": status,
                        "margin": own - other if status == "DONE" else None,
                        "written_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    }
                    written.append(rows[(name, arm, seed, seat)])
                with ledger.open("a", encoding="utf-8") as handle:
                    for row in written:
                        handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                written = []
    report = {}
    for examiner_path, _ in examiners:
        name = examiner_path.parent.name
        control = {seed: cluster_margin(rows, name, "control", seed, seeds) for seed in seeds}
        for arm in ARM_FILES:
            if arm == "control":
                continue
            margins = {seed: cluster_margin(rows, name, arm, seed, seeds) for seed in seeds}
            deltas, seen = paired_deltas(control, margins)
            summary = summarize(deltas)
            summary["clusters_read"] = len(seen)
            summary["statuses_not_done"] = sorted({
                row["status"] for key, row in rows.items()
                if key[0] == name and key[1] == arm and row["status"] != "DONE"})
            report.setdefault(name, {})[arm] = summary
    return report


def cluster_margin(rows, examiner, arm, seed, seeds):
    seats = [rows.get((examiner, arm, seed, seat)) for seat in (0, 1)]
    if any(row is None or row["margin"] is None for row in seats):
        return None
    return sum(row["margin"] for row in seats) / len(seats)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["identity", "runnability", "screen"], required=True)
    parser.add_argument("--clusters", type=int, default=8)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    if args.stage == "identity":
        document = stage_identity(prereg, args.clusters)
    elif args.stage == "runnability":
        document = stage_runnability(prereg)
    else:
        ledger = RESULTS / "g2a_ledger.jsonl"
        document = stage_screen(prereg, args.clusters, ledger)
    text = json.dumps(document, indent=2, ensure_ascii=False) + "\n"
    target = args.output or RESULTS / f"g1_{args.stage}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
