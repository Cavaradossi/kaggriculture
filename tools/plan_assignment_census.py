"""Census: which shop-pair route does our own package lose on?

Why: production `main.py` chooses its whole behaviour from ONE observation field - the first two
`town.unlocked_shops` entries index `SHOP_PLANS`, and the value selects a tape from actions.json. Both
seats read the same shared town, so in any one of our games the opponent faced the SAME shop pair we did.
That makes "plan 5 versus plan 0" a paired-by-construction comparison over public games, and it is the one
place in this package where a whole behaviour is switched rather than a threshold nudged.

Reads only. 0 engine games.
"""
import json
import pathlib
import statistics
import sys

# Read the routing table from the checked-out working tree, not from a hard-coded machine path.
REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
from main import SHOP_PLANS  # noqa: E402  the routing table production actually ships

paths = [line.strip() for line in open(sys.argv[1], encoding="utf-8") if line.strip()]
rows = {row["episode_number"]: row for row in
        json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))["rows"]}

groups = {}
missing = []
for path in paths:
    episode_number = "".join(ch for ch in pathlib.Path(path).name if ch.isdigit())
    row = rows.get(episode_number)
    if row is None:
        missing.append(path)
        continue
    episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    shops = None
    for step in episode["steps"]:
        town = (step[0].get("observation") or {}).get("town") or {}
        unlocked = town.get("unlocked_shops") or []
        if len(unlocked) >= 2:
            shops = tuple(unlocked[:2])
            break
    plan = 0 if shops is None else SHOP_PLANS.get(shops, 0)
    groups.setdefault(plan, []).append({"shops": shops, "gap": row["gap_ours_minus_theirs"],
                                        "outcome": row["recorded_outcome"],
                                        "submission": row["submission_id"],
                                        "episode": episode_number})
    print("  %-12s plan %2d shops %s gap %9.1f %s"
          % (episode_number, plan, "/".join(shops or ["<none>"]), groups[plan][-1]["gap"],
             groups[plan][-1]["outcome"]), flush=True)

print()
print("%-5s %4s %5s %6s %10s %10s   %s" % ("plan", "n", "win", "draw", "mean gap", "median gap", "shop pairs"))
for plan in sorted(groups):
    rows_in = groups[plan]
    gaps = [row["gap"] for row in rows_in]
    wins = sum(1 for gap in gaps if gap > 0)
    draws = sum(1 for gap in gaps if gap == 0)
    pairs = {}
    for row in rows_in:
        key = "/".join(row["shops"] or ["<none>"])
        pairs[key] = pairs.get(key, 0) + 1
    print("%-5s %4d %5d %6d %10.1f %10.1f   %s"
          % (plan, len(rows_in), wins, draws, statistics.fmean(gaps), statistics.median(gaps),
             json.dumps(pairs, ensure_ascii=False)))
print("games without a divergence row:", len(missing))
print("submissions seen:", json.dumps(sorted({row["submission"] for rows_in in groups.values()
                                              for row in rows_in})))
out = pathlib.Path(sys.argv[3])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"kind": "plan-assignment-census", "groups": groups,
                           "games_without_divergence_row": missing},
                          indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print("wrote", out)
