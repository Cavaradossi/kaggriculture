"""Answer: which channel does the v9/3 stack's coin edge actually come from?

Reads a paired local run (candidate versus base, mirrored seats, same seeds) through
`tools/market_cash_recorder.py`, so every coin is attributed to the unit that moved it, and prints the
two sides' sold revenue, outflow by purchase class, and the action surfaces the layers touch:
RACE/RACEPX act on SELL, CARROT/HERD/COURIER act on BUY_PRODUCT/BUY_ANIMAL/PLANT/CARE/HARVEST.

It reports a mechanism, it does not promote anything.

Sample unit: swapping the seats reproduces the same episode transposed (`docs/MODELING.md` 8.4.2 item 4,
pinned by `tests/t0_contract/test_seat_mirror_is_a_reflection.py`), so the two seat orders per seed carry
one observation, not two. The first version of this probe divided the standard deviation by sqrt of the
*row* count, which understated the standard error by sqrt(2); every figure below is deduplicated by seed
and the two counts are reported side by side.
"""
import collections
import hashlib
import json
import os
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

# src/agent/experiments/results/<topic>/file.py -> the repository root is five levels up. Asserted,
# because this arithmetic has been off by one in this repository several times and the symptom is a
# ModuleNotFoundError or an empty panel, not a complaint about the path.
CODE_ROOT = Path(__file__).resolve().parents[5]
if not (CODE_ROOT / "tools" / "oss_ladder.py").exists():
    raise SystemExit("wrong repository root: %s has no tools/oss_ladder.py" % CODE_ROOT)
sys.path.insert(0, str(CODE_ROOT))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from kaggle_environments import make  # noqa: E402
from tools.market_cash_recorder import recording  # noqa: E402
from tools.oss_ladder import kaggle_entry  # noqa: E402

STORE = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or CODE_ROOT) / \
    ".research/oss_reproduce_20260921/payloads"
CANDIDATE = STORE / "36812d632b18.py"
BASE = STORE / "80b97ae30c0f.py"
SEEDS = [17800, 17801, 17802, 17803]
SPEND_VERBS = ("BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL", "BUY_LAND", "HIRE")


def run(seed, candidate_seat):
    agents = [None, None]
    agents[candidate_seat] = kaggle_entry(CANDIDATE)
    agents[1 - candidate_seat] = kaggle_entry(BASE)
    with recording() as rows:
        env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed})
        env.run(agents)
    seats = {0: None, 1: None}
    for seat in (0, 1):
        sold = collections.Counter()
        coins = collections.Counter()
        spend = collections.Counter()
        verbs = collections.Counter()
        seats[seat] = {"sold": sold, "coins": coins, "spend": spend, "verbs": verbs}
    for step, seat, op, item, delta, committed in rows:
        if not committed or seat not in (0, 1):
            continue
        if str(op) == "SELL":
            seats[seat]["sold"][str(item)] += 1
            seats[seat]["coins"][str(item)] += float(delta)
        else:
            seats[seat]["spend"][str(op)] += -float(delta)
            seats[seat]["verbs"][str(op)] += 1
    cash = [int(farm["money"]) for farm in env.steps[-1][0]["observation"]["farms"]]
    return seats, cash, candidate_seat


def main():
    print("candidate", CANDIDATE.name, hashlib.sha256(CANDIDATE.read_bytes()).hexdigest()[:12],
          "base", BASE.name, hashlib.sha256(BASE.read_bytes()).hexdigest()[:12])
    agg = {0: None, 1: None}
    margins = []
    row_seeds = []
    diffs = collections.defaultdict(list)
    for seed in SEEDS:
        for seat in (0, 1):
            seats, cash, candidate_seat = run(seed, seat)
            cand, opp = seats[candidate_seat], seats[1 - candidate_seat]
            cand_cash = cash[candidate_seat]
            opp_cash = cash[1 - candidate_seat]
            margins.append(cand_cash - opp_cash)
            row_seeds.append(seed)
            for verb in SPEND_VERBS:
                diffs["spend:" + verb].append(cand["spend"][verb] - opp["spend"][verb])
            diffs["sold:units"].append(sum(cand["sold"].values()) - sum(opp["sold"].values()))
            diffs["sold:coins"].append(sum(cand["coins"].values()) - sum(opp["coins"].values()))
            for item in set(cand["sold"]) | set(opp["sold"]):
                diffs["units:" + item].append(cand["sold"][item] - opp["sold"][item])
            print("seed %d cand_seat %d  cash %+8d | sold cand %4du %7d  opp %4du %7d | spend cand %6d opp %6d" % (
                seed, seat, cand_cash - opp_cash,
                sum(cand["sold"].values()), sum(cand["coins"].values()),
                sum(opp["sold"].values()), sum(opp["coins"].values()),
                sum(cand["spend"].values()), sum(opp["spend"].values())))
    by_seed = collections.defaultdict(list)
    for seed, margin in zip(row_seeds, margins):
        by_seed[seed].append(margin)
    per_seed = {seed: statistics.fmean(values) for seed, values in by_seed.items()}
    seed_values = list(per_seed.values())
    rows_se = statistics.stdev(margins) / len(margins) ** 0.5 if len(margins) > 1 else None
    seeds_se = statistics.stdev(seed_values) / len(seed_values) ** 0.5 if len(seed_values) > 1 else None

    print("\nmean paired cash margin {} | rows n {} se {:.0f} | DEDUPLICATED BY SEED n {} se {:.0f}".format(
        "{:+,.0f}".format(statistics.fmean(margins)), len(margins), rows_se,
        len(seed_values), seeds_se))
    print("per-seed margins (the two seat orders agree, because one is the transpose of the other):")
    for seed in sorted(per_seed):
        print("  seed %d %+d" % (seed, round(per_seed[seed])))
    print("mean per-game difference, candidate minus opponent:")
    report = {
        "kind": "v9-3-channel-mechanism-probe",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/v9-3-release-readiness/channel_probe.py",
        "candidate": CANDIDATE.name,
        "candidate_sha256_12": hashlib.sha256(CANDIDATE.read_bytes()).hexdigest()[:12],
        "base": BASE.name,
        "base_sha256_12": hashlib.sha256(BASE.read_bytes()).hexdigest()[:12],
        "seeds": SEEDS,
        "rows": len(margins),
        "mean_margin_rows": round(statistics.fmean(margins), 1),
        "se_rows": round(rows_se, 1),
        "distinct_games": len(seed_values),
        "se_deduplicated_by_seed": round(seeds_se, 1),
        "per_seed_margin": {str(seed): int(round(value)) for seed, value in sorted(per_seed.items())},
        "per_game_difference": {key: round(statistics.fmean(values), 1)
                                for key, values in sorted(diffs.items())
                                if abs(statistics.fmean(values)) >= 1},
        "caveat": "4 distinct games is not a promotion measurement; this probe names the channel, "
                  "and the paired panel in docs/RESEARCH.md 4.46 owns the strength claim",
    }
    for key in sorted(diffs, key=lambda k: -abs(statistics.fmean(diffs[k]))):
        value = statistics.fmean(diffs[key])
        if abs(value) < 1:
            continue
        print("  %-22s %+9.1f" % (key, value))
    out = Path(__file__).resolve().parent / "channel_probe.json"
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
