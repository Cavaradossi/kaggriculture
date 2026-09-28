"""Strength ladder over the reproduced agents.

Nodes are keyed by content hash, never by name: the same bytes can appear under an anchor
name and under a staged payload name, and name-keying ranked one agent twice.

Stage a: every representative plays the configured anchors over mirrored seats.
Stage b: a selected tier plays each other, both seats.
The pair list is the evidence. Bradley-Terry is fitted only as a summary and is labelled
`NOT_A_RANKING` whenever the compared graph is too sparse to identify a fit -- a star-shaped
panel has no defined order among its leaves.

On de-duplication: the `oss-behaviour-dedupe-2026-09-21.json` input is stale (it covers 26
names against 78 staged methods), so stage a currently runs the raw representative list
rather than a freshly de-duplicated one. Read the node set as "everything staged", not as
"one node per behaviour".
"""
from __future__ import annotations

import argparse
import collections
import concurrent.futures as cf
import contextlib
import io
import itertools
import json
import math
import os
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

# Must be set before any worker process starts: these payloads iterate sets and dicts, so a
# per-process hash seed makes the same seed produce different games. Without it the pool
# children disagree with each other and a few packages fail *intermittently* rather than
# always, which reads as "the package is broken" instead of "the harness is non-deterministic".
# ProcessPoolExecutor children re-exec python and inherit this variable.
os.environ["PYTHONHASHSEED"] = "0"

# The game cache and the staged payloads are machine-local evidence and live in whatever tree
# ran the ladder, while this file may be checked out in several worktrees at once. Naming the
# data root keeps a worktree from reporting an empty panel as "no games were played".
ROOT = Path(os.environ.get("KAG_OSS_LADDER_ROOT") or Path(__file__).resolve().parents[1])
BASE = ROOT / ".research/oss_reproduce_20260921"
PAYLOADS = BASE / "payloads"
CACHE = BASE / "ladder"
DEDUPE = ROOT / "replay_catalog/references/oss-behaviour-dedupe-2026-09-21.json"
SEEDS = list(range(1650400, 1650416))

# --------------------------------------------------------------------------------------------
# Staging fast path. A payload is registered simply by copying its main.py into
# PAYLOADS/<sha256[:12]>.py. Because the payload half of a cache key is already that content
# hash, a newly staged payload whose bytes were measured before costs zero games, and only
# genuinely new content is played.
#
# The anchor half used to be a bare name, so editing an anchor file in place would keep
# reusing games played against the old bytes. Anchors now carry their content hash in the
# key as well. The bare name is still accepted, but only while the anchor still hashes to the
# value recorded in `legacy_anchor_baseline`, which is what the pre-existing cache was built
# against. Anything else misses the cache and is re-measured; old entries are never deleted.
CONFIG_PATH = ROOT / ".workbuddy/ladder_config.json"
_DEFAULT_ANCHORS = {"pipe16": ".research/community_chassis_20260921/pipe16/main.py",
                    "v53": ".research/currentgen_matrix_pack/v53_main.py"}


def _sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_config():
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8")) if CONFIG_PATH.exists() else {}
    merged = dict(_DEFAULT_ANCHORS)
    merged.update(cfg.get("anchors", {}))
    anchors = {}
    for name, rel in merged.items():
        p = Path(rel)
        anchors[name] = p if p.is_absolute() else ROOT / p
    retired = set(cfg.get("retired", []))
    baseline = dict(cfg.get("legacy_anchor_baseline", {}))
    # Names in `excluded` are dropped from the report entirely: they are not agents, so their
    # games are not measurements. Measured 2026-09-24: `a1b420143cf7` is a 9 KB stub whose every
    # game ends at cash 84, which handed 19 opponents a free 2-cluster win each and produced the
    # single largest margin in the panel (+183k). Exclusion is a named, reviewable list rather
    # than a heuristic on file size, because the heuristic is what let it in.
    excluded = dict(cfg.get("excluded", {}))
    return ({n: p for n, p in anchors.items() if n not in retired}, baseline, retired, anchors,
            excluded)


ANCHORS, ANCHOR_BASELINE, RETIRED_ANCHORS, ALL_ANCHORS, EXCLUDED_NODES = _load_config()



def payload_source(path):
    """The file that carries a staged method: the .py itself, or main.py inside a pack directory."""
    candidate = Path(path)
    if candidate.suffix == ".py" and candidate.exists():
        return candidate
    if candidate.is_dir() and (candidate / "main.py").exists():
        return candidate / "main.py"
    return None


def resolve(name):
    if name in ANCHORS:
        return str(ANCHORS[name])
    candidate = PAYLOADS / name
    return str(candidate if candidate.is_dir() else PAYLOADS / f"{name}.py")


def load(path, name):
    """Import a payload, reproducing Kaggle's submission-root import context for multi-file packs."""
    import importlib.util
    target = Path(path)
    if not target.is_absolute():
        target = ROOT / path
    added = None
    if target.is_dir():
        sys.path.insert(0, str(target))
        added = str(target)
        target = target / "main.py"
    spec = importlib.util.spec_from_file_location(name, str(target))
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
    finally:
        if added is not None and added in sys.path:
            sys.path.remove(added)
    return module

def kaggle_entry(path):
    """Return the callable Kaggle would run: the LAST one in the file, not the one named `agent`.

    Measured 2026-09-28 on the unheld-byte screen: `arsgorynich/order-book-v3` (`8045c8872406`) defines
    `agent` but its real entry is `orderbook_response_agent`, so `module.agent` played a different
    function than the uploaded package would have. The same positional rule is what `tools/package.py`
    checks for SUB-001 and what `kaggle_environments.agent.get_last_callable` implements.
    """
    from kaggle_environments.agent import get_last_callable

    target = Path(path)
    if target.is_dir():
        target = target / "main.py"
    raw = target.read_text(encoding="utf-8")
    entry = get_last_callable(raw, path=str(target))
    if entry is None:
        raise ValueError("no callable found in %s" % target)
    return entry


def cache_paths(left, right, seed, seat):
    """Cache filenames to try, most authoritative first, for one game.

    The anchor side carries the anchor's content hash, so a game is only reused while the
    anchor bytes are unchanged. The bare filename is returned last and only when the anchor
    still hashes to its recorded baseline, which is the condition under which the legacy
    cache entries were produced.
    """
    anchor = right if right in ANCHORS else (left if left in ANCHORS else None)
    plain = CACHE / f"{left}__{right}__{seed}__{seat}.json"
    if anchor is None:
        return [plain]
    sha = _sha256(ANCHORS[anchor])
    hashed = CACHE / f"{left}__{right}__{seed}__{seat}@{sha[:12]}.json"
    if ANCHOR_BASELINE.get(anchor) == sha:
        return [hashed, plain]
    return [hashed]


