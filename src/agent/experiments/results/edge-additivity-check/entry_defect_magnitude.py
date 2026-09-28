"""How much did the entry defect move the recorded v53 edges, and what is triangle T2 with the fix?

Old edges came from the shared ladder cache (played through `module.agent`), corrected edges from the scratch
cache (played through the callable Kaggle actually runs). Both are on the same seeds and the same mirrored-seat
rule, so the per-cluster difference is a paired measurement of the defect itself, with its own standard error.
Writes the derived summary into the card's results directory; the raw rerun rows stay in `.scratch/`.
"""
import datetime
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, r"D:/project/kaggriculture-wt/edge-additivity-check")
from tools import edge_additivity_check as E  # noqa: E402

SHARED = r"D:\project\kaggriculture\.research\oss_reproduce_20260921\ladder"
FIXED = r"D:\project\kaggriculture-wt\edge-additivity-check\.scratch\entry_fixed_cache"
OUT = Path(r"D:\project\kaggriculture-wt\edge-additivity-check\src\agent\experiments\results"
           r"\edge-additivity-check\v53_entry_defect_correction.json")
VALVE, BASE, NB3, V53 = "75fa1c89dde4", "80b97ae30c0f", "e9f4024bd018", "20fe549dd457"

records = []
corrected = {}
for label, pair, lo, hi in [("valve-off vs v53", (VALVE, V53), 15000, 15512),
                            ("nb3 vs v53", (NB3, V53), 11026, 11538)]:
    old, new = E.margins(pair, lo, hi, SHARED), E.margins(pair, lo, hi, FIXED)
    shared = sorted(set(old) & set(new))
    diff = [new[s] - old[s] for s in shared]
    values = [new[s] for s in shared]
    med = statistics.median(values)
    se = statistics.stdev(values) / len(values) ** 0.5
    corrected[pair] = new
    records.append({
        "edge": label, "identity": list(pair), "band": "%d-%d" % (lo, hi), "clusters": len(shared),
        "recorded_median_old_entry": round(statistics.median([old[s] for s in shared]), 1),
        "recorded_se_old_entry": round(statistics.stdev([old[s] for s in shared]) / len(shared) ** 0.5, 1),
        "corrected_median": round(med, 1), "corrected_se": round(se, 1),
        "corrected_positive_clusters": sum(1 for v in values if v > 0),
        "paired_shift_median": round(statistics.median(diff), 1),
        "paired_shift_se": round(statistics.stdev(diff) / len(diff) ** 0.5, 1),
        "gate_resolves_at_500_coins": bool(abs(med) > 500 and abs(med) > 2 * se),
    })
    print("%-16s recorded %+.1f -> corrected %+.1f (se %.1f), paired shift %+.1f (se %.1f), gate=%s" % (
        label, records[-1]["recorded_median_old_entry"], med, se,
        records[-1]["paired_shift_median"], records[-1]["paired_shift_se"],
        records[-1]["gate_resolves_at_500_coins"]))

ab = E.margins((VALVE, BASE), 15000, 15512, SHARED)
bc = E.margins((BASE, V53), 15000, 15512, SHARED)
ac = corrected[(VALVE, V53)]
shared = sorted(set(ab) & set(bc) & set(ac))
resid = [ab[s] + bc[s] - ac[s] for s in shared]
med = statistics.median(resid)
se = statistics.stdev(resid) / len(resid) ** 0.5
t2 = {"clusters": len(shared), "residual_median": round(med, 1), "residual_se": round(se, 1),
      "residual_in_standard_errors": round(abs(med) / se, 2),
      "verdict": "NOT_ADDITIVE" if abs(med) > 2 * se else "ADDITIVE",
      "edges": {"valve_off_minus_base": round(statistics.median([ab[s] for s in shared]), 1),
                "base_minus_v53": round(statistics.median([bc[s] for s in shared]), 1),
                "valve_off_minus_v53_corrected_entry": round(statistics.median([ac[s] for s in shared]), 1)}}
print("T2 corrected: residual %+.1f se %.1f (%.1f se) -> %s" % (med, se, abs(med) / se, t2["verdict"]))

OUT.write_text(json.dumps({
    "kind": "ladder_entry_resolution_defect_correction",
    "measured_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    "source": "python .scratch/entry_defect_magnitude.py",
    "defect": "oss_ladder.one() used to call module.agent; Kaggle runs the last module-level callable "
              "(kaggle_environments.agent.get_last_callable)",
    "payloads_affected": {"20fe549dd457": "_e363_agent", "98df1455ad92": "v15_submission_entry",
                          "d6565929be52": "v15_submission_entry"},
    "population_wrapper_is_equivalent": "two seeds played through both callables gave byte-identical cash "
                                        "([75750, 76304] and [77267, 77409]); v15_submission_entry returns "
                                        "agent(...), so edges against population are NOT retracted",
    "games": {"rerun": 2052, "errors": 0, "illegal_rows": 0,
              "seed_bands": ["15000-15512 (reused)", "11026-11538 (reused)"],
              "cache_written": ".scratch/entry_fixed_cache (shared ladder cache untouched, no new band)"},
    "edges": records,
    "triangle_T2_with_corrected_entry": t2,
    "triangle_T1_unaffected": "valve-off, base and nb3 all resolve to `agent` under both rules",
}, indent=1, ensure_ascii=False), encoding="utf-8")
print("wrote", OUT)
