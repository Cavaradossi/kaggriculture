"""CARD-BUYDIP-RELEASE-REHOLD-20260929 G2: what does the same-call re-hold cost, paired by seed?

G0 (release_rehold_census.py) found the defect reachable but concentrated: 74 release steps and 555 units
released over 16 games, of which 15 steps and 60 units were put straight back into the holding pen by the
split block in the same call, all of it inside 3 games. Frequency alone cannot say whether it is worth a
release cycle, so this arm removes exactly one behaviour - the split block may no longer take back the
order the release block appended in the same call - and compares the two bytes against the same opponent
on the same seeds.

One change only; nothing else in the file is touched, and the patch asserts it landed. Mirrored seats are
one observation per seed, so each seed plays once with the seat rotated across seeds.
"""
import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parents[4]
if not (CODE_ROOT / "tools" / "oss_ladder.py").exists():
    raise SystemExit("wrong repository root: %s" % CODE_ROOT)
sys.path.insert(0, str(CODE_ROOT))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.agent import get_last_callable  # noqa: E402

PAYLOADS = Path("D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads")
CANDIDATE = PAYLOADS / "36812d632b18.py"
BASE = PAYLOADS / "80b97ae30c0f.py"

# The release block appends, the split block then walks the whole list including that order.
APPEND_ANCHOR = "                market.append([\"BUY_PRODUCT\", _BD_ITEM, qty])\n"
APPEND_PATCHED = ("                _bd_released_order = [\"BUY_PRODUCT\", _BD_ITEM, qty]\n"
                  "                market.append(_bd_released_order)\n")
LOOP_ANCHOR = "        for o in market:\n            if len(o) >= 3 and o[0] == \"BUY_PRODUCT\""
LOOP_PATCHED = ("        for o in market:\n            if o is _bd_released_order:\n                continue\n"
                "            if len(o) >= 3 and o[0] == \"BUY_PRODUCT\"")


def patched_source():
    text = CANDIDATE.read_text(encoding="utf-8")
    before = text
    text = text.replace("    st = _BD_STATE.setdefault(player, {\"hist\": [], \"pending\": 0, \"since\": None})\n",
                        "    st = _BD_STATE.setdefault(player, {\"hist\": [], \"pending\": 0, \"since\": None})\n"
                        "    _bd_released_order = None\n", 1)
    if text.count(APPEND_ANCHOR) != 1:
        raise SystemExit("the release append anchor is not unique; refusing to build an unpatched arm")
    text = text.replace(APPEND_ANCHOR, APPEND_PATCHED, 1)
    if text.count(LOOP_ANCHOR) != 1:
        raise SystemExit("the split loop anchor is not unique; refusing to build an unpatched arm")
    text = text.replace(LOOP_ANCHOR, LOOP_PATCHED, 1)
    if text == before:
        raise SystemExit("the patched arm is byte-identical to the candidate; the edit did not land")
    return text


def play(source, seed, candidate_seat):
    namespace = {"__name__": "arm", "__file__": str(CANDIDATE)}
    exec(compile(source, str(CANDIDATE), "exec"), namespace)
    entry = [value for value in namespace.values() if callable(value)][-1]
    base_source = BASE.read_text(encoding="utf-8")
    base_namespace = {"__name__": "base", "__file__": str(BASE)}
    exec(compile(base_source, str(BASE), "exec"), base_namespace)
    base_entry = [value for value in base_namespace.values() if callable(value)][-1]
    agents = [None, None]
    agents[candidate_seat] = entry
    agents[1 - candidate_seat] = base_entry
    environment = make("kaggriculture", configuration={"seed": int(seed), "episodeSteps": 720})
    environment.run(agents)
    statuses = [str(step.get("status", "")) for step in environment.steps[-1]]
    if statuses != ["DONE", "DONE"]:
        raise SystemExit("episode did not finish on seed %s: %s" % (seed, statuses))
    cash = [int(farm["money"]) for farm in environment.steps[-1][0]["observation"]["farms"]]
    return cash[candidate_seat] - cash[1 - candidate_seat]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--band", default="19100-19115", help="LO-HI, must be a free band")
    parser.add_argument("--seeds", type=int, default=16)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    low, high = (int(part) for part in args.band.split("-"))
    band = (low, high)
    if args.out is None:
        args.out = HERE / ("release_rehold_ab_%d_%d.json" % band)

    candidate_source = CANDIDATE.read_text(encoding="utf-8")
    arm_source = patched_source()
    seeds = list(range(band[0], band[0] + args.seeds))
    rows = []
    for index, seed in enumerate(seeds):
        seat = index % 2
        as_is = play(candidate_source, seed, seat)
        fixed = play(arm_source, seed, seat)
        rows.append({"seed": seed, "candidate_seat": seat, "margin_as_is": as_is,
                     "margin_release_preserved": fixed, "delta_fixed_minus_as_is": fixed - as_is})
        print("seed %-9d seat %d as-is %+7d fixed %+7d delta %+7d"
              % (seed, seat, as_is, fixed, fixed - as_is), flush=True)

    deltas = [row["delta_fixed_minus_as_is"] for row in rows]
    mean = statistics.fmean(deltas)
    se = statistics.stdev(deltas) / len(deltas) ** 0.5 if len(deltas) > 1 else None
    document = {
        "kind": "buydip-release-rehold-paired-ab",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/buydip-release-reachability/release_rehold_ab.py --seeds %d"
                  % args.seeds,
        "candidate": CANDIDATE.name,
        "opponent": BASE.name,
        "band": "%d-%d" % band,
        "single_change": "the split block may not take back the order the release block appended in the same call",
        "clusters": len(rows),
        "mean_delta_coins": round(mean, 1),
        "median_delta_coins": round(statistics.median(deltas), 1),
        "standard_error": round(se, 1) if se else None,
        "median_over_se": round(statistics.median(deltas) / se, 2) if se else None,
        "games_where_the_fix_changes_the_outcome": sum(1 for d in deltas if d),
        "rows": rows,
        "caveat": "16 clusters is a screen; the >500 resolution floor and the +700 funding line are quoted "
                  "only at >=64 clusters, and this arm is an offline measurement, not a candidate package",
    }
    args.out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\nband {} mean delta {} coins/game | median {} | se {} | changed games {}/{}"
          .format(document["band"], round(mean, 1), round(statistics.median(deltas), 1),
                  round(se or 0.0, 1), document["games_where_the_fix_changes_the_outcome"], len(rows)))
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
