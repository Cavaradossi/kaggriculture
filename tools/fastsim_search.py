"""CARD-FASTSIM-ROLLOUT-SEARCH-20260921: island evolutionary search over the
base emitted action stream, screened in the validated C++ fast simulator.

Substrate: tools/fastsim/refs/ref_<seed>.txt reference games (Git entry vs live
tschinkel; both seats' emitted streams recorded from the pinned Python engine).
Candidate = typed multi-factor edit vector applied to seat-0's emitted stream.
Reward = (candidate margin) - (base margin) on the same seed, margins from
rollout.exe (fastsim) finals. Deterministic; PYTHONHASHSEED is irrelevant here
(no dict-order effects) but pinned by convention.

Registered parameters (prereg fastsim_rollout_search_20260921): population 256,
generations 12, 1-6 edits/candidate, elites 16, islands 8 x 4 seeds, episode cap
1,000,000. Validation band is only read after the selection policy is frozen.
"""
import argparse
import copy
import hashlib
import json
import os
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REFS = os.path.join(HERE, "fastsim", "refs")
ROLLOUT = os.path.join(HERE, "fastsim", "rollout.exe")
WORK = os.path.join(ROOT, "src", "agent", "experiments", "results",
                    "fastsim_rollout_search_20260921")

# MOPS order from the vendored exporter
OP_NONE, OP_HIRE, OP_BUY_LAND, OP_BUY_SEED, OP_BUY_PRODUCT, OP_BUY_ANIMAL, OP_SELL = range(7)
ITEMS = ["WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL",
         "FERTILIZER", "GOOSE", "COW", "SHEEP"]
WINDOWS = [(0, 4), (5, 10), (11, 18), (19, 29), (0, 29)]


