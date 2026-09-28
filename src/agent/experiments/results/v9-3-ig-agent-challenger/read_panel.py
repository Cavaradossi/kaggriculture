"""RESEARCH 4.43 driver: read the four 513-cluster challenger edges and apply the pre-registered gate.

Read-only. Nothing here plays a game; it collapses rows that `tools/oss_ladder.py` already wrote to the
shared cache, so it can be run against a partial panel without changing what a partial panel means.

Why each field is printed even when it looks obvious:
- `rows_expected` vs `rows_read` — a comparison that silently lost games has printed "no side effect found"
  in this repository twice (2026-09-25), so coverage is reported before any margin is.
- `entry` per side — every row carries the callable the loader actually used. A pair whose rows disagree on
  the candidate's entry mixes two different agents and must not be read as one edge.
- gate is the coin gate from the brief; the paired score is reported next to it but cannot decide it.
"""

import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(CODE_ROOT))

from tools import oss_ladder, winrate_gate  # noqa: E402

CANDIDATE = "36812d632b18"
CONTROLS = {
    "75fa1c89dde4": "in-slot valve-off",
    "80b97ae30c0f": "base (uploaded 56506970, card-32 promotion control)",
    "e9f4024bd018": "nb3 (uploaded 56632891)",
    "20fe549dd457": "in-slot v53 body",
}
BAND = (17800, 18312)
GATE_COINS = 500.0
GATE_SE_MULTIPLE = 2.0
IN_SLOT = ("75fa1c89dde4", "20fe549dd457")


def band_rows(lo, hi):
    """Every cache row whose seed falls inside the band, no pair filtering."""
    rows = []
    for path in sorted(oss_ladder.CACHE.glob("*.json")):
        parts = path.stem.split("__")
        if len(parts) < 3:
            continue
        try:
            seed = int(parts[2])
        except ValueError:
            continue
        if not (lo <= seed <= hi):
            continue
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            continue
        rows.append(row)
    return rows


def entries(rows, left, right):
    """{side: {entry name: row count}} for one pair, from the rows' own provenance field."""
    seen = {}
    for row in rows:
        if {row.get("left"), row.get("right")} != {left, right}:
            continue
        for side, name in (row.get("entry") or {}).items():
            seen.setdefault(side, {}).setdefault(name, 0)
            seen[side][name] += 1
    return seen


def spread(values):
    med = statistics.median(values)
    se = statistics.stdev(values) / math.sqrt(len(values)) if len(values) > 1 else 0.0
    return med, se


def split_half(margins):
    """First half vs second half of the SAME band — a drift check, not a second measurement.

    4.41 measured that a 16-cluster band segment can disagree with its own band by more than the
    funding line, so a 513-cluster median is only trustworthy if the two halves of that band point
    the same way. This cannot re-open or support the gate; it only says whether the band is uniform.
    """
    seeds = sorted(margins)
    if len(seeds) < 8:
        return None
    mid = len(seeds) // 2
    first = [margins[s] for s in seeds[:mid]]
    second = [margins[s] for s in seeds[mid:]]
    m1, s1 = spread(first)
    m2, s2 = spread(second)
    pooled = math.hypot(s1, s2)
    return {
        "first_clusters": len(first), "second_clusters": len(second),
        "first_median": round(m1, 1), "second_median": round(m2, 1),
        "gap": round(m1 - m2, 1),
        "gap_in_combined_se": round(abs(m1 - m2) / pooled, 2) if pooled else None,
    }