def one(job):
    left, right, seed, seat = job
    paths = cache_paths(left, right, seed, seat)
    for candidate in paths:
        if candidate.exists():
            return json.loads(candidate.read_text(encoding="utf-8"))
    key = paths[0]
    names = [f"L{seed}{seat}", f"R{seed}{seat}"]
    from kaggle_environments import make
    ran = {}
    try:
        agents = [None, None]
        agents[seat] = kaggle_entry(resolve(left))
        agents[1 - seat] = kaggle_entry(resolve(right))
        # Record which callable actually played, keyed by payload. Measured 2026-09-28: the ladder used to
        # take `module.agent` while Kaggle runs the last module-level callable, and for v53 those are two
        # different functions - a 513-cluster gate-passing edge turned out to measure code never uploaded.
        # A row without this field predates the fix and must not be mixed with one that has it.
        ran = {left: getattr(agents[seat], "__name__", "?"),
               right: getattr(agents[1 - seat], "__name__", "?")}
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            env = make("kaggriculture", configuration={"episodeSteps": 720, "seed": seed}, debug=False)
            env.run(agents)
        farms = env.steps[-1][0]["observation"]["farms"]
        bad = [t for t, st in enumerate(env.steps) for s in st
               if isinstance(s, dict) and s.get("status") not in (None, "ACTIVE", "DONE")]
        row = {"left": left, "right": right, "seed": seed, "seat": seat,
               "cash": [int(farms[0]["money"]), int(farms[1]["money"])], "bad": bad, "entry": ran}
    except Exception as exc:
        row = {"left": left, "right": right, "seed": seed, "seat": seat, "error": repr(exc)[:200]}
        if ran:
            row["entry"] = ran
    finally:
        for name in names:
            sys.modules.pop(name, None)
    # Persist failures as well: an error row that never reaches disk makes a pair look
    # like it was never played, which is how a whole tier ended up with no data.
    CACHE.mkdir(parents=True, exist_ok=True)
    if "cash" in row or row.get("error"):
        key.write_text(json.dumps(row), encoding="utf-8")
    return row


def cluster_margins(rows, left, right):
    """{seed: margin of `left` over `right`}, one entry per cluster, same seat rule as pair_stats.

    Card drivers used to re-implement this by hand and got it wrong twice on 2026-09-25: one copy
    dropped rows whose side name differed from the requested order, and one silently skipped a
    comparison whose control margin was missing, so 416 played games disappeared from a report and
    the run printed "no side effect found" when it had measured nothing. Callers that need a
    median over clusters should take it from this mapping rather than write the seat logic again.
    """
    clusters = {}
    for row in rows:
        if {row.get("left"), row.get("right")} != {left, right}:
            continue
        if row.get("bad") or row.get("error") or "cash" not in row:
            continue
        same_side = (row["seat"] == 0) == (row["left"] == left)
        cash = row["cash"]
        ours, theirs = (cash[0], cash[1]) if same_side else (cash[1], cash[0])
        clusters.setdefault(row["seed"], []).append(ours - theirs)
    return {seed: sum(values) / len(values) for seed, values in sorted(clusters.items())}


def pair_stats(rows, left, right, include_illegal=False):
    """Cluster by seed over mirrored seats; margin is always left minus right.

    Only rows belonging to this exact pair are counted. The earlier version computed
    `illegal` as `sum(1 for r in rows if r.get("bad"))`, i.e. over the whole cache rather
    than over the pair, so that figure was wrong before it was ever dropped from the report.

    A row with a bad status is counted as `illegal` and then *dropped* unless
    `include_illegal` is set. Measured 2026-09-24: one payload crashes part-way through 55
    games and its cash is frozen from that step to the end, so the final number measures the
    crash rather than the strategy, and letting it through hands its opponent a large win.
    Dropping it also means a pair whose every game crashed reports `games: 0` and is listed
    as dropped rather than silently contributing a fabricated margin.
    """
    clusters = {}
    illegal = errors = 0
    for r in rows:
        if {r.get("left"), r.get("right")} != {left, right}:
            continue
        if r.get("bad"):
            illegal += 1
            if not include_illegal:
                continue
        if r.get("error") or "cash" not in r:
            errors += 1
            continue
        cash = r["cash"]
        same_side = (r["seat"] == 0) == (r["left"] == left)
        ours, theirs = (cash[0], cash[1]) if same_side else (cash[1], cash[0])
        clusters.setdefault(r["seed"], []).append(ours - theirs)
    means = [sum(v) / len(v) for v in clusters.values()]
    wins = sum(1 for m in means if m > 0)
    return {"clusters": len(means), "seeds": sorted(clusters),
            "mean_margin": round(statistics.fmean(means)) if means else None,
            "positive": wins, "negative": sum(1 for m in means if m < 0),
            "ties": sum(1 for m in means if m == 0),
            "games": sum(len(v) for v in clusters.values()),
            # The two mirrored seats of one seed are very often the same game with the roles
            # swapped, so they are one measurement and not two. Measured 2026-09-25: 6,607 of
            # 7,488 seat-paired seed groups return an identical margin, which means `games`
            # overstates the sample by close to a factor of two.
            "independent_measurements": sum(len(set(v)) for v in clusters.values()),
            "illegal": illegal, "errors": errors}


