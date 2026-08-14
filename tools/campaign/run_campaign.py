"""Unattended Windows scaling campaign driver (RESEARCH §8).

Phases:
  0 fingerprint / fork / prereg
  1 oracle screen per lane (kill on fail, no distill)
  2 counterfactual labels + CART
  3 scaling curve on validation
  4 validation pick + one holdout read
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.campaign.cart_train import fidelity, train_tree
from tools.campaign.closed_loop import Budget, RESULTS, evaluate
from tools.campaign.metrics import oracle_screen_pass, promotion_pass, seed_cluster_summary
from tools.campaign.splits import load_prereg, seeds_for

PY = sys.executable
LANES = {
    "scheduler": {"campaign_scheduler": True},
    "capital": {"campaign_capital": True},
    "market": {"campaign_market": True},
}


def _dump(name, payload):
    os.makedirs(RESULTS, exist_ok=True)
    path = os.path.join(RESULTS, name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
        fh.write("\n")
    return path


def _budget(prereg):
    return Budget(
        prereg["budget"]["max_full_equivalent_games"],
        prereg["budget"]["max_wall_hours"] * 3600.0,
        os.path.join(RESULTS, "budget.json"),
    )


def phase1_oracle(lane, budget):
    prereg = load_prereg()
    seeds, _ = seeds_for("train", slice_pair=prereg["oracle_screen"]["seed_slice"])
    layers = LANES[lane]
    out = os.path.join(RESULTS, "oracle_%s.json" % lane)
    payload = evaluate(
        layers, seeds, prereg["oracle_screen"]["opponents"], out,
        disaster_threshold=prereg["metrics"]["disaster_threshold"],
        budget=budget,
    )
    # Champion-only baseline is the opponent side of the same games.
    baseline_games = []
    for row in payload["games"]:
        baseline_games.append({
            "seed": row["seed"],
            "candidate_reward": row["opponent_reward"],
            "opponent_reward": row["candidate_reward"],
            "status": "DONE",
            "crash": False,
            "illegal": False,
        })
    baseline = seed_cluster_summary(
        baseline_games, disaster_threshold=prereg["metrics"]["disaster_threshold"]
    )
    ok, reasons = oracle_screen_pass(
        payload["summary"], prereg["oracle_screen"]["pass"], baseline
    )
    decision = {
        "lane": lane,
        "oracle_pass": ok,
        "kill": not ok,
        "reasons": reasons,
        "summary": payload["summary"],
        "baseline": baseline,
        "p99_ms": payload["p99_ms"],
        "wall_s": payload["wall_s"],
        "evidence": out,
    }
    _dump("oracle_%s_decision.json" % lane, decision)
    return decision


def phase2_distill(lane, budget):
    from tools.campaign.label import (
        label_capital_states, label_market_states, label_scheduler_states,
    )
    prereg = load_prereg()
    seeds, _ = seeds_for("train", slice_pair=[0, 8])
    max_states = int(prereg["distill"]["max_labeled_states"])
    label_path = os.path.join(RESULTS, "labels_%s.json" % lane)
    if lane == "scheduler":
        labeled = label_scheduler_states(seeds, max_states=max_states, out_path=label_path)
    elif lane == "capital":
        labeled = label_capital_states(
            seeds, max_states=max_states,
            rollout_days=prereg["distill"]["rollout_days"], out_path=label_path)
    else:
        labeled = label_market_states(seeds, max_states=max_states, out_path=label_path)
    samples = labeled["samples"]
    best = None
    for depth in range(prereg["distill"]["tree_depth"][0],
                       prereg["distill"]["tree_depth"][1] + 1):
        tree = train_tree(samples, max_depth=depth,
                          min_leaf=prereg["distill"]["min_leaf"])
        tree["fidelity"] = fidelity(tree, samples)
        tree["depth"] = depth
        if best is None or tree["fidelity"] > best["fidelity"]:
            best = tree
    dest_dir = os.path.join(ROOT, "src", "agent", "params", "campaign_trees")
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "%s.json" % lane)
    with open(dest, "w", encoding="utf-8") as fh:
        json.dump(best, fh, indent=2)
        fh.write("\n")
    if lane == "scheduler":
        from src.agent.campaign.scheduler import reset_tree_cache
        reset_tree_cache()
    elif lane == "capital":
        from src.agent.campaign.capital import reset_tree_cache
        reset_tree_cache()
    else:
        from src.agent.campaign.market import reset_tree_cache
        reset_tree_cache()
    distilled = evaluate(
        LANES[lane], seeds, ["champion_6ad08fe"],
        os.path.join(RESULTS, "distilled_%s.json" % lane),
        disaster_threshold=prereg["metrics"]["disaster_threshold"],
        budget=budget,
    )
    report = {
        "lane": lane,
        "n_labels": len(samples),
        "tree_fidelity": None if best is None else best.get("fidelity"),
        "tree_depth": None if best is None else best.get("depth"),
        "tree_path": dest,
        "distilled_summary": distilled["summary"],
        "distilled_p99_ms": distilled["p99_ms"],
        "note": "oracle_uplift, distillation_fidelity, distilled_uplift are separate fields",
    }
    _dump("distill_%s.json" % lane, report)
    return report


def phase3_scaling(lane, budget):
    prereg = load_prereg()
    seeds, _ = seeds_for("validation")
    rungs = list(prereg["scaling"]["rungs"])
    knee_delta = float(prereg["scaling"]["knee_delta"])
    need = int(prereg["scaling"]["knee_consecutive"])
    curve = []
    below = 0
    knee = None
    prev = None
    for rung in rungs:
        if budget.exhausted():
            break
        # Approximate compute: replay-label that many day-boundaries then re-eval.
        from tools.campaign.label import (
            label_capital_states, label_market_states, label_scheduler_states,
        )
        n_states = min(rung // 20, 400)
        train_seeds, _ = seeds_for("train", slice_pair=[0, min(16, 8 + rung // 4000)])
        if lane == "scheduler":
            labeled = label_scheduler_states(train_seeds, max_states=n_states)
        elif lane == "capital":
            labeled = label_capital_states(train_seeds, max_states=n_states)
        else:
            labeled = label_market_states(train_seeds, max_states=n_states)
        tree = train_tree(labeled["samples"], max_depth=4,
                          min_leaf=prereg["distill"]["min_leaf"])
        dest = os.path.join(ROOT, "src", "agent", "params", "campaign_trees",
                            "%s.json" % lane)
        with open(dest, "w", encoding="utf-8") as fh:
            json.dump(tree, fh, indent=2)
            fh.write("\n")
        payload = evaluate(
            LANES[lane], seeds[:8], ["champion_6ad08fe"],
            os.path.join(RESULTS, "scale_%s_%s.json" % (lane, rung)),
            disaster_threshold=prereg["metrics"]["disaster_threshold"],
            budget=budget,
        )
        score = payload["summary"]["paired_score"]
        fid = fidelity(tree, labeled["samples"])
        row = {"rung": rung, "paired_score": score, "fidelity": fid,
               "p99_ms": payload["p99_ms"]}
        if prev is not None:
            row["delta"] = score - prev
            if row["delta"] < knee_delta:
                below += 1
            else:
                below = 0
            if below >= need and knee is None:
                knee = rung
        prev = score
        curve.append(row)
        if knee is not None:
            break
    report = {"lane": lane, "curve": curve, "knee": knee}
    _dump("scaling_%s.json" % lane, report)
    return report


def phase4(finalist_layers, budget):
    prereg = load_prereg()
    val_seeds, _ = seeds_for("validation")
    val = evaluate(
        finalist_layers, val_seeds, prereg["validation_pick"]["opponents"],
        os.path.join(RESULTS, "validation_finalist.json"),
        disaster_threshold=prereg["metrics"]["disaster_threshold"],
        budget=budget,
    )
    # Baseline: production vs same opponents on validation (campaign OFF).
    baseline = evaluate(
        {}, val_seeds, prereg["validation_pick"]["opponents"],
        os.path.join(RESULTS, "validation_baseline.json"),
        disaster_threshold=prereg["metrics"]["disaster_threshold"],
        budget=budget,
    )
    ok, reasons = promotion_pass(
        val["summary"], prereg["validation_pick"]["pass"],
        baseline["summary"], p99_ms=val["p99_ms"]
    )
    holdout = None
    holdout_ok = False
    holdout_reasons = ["skipped_validation_fail"]
    if ok:
        hold_seeds, _ = seeds_for("holdout", phase=4, consume_holdout=True)
        holdout = evaluate(
            finalist_layers, hold_seeds, prereg["holdout_pass"]["opponents"],
            os.path.join(RESULTS, "holdout_finalist.json"),
            disaster_threshold=prereg["metrics"]["disaster_threshold"],
            budget=budget,
        )
        hold_base = evaluate(
            {}, hold_seeds, prereg["holdout_pass"]["opponents"],
            os.path.join(RESULTS, "holdout_baseline.json"),
            disaster_threshold=prereg["metrics"]["disaster_threshold"],
            budget=budget,
        )
        holdout_ok, holdout_reasons = promotion_pass(
            holdout["summary"], prereg["holdout_pass"]["pass"],
            hold_base["summary"], p99_ms=holdout["p99_ms"]
        )
    survivor = bool(ok and holdout_ok)
    decision = {
        "finalist_layers": finalist_layers,
        "validation_pass": ok,
        "validation_reasons": reasons,
        "validation": val["summary"],
        "holdout_pass": holdout_ok,
        "holdout_reasons": holdout_reasons,
        "holdout": None if holdout is None else holdout["summary"],
        "survivor": survivor,
        "promote": survivor,
        "keep_champion": not survivor,
        "package": False,
        "upload": False,
    }
    _dump("phase4_decision.json", decision)
    return decision


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", default="all",
                    choices=["all", "0", "1", "2", "3", "4"])
    ap.add_argument("--lane", default=None, choices=list(LANES))
    args = ap.parse_args()
    prereg = load_prereg()
    budget = _budget(prereg)
    if args.phase in ("all", "0"):
        from tools.campaign.phase0 import main as phase0_main
        rc = phase0_main()
        if rc != 0:
            print("phase0 failed; continuing with local evidence")
    decisions = {}
    lanes = [args.lane] if args.lane else list(LANES)
    if args.phase in ("all", "1"):
        for lane in lanes:
            if budget.exhausted():
                break
            decisions[lane] = phase1_oracle(lane, budget)
            _dump("lane_%s_status.json" % lane, decisions[lane])
    else:
        for lane in lanes:
            path = os.path.join(RESULTS, "oracle_%s_decision.json" % lane)
            if os.path.isfile(path):
                with open(path, encoding="utf-8") as fh:
                    decisions[lane] = json.load(fh)
    survivors = [lane for lane, d in decisions.items() if d.get("oracle_pass")]
    distill_reports = {}
    if args.phase in ("all", "2"):
        for lane in survivors:
            if budget.exhausted():
                break
            distill_reports[lane] = phase2_distill(lane, budget)
    scale_reports = {}
    if args.phase in ("all", "3"):
        for lane in survivors:
            if budget.exhausted():
                break
            scale_reports[lane] = phase3_scaling(lane, budget)
    if args.phase in ("all", "4"):
        finalist = {}
        if len(survivors) == 1:
            finalist = dict(LANES[survivors[0]])
        elif len(survivors) > 1:
            # Combo only after single-lane validation winners exist; default to
            # the best oracle paired_score rather than an unablated mix.
            best = max(survivors, key=lambda l: decisions[l]["summary"]["paired_score"])
            finalist = dict(LANES[best])
        if finalist:
            phase4(finalist, budget)
        else:
            _dump("phase4_decision.json", {
                "finalist_layers": {},
                "survivor": False,
                "promote": False,
                "keep_champion": True,
                "reason": "no_oracle_survivor",
            })
    print(json.dumps({
        "decisions": {k: {"pass": v.get("oracle_pass"), "reasons": v.get("reasons")}
                      for k, v in decisions.items()},
        "survivors": survivors,
        "budget": budget.snapshot(),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
