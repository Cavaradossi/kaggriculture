"""Screen a built arm head to head against named packages, and price what the mechanism earns.

Gate G2 of CARD-NB-GAP-ATTRIBUTION-20260927. Each pairing runs every seed twice, once with each side
in seat 0, because mirrored seats are one sample rather than two (16 of 16 sampled pairs gave
byte-identical cash both ways); a cluster is one seed and its value is the mean of the two seat
orders. The engine's own coin ledger is captured on every season so tomato revenue is read from
committed sells, not inferred from the score.

A same-bytes control runs alongside: the arm copied under a second name and played against itself.
That is what makes a small reading quotable, and it was measured at about +140 coins per cluster with
a +/-400 floor earlier today.

Run: python src/agent/experiments/results/nb_gap_attribution_20260927/screen_arm.py
       --arm arms/tomato_shepherd.py --seeds 8730-8731
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("PYTHONHASHSEED", "0")
HERE = Path(__file__).resolve().parent
ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
sys.path.insert(0, "D:/project/Kaggriculture.intake-fail-closed/tools")

POOL = Path("D:/project/kaggriculture/.research/slot_matrix_20260927")
IN_SLOT = POOL / "in-slot-melon-takeover__d84bb60b0547.py"
NB = POOL / "nb1-shepherds-ledger__80b97ae30c0f.py"


def parse_band(text):
    if "-" in text:
        low, high = text.split("-")
        return list(range(int(low), int(high) + 1))
    return [int(value) for value in text.split(",") if value]


def paired_season(first, second, seed, seat):
    """One season of the arm against an opponent, with the engine's coin ledger captured."""
    import oss_graft_paired_play as paired
    from kaggle_environments import make
    from tools.market_cash_recorder import TURNS_PER_DAY, recording
    import contextlib
    import io

    first_module, first_agent = paired.load(first, "scr_a_%s_%d%d" % (first.stem[:8], seed, seat))
    _, second_agent = paired.load(second, "scr_b_%s_%d%d" % (second.stem[:8], seed, seat))
    agents = [None, None]
    agents[seat] = first_agent
    agents[1 - seat] = second_agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        with recording() as rows:
            env.run(agents)
    money = [float(state.observation["farms"][index]["money"])
             for index, state in enumerate(env.steps[-1])]
    tomato = defaultdict(float)
    units = defaultdict(int)
    errors = bad = 0
    for step_rows in env.steps:
        for state in step_rows:
            raw = getattr(state, "raw", None) or {}
            errors += 1 if raw.get("error") else 0
            bad += 1 if raw.get("status") not in ("ACTIVE", "DONE") else 0
    for _step, side, operation, item, coins, committed in rows:
        if side != seat or not committed or str(operation) != "SELL":
            continue
        tomato[str(item)] += coins
        units[str(item)] += 1
    return {"seed": seed, "seat": seat, "margin": money[seat] - money[1 - seat],
            "tomato_revenue": tomato.get("TOMATO", 0.0), "tomato_units": units.get("TOMATO", 0),
            "turns": len(env.steps) - 1, "errors": errors, "bad_status": bad}


def cluster_values(runs):
    by_seed = defaultdict(list)
    for run in runs:
        by_seed[run["seed"]].append(run)
    values = {}
    for seed, group in sorted(by_seed.items()):
        values[seed] = {
            "margin": sum(run["margin"] for run in group) / len(group),
            "tomato_revenue": sum(run["tomato_revenue"] for run in group) / len(group),
            "tomato_units": sum(run["tomato_units"] for run in group) / len(group),
            "seat_orders": len(group),
            "seats_agree": max(abs(run["margin"]) for run in group)
                           - min(abs(run["margin"]) for run in group) < 0.51,
            "clean": all(run["errors"] == 0 and run["bad_status"] == 0 and run["turns"] == 719
                         for run in group)}
    return values


def summarise(name, values):
    margins = sorted(item["margin"] for item in values.values())
    clean = [item for item in values.values() if item["clean"]]
    if not margins:
        return {"pairing": name, "clusters": 0, "note": "no clean seasons"}
    mean = statistics.mean(margins)
    se = statistics.stdev(margins) / len(margins) ** 0.5 if len(margins) > 1 else 0.0
    reading = "decided" if abs(mean) > 500 and abs(mean) > 2 * se else "not decided"
    return {"pairing": name, "clusters": len(margins), "clean_clusters": len(clean),
            "mean_margin_coins": round(mean, 1), "standard_error": round(se, 1),
            "median_margin_coins": round(statistics.median(margins), 1),
            "positive_clusters": sum(1 for value in margins if value > 0),
            "tomato_revenue_per_season": round(statistics.mean(
                item["tomato_revenue"] for item in values.values()), 1),
            "tomato_units_per_season": round(statistics.mean(
                item["tomato_units"] for item in values.values()), 1),
            "mirror_seats_identical": sum(1 for item in values.values() if item["seats_agree"]),
            "reading": reading}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", required=True, type=Path)
    parser.add_argument("--seeds", default="8730-8737")
    parser.add_argument("--out", type=Path, default=HERE / "arm_screen.json")
    args = parser.parse_args()

    arm = args.arm if args.arm.is_absolute() else HERE / args.arm
    shadow_dir = arm.parent / "shadow"
    shadow_dir.mkdir(exist_ok=True)
    shadow = shadow_dir / ("mirror_%s.py" % hashlib.sha256(arm.read_bytes()).hexdigest()[:8])
    shutil.copyfile(arm, shadow)

    if not args.out.is_absolute():
        args.out = HERE / args.out
    seeds = parse_band(args.seeds)
    report = {"card_id": "CARD-NB-GAP-ATTRIBUTION-20260927", "gate": "G2 arm screen",
              "generated_at": datetime.now(timezone.utc).isoformat(),
              "source": "python " + " ".join(sys.argv), "kind": "arm_screen",
              "arm": arm.name, "arm_sha256": hashlib.sha256(arm.read_bytes()).hexdigest()[:12],
              "seeds": seeds, "pairings": []}
    pairings = [("arm_vs_in_slot", arm, IN_SLOT), ("arm_vs_nb1", arm, NB),
                ("same_bytes_control", arm, shadow)]
    for name, first, second in pairings:
        runs = []
        for seed in seeds:
            for seat in (0, 1):
                runs.append(paired_season(first, second, seed, seat))
        values = cluster_values(runs)
        summary = summarise(name, values)
        summary["clusters_expected"] = len(seeds)
        report["pairings"].append(summary)
        print("%-20s clusters=%-3s mean %+9.1f se %7.1f median %+9.1f positive=%s "
              "tomato=%.0f coins (%.0f units) seats_agree=%s/%s reading=%s"
              % (name, summary.get("clusters"), summary.get("mean_margin_coins", 0.0),
                 summary.get("standard_error", 0.0), summary.get("median_margin_coins", 0.0),
                 "%s/%s" % (summary.get("positive_clusters"), summary.get("clusters")),
                 summary.get("tomato_revenue_per_season", 0.0),
                 summary.get("tomato_units_per_season", 0.0),
                 summary.get("mirror_seats_identical"), summary.get("clusters"),
                 summary.get("reading")), flush=True)
    report["funding_line_coins"] = 2000.0
    report["decision_rule"] = ("promote only when arm_vs_in_slot is decided and its mean clears 2,000 "
                              "coins per cluster, and the same-bytes control stays under the floor")
    args.out.write_text(json_dumps(report), encoding="utf-8", newline="\r\n")
    print("wrote %s" % args.out.name)


def json_dumps(payload):
    import json
    return json.dumps(payload, indent=1, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    main()