def bradley_terry(pairs, prior=0.5):
    """MM fit; each pair is ((left, right), left_wins, right_wins).

    `prior` is a pseudo-win added to each side of every pair, and it is not optional in
    practice. Measured 2026-09-24 on the 12-batch panel: 30 of 113 players never lost, or never
    won, any of the clusters they played. A player with no losses has no finite maximum
    likelihood estimate -- the likelihood keeps rising as its skill goes to infinity -- so the
    unregularised fit returned a top skill of 106.5 against 1.35 for second place, and the
    ordering below the top was arbitrary. With the prior the whole table stays on one scale.

    Normalisation is by the geometric mean, not the arithmetic mean: the ratio of two skills is
    what the model means, so dividing by the arithmetic mean biases the scale whenever the
    spread is wide.
    """
    players = sorted({name for pair in pairs for name in pair[0]})
    skill = dict.fromkeys(players, 1.0)
    for _ in range(4000):
        won = dict.fromkeys(players, 0.0)
        denom = dict.fromkeys(players, 0.0)
        for (left, right), left_wins, right_wins in pairs:
            left_wins, right_wins = left_wins + prior, right_wins + prior
            total = left_wins + right_wins
            won[left] += left_wins
            won[right] += right_wins
            share = total / (skill[left] + skill[right])
            denom[left] += share
            denom[right] += share
        updated = {player: (skill[player] if not denom[player] else won[player] / denom[player])
                   for player in players}
        scale = math.exp(sum(math.log(value) for value in updated.values()) / len(updated))
        skill = {player: value / scale for player, value in updated.items()}
    return skill


def _read_jsonl(path):
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _slug_owner_map():
    """`<owner>__<slug>` directory names give the owner for a notebook slug."""
    out = {}
    base_dir = ROOT / ".research" / "open_source"
    if not base_dir.exists():
        return out
    for base in base_dir.iterdir():
        if not base.is_dir() or not base.name.startswith(("pulls_", "extracted_agents")):
            continue
        for d in base.iterdir():
            if d.is_dir() and "__" in d.name:
                owner, slug = d.name.split("__", 1)
                out.setdefault(slug, owner)
    return out


def _sha_to_ref():
    """sha256[:12] -> source ref, gathered from every manifest already on disk."""
    out = {}
    man = ROOT / ".workbuddy/_ingest_manifest.json"
    if man.exists():
        for ref, v in json.loads(man.read_text(encoding="utf-8")).get("sources", {}).items():
            if v.get("sha256"):
                out.setdefault(v["sha256"][:12], ref)
    cand = ROOT / ".workbuddy/_cand_map.json"
    if cand.exists():
        for e in json.loads(cand.read_text(encoding="utf-8")):
            if e.get("sha"):
                out.setdefault(e["sha"][:12], e["ref"])
    for row in _read_jsonl(ROOT / ".workbuddy/_ingest_ondisk.jsonl"):
        h = (row.get("sha256") or "")[:12]
        if h and row.get("ref"):
            out.setdefault(h, row["ref"])
    for row in _read_jsonl(ROOT / ".workbuddy/_pipe_family_reproduced.jsonl"):
        h = (row.get("repaired_sha256") or "")[:12]
        if h and row.get("ref"):
            out.setdefault(h, row["ref"])
    return out


def build_registry():
    """Canonical name for every staged method, keyed by content hash.

    Identity is the content hash; the canonical name is derived mechanically from whatever
    source label we can resolve, so it can always be regenerated. Working aliases such as
    "nb0" or a bare sha12 are display-only and must never be treated as identity, because
    the same package appears under several ref spellings and under a sha12 payload name.
    """
    census_path = ROOT / "replay_catalog/references/oss-reproduction-2026-09-21.json"
    census = json.loads(census_path.read_text(encoding="utf-8"))["payloads"] if census_path.exists() else []
    verdict, notebook_ref = {}, {}
    for p in census:
        h = p["payload_sha256_12"]
        verdict.setdefault(h, {})["census_09_21"] = p.get("reproduction")
        books = p.get("notebooks") or []
        if books:
            notebook_ref[h] = books[0]
    for r in _read_jsonl(ROOT / ".workbuddy/_ingest_ondisk.jsonl"):
        h = (r.get("sha256") or "")[:12]
        if h:
            entry = verdict.setdefault(h, {})
            entry["ingest_09_24"] = r.get("smoke_status")
            entry.setdefault("ref", r.get("ref"))
    for r in _read_jsonl(ROOT / ".workbuddy/_pipe_family_reproduced.jsonl"):
        h = (r.get("repaired_sha256") or "")[:12]
        if h:
            entry = verdict.setdefault(h, {})
            entry["pipe_repair"] = r.get("smoke_status")
            entry.setdefault("ref", r.get("ref"))

    owner_of, sha_ref = _slug_owner_map(), _sha_to_ref()
    registry = {}
    for p in staged_payloads():
        source = payload_source(p)
        if source is None:
            continue
        h = p.stem
        v = verdict.get(h, {})
        sha = _sha256(source)
        sha12 = sha[:12]
        if sha12 != h:
            v = verdict.get(sha12, v)  # a hand-named file: its name is not its hash
        ref = v.get("ref") or sha_ref.get(sha12) or sha_ref.get(h) or notebook_ref.get(sha12) or notebook_ref.get(h) or ""
        if "/" in ref:
            owner, slug = ref.split("/", 1)
        elif "__" in ref:
            # Most staged directories are named `owner__slug` rather than `owner/slug`, and the
            # registry used to leave every one of them at `unresolved/<owner>__<slug>`. Measured
            # 2026-09-25: 39 extracted packages had no manifest row at all, so the naming was the
            # only clue to who wrote them, and it was being discarded.
            owner, slug = ref.split("__", 1)
        else:
            slug = ref or sha12
            owner = owner_of.get(slug, "")
        runs = [x for x in (v.get("census_09_21"), v.get("ingest_09_24"), v.get("pipe_repair")) if x]
        registry[h] = {
            "canonical_name": f"{owner or 'unresolved'}/{slug}@{sha12}",
            "owner": owner or None, "package": slug, "sha256_12": sha12,
            "staged_name": h,
            # A staged name that is not its own content hash breaks the content-addressing
            # convention and previously made the same bytes rank twice.
            "name_matches_content": h == sha12,
            "path": str(source), "bytes": source.stat().st_size,
            "verified_720_steps": any(str(x).startswith("REPRODUCED_CLEAN") or x == "DONE"
                                      for x in runs),
            "verdicts": runs,
        }
    return registry


