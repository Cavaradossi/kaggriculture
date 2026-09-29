"""Feasibility: can day-20 visible state separate valve-off losses from wins?

The rule is fixed in docs/RESEARCH.md section 4.37. This file implements that rule.
It does not search snapshots or add features.
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

os.environ["PYTHONHASHSEED"] = "0"

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tools.oss_ladder as oss_ladder  # noqa: E402

PRODUCTS = (
    "WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
    "EGG", "MILK", "WOOL", "FERTILIZER",
)
FEATURE_NAMES = (
    "glut_count",
    "min_price_gap",
    "mean_price_gap",
    "market_inv_sum",
    "money_gap",
    "opp_money",
    "opp_quads",
    "opp_animals",
    "our_money",
)
SNAPSHOT_STEP = 480
LEFT = "75fa1c89dde4"
RIGHT = "20fe549dd457"
PASS_LINE = 0.60


def feature_dir() -> Path:
    path = (
        ROOT
        / ".research/oss_reproduce_20260921/valve_state_features"
        / f"{LEFT}__{RIGHT}"
    )
    path.mkdir(parents=True, exist_ok=True)
    return path


def row_path(seed: int, seat: int) -> Path:
    return feature_dir() / f"{seed}__{seat}.json"


def extract(obs: dict, bases: dict) -> dict:
    player = int(obs["player"])
    prices = obs["market"]["prices"]
    inventory = obs["market"]["inventory"]
    gaps = [float(prices.get(item, 0)) - float(bases[item]) for item in PRODUCTS]
    farms = obs["farms"]
    ours = farms[player]
    opp = farms[1 - player]
    animals = opp.get("animals") or []
    quads = opp.get("unlocked_quadrants") or []
    return {
        "glut_count": sum(1 for gap in gaps if gap <= 0),
        "min_price_gap": min(gaps),
        "mean_price_gap": sum(gaps) / len(gaps),
        "market_inv_sum": sum(float(inventory.get(item, 0)) for item in PRODUCTS),
        "money_gap": float(ours["money"]) - float(opp["money"]),
        "opp_money": float(opp["money"]),
        "opp_quads": len(quads),
        "opp_animals": len(animals),
        "our_money": float(ours["money"]),
    }


def play_one(job: tuple[int, int]) -> dict:
    seed, seat = job
    dest = row_path(seed, seat)
    if dest.exists():
        return json.loads(dest.read_text(encoding="utf-8"))
    from kaggle_environments import make

    module = oss_ladder.load(oss_ladder.resolve(LEFT), f"L{seed}{seat}")
    other = oss_ladder.load(oss_ladder.resolve(RIGHT), f"R{seed}{seat}")
    bases = dict(module.V9_RACEGATE_BASE)
    if tuple(bases) != PRODUCTS and set(bases) != set(PRODUCTS):
        raise RuntimeError(f"product set drifted: {sorted(bases)}")
    captured: dict = {}

    def valve_agent(obs, configuration=None):
        if int(obs.get("step", -1)) == SNAPSHOT_STEP and "features" not in captured:
            captured["features"] = extract(obs, bases)
            captured["step"] = int(obs["step"])
            captured["day"] = int(obs.get("day", -1))
            captured["hour"] = int(obs.get("hour", -1))
        if configuration is None:
            return module.agent(obs)
        return module.agent(obs, configuration)

    agents = [None, None]
    agents[seat] = valve_agent
    agents[1 - seat] = other.agent
    env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
    env.run(agents)
    farms = env.steps[-1][0]["observation"]["farms"]
    row = {
        "left": LEFT,
        "right": RIGHT,
        "seed": seed,
        "seat": seat,
        "cash": [int(farms[0]["money"]), int(farms[1]["money"])],
        "features": captured.get("features"),
        "step": captured.get("step"),
        "day": captured.get("day"),
        "hour": captured.get("hour"),
    }
    dest.write_text(json.dumps(row), encoding="utf-8")
    return row


def cache_cash(seed: int, seat: int) -> list[int] | None:
    path = oss_ladder.CACHE / f"{LEFT}__{RIGHT}__{seed}__{seat}.json"
    if not path.exists():
        return None
    row = json.loads(path.read_text(encoding="utf-8"))
    cash = row.get("cash")
    return [int(cash[0]), int(cash[1])] if cash else None


def cmd_play(args: argparse.Namespace) -> int:
    seeds = list(range(args.lo, args.hi + 1))
    jobs = [(seed, seat) for seed in seeds for seat in (0, 1)]
    pending = [job for job in jobs if not row_path(*job).exists()]
    print(f"seeds={len(seeds)} games={len(jobs)} need_work={len(pending)}", flush=True)
    if args.plan_only or not pending:
        return 0
    if len(pending) > 400:
        raise SystemExit(f"refusing {len(pending)} games in one call; keep a chunk <= 400")
    workers = min(args.workers, len(pending))
    # Each game keeps the engine and a 1 MB agent alive. A reused worker grew to
    # about 4 GB, so recycle the process every two games.
    with ProcessPoolExecutor(max_workers=workers, max_tasks_per_child=2) as pool:
        rows = list(pool.map(play_one, pending))
    mismatches = 0
    missing_step = 0
    for row in rows:
        expected = cache_cash(row["seed"], row["seat"])
        if expected is not None and expected != row["cash"]:
            mismatches += 1
            print(f"CASH MISMATCH seed={row['seed']} seat={row['seat']} replay={row['cash']} cache={expected}")
        if row.get("features") is None:
            missing_step += 1
    print(json.dumps({
        "played": len(rows),
        "cash_mismatches": mismatches,
        "missing_snapshot": missing_step,
    }))
    return 1 if mismatches or missing_step else 0


def load_labels(path: Path) -> dict[int, float]:
    document = json.loads(path.read_text(encoding="utf-8"))
    labels: dict[int, float] = {}
    for edge in document["table"]:
        pair = {edge["left"], edge["right"]}
        if pair != {LEFT, RIGHT}:
            continue
        sign = 1.0 if edge["left"] == LEFT else -1.0
        for seed, margin in edge["cluster_margins"].items():
            labels[int(seed)] = sign * float(margin)
    if not labels:
        raise SystemExit(f"no cluster margins for {LEFT} vs {RIGHT} in {path}")
    return labels


def cluster_feature(seed: int) -> dict | None:
    rows = []
    for seat in (0, 1):
        path = row_path(seed, seat)
        if not path.exists():
            return None
        row = json.loads(path.read_text(encoding="utf-8"))
        if not row.get("features"):
            return None
        rows.append(row["features"])
    return {name: (rows[0][name] + rows[1][name]) / 2 for name in FEATURE_NAMES}


def balanced_accuracy(predict_loss: list[bool], is_loss: list[bool]) -> float | None:
    tp = sum(p and y for p, y in zip(predict_loss, is_loss))
    fn = sum((not p) and y for p, y in zip(predict_loss, is_loss))
    tn = sum((not p) and (not y) for p, y in zip(predict_loss, is_loss))
    fp = sum(p and (not y) for p, y in zip(predict_loss, is_loss))
    if tp + fn == 0 or tn + fp == 0:
        return None
    return 0.5 * (tp / (tp + fn) + tn / (tn + fp))


def cmd_judge(args: argparse.Namespace) -> int:
    labels = load_labels(args.labels)
    records = []
    missing = ties = 0
    for seed, margin in sorted(labels.items()):
        if margin == 0:
            ties += 1
            continue
        features = cluster_feature(seed)
        if features is None:
            missing += 1
            continue
        records.append({
            "seed": seed,
            "margin": margin,
            "loss": margin < 0,
            "select": seed % 2 == 1,
            "features": features,
        })
    select = [row for row in records if row["select"]]
    confirm = [row for row in records if not row["select"]]
    report = {
        "labeled_clusters": len(labels),
        "ties_excluded": ties,
        "missing_features": missing,
        "selection_clusters": len(select),
        "confirm_clusters": len(confirm),
        "selection_losses": sum(row["loss"] for row in select),
        "confirm_losses": sum(row["loss"] for row in confirm),
        "features": [],
        "passed": False,
    }
    for name in FEATURE_NAMES:
        loss_vals = [row["features"][name] for row in select if row["loss"]]
        win_vals = [row["features"][name] for row in select if not row["loss"]]
        item = {"name": name}
        if not loss_vals or not win_vals:
            item["status"] = "NO_SELECTION_CLASS"
            report["features"].append(item)
            continue
        med_loss = statistics.median(loss_vals)
        med_win = statistics.median(win_vals)
        item["selection_median_loss"] = med_loss
        item["selection_median_win"] = med_win
        if med_loss == med_win:
            item["status"] = "INERT"
            report["features"].append(item)
            continue
        threshold = (med_loss + med_win) / 2
        loss_if_low = med_loss < med_win

        def predict(value: float, thr: float = threshold, low: bool = loss_if_low) -> bool:
            return value <= thr if low else value >= thr

        accuracy = balanced_accuracy(
            [predict(row["features"][name]) for row in confirm],
            [row["loss"] for row in confirm],
        )
        item.update({
            "threshold": threshold,
            "loss_if_low": loss_if_low,
            "confirm_balanced_accuracy": accuracy,
            "status": "PASS" if accuracy is not None and accuracy >= PASS_LINE else "FAIL",
        })
        if item["status"] == "PASS":
            report["passed"] = True
        report["features"].append(item)
    report["verdict"] = (
        "FEATURE_SEPARATES_ON_CONFIRM" if report["passed"] else "NO_FEATURE_SEPARATES"
    )
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps({k: report[k] for k in (
        "selection_clusters", "confirm_clusters", "selection_losses", "confirm_losses",
        "missing_features", "verdict",
    )}, indent=1))
    for item in report["features"]:
        print(item["name"], item.get("status"), item.get("confirm_balanced_accuracy"))
    return 0 if report["passed"] else 2


def main() -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    play = sub.add_parser("play")
    play.add_argument("--lo", type=int, required=True)
    play.add_argument("--hi", type=int, required=True)
    play.add_argument("--workers", type=int, default=1)
    play.add_argument("--plan-only", action="store_true")
    judge = sub.add_parser("judge")
    judge.add_argument("--labels", type=Path, required=True)
    judge.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.cmd == "play":
        return cmd_play(args)
    return cmd_judge(args)


if __name__ == "__main__":
    raise SystemExit(main())
