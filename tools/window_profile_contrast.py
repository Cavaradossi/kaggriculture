"""Paired per-window action contrast: what the winning seat actually did in the same episode.

Why this exists: `tools/flow_gap.py` and `tools/verb_profile.py` compare OUR whole-game profile
against a top-player reference, which is the right shape for "what are we short of" but cannot say
WHERE in the season the difference lives. The recorded loss profile says our games start bleeding in
days 6-9 (docs/RESEARCH.md section 4.15), so a contrast that is only whole-game cannot price the
window the shippable object's only remaining knob controls - the handover step.

The unit is a pair inside one episode, so the market, the prices and the opponent are shared by
construction. That makes it correlation about *where* actions happen, never a counterfactual value:
the winning seat is the winning seat by definition. Any number here has to be re-priced on the
ladder before it can be called a gain.

    python tools/window_profile_contrast.py --replay <file.json[.gz]> [--pairs 26] --out <evidence.json>

Reads recorded replays only. Writes one JSON document carrying captured_at, source and kind.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import glob
import gzip
import json
import pathlib
import random
import statistics

VERBS = ["PLANT", "WATER", "HARVEST", "FERTILIZE", "COLLECT_FERTILIZER", "CARE", "FEED", "PICKUP",
         "PLACE", "DIG", "BUILD_COOP", "BUILD_PASTURE", "HIRE", "BUY_LAND", "BUY_SEED",
         "BUY_PRODUCT", "BUY_ANIMAL", "SELL"]
# Engine fact pinned by kaggle_environments 1.32.7: buys and sells are market orders, so they never
# appear in `farmer` or `hands`. Counting only the two body lists reports every BUY_* as zero.
SPEND_VERBS = {"HIRE", "BUY_LAND", "BUY_SEED", "BUY_PRODUCT", "BUY_ANIMAL"}
# Steps per day is 24 in this engine (episodeSteps 720 over a 30-day season).
WINDOWS = [(0, 144), (144, 288), (288, 720)]


def verbs_of(action):
    """Count action verbs in one turn across all three channels the engine accepts."""
    counts = collections.Counter()
    for channel in ("farmer", "hands"):
        for operation in (action.get(channel) or []):
            verb = operation if isinstance(operation, str) else (
                operation[0] if isinstance(operation, (list, tuple)) and operation else None)
            if verb in VERBS:
                counts[verb] += 1
    for operation in (action.get("market") or []):
        verb = operation[0] if isinstance(operation, (list, tuple)) and operation else (
            operation if isinstance(operation, str) else None)
        if verb in VERBS:
            counts[verb] += 1
    return counts


def window_profile(steps, seat, windows=WINDOWS):
    """Verb totals per window for one seat, ignoring the step-0 null action."""
    profile = {tuple(w): collections.Counter() for w in windows}
    for step, state in enumerate(steps):
        if step == 0:
            continue
        action = (state[seat] or {}).get("action") or {}
        verbs = verbs_of(action)
        for window in windows:
            if window[0] <= step < window[1]:
                profile[tuple(window)].update(verbs)
                profile[tuple(window)]["SPEND_ALL"] = sum(profile[tuple(window)][v] for v in SPEND_VERBS)
    return profile


def paired_contrast(replay, windows=WINDOWS):
    """Winner minus loser inside one episode, per window and verb. None if the game is a tie."""
    steps = replay.get("steps") or []
    if len(steps) < 2:
        return None
    rewards = replay.get("rewards") or [steps[-1][i].get("reward") for i in (0, 1)]
    if not rewards or rewards[0] is None or rewards[0] == rewards[1]:
        return None
    winner, loser = (0, 1) if rewards[0] > rewards[1] else (1, 0)
    tw = window_profile(steps, winner, windows)
    tl = window_profile(steps, loser, windows)
    return {tuple(w): {v: tw[tuple(w)][v] - tl[tuple(w)][v] for v in list(VERBS) + ["SPEND_ALL"]}
            for w in windows}, rewards[winner] - rewards[loser]


def load_replay(path):
    with (gzip.open(path, "rt", encoding="utf-8") if str(path).endswith(".gz")
          else open(path, encoding="utf-8")) as handle:
        return json.load(handle)


def parse_window(text):
    """Accept `LO-HI` step bounds. Days are 24 steps, so day 23-28 is 552-720."""
    try:
        low, high = (int(part) for part in text.split("-", 1))
    except ValueError:
        raise SystemExit("--window must be LO-HI in steps, got %r" % text)
    if not 0 <= low < high:
        raise SystemExit("--window needs 0 <= LO < HI, got %r" % text)
    return low, high


def read_id_file(path):
    """Episode ids to keep, one per line or a JSON list; blank input is an error, not 'take everything'."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    try:
        loaded = json.loads(text)
    except ValueError:
        loaded = [line.strip() for line in text.splitlines() if line.strip()]
    else:
        if isinstance(loaded, dict):
            raise SystemExit("%s must hold episode ids, one per line or a JSON list" % path)
        loaded = loaded if isinstance(loaded, list) else [loaded]
    ids = [str(item) for item in loaded if str(item).strip()]
    if not ids:
        raise SystemExit("%s lists no episode ids; refusing to read the whole glob" % path)
    return ids


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--replay", required=True, help="glob of recorded episode files")
    parser.add_argument("--pairs", type=int, default=26, help="how many files to attempt, after shuffling")
    parser.add_argument("--seed", type=int, default=9976, help="shuffle seed for the sample, not an engine seed")
    parser.add_argument("--window", action="append", metavar="LO-HI",
                        help="step window to contrast, repeatable; defaults to the three season thirds")
    parser.add_argument("--id-file", help="file of episode ids to keep, so a named subset can be read without copying it")
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)

    windows = [parse_window(w) for w in args.window] if args.window else list(WINDOWS)
    files = sorted(glob.glob(args.replay))
    if args.id_file:
        wanted = set(read_id_file(args.id_file))
        files = [f for f in files if any(("episode-%s-" % eid) in f.replace("\\", "/") for eid in wanted)]
    random.Random(args.seed).shuffle(files)
    diffs = collections.defaultdict(list)
    used = skipped = 0
    margins = []
    for path in files[:args.pairs]:
        try:
            contrast = paired_contrast(load_replay(path), windows=windows)
        except Exception:
            skipped += 1
            continue
        if contrast is None:
            skipped += 1
            continue
        used += 1
        margins.append(contrast[1])
        for window, verbs in contrast[0].items():
            for verb, value in verbs.items():
                diffs[(window, verb)].append(value)

    table = {}
    for (window, verb), values in sorted(diffs.items()):
        table.setdefault(verb, {})["%d-%d" % window] = {
            "median": round(statistics.median(values), 1),
            "mean": round(statistics.fmean(values), 1),
            "share_winner_higher": round(sum(1 for x in values if x > 0) / len(values), 3),
            "pairs": len(values),
        }
    document = {
        "kind": "top_live_winner_loser_window_contrast",
        "captured_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source": "python tools/window_profile_contrast.py --replay %s --pairs %d --seed %d%s%s --out %s"
                  % (args.replay, args.pairs, args.seed,
                     "".join(" --window %d-%d" % w for w in windows),
                     " --id-file %s" % args.id_file if args.id_file else "", args.out),
        "replay_glob": args.replay,
        "episode_id_file": args.id_file,
        "episodes_attempted": min(args.pairs, len(files)),
        "episodes_used": used,
        "episodes_skipped": skipped,
        "windows": ["%d-%d" % w for w in windows],
        "steps_per_day": 24,
        "winner_margin_coins": {"median": round(statistics.median(margins), 1)} if margins else None,
        "note": ("Winner minus loser within the same episode, so market, prices and opponent are shared "
                 "by construction. This says where actions happen, not what they would have been worth: "
                 "the winning seat is the winner by definition. Nothing here is a promotion claim."),
        "median_winner_minus_loser": table,
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("episodes used %d, skipped %d, median winning margin %.0f coins -> %s"
          % (used, skipped, statistics.median(margins) if margins else float("nan"), out))
    for verb in ["SPEND_ALL", "SELL", "BUY_PRODUCT", "WATER", "PLANT", "PICKUP", "CARE", "HIRE", "FERTILIZE"]:
        row = table.get(verb, {})
        print("%-14s %s" % (verb, "  ".join(
            "%s med%+7.1f share%.2f" % (w, v["median"], v["share_winner_higher"]) for w, v in sorted(row.items()))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