def node_identity(name, registry):
    """Identity of a ladder node: the content hash, never the name.

    A name is only a label. The same bytes can appear as an anchor name and as a staged
    payload name (measured: `.research/pipe18/pipe18_main.py` and the staged
    `payloads/pipe18_20260922.py` are byte-identical), and keying nodes by name put that one
    agent into the rating twice -- once ranking first and once ranking sixth. Collapsing by
    content hash is what makes "which method is strongest" a single reading.

    Retired anchors are hashed too, not just active ones. Measured 2026-09-24: `pipe16` was
    retired, so this function fell through to the literal name, and `pipe16` plus the staged
    `payloads/827ddf2997fa.py` -- byte-identical files -- came back as two separate players in
    the same report. Retirement should stop a name being *run*, not stop it being *identified*.

    Payload names that are not already a sha256 prefix (legacy hand-named files such as
    `pipe18_20260922.py`) are hashed from disk, because otherwise they never collapse.
    """
    anchor_path = ANCHORS.get(name) or ALL_ANCHORS.get(name)
    if anchor_path is not None and Path(anchor_path).exists():
        sha = _sha256(anchor_path)
        return sha[:12], f"{name}@{sha[:12]}"
    entry = registry.get(name)
    if entry:
        return entry["sha256_12"], entry["canonical_name"]
    plain = PAYLOADS / f"{name}.py"
    as_dir = PAYLOADS / name
    if plain.exists():
        sha = _sha256(plain)
        return sha[:12], f"{name}@{sha[:12]}"
    if as_dir.is_dir() and (as_dir / "main.py").exists():
        sha = _sha256(as_dir / "main.py")
        return sha[:12], f"{name}@{sha[:12]}"
    return name, name


def staged_payloads():
    """The payloads on disk, or a named failure.

    The staging directory is machine-local evidence, so a second checkout simply does not have it.
    Listing it anyway would read as "this panel contains no arrivals", which is how an empty result
    used to be mistaken for a finished one; and the `else []` form of that mistake is what a gate
    cannot be built on.
    """
    if not PAYLOADS.is_dir():
        raise FileNotFoundError(
            f"no staged payload directory at {PAYLOADS}. Stage one with "
            f"'cp <main.py> {PAYLOADS}/<sha256 of main.py, first 12>.py', or point "
            f"KAG_OSS_LADDER_ROOT at the checkout that already holds the ladder data.")
    return sorted(p for p in PAYLOADS.iterdir() if p.suffix == ".py" or p.is_dir())


def display_names(registry):
    """Preferred label per content hash: a registry canonical name beats a bare label."""
    out = {}
    for name in list(registry) + list(ANCHORS):
        sha, label = node_identity(name, registry)
        current = out.get(sha)
        if current is None or ("@" in label and "/" in label and "/" not in current):
            out[sha] = label
    for p in staged_payloads():
        sha, label = node_identity(p.stem, registry)
        out.setdefault(sha, label)
    return out


