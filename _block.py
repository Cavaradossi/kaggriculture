def coverage_flags(health, minimum_share=0.10):
    """Nodes measured against too small a share of the panel to hold a comparable rank.

    Bradley-Terry charges nothing for an opponent that was never played, so a node measured on
    43 of 117 rivals can outrank one measured on 117 for no reason other than the field it
    happened to meet. Measured 2026-09-25: the reported first place faced 43 nodes at median
    opponent skill 1.24, while the full-coverage hubs sit at 1.00.
    """
    possible = max(health["nodes"] - 1, 1)
    bar = minimum_share * possible
    return [{"node": node, "opponents": d, "possible": possible}
            for node, d in sorted(health["degree"].items(), key=lambda kv: kv[1]) if d < bar]


def _margins_by_pair(rows, ids=None):
    """{(hash_a, hash_b) sorted: [margin of a over b per game]} over clean rows only."""
    resolve = ids.get if ids else (lambda name: name)
    per = collections.defaultdict(list)
    for r in rows:
        a, b = resolve(r.get("left")), resolve(r.get("right"))
        if not a or not b or a == b or r.get("error") or "cash" not in r or r.get("bad"):
            continue
        left_is_first = a < b
        key = (a, b) if left_is_first else (b, a)
        seat = int(r["seat"])
        mine = r["cash"][seat] if resolve(r["left"]) == key[0] else r["cash"][1 - seat]
        theirs = r["cash"][1 - seat] if resolve(r["left"]) == key[0] else r["cash"][seat]
        per[key].append(mine - theirs)
    return per


def _clusters_by_pair(rows, ids=None):
    """{(a, b) sorted: {seed: mean margin of a over b}}; a cluster pools the mirrored seats."""
    resolve = ids.get if ids else (lambda name: name)
    grouped = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows:
        a, b = resolve(r.get("left")), resolve(r.get("right"))
        if not a or not b or a == b or r.get("error") or "cash" not in r or r.get("bad"):
            continue
        key = (a, b) if a < b else (b, a)
        seat = int(r["seat"])
        mine = r["cash"][seat] if resolve(r["left"]) == key[0] else r["cash"][1 - seat]
        theirs = r["cash"][1 - seat] if resolve(r["left"]) == key[0] else r["cash"][seat]
        grouped[key][r["seed"]].append(mine - theirs)
    return {key: {seed: statistics.fmean(v) for seed, v in seeds.items()}
            for key, seeds in grouped.items()}


def behaviour_classes(rows, ids, minimum_games=4):
    """Groups of nodes that never score differently: one behaviour under several hashes.

    The content hash is the right identity for a file, but the panel is a claim about strategies
    and two files can play identically. Measured 2026-09-25 on the live cache: 19 pairs tie at
    exactly zero cash over at least four clusters, and against their common third parties 18 of
    19 agree about who wins at 99% or better. The board's reported second and third places are one
    such pair -- 38 shared rivals, 100% sign agreement, median gap 0 coins -- so the reported first
    place's two "losses to two different rivals" are one loss counted twice, and the duplicate also
    takes a second share of the fit's weight.

    The tie is the entry criterion, not the proof: exact-value agreement across third parties is
    only 18-53%, because the last digits move with seat-side bookkeeping. Every class is therefore
    graded afterwards by `behaviour_class_fidelity`, and a class that fails the grade is reported
    as disputed rather than merged quietly.
    """
    per = _margins_by_pair(rows, ids)
    parent = {}

    def find(node):
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    for (a, b), margins in per.items():
        if len(margins) >= minimum_games and all(m == 0 for m in margins):
            root_a, root_b = find(a), find(b)
            if root_a != root_b:
                parent[max(root_a, root_b)] = min(root_a, root_b)
    groups = collections.defaultdict(list)
    for node in parent:
        groups[find(node)].append(node)
    return sorted([sorted(v) for v in groups.values() if len(v) > 1])


