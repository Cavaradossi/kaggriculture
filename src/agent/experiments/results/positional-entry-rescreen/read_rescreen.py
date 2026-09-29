"""RESEARCH 4.48: read the positional-entry rescreen of the payloads whose `agent` is not the entry.

The screen plays each payload against the strongest in-slot byte on a fresh seed band with mirrored seats,
so a cluster is one seed averaged over the two seat assignments. Sixteen clusters is a screen, not a
verdict: the >500-coin resolution floor only holds at >=64 clusters, so a survivor is written as
"re-read at 64 clusters", never as a promotion.

Fidelity is checked before anything is read: every row carries the name of the callable that played, and
each must equal the positional entry the 09-28 audit computed for that payload. A row whose entry is the
payload's `module.agent` is not evidence about the platform behaviour and is reported separately.
"""
import argparse
import collections
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODE_ROOT = HERE.parents[4]
sys.path.insert(0, str(CODE_ROOT))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except (AttributeError, ValueError):
    pass

CACHE = Path("D:/project/kaggriculture/.research/oss_reproduce_20260921/ladder")
AUDIT = CODE_ROOT / "src/agent/experiments/results/ladder-entry-provenance/entry_audit.json"
BAND = (18400, 18415)


def candidate_margin(row, candidate):
    """Coins the candidate earned above the anchor in this row, from the seat layout the ladder wrote.

    `one(job)` puts the left payload in seat `seat`, so `cash[seat]` is the left agent's money and
    `cash[1-seat]` the right one's - reading `cash[0]-cash[1]` mixes the two whenever seat is 1.
    """
    cash, seat = row["cash"], int(row["seat"])
    left_cash, right_cash = cash[seat], cash[1 - seat]
    if row["left"] == candidate:
        return left_cash - right_cash
    if row["right"] == candidate:
        return right_cash - left_cash
    raise ValueError("row holds neither candidate nor anchor: %s" % row)


def margins_by_cluster(rows, candidate):
    """One cluster per seed: the mean of the two mirrored seat assignments for that seed."""
    by_seed = collections.defaultdict(list)
    for row in rows:
        by_seed[row["seed"]].append(candidate_margin(row, candidate))
    return {seed: statistics.fmean(values) for seed, values in sorted(by_seed.items())}


