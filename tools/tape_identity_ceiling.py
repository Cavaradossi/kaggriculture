"""CARD-CLONE-PLAN-IDENTITY-20260922 stage P1 and P2: what the script alone can bound.

Two conditional-frequency tables over the recorded corpus, fitted on the fitting band and scored on
the scoring band. Reading one keys on what the entry point's own choice depends on - which tape is
playing, which step of it, which worker slot. Reading two adds what the worker is standing on and
what it is carrying. A table is used deliberately: it is both the cheapest possible deployment and
the upper bound on what any small network reading those same fields can do, so a low number here is
a statement about the state rather than about a training run.

Run:  python tools/tape_identity_ceiling.py
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools import atomic_policy  # noqa: E402

CARD = "CARD-CLONE-PLAN-IDENTITY-20260922"
PREREG = os.path.join(ROOT, "src", "agent", "experiments", "prereg",
                      "clone_plan_identity_20260922.json")
RESULTS = os.path.join(ROOT, "src", "agent", "experiments", "results",
                       "clone_plan_identity_20260922")
CORPUS = os.path.join(RESULTS, "corpus")
VERBS = len(atomic_policy.UNIT_VERBS)


def band_seeds(description):
    first, _, _ = description.partition(",")
    low, _, high = first.strip().partition("-")
    return set(range(int(low), int(high) + 1))


def registered_bands():
    with open(PREREG, encoding="utf-8") as handle:
        prereg = json.load(handle)
    bands = prereg["data"]["bands"]
    return {name: band_seeds(bands[name]) for name in ("fitting", "scoring")}


def load_rows(seeds):
    rows, found = [], set()
    for path in sorted(glob.glob(os.path.join(CORPUS, "seed_*.jsonl"))):
        seed = int(os.path.basename(path)[len("seed_"):-len(".jsonl")])
        if seed not in seeds:
            continue
        with open(path, encoding="utf-8") as handle:
            recorded = [json.loads(line) for line in handle if line.strip()]
        if not recorded:
            continue
        found.add(seed)
        rows.extend(recorded)
    missing = sorted(seeds - found)
    if missing:
        raise SystemExit("corpus missing for seeds %s; record them first" % missing[:8])
    return rows


def decisions(row):
    """(slot, verb index) for every slot the shipped decoder would have read a verb for."""
    live = min(len(row["slot_vectors"]), atomic_policy.MAX_WORKERS)
    tape_verbs = row.get("tape_verbs") or []
    out = []
    for slot in range(min(live, len(row["unit_targets"]))):
        verb = row["unit_targets"][slot][0]
        if slot < len(tape_verbs) and tape_verbs[slot] not in atomic_policy.UNIT_VERBS:
            continue
        out.append((slot, verb))
    return out


def key_one(row, slot):
    return (row["plan_slot"], row["step"], slot)


def key_two(row, slot):
    vector = row["slot_vectors"][slot]
    return (row["plan_slot"], row["step"], slot, round(vector[4], 2), round(vector[5], 2),
            round(vector[6], 2), round(vector[3], 1))


def bump(mapping, key, verb):
    counts = mapping.setdefault(key, {})
    counts[verb] = counts.get(verb, 0) + 1


class Table:
    """Add-one smoothed conditional frequencies with a coarser-key fallback then a slot majority.

    The coarse key is the fine key without the step, so a position never seen in the fitting band
    still gets the behaviour of the same tape and slot rather than a global guess.
    """

    def __init__(self, fine, coarse, majority):
        self.fine = fine
        self.coarse = coarse
        self.majority = majority

    @classmethod
    def fit(cls, rows, keying):
        fine, coarse, majority = {}, {}, {}
        for row in rows:
            per_slot = {}
            for slot, verb in decisions(row):
                key = keying(row, slot)
                bump(fine, key, verb)
                bump(coarse, cls.coarse_key(key), verb)
                counts = per_slot.setdefault(slot, {})
                counts[verb] = counts.get(verb, 0) + 1
            for slot, counts in per_slot.items():
                majority[slot] = max(counts, key=lambda verb: (counts[verb], -verb))
        return cls(fine, coarse, majority)

    @staticmethod
    def coarse_key(key):
        raise NotImplementedError

    def predict(self, row, slot):
        key = self.key_for(row, slot)
        counts = self.fine.get(key) or self.coarse.get(self.coarse_key(key))
        if not counts:
            return self.majority.get(slot, 0)
        return max(counts, key=lambda verb: (counts[verb], -verb))

    @staticmethod
    def key_for(row, slot):
        raise NotImplementedError


class TableOne(Table):
    @staticmethod
    def key_for(row, slot):
        return key_one(row, slot)

    @staticmethod
    def coarse_key(key):
        return (key[0], key[2])


class TableTwo(Table):
    @staticmethod
    def key_for(row, slot):
        return key_two(row, slot)

    @staticmethod
    def coarse_key(key):
        return (key[0], key[2]) + key[3:]


def score(table, rows):
    positions = matched = 0
    per_slot = {}
    for row in rows:
        for slot, verb in decisions(row):
            predicted = table.predict(row, slot)
            positions += 1
            matched += int(predicted == verb)
            hit = per_slot.setdefault(slot, [0, 0])
            hit[0] += 1
            hit[1] += int(predicted == verb)
    return {"positions": positions, "correct": matched,
            "agreement": round(matched / positions, 4) if positions else None,
            "by_slot": {str(slot): {"positions": hit[0], "agreement": round(hit[1] / hit[0], 4)}
                        for slot, hit in sorted(per_slot.items())}}


def majority_floor(rows):
    counts = {}
    for row in rows:
        for _, verb in decisions(row):
            counts[verb] = counts.get(verb, 0) + 1
    total = sum(counts.values())
    best = max(counts.values()) if counts else 0
    return {"positions": total, "agreement": round(best / total, 4) if total else None,
            "verb": atomic_policy.UNIT_VERBS[max(counts, key=counts.get)] if counts else None}


def tape_repair(rows):
    positions = matched = 0
    by_plan = {}
    for row in rows:
        for slot, verb in decisions(row):
            tape = row["tape_verbs"][slot] if slot < len(row.get("tape_verbs") or []) else None
            if tape not in atomic_policy.UNIT_VERBS:
                continue
            same = int(atomic_policy.UNIT_VERBS.index(tape) == verb)
            positions += 1
            matched += same
            hit = by_plan.setdefault(str(row["plan"]), [0, 0])
            hit[0] += 1
            hit[1] += same
    return {"slot_positions": positions, "matches_tape": matched,
            "agreement": round(matched / positions, 4) if positions else None,
            "by_plan": {plan: {"positions": hit[0], "agreement": round(hit[1] / hit[0], 4)}
                        for plan, hit in sorted(by_plan.items(), key=lambda pair: int(pair[0]))}}


def student_agreement():
    """The trained student over the same widened fields, when the clone run has been recorded."""
    path = os.path.join(RESULTS, "s1_clone.json")
    if not os.path.isfile(path):
        return {"status": "not run yet"}
    with open(path, encoding="utf-8") as handle:
        clone = json.load(handle)
    return {"status": "recorded", "unit_verb": clone["validation_agreement"]["unit_verb"],
            "weighted": clone["weighted_agreement"],
            "majority_floor": clone["majority_class_agreement"]["unit_verb"],
            "parameters": clone["shapes"]["parameters"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=os.path.join(RESULTS, "identity_ceiling.json"))
    args = parser.parse_args()

    bands = registered_bands()
    with open(PREREG, encoding="utf-8") as handle:
        prereg_text = handle.read()
    for line in ("0.35", "0.70"):
        if line not in prereg_text:
            raise SystemExit("the registered gate no longer states the line %s this tool applies"
                             % line)
    fit_rows = load_rows(bands["fitting"])
    score_rows = load_rows(bands["scoring"])
    print("rows fit %d score %d" % (len(fit_rows), len(score_rows)))
    started = time.time()
    reading_one = score(TableOne.fit(fit_rows, key_one), score_rows)
    reading_two = score(TableTwo.fit(fit_rows, key_two), score_rows)
    floor = majority_floor(score_rows)
    repair = tape_repair(score_rows)
    report = {
        "schema_version": 1, "kind": "tape_identity_ceiling", "card": CARD,
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "source": "python tools/tape_identity_ceiling.py",
        "seconds": round(time.time() - started, 1),
        "bands": {name: sorted(seeds) for name, seeds in bands.items()},
        "rows": {"fit": len(fit_rows), "score": len(score_rows)},
        "majority_floor": floor,
        "reading_one_tape_and_step": reading_one,
        "reading_two_plus_local_tile": reading_two,
        "reading_three_trained_student": student_agreement(),
        "tape_versus_emitted": repair,
        "gates": {"P1_admissibility_line": 0.35, "P2_sufficiency_line": 0.70},
    }
    report["P1"] = "PASS" if (reading_one["agreement"] or 0) >= 0.35 else "FAIL"
    report["P2"] = "PASS" if (reading_two["agreement"] or 0) >= 0.70 else "FAIL"
    student = report["reading_three_trained_student"]
    if student.get("status") == "recorded":
        report["P2_student"] = ("PASS" if student["unit_verb"] >= 0.70 else "FAIL")
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    print(json.dumps({"floor": floor["agreement"],
                      "one": reading_one["agreement"], "two": reading_two["agreement"],
                      "tape_matches_emitted": repair["agreement"],
                      "P1": report["P1"], "P2": report["P2"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