def behaviour_class_fidelity(rows, ids, classes, floor_coins=500):
    """Grade each proposed merge against the rivals its members both met.

    Two members of a class are the same behaviour if, for every common third party, they beat or
    lose to it the same way within the panel's own resolution floor. A class that fails is still
    reported -- but as `certified: false`, so a reader of the collapsed board knows the merge was
    contested.
    """
    clusters = _clusters_by_pair(rows, ids)

    def margin(x, y):
        key = (x, y) if x < y else (y, x)
        seeds = clusters.get(key)
        if not seeds:
            return None
        mean = statistics.fmean(seeds.values())
        return mean if key[0] == x else -mean

    out = []
    for group in classes:
        tested = agree = exact = 0
        gaps = []
        worst = None
        for one, two in itertools.combinations(group, 2):
            for other in sorted({n for key in clusters for n in key} - set(group)):
                first, second = margin(one, other), margin(two, other)
                if first is None or second is None:
                    continue
                tested += 1
                agree += (first > 0) == (second > 0)
                exact += abs(first - second) <= 0.5
                gap = abs(first - second)
                gaps.append(gap)
                if worst is None or gap > worst[0]:
                    worst = (gap, other, first, second)
        rate = round(agree / tested, 4) if tested else None
        out.append({
            "class": group, "member_count": len(group),
            "third_party_comparisons": tested,
            "third_party_sign_agreement": rate,
            "exact_value_agreement": round(exact / tested, 4) if tested else None,
            "median_gap_coins": round(statistics.median(gaps)) if gaps else None,
            "worst_gap": ({"vs": worst[1], "one": round(worst[2]), "other": round(worst[3]),
                           "gap": round(worst[0])} if worst else None),
            "certified": bool(tested and rate is not None and rate >= 0.95),
        })
    return out


def resolution_floor(rows, seen_band, buckets=(100, 250, 500, 1000, 2000, 5000, 10000),
                     target=0.95):
    """The smallest margin this panel can see, measured rather than assumed.

    `seen_band` splits the rows into two mutually independent halves, which is a split-half test
    that costs no games: for every pair with clusters in both halves, compare the sign of each
    half's mean margin. Measured 2026-09-25 on the campaign band against the tool's historical
    band, 827 pairs: agreement is 100% at and above 500 coins (753 pairs), 53% in 250-500 and 62%
    below 250. Below the floor the panel does not know who is stronger, whatever estimator is
    fitted on top of it.

    A half whose clusters cancel to exactly zero is skipped: the mirrored seats of one seed are
    very often the same game with the roles swapped, and a zero says nothing about which side is
    stronger.
    """
    clusters = _clusters_by_pair(rows)
    observations, flipping = [], []
    for key, seeds in clusters.items():
        first = [m for s, m in seeds.items() if s not in seen_band]
        second = [m for s, m in seeds.items() if s in seen_band]
        if not first or not second:
            continue
        mean_first, mean_second = statistics.fmean(first), statistics.fmean(second)
        if mean_first == 0 or mean_second == 0:
            continue
        observations.append((abs(statistics.fmean(list(seeds.values()))),
                             (mean_first > 0) == (mean_second > 0), key))
        if mean_first > 0 != mean_second > 0:
            flipping.append("/".join(key))
    floor = agreement = None
    for candidate in buckets:
        sel = [o for o in observations if o[0] >= candidate]
        if not sel:
            continue
        rate = sum(1 for o in sel if o[1]) / len(sel)
        if rate >= target:
            floor, agreement = candidate, round(rate, 4)
            break
    return {"pairs_tested": len(observations), "flipping_pairs": sorted(flipping),
            "floor_coins": floor, "agreement_at_floor": agreement,
            "flipped_share": round(len(flipping) / len(observations), 4) if observations else None}


def select_seed_band(spec):
    """Names the seeds a report may read. Refusing to guess is the whole point."""
    if not spec:
        raise SystemExit(
            "a seed band must be named (--report-seeds START-END). The cache holds a consumed "
            "campaign band and the tool's historical band; pooling them describes no single seed "
            "count and cannot be read as an unseen check. Band ledger: "
            "src/agent/experiments/prereg/seed_registry.json.")
    allowed = set()
    for part in spec.split(","):
        if "-" in part:
            low, high = (int(x) for x in part.split("-"))
            allowed |= set(range(low, high + 1))
        else:
            allowed.add(int(part))
    return allowed