def summarise(values):
    n = len(values)
    if n < 2:
        return {"n": n, "median": round(statistics.median(values), 1) if values else None,
                "mean": round(statistics.fmean(values), 1) if values else None,
                "se": None, "wins": sum(1 for v in values if v > 0),
                "losses": sum(1 for v in values if v < 0), "draws": sum(1 for v in values if v == 0)}
    mean = statistics.fmean(values)
    se = statistics.stdev(values) / math.sqrt(n)
    median = statistics.median(values)
    return {"n": n, "mean": round(mean, 1), "median": round(median, 1), "se": round(se, 1),
            "mean_over_se": round(mean / se, 2) if se else None,
            "median_over_se": round(median / se, 2) if se else None,
            "wins": sum(1 for v in values if v > 0), "losses": sum(1 for v in values if v < 0),
            "draws": sum(1 for v in values if v == 0)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--cache", type=Path, default=CACHE)
    ap.add_argument("--anchor", default="75fa1c89dde4")
    ap.add_argument("--out", type=Path, default=HERE / "rescreen_read.json")
    args = ap.parse_args()

    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    positional = {r["payload"]: r["positional_entry"] for r in audit["rows"] if r.get("status") == "ok"}
    # Identity per content hash, from the ladder's own registry: `owner/package@sha12` means the bytes
    # are a reproduced external package, `unresolved/<sha>@<sha>` means a staged or derived file of
    # ours. Measured on the first 30 payloads of this screen: most are staged copies, so a read that
    # treats all 83 rows as "external packages" would be describing our own ablations.
    from tools import oss_ladder
    registry = oss_ladder.build_registry()
    labels = oss_ladder.display_names(registry)

    rows = collections.defaultdict(list)
    entries_seen = collections.defaultdict(set)
    errors = collections.Counter()
    skipped_no_entry = 0
    for path in sorted(args.cache.glob("*.json")):
        parts = path.stem.split("__")
        if len(parts) != 4 or not parts[2].isdigit():
            continue
        if not (BAND[0] <= int(parts[2]) <= BAND[1]):
            continue
        left, right = parts[0], parts[1]
        candidate = left if right == args.anchor else (right if left == args.anchor else None)
        if candidate is None:
            continue
        row = json.loads(path.read_text(encoding="utf-8"))
        if row.get("error"):
            errors[candidate] += 1
            continue
        entry = row.get("entry") or {}
        if not entry:
            skipped_no_entry += 1
            continue
        for payload, name in entry.items():
            entries_seen[payload].add(name)
        rows[candidate].append(row)

    table = {}
    for candidate, group in sorted(rows.items()):
        margins = list(margins_by_cluster(group, candidate).values())
        if not margins:
            continue
        expected = positional.get(candidate)
        ran = sorted(entries_seen.get(candidate, ()))
        summary = summarise(margins)
        label = labels.get(candidate) or oss_ladder.node_identity(candidate, registry)[1]
        signature = tuple(round(m) for m in margins)
        table[candidate] = {
            "rows": len(group), "clusters": summary["n"], "label": label,
            "external_package": ("/" in label and "@" in label and not label.startswith("unresolved/")),
            "behaviour_signature": signature,
            "entry_ran": ran, "entry_expected_positional": expected,
            "entry_fidelity": ("ok" if expected and ran == [expected] else
                               ("module_agent" if ran == ["agent"] else "check")),
            "margin": summary,
            # `resolved` is two-sided: it only says the band measured a difference bigger than the
            # screen can resolve. Most candidates are resolved as losses, and an earlier version of
            # this field was named `screen_pass`, which read as a challenger passing while its median
            # was -93,000 coins. A screen for a stronger package is one-sided, so that is now `screen_pass`.
            "resolved": bool(summary["median"] is not None and abs(summary["median"]) > 500
                             and summary["se"] and abs(summary["median"]) > 2 * summary["se"]),
            "resolved_ahead": bool(summary["median"] is not None and summary["median"] > 500
                                   and summary["se"] and summary["median"] > 2 * summary["se"]),
            "beats_anchor": bool(summary["median"] is not None and summary["median"] > 0),
        }
        table[candidate]["screen_pass"] = (table[candidate]["resolved_ahead"]
                                           and table[candidate]["entry_fidelity"] == "ok")

    fidelity = collections.Counter(v["entry_fidelity"] for v in table.values())
    groups = collections.defaultdict(list)
    for payload, row in table.items():
        groups[row["behaviour_signature"]].append(payload)
    external = [c for c, v in table.items() if v["external_package"]]
    out = {
        "kind": "research-4.48-positional-entry-rescreen",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/positional-entry-rescreen/read_rescreen.py",
        "band": "%d-%d" % BAND,
        "anchor": args.anchor,
        "candidates_with_rows": len(table),
        "behaviour_group_count": len(groups),
        "largest_behaviour_groups": [
            {"members": sorted(members), "clusters_identical": len(members),
             "median_margin": table[members[0]]["margin"]["median"]}
            for members in sorted(groups.values(), key=len, reverse=True)[:6]],
        "payloads_with_external_identity": len(external),
        "error_rows_by_candidate": {k: v for k, v in errors.items() if v},
        "rows_skipped_without_entry_field": skipped_no_entry,
        "entry_fidelity_counts": dict(fidelity),
        "resolved_counts": dict(collections.Counter(
            ("ahead" if v["resolved"] and v["beats_anchor"] else
             "behind" if v["resolved"] else "unresolved") for v in table.values())),
        "screen_passers": sorted([c for c, v in table.items() if v["screen_pass"]]),
        "screen_passers_external": sorted([c for c in external if table[c]["screen_pass"]]),
        "candidates_beating_the_anchor": sorted([c for c, v in table.items() if v["beats_anchor"]]),
        "table": table,
        "caveat": "16 clusters is a screen: the >500 floor and the 2xSE rule are only trustworthy at "
                  ">=64 clusters, so a survivor is written as needing a re-read, and a non-survivor is "
                  "not proof of weakness - the same bytes measured here are all this band says",
    }
    args.out.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("candidates with rows: %d | fidelity %s | error rows %d | skipped %d" % (
        out["candidates_with_rows"], fidelity, sum(errors.values()), skipped_no_entry))
    print("behaviour groups: %d | with an external package identity: %d" % (
        out["behaviour_group_count"], out["payloads_with_external_identity"]))
    print("\n%-14s %5s %9s %8s %8s %6s %6s %6s  %-9s %s" % (
        "payload", "clus", "median", "se", "med/se", "wins", "loss", "draws", "entry", "identity"))
    ranked = sorted(table.items(), key=lambda kv: -(kv[1]["margin"].get("median") or -1e9))
    for payload, row in ranked[:20]:
        m = row["margin"]
        print("%-14s %5d %9.1f %8.1f %8s %6d %6d %6d  %-9s %s" % (
            payload, m["n"], m["median"] or 0.0, m["se"] or 0.0, m.get("median_over_se"),
            m["wins"], m["losses"], m["draws"], row["entry_fidelity"], row["label"][:52]))
    print("\nresolved by this band:", out["resolved_counts"])
    print("screen passers (resolved ahead with a verified entry):", out["screen_passers"] or "none")
    print("of which carry an external package identity:", out["screen_passers_external"] or "none")
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
