"""Price the takeover seam: the chassis plants tomatoes at step 432, the donor takes charge at 480.

Gate G1 of CARD-NB-GAP-ATTRIBUTION-20260927. The instrument in `attribute_gap.py` says our package
sells zero tomatoes while the rival sells about twenty for 3,641 coins a season, and the shared
qualification gate returns True for both of them, so the block is not eligibility. The shipped
dispatcher hands the farm and the market over at step 480, and tomato's first yield day is eight days
after planting, so every plant the chassis starts is inherited by a donor that does not tend it.

Arms are built by editing the one constant our own dispatcher owns, and each is paired against the
shipped bytes on the same seeds, so the reading is the cost of the seam and not of the season.

Run: python src/agent/experiments/results/nb_gap_attribution_20260927/price_takeover_seam.py
       [--seeds 8730-8737]
"""
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

os.environ.setdefault("PYTHONHASHSEED", "0")
ROOT = Path(__file__).resolve().parents[5]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, "D:/project/Kaggriculture.intake-fail-closed/tools")

SHIPPED = Path("D:/project/kaggriculture/.research/slot_matrix_20260927/"
               "in-slot-melon-takeover__d84bb60b0547.py")
NB = Path("D:/project/kaggriculture/.research/slot_matrix_20260927/"
          "nb1-shepherds-ledger__80b97ae30c0f.py")
ARMS = {"shipped_takeover_at_480": None, "takeover_at_648": 648, "no_takeover_719": 719}


def parse_band(text):
    if "-" in text:
        low, high = text.split("-")
        return list(range(int(low), int(high) + 1))
    return [int(value) for value in text.split(",") if value]


def build_arm(step, work_dir):
    """Re-write only the takeover constant, leaving every other byte of our dispatcher alone."""
    text = SHIPPED.read_text(encoding="utf-8")
    assert text.count("_TAKEOVER_STEP = 480") == 1
    patched = text.replace("_TAKEOVER_STEP = 480", "_TAKEOVER_STEP = %d" % step)
    out = work_dir / ("takeover_%d.py" % step)
    out.write_text(patched, encoding="utf-8")
    return out


def season(first, second, seed, seat, tag):
    import oss_graft_paired_play as paired
    from kaggle_environments import make

    first_module, first_agent = paired.load(first, "seam_first_%s" % tag)
    _, second_agent = paired.load(second, "seam_second_%s" % tag)
    agents = [None, None]
    agents[seat] = first_agent
    agents[1 - seat] = second_agent
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
        env.run(agents)
    steps = env.steps
    money = [float(state.observation["farms"][index]["money"])
             for index, state in enumerate(steps[-1])]
    private = steps[-1][seat].observation.get("private") or {}
    tomato = int((private.get("shed") or {}).get("TOMATO", 0))
    def raw(state):
        # `error` is simply absent from the struct when nothing failed, and Struct raises on that.
        value = getattr(state, "raw", None)
        return value if isinstance(value, dict) else dict(state)

    errors = sum(1 for step_rows in steps for state in step_rows if raw(state).get("error"))
    bad = sum(1 for step_rows in steps for state in step_rows
              if raw(state).get("status") not in ("ACTIVE", "DONE"))
    return {"seed": seed, "seat": seat, "first_cash": money[seat], "second_cash": money[1 - seat],
            "turns": len(steps) - 1, "errors": errors, "bad_status": bad,
            "first_tomato_in_shed": tomato}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", default="8730-8737")
    args = parser.parse_args()
    work_dir = Path(__file__).with_name("arms")
    work_dir.mkdir(exist_ok=True)

    paths = {"shipped_takeover_at_480": SHIPPED}
    for name, step in ARMS.items():
        if step is not None:
            paths[name] = build_arm(step, work_dir)

    report = {"card_id": "CARD-NB-GAP-ATTRIBUTION-20260927", "gate": "G1 seam pricing",
              "generated_at": datetime.now(timezone.utc).isoformat(),
              "source": "python " + " ".join(sys.argv),
              "kind": "takeover_seam_pricing", "seeds": parse_band(args.seeds), "arms": {}}
    print("arms: %s" % ", ".join(sorted(paths)))
    base_cache = {}
    for name, path in sorted(paths.items()):
        margins_vs_shipped, tomato_shed, broken = [], [], []
        for seed in report["seeds"]:
            for seat in (0, 1):
                rival = season(path, NB, seed, seat, "%s_%d%d" % (name[:6], seed, seat))
                key = (seed, seat)
                if key not in base_cache:
                    base_cache[key] = season(SHIPPED, NB, seed, seat, "base_%d%d" % (seed, seat))
                base = base_cache[key]
                if rival["errors"] or rival["bad_status"] or rival["turns"] != 719:
                    broken.append(rival)
                    continue
                margins_vs_shipped.append(
                    (rival["first_cash"] - rival["second_cash"])
                    - (base["first_cash"] - base["second_cash"]))
                tomato_shed.append(rival["first_tomato_in_shed"])
        values = sorted(margins_vs_shipped)
        mean = statistics.mean(values) if values else 0.0
        se = statistics.stdev(values) / len(values) ** 0.5 if len(values) > 1 else 0.0
        report["arms"][name] = {
            "seasons": len(values), "broken_seasons": len(broken),
            "coins_vs_shipped_mean": round(mean, 1), "standard_error": round(se, 1),
            "coins_vs_shipped_median": round(statistics.median(values), 1) if values else 0.0,
            "positive_seasons": sum(1 for v in values if v > 0),
            "tomato_left_in_shed_mean": round(statistics.mean(tomato_shed), 2) if tomato_shed else 0,
            "path": str(path)}
        print("%-24s seasons=%d  vs shipped %+8.1f (se %6.1f)  median %+8.1f  positive=%d  "
              "tomato_in_shed=%.2f" % (name, len(values), mean, se,
                                       statistics.median(values) if values else 0.0,
                                       sum(1 for v in values if v > 0),
                                       statistics.mean(tomato_shed) if tomato_shed else 0.0))
    out = Path(__file__).with_name("takeover_seam.json")
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8",
                   newline="\r\n")
    print("wrote %s" % out.name)


if __name__ == "__main__":
    main()
