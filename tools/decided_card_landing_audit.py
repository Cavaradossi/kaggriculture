"""List decided research cards whose evidence never landed on the integration branch.

Why this exists: two separate rounds wrote "this card has no trace" about a card that was committed in
full on an unmerged branch, and the second time the claim was copied into the current-state index and
nearly bought a duplicate run. A grep over the working tree or over merged refs cannot see a branch,
so this walks every ref, reads each preregistration the registry format actually carries, and reports
the decision state against what the integration branch holds.

Three states are distinguished, because they fail differently:
  decided_missing   - the card is decided and the integration branch holds neither the registration
                      nor its results directory. Someone reading the index will think the work vanished.
  decided_partial   - the registration or the results are on the integration branch but not both, so a
                      claim of completion sits next to absent evidence.
  decided_landed    - both halves are present.

Reads only: every git call is a query, nothing is written except the optional --out artifact.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PREREG_DIR = "src/agent/experiments/prereg"
RESULTS_DIR = "src/agent/experiments/results"
DECIDED_PREFIXES = ("DECIDED", "CLOSED", "REJECTED", "STOP_AND_REPORT")
STATES = ("decided_landed", "decided_missing", "decided_registration_without_evidence",
        "decided_evidence_without_registration")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def refs(repo, include):
    listed = git(repo, "for-each-ref", "--format=%(refname)").split()
    wanted = []
    for ref in listed:
        if ref.startswith("refs/heads/") or ref.startswith("refs/remotes/"):
            if include == "origin" and not ref.startswith("refs/remotes/origin/"):
                continue
            wanted.append(ref)
    return wanted


class BlobReader:
    """One `git cat-file --batch` process for the whole audit.

    This started as one `git show` per file per ref, which on this repository is several thousand process
    spawns and dies on Windows with "the paging file is too small" before it finishes. The tree listings
    are cached per commit and the blobs are keyed by object id, so a shared history is read once.
    """

    def __init__(self, repo):
        self.proc = subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.cache = {}

    def blob(self, oid):
        if oid not in self.cache:
            self.proc.stdin.write((oid + "\n").encode("ascii"))
            self.proc.stdin.flush()
            header = self.proc.stdout.readline().decode("ascii", "replace").strip()
            if not header or header.endswith("MISSING"):
                self.cache[oid] = ""
            else:
                size = int(header.split()[-1])
                self.cache[oid] = self.proc.stdout.read(size + 1)[:-1].decode("utf-8", "replace")
        return self.cache[oid]

    def close(self):
        try:
            self.proc.stdin.close()
        finally:
            self.proc.terminate()


def tree_lines(repo, ref):
    return git(repo, "ls-tree", "-r", "--format=%(objectname) %(path)", ref).splitlines()


def read_cards(reader, lines):
    """Every card visible at a tree listing: its registration, its decision, or both.

    A decision can sit in either place - newer cards write `status` into the preregistration, older ones
    only write `decision` into results/<topic>/decision.json - so both are read and merged. Reading only
    the registration is how this tool first reported two cards for a repository with dozens decided.
    """
    cards = {}
    for line in lines:
        oid, _, path = line.partition(" ")
        if not path.endswith(".json"):
            continue
        in_prereg = path.startswith(PREREG_DIR + "/")
        is_decision = path.startswith(RESULTS_DIR + "/") and path.endswith("/decision.json")
        if not in_prereg and not is_decision:
            continue
        try:
            payload = json.loads(reader.blob(oid))
        except json.JSONDecodeError:
            continue
        if not isinstance(payload, dict):
            continue
        if in_prereg:
            # Any document in the registration directory that names a card counts, because only the
            # newer cards carry kind=research_card_preregistration. seed_registry.json and friends are
            # skipped by having no card_id.
            if "card_id" not in payload:
                continue
            card_id = payload["card_id"]
            topic = Path(path).stem
            status = str(payload.get("status") or "")
        else:
            card_id = payload.get("card") or payload.get("card_id")
            if not card_id:
                continue
            topic = Path(path).parents[0].name
            status = str(payload.get("decision") or payload.get("status") or "")
        entry = cards.setdefault(card_id, {"card_id": card_id, "prereg": "", "results": "",
                                          "statuses": set(), "branch": ""})
        if in_prereg and not entry["prereg"]:
            entry["prereg"] = path
        # The directory a decision was actually found in wins over the registration filename: one card
        # registers as slot_increment_promotion_panel and writes results/slot_increm_promotion_panel,
        # and trusting the filename reports a present card as missing.
        if topic and (is_decision or not entry["results"]):
            entry["results"] = "%s/%s" % (RESULTS_DIR, topic)
        if status:
            entry["statuses"].add(status)
        entry["branch"] = entry["branch"] or str(payload.get("branch") or "")
    for entry in cards.values():
        entry["status"] = "|".join(sorted(entry["statuses"]))
        entry["decided"] = any(s.startswith(DECIDED_PREFIXES) for s in entry["statuses"])
    return cards


def audit(repo, integration="origin/main", include="all"):
    reader = BlobReader(repo)
    try:
        integration_lines = tree_lines(repo, integration)
        paths = [line.split(" ", 1)[1] for line in integration_lines if " " in line]
        landed_prereg = {path for path in paths if path.startswith(PREREG_DIR + "/")}
        landed_results = {path for path in paths if path.startswith(RESULTS_DIR + "/")}
        seen = {}
        for ref in refs(repo, include):
            for card_id, card in read_cards(reader, tree_lines(repo, ref)).items():
                entry = seen.setdefault(card_id, {"card_id": card_id, "prereg": "", "results": "",
                                                  "statuses": set(), "refs": []})
                entry["statuses"] |= card["statuses"]
                entry["prereg"] = entry["prereg"] or card["prereg"]
                entry["results"] = entry["results"] or card["results"]
                entry["refs"].append(ref)
    finally:
        reader.close()
    report = []
    for card_id, entry in sorted(seen.items()):
        statuses = entry.pop("statuses")
        if not any(s.startswith(DECIDED_PREFIXES) for s in statuses):
            continue
        prereg_landed = bool(entry["prereg"]) and entry["prereg"] in landed_prereg
        results_landed = any(p.startswith(entry["results"] + "/") for p in landed_results)
        state = ("decided_landed" if prereg_landed and results_landed else
                 "decided_missing" if not prereg_landed and not results_landed else
                 "decided_registration_without_evidence" if prereg_landed else
                 "decided_evidence_without_registration")
        report.append({"card_id": card_id, "status": "|".join(sorted(statuses)), "state": state,
                       "prereg_landed": prereg_landed, "results_landed": results_landed,
                       "prereg": entry["prereg"], "results": entry["results"],
                       "carrying_branches": sorted(set(entry["refs"]))[:6],
                       "ref_count": len(set(entry["refs"]))})
    # Every state key is always present: a consumer that reads counts["decided_missing"] should get 0
    # when the number is zero, not a KeyError that looks like a crash.
    counts = {state: sum(1 for row in report if row["state"] == state) for state in STATES}
    return {"integration": integration, "decided_cards": len(report), "counts": counts, "cards": report}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", default=str(ROOT))
    parser.add_argument("--integration", default="origin/main")
    parser.add_argument("--include", choices=["all", "origin"], default="all",
                        help="all scans local branches too, which is where lost cards usually sit")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    report = audit(args.repo, args.integration, args.include)
    for row in report["cards"]:
        if row["state"] != "decided_landed":
            print("%-16s %-46s %s" % (row["state"], row["card_id"],
                                      ",".join(b.split("/")[-1] for b in row["carrying_branches"])))
    print(json.dumps(report["counts"]))
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
