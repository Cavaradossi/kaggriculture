"""Census: which shop-pair route does our own package lose on?

Why: the repository root `main.py` chooses its whole behaviour from ONE observation field - the first two
`town.unlocked_shops` entries index `SHOP_PLANS`, and the value selects a tape from actions.json. Both
seats read the same shared town, so in any one of our games the opponent faced the SAME shop pair we did.
That makes "plan 5 versus plan 0" a paired-by-construction comparison over public games, and it is the one
place in THAT entry where a whole behaviour is switched rather than a threshold nudged.

The guard this tool needed: an earlier version imported `SHOP_PLANS` from the repository root and reported
the result as a fact about the packages we uploaded. The uploaded v9-3 byte has no such table - it exposes
`ig_agent` with 41 inline tapes - so those readings were retracted in `docs/RESEARCH.md` 4.51. `--entry`
now names whose table is being read, the table is parsed as text instead of imported (importing an entry
runs it), and an entry that declares no table is refused by name.

Reads only. 0 engine games.
"""
import argparse
import ast
import hashlib
import json
import pathlib
import statistics
import sys
from datetime import datetime, timezone

REPO = pathlib.Path(__file__).resolve().parents[1]


def routing_table(entry):
    """The `SHOP_PLANS` literal declared by THIS file, read as text - never imported."""
    tree = ast.parse(pathlib.Path(entry).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(target, "id", None) == "SHOP_PLANS"
                                                for target in node.targets):
            return ast.literal_eval(node.value)
    raise SystemExit("%s declares no SHOP_PLANS, so no plan can be assigned from it: these games were "
                     "played by an entry whose behaviour is not in any table this tool can read"
                     % pathlib.Path(entry).name)


def shops_of(episode, seat=0):
    """The first town shop pair this seat could see, which is the whole routing input."""
    for step in episode["steps"]:
        town = (step[seat].get("observation") or {}).get("town") or {}
        unlocked = town.get("unlocked_shops") or []
        if len(unlocked) >= 2:
            return tuple(unlocked[:2])
    return None


def census(paths, rows_by_episode, plans, default_plan=0):
    """Assign each recorded game the plan its own entry table selects, and carry its coin gap."""
    groups = {}
    missing = []
    for path in paths:
        episode_number = "".join(ch for ch in pathlib.Path(path).name if ch.isdigit())
        row = rows_by_episode.get(episode_number)
        if row is None:
            missing.append(path)
            continue
        shops = shops_of(json.loads(pathlib.Path(path).read_text(encoding="utf-8")))
        plan = default_plan if shops is None else plans.get(shops, default_plan)
        groups.setdefault(plan, []).append({"shops": shops, "gap": row["gap_ours_minus_theirs"],
                                            "outcome": row["recorded_outcome"],
                                            "submission": row["submission_id"],
                                            "episode": episode_number})
        print("  %-12s plan %2d shops %s gap %9.1f %s"
              % (episode_number, plan, "/".join(shops or ["<none>"]), groups[plan][-1]["gap"],
                 groups[plan][-1]["outcome"]), flush=True)
    return groups, missing


def report(groups, missing):
    print()
    print("%-5s %4s %5s %6s %10s %10s   %s" % ("plan", "n", "win", "draw", "mean gap", "median gap",
                                               "shop pairs"))
    for plan in sorted(groups):
        members = groups[plan]
        gaps = [row["gap"] for row in members]
        pairs = {}
        for row in members:
            key = "/".join(row["shops"] or ["<none>"])
            pairs[key] = pairs.get(key, 0) + 1
        print("%-5s %4d %5d %6d %10.1f %10.1f   %s"
              % (plan, len(members), sum(1 for gap in gaps if gap > 0),
                 sum(1 for gap in gaps if gap == 0), statistics.fmean(gaps), statistics.median(gaps),
                 json.dumps(pairs, ensure_ascii=False)))
    print("games without a divergence row:", len(missing))
    print("submissions seen:", json.dumps(sorted({row["submission"] for members in groups.values()
                                                  for row in members})))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episode-list", required=True)
    parser.add_argument("--divergence", required=True,
                        help="divergence artifact carrying gap/outcome/submission per episode")
    parser.add_argument("--out", required=True)
    parser.add_argument("--entry", default=str(REPO / "main.py"),
                        help="whose routing table to read; the file must declare SHOP_PLANS")
    args = parser.parse_args(argv)

    plans = routing_table(args.entry)
    raw_entry = pathlib.Path(args.entry).read_bytes()
    paths = [line.strip() for line in open(args.episode_list, encoding="utf-8") if line.strip()]
    rows = {row["episode_number"]: row for row in
            json.loads(pathlib.Path(args.divergence).read_text(encoding="utf-8"))["rows"]}
    groups, missing = census(paths, rows, plans)
    report(groups, missing)
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"kind": "plan-assignment-census",
                               "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "source": "%s %s" % (pathlib.Path(__file__).name, " ".join(
                                   argv if argv is not None else sys.argv[1:])),
                               "entry": str(args.entry),
                               "entry_sha256": hashlib.sha256(raw_entry).hexdigest()[:12],
                               "groups": groups, "games_without_divergence_row": missing},
                              indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", out)
    return 0


if __name__ == "__main__":
    main()