def graph_health(edges):
    """Density and degree spread. A star-shaped panel cannot support a rating fit."""
    nodes = sorted({n for e in edges for n in e})
    degree = {n: 0 for n in nodes}
    for a, b in edges:
        degree[a] += 1
        degree[b] += 1
    n = len(nodes)
    possible = n * (n - 1) / 2 if n > 1 else 0
    median = sorted(degree.values())[len(nodes) // 2] if nodes else 0
    return {"nodes": n, "edges": len(edges), "density": round(len(edges) / possible, 4) if possible else 0.0,
            "median_opponents": median, "min_opponents": min(degree.values()) if nodes else 0,
            "max_opponents": max(degree.values()) if nodes else 0,
            "degree": dict(sorted(degree.items(), key=lambda kv: -kv[1]))}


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
        if (mean_first > 0) != (mean_second > 0):
            flipping.append("/".join(key))
    # Agreement is graded inside each band, not over the tail above it. Over the live cache the
    # tail above 100 coins agrees 96% of the time while the 250-500 band alone agrees 53%, and it
    # is the second number that says whether a 300-coin gap ranks anybody. A band with fewer than
    # three observations certifies nothing in either direction, so it holds the floor above it.
    bounds = list(buckets)
    bands = []
    for low, high in zip(bounds, bounds[1:] + [None]):
        sel = [o for o in observations if o[0] >= low and (high is None or o[0] < high)]
        bands.append({"coins": low, "upper": high, "pairs": len(sel),
                      "agreement": round(sum(1 for o in sel if o[1]) / len(sel), 4) if sel else None})
    floor = agreement = None
    for index, band in enumerate(bands):
        above = [b for b in bands[index:] if b["pairs"]]
        if not above or any(b["pairs"] < 3 for b in above):
            continue
        if all(b["agreement"] >= target for b in above):
            tested = sum(b["pairs"] for b in above)
            floor = band["coins"]
            agreement = round(sum(b["agreement"] * b["pairs"] for b in above) / tested, 4)
            break
    return {"pairs_tested": len(observations), "flipping_pairs": sorted(flipping),
            "floor_coins": floor, "agreement_at_floor": agreement,
            "band_agreement": bands,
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

def cmd_registry(args):
    registry = build_registry()
    out = Path(args.out) if args.out else (
        ROOT / "replay_catalog/references" /
        f"oss-methods-registry-{datetime.now(timezone.utc):%Y-%m-%d}.json")
    out.write_text(json.dumps({
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/oss_ladder.py registry",
        "kind": "canonical method registry keyed by content hash",
        "naming_rule": "identity = content hash and never changes (for machines); the name used "
                       "in human and model-facing text is <owner>/<package>, with @<sha256[:12]> "
                       "appended only when a slug is ambiguous across contents; working aliases "
                       "such as nb13 or a bare sha12 are display-only",
        "methods": registry,
    }, indent=1, ensure_ascii=False), encoding="utf-8")
    verified = sum(1 for v in registry.values() if v["verified_720_steps"])
    print(f"methods: {len(registry)}  with a 720-step run: {verified}")
    print(f"written: {out}")


def cmd_allpairs(args):
    """Enqueue every missing pair among the selected methods, so the rating fits on a full graph.

    Selected names may be staged payloads (sha12 stems) or anchors; anything else is refused
    loudly. An earlier version filtered the request through the payload registry only, which
    silently dropped every anchor name and therefore never played a third of each batch's
    comparisons -- a smaller experiment than intended, with no error to notice.
    """
    registry = build_registry()
    known = set(registry) | set(ANCHORS)
    # A content hash may be requested instead of a name, as long as exactly one staged file or
    # one anchor hashes to it, and the substitution is printed. The panel identifies nodes by
    # content hash, but the cache is keyed by the staged name, and 65 of the 119 staged files are
    # named something other than their own hash (anchors are named too). An increment written in
    # hashes therefore has to resolve back to a name here. Ambiguity is refused, never guessed.
    by_hash = collections.defaultdict(list)
    for name, entry in registry.items():
        by_hash[entry["sha256_12"]].append(name)
    for name in list(ALL_ANCHORS):
        path = ANCHORS.get(name) or ALL_ANCHORS.get(name)
        if path is not None and Path(path).exists():
            by_hash[_sha256(path)[:12]].append(name)

    requested = (set(s.strip() for s in args.only.split(",") if s.strip())
                 if args.only else set(known))
    names = sorted(resolve_set(requested, known, by_hash))
    if len(names) != len(requested):
        raise SystemExit("resolved set is smaller than requested; refusing to proceed")
    right = set()
    if args.right:
        if not args.only:
            raise SystemExit("--right needs an explicit --only set; the whole staged pool is not a candidate list")
        requested_right = {s.strip() for s in args.right.split(",") if s.strip()}
        right = resolve_set(requested_right, known, by_hash)
        if len(right) != len(requested_right):
            raise SystemExit("right set collapsed during resolution; refusing to proceed")
    seeds = SEEDS[:args.seeds]
    seats = (0, 1) if args.seats == 2 else (args.seat,)
    if right:
        jobs = [(a, b, seed, seat) for a in names for b in sorted(right) if a != b
                for seed in seeds for seat in seats]
    else:
        jobs = [(a, b, seed, seat) for i, a in enumerate(names) for b in names[i + 1:]
                for seed in seeds for seat in seats]
    todo = [j for j in jobs if not any(c.exists() for c in cache_paths(*j))]
    per_pair = len(seeds) * len(seats)
    print(f"methods={len(names)} (requested {len(requested)}) seeds={len(seeds)} seats={list(seats)} "
          f"pairs={len(jobs) // per_pair} games={len(jobs)} need work={len(todo)}")
    if args.plan_only:
        return
    # A reused worker keeps every payload it has ever imported in its working set. Replaying the
    # ~1 MB shipped base on 2026-09-28 grew one worker to about 4.7 GB and paged the machine, and
    # max_workers does not help: the leak lives in the reused process, not in the process count.
    pool_kwargs = {"max_workers": args.workers}
    if sys.version_info >= (3, 11):
        pool_kwargs["max_tasks_per_child"] = 2
    with cf.ProcessPoolExecutor(**pool_kwargs) as pool:
        rows = list(pool.map(one, todo))
    print(json.dumps({"games": len(todo), "errors": sum(1 for r in rows if r.get("error")),
                      "illegal": sum(1 for r in rows if r.get("bad"))}))


def resolve_set(requested, known, by_hash):
    """Names the cache can be keyed by, refusing to guess at anything ambiguous."""
    wanted, unknown = set(), []
    for name in sorted(requested):
        if name in known:
            wanted.add(name)
        elif len(by_hash.get(name, [])) == 1:
            print(f"resolved content hash {name} -> staged name {by_hash[name][0]}")
            wanted.add(by_hash[name][0])
        elif len(by_hash.get(name, [])) > 1:
            # Same bytes staged under two labels. A registered anchor wins, because the anchor
            # name is the stable label and it already owns the earlier cache entries for those
            # bytes; anything else is genuinely ambiguous and is left to the operator.
            registered = [c for c in by_hash[name] if c in ALL_ANCHORS]
            if len(registered) == 1:
                print(f"resolved content hash {name} -> anchor {registered[0]} "
                      f"(also staged as {sorted(set(by_hash[name]) - {registered[0]})})")
                wanted.add(registered[0])
            else:
                unknown.append(f"{name} (ambiguous, staged as {sorted(by_hash[name])})")
        else:
            unknown.append(name)
    if unknown:
        raise SystemExit(f"refusing to run a silently smaller set; unknown method names: {unknown}")
    return wanted


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("a", "b", "report", "registry", "allpairs"))
    ap.add_argument("--only", default="", help="allpairs: comma list of sha12 to include")
    ap.add_argument("--right", default="",
                    help="allpairs: play the --only set against this comma list instead of a round "
                         "robin, so a candidate screen does not also buy every candidate-candidate pair")
    ap.add_argument("--plan-only", action="store_true", help="allpairs: report the job count, run nothing")
    ap.add_argument("--seats", type=int, default=2, choices=(1, 2))
    ap.add_argument("--seat", type=int, default=0, choices=(0, 1))
    ap.add_argument("--seed-band", default="",
                    help="START-END seed band to draw from. Defaults to the tool's historical "
                         "band, which was used for days before it was ever registered, so that "
                         "band cannot be claimed as an unseen verification band.")
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--tier", default="", help="comma list for stage b")
    ap.add_argument("--reps", default="", help="comma list of representatives to run (chunked launches)")
    ap.add_argument("--out", default="", help="report output path; defaults to a date-stamped reference file, "
                                              "so re-running never overwrites an earlier snapshot")
    ap.add_argument("--report-seeds", default="",
                    help="report: comma list of seeds or START-END ranges to read, e.g. "
                         "6408-6409. Default reads every band in the cache, which mixes the "
                         "campaign band with the tool's historical one and leaves pairs with "
                         "1 to 10 clusters.")
    ap.add_argument("--include-illegal", action="store_true",
                    help="report: count rows with a bad status as outcomes. Default drops them, "
                         "because a crashed agent's cash is frozen and measures the crash.")
    ap.add_argument("--drift-from", default="",
                    help="report: path to an earlier report. Records how far the players present "
                         "in both moved, which is how backward compatibility gets measured when an "
                         "increment is appended to the panel.")
    ap.add_argument("--allow-all-bands", action="store_true",
                    help="report: pool every band in the cache. Off by default because the cache "
                         "mixes the campaign band with the tool's historical one, and the mixed "
                         "view is an open-loop screen rather than promotion evidence.")
    args = ap.parse_args()
    if args.seed_band:
        lo, hi = (int(x) for x in args.seed_band.split("-"))
        global SEEDS
        SEEDS = list(range(lo, hi + 1))
    if args.stage == "registry":
        return cmd_registry(args)
    if args.stage == "allpairs":
        return cmd_allpairs(args)
    dedupe = json.loads(DEDUPE.read_text(encoding="utf-8"))
    same_play = dedupe["identical_play_groups"]
    all_payloads = sorted(p.stem for p in staged_payloads())
    collapsed = {member for group in same_play for member in group}
    representatives = []
    for group in same_play:
        representatives.append("pipe16" if "pipe16" in group or "main" in group else group[0])
    representatives += [p for p in all_payloads if p not in collapsed]
    representatives = sorted(set(representatives))
    if args.reps:
        wanted = set(args.reps.split(","))
        representatives = [r for r in representatives if r in wanted]
    print(f"representatives ({len(representatives)}): " + ",".join(representatives), flush=True)
    if args.seeds == 0:
        return
    seeds = SEEDS[:args.seeds]
    if args.stage == "a":
        jobs = [(rep, anchor, seed, seat) for rep in representatives if rep not in ANCHORS
                for anchor in ANCHORS for seed in seeds for seat in (0, 1)]
        with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows = list(pool.map(one, jobs))
        print(json.dumps({"games": len(jobs), "cached": sum(1 for r in rows if "cash" in r),
                          "errors": sum(1 for r in rows if r.get("error")),
                          "illegal": sum(1 for r in rows if r.get("bad"))}))
        return
    if args.stage == "b":
        tier = (args.tier.split(",") if args.tier else representatives[:10])
        jobs = [(a, b, seed, seat) for i, a in enumerate(tier) for b in tier[i + 1:]
                for seed in seeds for seat in (0, 1)]
        with cf.ProcessPoolExecutor(max_workers=args.workers) as pool:
            rows = list(pool.map(one, jobs))
        print(json.dumps({"games": len(jobs), "cached": sum(1 for r in rows if "cash" in r),
                          "errors": sum(1 for r in rows if r.get("error")),
                          "illegal": sum(1 for r in rows if r.get("bad"))}))
        return
    all_rows = [json.loads(p.read_text(encoding="utf-8")) for p in CACHE.glob("*.json")]
    registry = build_registry()

    # `--report-seeds` restricts which seeds are read. It exists because the cache holds two
    # bands: the campaign band 6408-6409 and the tool's historical 1650400-1650415. Measured
    # 2026-09-24: 61% of the usable rows are the historical band, and pairs therefore carry
    # between 1 and 10 clusters depending on which earlier campaign happened to touch them. A
    # report that silently pools the two cannot be described by any single seed count.
    allowed = None
    if args.report_seeds:
        allowed = set()
        for part in args.report_seeds.split(","):
            if "-" in part:
                low, high = (int(x) for x in part.split("-"))
                allowed |= set(range(low, high + 1))
            else:
                allowed.add(int(part))
    elif not args.allow_all_bands:
        # Pooling every band mixes the campaign band with the tool's historical one, which the
        # tool itself records as unusable as a held-out check. Measured 2026-09-25: 61% of the
        # usable rows in this cache were the historical band, and pairs carried between 1 and 10
        # clusters. Making the choice explicit is the point; `--allow-all-bands` is the escape.
        raise SystemExit(
            "report: choose the evidence explicitly -- `--report-seeds START-END` for one band, "
            "or `--allow-all-bands` to pool every band in the cache (mixing them means the panel "
            "is an open-loop screen, not promotion evidence)")

    # Provenance, counted before any filtering, so a reader can see what the file did not use.
    seeds_present = collections.Counter()
    error_rows = illegal_rows = 0
    for record in all_rows:
        if record.get("error"):
            error_rows += 1
        if record.get("bad"):
            illegal_rows += 1
        if allowed is None or record.get("seed") in allowed:
            seeds_present[record.get("seed")] += 1

    # Collapse every name onto its content hash before anything is counted. Keying nodes by
    # name put one byte-identical agent into the rating twice (measured: anchor `pipe18` and
    # staged payload `pipe18_20260922` are the same file), so "which method is strongest" had
    # no single answer.
    excluded = set(EXCLUDED_NODES)
    mapped = []
    for row in all_rows:
        a, b = row.get("left"), row.get("right")
        if not a or not b:
            continue
        if allowed is not None and row.get("seed") not in allowed:
            continue
        ia = node_identity(a, registry)[0]
        ib = node_identity(b, registry)[0]
        if ia == ib or ia in excluded or ib in excluded:
            continue
        mapped.append({**row, "left": ia, "right": ib})

    # Behaviour identity, measured on the games rather than assumed from file hashes. A mutual tie
    # is only the entry criterion: each proposed merge is graded against the rivals its members both
    # met, and an uncertified class is left alone. Measured 2026-09-25 on the full cache: 19 pairs
    # tie at exactly zero over four or more clusters, and 18 of them agree on the sign against at
    # least 99% of their common third parties.
    identity_map = {name: name for row in mapped for name in (row["left"], row["right"])}
    classes = behaviour_classes(mapped, identity_map)
    floor = resolution_floor(mapped, set(SEEDS))
    threshold = floor["floor_coins"]
    fidelity = behaviour_class_fidelity(mapped, identity_map, classes, floor_coins=threshold or 0)
    merge = {member: group[0] for group in classes for member in group
             if next((f for f in fidelity if f["class"] == group), {}).get("certified")}
    if merge:
        kept = []
        for row in mapped:
            left = merge.get(row["left"], row["left"])
            right = merge.get(row["right"], row["right"])
            if left != right:
                kept.append({**row, "left": left, "right": right})
        mapped = kept

    rows_by_pair = collections.defaultdict(list)
    for row in mapped:
        # Skip rows that produced no outcome, and rows whose agent froze mid-episode, so these
        # statistics describe the same evidence the default margins do.
        if "cash" not in row or row.get("error") or row.get("bad"):
            continue
        rows_by_pair[frozenset((row["left"], row["right"]))].append(row)

    # A mutual-tie pair is one where both agents finish every game with the same cash. Measured
    # 2026-09-25: 40 such pairs covering 43 nodes, so their edges contribute games but no decisive
    # cluster. It is NOT evidence of behavioural identity: against 37 common third parties the two
    # members of the largest such pair produced an exactly identical margin only 75.7% of the time
    # and diverged by up to 49,392 coins, so their evidence must never be merged or one of them
    # dropped. The honest reading is "this edge ranks nobody", not "these are the same agent".
    mutual_tie = sorted(key for key, records in rows_by_pair.items()
                        if len(records) >= 4 and all(r["cash"][0] == r["cash"][1] for r in records))

    # The two seats are near mirrors, so a pair's four games are close to two measurements.
    # Measured 2026-09-25: 6,564 of 7,432 (pair, seed) groups have an identical margin in both
    # seats, so `games` overstates the independent evidence by roughly 2x.
    mirrored = seated_groups = 0
    for records in rows_by_pair.values():
        by_seed = collections.defaultdict(dict)
        for row in records:
            leftmost = sorted((row["left"], row["right"]))[0]
            margin = row["cash"][row["seat"]] - row["cash"][1 - row["seat"]]
            by_seed[row["seed"]][row["seat"]] = margin if row["left"] == leftmost else -margin
        for seats in by_seed.values():
            if 0 in seats and 1 in seats:
                seated_groups += 1
                if abs(seats[0] - seats[1]) < 1e-9:
                    mirrored += 1

    display = display_names(registry)
    pairs, seen, edges, dropped = [], set(), [], []
    for row in mapped:
        key = frozenset((row["left"], row["right"]))
        if key in seen:
            continue
        seen.add(key)
        left, right = sorted(key)
        forward = pair_stats(mapped, left, right, args.include_illegal)
        backward = pair_stats(mapped, right, left, args.include_illegal)
        if forward["games"]:
            edges.append((left, right))
            pairs.append(((left, right), forward, backward))
        else:
            # Attempted and wholly failed. Listed so an attempted comparison cannot read as one
            # that was never tried: measured 2026-09-24, 29 pairs were dropped this way and two
            # payloads (137 and 32 error rows) appeared nowhere in the report at all.
            dropped.append([display.get(left, left), display.get(right, right)])

    health = graph_health(edges)

    def fit(mode):
        if mode == "cluster_wins":
            specs = [(pair, forward["positive"], backward["positive"])
                     for pair, forward, backward in pairs]
        else:
            # Equal weight per cluster and ties split half. Raw counts scale with the number of
            # seeds a pair happens to have, so a 10-cluster pair carried ~3.7x the weight of a
            # 2-cluster pair and the extra weight came entirely from the historical band.
            specs = []
            for pair, forward, backward in pairs:
                clusters = forward["clusters"]
                specs.append((pair, (forward["positive"] + forward["ties"] / 2) / clusters,
                              (backward["positive"] + backward["ties"] / 2) / clusters))
        return bradley_terry(specs)

    skills = fit("cluster_wins")
    skills_by_rate = fit("cluster_win_rate")
    rank_wins = {n: i for i, n in enumerate(sorted(skills, key=lambda s: -skills[s]))}
    rank_rate = {n: i for i, n in enumerate(sorted(skills_by_rate, key=lambda s: -skills_by_rate[s]))}
    shared_nodes = [n for n in skills if n in rank_rate]
    if len(shared_nodes) > 2:
        n = len(shared_nodes)
        agreement = 1 - 6 * sum((rank_wins[x] - rank_rate[x]) ** 2 for x in shared_nodes) / (n * (n * n - 1))
    else:
        agreement = None

    # A player with no losses (or no wins) has no finite estimate, so its number is driven by the
    # prior rather than by the games. Report how many players are in that state so a reader can
    # see how much of the top of the table is being carried by the regulariser. Ties are counted
    # as neither, because `clusters - positive` also contains them and would report a player that
    # tied twice as if it had lost twice.
    decisive = {p: [0, 0] for p in skills}
    for pair, forward, backward in pairs:
        decisive[pair[0]][0] += forward["positive"]
        decisive[pair[0]][1] += forward["negative"]
        decisive[pair[1]][0] += backward["positive"]
        decisive[pair[1]][1] += backward["negative"]
    separated = [n for n, (w, l) in decisive.items() if w == 0 or l == 0]
    # A star-shaped panel cannot support a rating fit: the hub is only compared to the leaves
    # and the leaves are only compared to the hub, so relative skill among leaves is undefined.
    # The number is kept, but labelled, instead of being read as a ranking.
    #
    # Graph shape alone is not enough. Measured 2026-09-25: this panel passed the shape conditions
    # while its least-connected node had 18 opponents against a hub's 117. In a Bradley-Terry fit
    # an unplayed opponent never counts against you, so a narrow schedule flatters its owner; the
    # narrowest node's median opponent skill was 1.24 against 1.00 for the full-coverage hubs.
    # Per-node coverage is therefore part of the gate, not a footnote.
    gate = {"density>=0.25": health["density"] >= 0.25,
            "median_opponents>=5": health["median_opponents"] >= 5,
            "min_opponents>=20": health["min_opponents"] >= 20,
            "no_under_covered_node": not coverage_flags(health, minimum_share=0.20),
            "no_disputed_behaviour_merge": not any(not f["certified"] for f in fidelity)}
    ranking_status = ("USABLE" if all(gate.values())
                      else "INSUFFICIENT_GRAPH_DENSITY_NOT_A_RANKING")

    # Increment state, echoed so a reader can reproduce how arrivals were placed and see whether
    # adding them moved the pre-existing board. Backward compatibility is a measurement, not a
    # property of the estimator: a plain refit lets an arrival's results inform the core's skills,
    # so the honest thing is to report how far the old players actually moved.
    panel_config = (json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
                    if CONFIG_PATH.exists() else {})
    drift = None
    if args.drift_from:
        try:
            previous = json.loads(Path(args.drift_from).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise SystemExit(f"cannot read --drift-from {args.drift_from}: {exc}")
        previous_board = previous.get("bradley_terry", {})
        old_rank = {name: i for i, name in enumerate(previous_board, 1)}
        current = {display.get(k, k): i
                   for i, k in enumerate(sorted(skills, key=lambda s: -skills[s]), 1)}
        shared = [name for name in old_rank if name in current]
        moves = sorted(((current[n] - old_rank[n], n) for n in shared), key=lambda kv: -abs(kv[0]))
        drift = {
            "previous_report": str(args.drift_from),
            "previous_players": len(old_rank),
            "shared_players": len(shared),
            "arrived": sorted(set(current) - set(old_rank)),
            "left": sorted(set(old_rank) - set(current)),
            "max_abs_rank_change": max((abs(c) for c, _ in moves), default=0),
            "median_abs_rank_change": (statistics.median([abs(c) for c, _ in moves])
                                       if moves else None),
            "largest_moves": [{"name": n, "was": old_rank[n], "now": current[n]}
                              for _, n in moves[:10]],
        }

    ladder = {"captured_at": datetime.now(timezone.utc).isoformat(),
              "source": "python tools/oss_ladder.py a / b / report",
              "kind": "pairwise strength ladder over reproduced agents, nodes keyed by content hash",
              "evidence_scope": {
                  "rows_read": len(all_rows),
                  "report_seed_filter": args.report_seeds or "none (every band in the cache)",
                  "seeds_present": {str(k): v for k, v in sorted(seeds_present.items())},
                  "pairs_attempted": len(seen),
                  "pairs_in_report": len(pairs),
                  "pairs_dropped_every_game_failed": {"count": len(dropped), "names": dropped},
                  "error_rows": error_rows,
                  "rows_with_a_bad_status": illegal_rows,
                  "illegal_rows_counted_as_outcomes": bool(args.include_illegal),
                  "excluded_nodes": {k: v for k, v in EXCLUDED_NODES.items()},
              },
              "panel_epoch": panel_config.get("panel_epoch"),
              "anchor_core": panel_config.get("anchor_core", []),
              "drift_from_previous": drift,
              "ranking_gate": gate,
              "independent_measurements": sum(p[1]["independent_measurements"] for p in pairs),
              "games_row_count": sum(p[1]["games"] for p in pairs),
              "seat_mirror_rate": (round(mirrored / seated_groups, 4) if seated_groups else None),
              "mutual_tie_pairs": {
                  "count": len(mutual_tie),
                  "nodes": len({n for key in mutual_tie for n in key}),
                  "why_it_matters": "both agents finish every game with the same cash, so the edge "
                                    "ranks nobody and its games are spent for nothing. This is NOT "
                                    "evidence of behavioural identity: the largest such pair agreed "
                                    "exactly with itself against only 75.7% of 37 common third "
                                    "parties (worst divergence 49,392), so never merge or drop one "
                                    "of a mutual-tie pair on this evidence alone."},
              "resolution_floor_coins": {
                  **floor,
                  "meaning": "the smallest |mean margin| whose winner is the same in both seed halves at "
                             "95% or better. A head-to-head under this number ranks nobody, whatever is "
                             "fitted on top of it. None when the report reads one band, because then "
                             "there is no second half to compare against."},
              "behaviour_classes": {
                  "classes_found": len(classes),
                  "merged": sum(1 for f in fidelity if f["certified"]),
                  "disputed": [f for f in fidelity if not f["certified"]],
                  "certified": [f["class"] for f in fidelity if f["certified"]],
                  "why_it_matters": "the content hash identifies a file, not a strategy. Two nodes that "
                                    "tie every game and beat the same rivals the same way are one method, "
                                    "and leaving them apart lets one method hold two seats on the board "
                                    "and take two shares of the fit's weight."},
              "coverage_flags": coverage_flags(health, minimum_share=0.20),
              "graph": {k: v for k, v in health.items() if k != "degree"},
              "graph_degree_top_and_bottom": {
                  "most_connected": list(health["degree"].items())[:5],
                  "least_connected": list(health["degree"].items())[-5:]},
              "pairs": [{"vs": [display.get(p[0][0], p[0][0]), display.get(p[0][1], p[0][1])],
                         "vs_sha12": list(p[0]),
                         "clusters": p[1]["clusters"],
                         "seeds": p[1]["seeds"],
                         "games": p[1]["games"],
                         "positive": p[1]["positive"],
                         "negative": p[1]["negative"],
                         "ties": p[1]["ties"],
                         "mean_margin_left_minus_right": p[1]["mean_margin"],
                         "independent_measurements": p[1]["independent_measurements"],
                         "resolvable_by_this_panel": (None if threshold is None else
                                                      abs(p[1]["mean_margin"] or 0) >= threshold),
                         "illegal": p[1]["illegal"],
                         "errors": p[1]["errors"]} for p in pairs],
               "bradley_terry_resolvable_edges_only": {
                   display.get(k, k): round(v, 4) for k, v in sorted(
                       bradley_terry([(pair, forward["positive"], backward["positive"])
                                      for pair, forward, backward in pairs
                                      if threshold is not None
                                      and abs(forward["mean_margin"] or 0) >= threshold]).items(),
                       key=lambda kv: -kv[1])} if threshold else None,
              "bradley_terry_status": ranking_status,
              "bradley_terry_prior": 0.5,
              "bradley_terry_input": "cluster_wins",
              "spearman_cluster_wins_vs_cluster_win_rate": (round(agreement, 3)
                                                             if agreement is not None else None),
              "bradley_terry_by_cluster_win_rate": {
                  display.get(k, k): round(v, 4)
                  for k, v in sorted(skills_by_rate.items(), key=lambda kv: -kv[1])},
              "players_with_only_wins_or_only_losses": {
                  "count": len(separated),
                  "of": len(skills),
                  "names": sorted(display.get(n, n) for n in separated)[:20],
                  "why_it_matters": "these players have no finite maximum likelihood estimate, so "
                                    "their skill is set by the prior and not by the games; read "
                                    "their rank as 'undefeated in a small panel', not as measured "
                                    "strength"},
              "bradley_terry": {display.get(k, k): round(v, 4)
                                for k, v in sorted(skills.items(), key=lambda kv: -kv[1])},
              "caveat": "The pair list is the evidence; the skill column is a summary and is "
                        "labelled NOT_A_RANKING whenever the compared graph is too sparse for a "
                        "fit to be identified. Margins do not compose across opponents in this "
                        "game (measured: two V45-line packs at +12.8k over pipe16 sit at "
                        "-3.1k/-5.6k against V53), so do not rank by a margin column either. "
                        "The skill column carries a 0.5 pseudo-win prior because undefeated "
                        "players are otherwise unbounded; check "
                        "players_with_only_wins_or_only_losses before quoting a rank. Read "
                        "evidence_scope before quoting any pair: it states which seeds are in "
                        "the file, how many pairs were attempted, and what was dropped. Compare "
                        "two nodes only when their margin exceeds resolution_floor_coins, and "
                        "read independent_measurements rather than games_row_count: the two "
                        "seats are near mirrors, so about half of every game count is a repeat "
                        "of the other seat's measurement."}
    # Date-stamped by default: the previous hardcoded name meant a later report silently
    # overwrote the 2026-09-21 snapshot, which is cited as evidence elsewhere.
    out = Path(args.out) if args.out else (
        ROOT / "replay_catalog/references" / f"oss-ladder-{datetime.now(timezone.utc):%Y-%m-%d}.json")
    out.write_text(json.dumps(ladder, indent=1), encoding="utf-8")
    print(json.dumps({"pairs": len(pairs), "players": len(skills),
                      "graph": ladder["graph"], "ranking_status": ranking_status,
                      "top": list(ladder["bradley_terry"].items())[:10]}, indent=1))


if __name__ == "__main__":
    main()