def summarize(rows, left, right, seeds_expected):
    margins = oss_ladder.cluster_margins(rows, left, right)
    values = list(margins.values())
    used = {int(seed) for seed in margins}
    games = []
    dropped = 0
    for row in rows:
        if {row.get("left"), row.get("right")} != {left, right}:
            continue
        if row.get("bad") or row.get("error") or "cash" not in row:
            dropped += 1
            continue
        same_side = (row["seat"] == 0) == (row["left"] == left)
        ours, theirs = (row["cash"][0], row["cash"][1]) if same_side else (row["cash"][1], row["cash"][0])
        games.append((row["seed"], ours, theirs, "DONE"))
    scored = winrate_gate.seed_cluster_summary(games)
    med, se = spread(values) if values else (0.0, 0.0)
    return {
        "edge": "%s vs %s" % (left, right),
        "role": CONTROLS.get(right, right),
        "clusters": len(values),
        "clusters_expected": seeds_expected,
        "rows_dropped_bad_or_error": dropped,
        "median_margin_coins": round(med, 1),
        "standard_error": round(se, 1),
        "margin_in_se": round(abs(med) / se, 2) if se else None,
        "gate_median_over_500": abs(med) > GATE_COINS,
        "gate_over_2se": bool(se) and abs(med) > GATE_SE_MULTIPLE * se,
        "gate_passed": bool(values) and abs(med) > GATE_COINS and bool(se) and abs(med) > GATE_SE_MULTIPLE * se,
        "sign": "candidate wins" if med > 0 else ("candidate loses" if med < 0 else "tie"),
        "paired_score": round(scored["paired_score"], 4),
        "paired_wdl": "%dW/%dD/%dL of %d clusters" % (
            scored["wins"], scored["draws"], scored["losses"], scored["n"]),
        "seed_coverage_gaps": len(range(BAND[0], BAND[1] + 1)) - len(used),
        "split_half_same_band": split_half(margins),
        "entries": entries(rows, left, right),
    }


def main():
    seeds_expected = BAND[1] - BAND[0] + 1
    rows = band_rows(*BAND)
    out = {
        "kind": "research-4.43-challenger-panel-read",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "card": "RESEARCH 4.43 (route item 26, PRODUCTION_CANDIDATE)",
        "code_root": str(CODE_ROOT),
        "cache_root": str(oss_ladder.CACHE),
        "band": "%d-%d" % BAND,
        "rows_read_on_band": len(rows),
        "rows_expected_total": seeds_expected * 2 * len(CONTROLS),
        "gate": "|median per cluster| > %d coins AND > %.1f x SE" % (
            GATE_COINS, GATE_SE_MULTIPLE),
        "edges": [],
    }
    for right in CONTROLS:
        edge = summarize(rows, CANDIDATE, right, seeds_expected)
        out["edges"].append(edge)
        print("%-34s clusters %3d/%3d  median %+9.1f  se %6.1f  (%s x se)  %s  paired %s [%s]" % (
            edge["role"][:34], edge["clusters"], edge["clusters_expected"],
            edge["median_margin_coins"], edge["standard_error"],
            edge["margin_in_se"], "GATE PASS" if edge["gate_passed"] else "not resolved",
            edge["paired_wdl"], edge["sign"]))
        for side, names in sorted(edge["entries"].items()):
            print("      entry %-14s %s" % (side, names))
        sh = edge["split_half_same_band"]
        if sh:
            print("      split-half same band: first %d clusters %+8.1f | second %d %+8.1f"
                  " (gap %+.1f = %s combined se)" % (
                      sh["first_clusters"], sh["first_median"],
                      sh["second_clusters"], sh["second_median"],
                      sh["gap"], sh["gap_in_combined_se"]))

    complete = all(e["clusters"] == seeds_expected for e in out["edges"])
    won_in_slot = [e["role"] for e in out["edges"] if e["gate_passed"] and e["median_margin_coins"] > 0
                   and any(s in e["edge"] for s in IN_SLOT)]
    lost_gate = [e["role"] for e in out["edges"] if e["gate_passed"] and e["median_margin_coins"] < 0]
    out["panel_complete"] = complete
    out["stop_condition_3_promotion_path"] = bool(complete
                                                  and len(won_in_slot) == len(IN_SLOT)
                                                  and not lost_gate)
    out["stop_condition_4_reproduced_16_cluster_direction"] = all(
        e["median_margin_coins"] > 0 for e in out["edges"])
    out["gate_passing_wins"] = won_in_slot
    out["gate_passing_losses"] = lost_gate
    print("\npanel complete: %s | both in-slot edges gate-win and no gate-loss: %s | all four positive: %s" % (
        complete, out["stop_condition_3_promotion_path"],
        out["stop_condition_4_reproduced_16_cluster_direction"]))
    if not complete:
        print("NOTE: panel is PARTIAL. These edges must not be reported as a verdict until every edge has "
              "%d clusters (a dropped comparison has looked like a null result before)." % seeds_expected)
    target = Path(__file__).with_name("panel_read.json")
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", target)


if __name__ == "__main__":
    main()