def load_trace(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    seed, n = (int(x) for x in lines[0].split())
    config = lines[1]
    turns = []
    pos = 2
    for _ in range(n):
        row = []
        for _seat in (0, 1):
            toks = [int(x) for x in lines[pos].split()]
            pos += 1
            nu, no = toks[0], toks[1]
            units = [tuple(toks[2 + 3 * i:5 + 3 * i]) for i in range(nu)]
            orders = [tuple(toks[2 + 3 * nu + 3 * i:5 + 3 * nu + 3 * i]) for i in range(no)]
            row.append((units, orders))
        turns.append(row)
    assert lines[pos] == "TRUTH"
    truth = [[int(x) for x in ln.split()] for ln in lines[pos + 1:]]
    return {"seed": seed, "n": n, "config": config, "turns": turns, "truth": truth}


def day_of(turn, turns_per_day):
    return turn // turns_per_day


def turns_per_day_of(config_line):
    return int(config_line.split()[6])  # CONFIG episodeSteps board money maxorders tpd ...


def apply_edit(turns, edit, tpd):
    """One typed edit on seat-0 order lists. Returns count of touched orders."""
    kind = edit["kind"]
    d0, d1 = edit["window"]
    touched = 0
    for t, row in enumerate(turns):
        d = day_of(t, tpd)
        if not (d0 <= d <= d1):
            continue
        units, orders = row[0]
        if kind == "scale_buy":
            crop, factor = edit["crop"], edit["factor"]
            new = []
            for o in orders:
                if o[0] in (OP_BUY_SEED, OP_BUY_PRODUCT) and o[1] < len(ITEMS) \
                        and ITEMS[o[1]] == crop:
                    cnt = int(round(o[2] * factor))
                    touched += 1
                    if cnt > 0:
                        new.append((o[0], o[1], cnt))
                else:
                    new.append(o)
            row[0] = (units, new)
        elif kind == "scale_sell":
            crop, factor = edit["crop"], edit["factor"]
            new = []
            for o in orders:
                if o[0] == OP_SELL and o[1] < len(ITEMS) and ITEMS[o[1]] == crop:
                    cnt = int(round(o[2] * factor))
                    touched += 1
                    if cnt > 0:
                        new.append((o[0], o[1], cnt))
                else:
                    new.append(o)
            row[0] = (units, new)
        elif kind == "hire_delta":
            delta = edit["delta"]
            n_hire = sum(1 for o in orders if o[0] == OP_HIRE)
            if n_hire:
                keep = max(0, n_hire + delta)
                touched += abs(delta)
                rebuilt = [o for o in orders if o[0] != OP_HIRE]
                rebuilt = rebuilt + [(OP_HIRE, 0, 1)] * min(keep, 12)
                row[0] = (units, rebuilt[:16])
        elif kind == "land":
            if edit["mode"] == "remove" and any(o[0] == OP_BUY_LAND for o in orders):
                row[0] = (units, [o for o in orders if o[0] != OP_BUY_LAND])
                touched += 1
            elif edit["mode"] == "add" and not any(o[0] == OP_BUY_LAND for o in orders):
                row[0] = (units, [(OP_BUY_LAND, 0, 1)] + list(orders))
                touched += 1
        elif kind == "animal":
            if edit["mode"] == "remove":
                new = [o for o in orders if o[0] != OP_BUY_ANIMAL]
                touched += len(orders) - len(new)
                row[0] = (units, new)
            elif edit["mode"] == "double":
                new = list(orders)
                for o in orders:
                    if o[0] == OP_BUY_ANIMAL and len(new) < 16:
                        new.append(o)
                        touched += 1
                row[0] = (units, new)
    return touched


def sample_edits(rng, count):
    edits = []
    for _ in range(count):
        kind = rng.choice(["scale_buy", "scale_sell", "hire_delta", "land", "animal",
                           "scale_buy", "scale_sell"])  # market factors weighted per prereg
        edit = {"kind": kind, "window": rng.choice(WINDOWS)}
        if kind in ("scale_buy", "scale_sell"):
            edit["crop"] = rng.choice(["WHEAT", "CARROT", "STRAWBERRY", "MELON", "EGG",
                                       "MILK", "WOOL", "FERTILIZER"])
            edit["factor"] = rng.choice([0.5, 1.5, 2.0]) if kind == "scale_buy" \
                else rng.choice([0.5, 0.75, 1.5, 2.0])
        elif kind == "hire_delta":
            edit["delta"] = rng.choice([-2, -1, 1, 2])
        elif kind == "land":
            edit["mode"] = rng.choice(["add", "remove"])
        elif kind == "animal":
            edit["mode"] = rng.choice(["remove", "double"])
        edits.append(edit)
    return edits


def encode_turn(row):
    parts = []
    for units, orders in row:
        parts.append(" ".join([str(len(units)), str(len(orders))]
                              + [str(v) for u in units for v in u]
                              + [str(v) for o in orders for v in o]))
    return parts


def write_candidate(base, edits, out_path):
    turns = copy.deepcopy(base["turns"])
    tpd = turns_per_day_of(base["config"])
    applied = 0
    for edit in edits:
        applied += apply_edit(turns, edit, tpd)
    lines = ["%d %d" % (base["seed"], base["n"]), base["config"]]
    for row in turns:
        lines.extend(encode_turn(row))
    lines.append("TRUTH")
    lines.extend(" ".join(str(v) for v in t) for t in base["truth"])
    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")
    return applied


def rollout_batch(paths):
    # Pass the list as an arg-file: stdin pipes under Windows translate newlines
    # (the child then sees trailing \\r inside paths) and utf-8 mode interacts
    # badly with text=True. Arg-file lines are opened in binary and rstripped.
    list_path = os.path.join(WORK, "_rollout_list.txt")
    os.makedirs(WORK, exist_ok=True)
    with open(list_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(paths) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    done = None
    for attempt in range(3):
        raw = subprocess.run([ROLLOUT, list_path], capture_output=True, timeout=600)
        text = raw.stdout.decode("utf-8", errors="replace")
        lines = [l for l in text.splitlines() if l.strip()]
        if raw.returncode == 0 and len(lines) == len(paths):
            break
        time.sleep(0.5 * (attempt + 1))  # fresh-file visibility race on scanned dirs
    assert raw.returncode == 0, (raw.returncode,
                                 raw.stderr.decode("utf-8", errors="replace")[:200])
    out = {}
    bad = []
    for line in text.splitlines():
        toks = line.split()
        if not toks:
            continue
        if "LOAD_FAIL" in line:
            bad.append(line)
        elif len(toks) == 3:                       # "<path> <money0> <money1>"
            out[toks[0]] = (int(toks[1]), int(toks[2]))
    assert len(out) + len(bad) == len(paths), (len(out), len(bad), len(paths),
                                               text[:200], done_args_repr(list_path))
    assert not bad, bad[:3]
    return out


def done_args_repr(list_path):
    try:
        return open(list_path).read()[:160]
    except OSError:
        return ""


def evaluate(cands, bases, gen_dir):
    """cands: {cid: (edits, [seeds])}. Returns {cid: {seed: margin_gain}}."""
    os.makedirs(gen_dir, exist_ok=True)
    paths, index = [], []
    for cid, (edits, seeds) in cands.items():
        for seed in seeds:
            path = os.path.join(gen_dir, "c%d_%d.txt" % (cid, seed))
            write_candidate(bases[seed], edits, path)
            paths.append(path)
            index.append((cid, seed, path))
    finals = rollout_batch(paths)
    gains = {}
    for cid, seed, path in index:
        m0, m1 = finals[path]
        base0, base1 = bases[seed]["truth"][-1][0], bases[seed]["truth"][-1][1]
        gains.setdefault(cid, {})[seed] = (m0 - m1) - (base0 - base1)
    for path in paths:
        os.remove(path)
    return gains


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--band", type=int, nargs=2, required=True,
                        help="seed band of reference traces to search on")
    parser.add_argument("--tag", required=True, help="output file tag, e.g. train_gen or validation")
    parser.add_argument("--population", type=int, default=256)
    parser.add_argument("--generations", type=int, default=12)
    parser.add_argument("--seed-rng", type=int, default=20260921)
    args = parser.parse_args()

    os.makedirs(WORK, exist_ok=True)
    bases = {}
    for seed in range(args.band[0], args.band[1] + 1):
        path = os.path.join(REFS, "ref_%d.txt" % seed)
        bases[seed] = load_trace(path)
    seeds = sorted(bases)
    print("loaded %d reference traces" % len(bases), flush=True)

    # identity/ECHO probe: zero-edit rewrite must reproduce the truth finals exactly
    echo_gain = evaluate({0: ([], seeds)}, bases, os.path.join(WORK, "echo_%s" % args.tag))
    worst = max(abs(g) for s in seeds for g in echo_gain[0].values())
    print("ECHO probe max |gain| across %d seeds: %d (must be 0)" % (len(seeds), worst))
    assert worst == 0, "ECHO identity failed - substrate inconsistent"

    rng = random.Random(args.seed_rng)
    islands = 8
    per_island = args.population // islands
    island_seeds = {i: list(dict.fromkeys(seeds[(i * 4 + j) % len(seeds)] for j in range(4)))
                    for i in range(islands)}
    pool = {i: [] for i in range(islands)}
    for i in range(islands):
        for _ in range(per_island):
            pool[i].append(sample_edits(rng, rng.randint(1, 6)))
    history, best_log = [], []
    episodes = len(seeds)  # echo probe
    for gen in range(args.generations):
        cands = {}
        cid = 0
        max_edits = max(1, 6 - gen // 2)  # anneal breadth
        for i in range(islands):
            for edits in pool[i]:
                cands[cid] = (edits, island_seeds[i])
                cid += 1
        gains = evaluate(cands, bases, os.path.join(WORK, "gen_%s_%d" % (args.tag, gen)))
        scored = sorted(cands, key=lambda c: -sum(gains[c].values()) / len(gains[c]))
        means = {c: sum(gains[c].values()) / len(gains[c]) for c in scored}
        history.append({"gen": gen, "episodes": sum(len(v) for v in gains.values()),
                        "best_mean_gain": round(means[scored[0]], 1),
                        "best_edits": cands[scored[0]][0]})
        print("gen %d best island-seed gain %.0f" % (gen, means[scored[0]]), flush=True)
        episodes += sum(len(v) for v in gains.values())
        # selection: per-island elites survive; refill by mutating own elites
        pool = {i: [] for i in range(islands)}
        for i in range(islands):
            mine = [c for c in scored if c in cands and cands[c][1] == island_seeds[i]][:per_island // 2]
            for c in mine:
                pool[i].append(copy.deepcopy(cands[c][0]))
            while len(pool[i]) < per_island:
                parent = rng.choice(mine) if mine else rng.choice(scored[:16])
                child = copy.deepcopy(cands[parent][0])
                if rng.random() < 0.5 and len(child) < 6:
                    child.extend(sample_edits(rng, rng.randint(1, max_edits)))
                elif child:
                    child[rng.randrange(len(child))] = rng.choice(sample_edits(rng, 1))
                pool[i].append(child)
        if episodes > 1000000:
            print("episode cap reached at gen", gen)
            break

    # FINAL SELECTION (frozen rule): top 8 by island mean -> full train-band mean, pick best
    top = {}
    flat = [e for i in range(islands) for e in pool[i]]
    uniq = []
    seen = set()
    for edits in flat + [cands[c][0] for c in sorted(cands, key=lambda c: -means[c])[:32]]:
        key = json.dumps(edits, sort_keys=True)
        if key not in seen:
            seen.add(key)
            uniq.append(edits)
    for k, edits in enumerate(uniq[:64]):
        top[k] = (edits, seeds)
    final_gains = evaluate(top, bases, os.path.join(WORK, "final_%s" % args.tag))
    ranking = sorted(top, key=lambda c: -sum(final_gains[c].values()) / len(seeds))
    winner = {"edits": top[ranking[0]][0],
              "mean_gain_train_band": round(sum(final_gains[ranking[0]].values()) / len(seeds), 1),
              "per_seed_gain": {str(s): round(final_gains[ranking[0]][s], 1) for s in seeds},
              "history": history, "episodes_used": episodes + len(seeds) * len(top)}
    out = os.path.join(WORK, "search_%s.json" % args.tag)
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(winner, handle, indent=1)
    # persist winner + runner-up candidate streams for G0/G2
    for rank, c in enumerate(ranking[:8]):
        path = os.path.join(WORK, "candidate_%s_%d.txt" % (args.tag, rank))
        write_candidate(bases[seeds[0]], top[c][0], path)  # seed-0 instance; G0 re-instantiates per seed
        meta = os.path.join(WORK, "candidate_%s_%d_edits.json" % (args.tag, rank))
        with open(meta, "w", encoding="utf-8") as handle:
            json.dump({"edits": top[c][0],
                       "mean_gain": round(sum(final_gains[c].values()) / len(seeds), 1)}, handle, indent=1)
    print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.path.insert(0, ROOT)
    os.environ.setdefault("PYTHONHASHSEED", "0")
    sys.exit(main())
