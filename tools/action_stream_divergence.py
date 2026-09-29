#!/usr/bin/env python3
"""Where do two seats in one recorded episode stop choosing the same thing?

The operator watched several games of the live package by hand and reported that a number of thin
losses look like near-mirrors, while one bronze-team loss diverged around day 3 turn 10 and the big
losses diverged from the first turn. That is a testable shape claim, and it is a different quantity
from everything this repository has measured before: section 4.26 closed choosing a takeover moment by
replay *shape score*, which is about value, not about where two policies part company.

What is compared per step is the **choice sequence**: the farmer's action, the action of each worker
unit, and the market orders with item and quantity - each taken from that seat's own action record, so no
action is ever interpreted across seats (docs/MODELING.md 8.4.2 item 4: field verbs act on the tile under
the unit and moves are absolute directions, so a transplanted stream is a different program). Because of
that this is a choice-divergence ruler, not a path-geometry ruler: identical farm layouts are not assumed,
and "the same verb on a different tile" still counts as agreement.

Order is part of the choice, not noise in it. The engine fills one turn's market block in sequence and
re-prices after every fill, so swapped orders are different decisions; the first version of this ruler
compared multisets and therefore reported a real 100-coin loss as "identical play". `agreement_overall`
is sequence-exact, `agreement_ignoring_order_overall` and `order_only_steps` keep the old, looser signal
visible so a difference in ordering can be told apart from a difference in content.

The ruler proves itself before it speaks. Two synthetic controls run first, on every invocation:
identical streams must agree everywhere with no divergence step, and one changed verb at step k must
put the first divergence exactly on k. If either fails, the run refuses to emit any episode numbers.

Offline and read-only apart from --out. 0 engine games: this parses recorded action streams, it never
replays them through the engine (that is tools/recorded_episode_ledger.py, whose identity proof says
what the coins were; this says which choices differed and when).
"""
from __future__ import annotations

import argparse
import io
import json
import pathlib
import random
import re
import sys
from collections import Counter
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[1]
STEPS_PER_DAY = 24


def ascii_safe(text):
    """Console-safe rendering. The JSON artifact always keeps the exact name."""
    return str(text).encode("ascii", "replace").decode("ascii")


def _seat_stream(episode, seat):
    return [step[seat] for step in episode["steps"]]


def action_records(record):
    """One seat's recorded step, flattened to `(channel, tokens)` actions.

    Read off the replay files rather than guessed: `farmer` holds a single action as a token list
    (`["PICKUP", "COW", 1]`), `hands` holds one action per worker unit, `market` one order per slot.
    """
    action = record.get("action") or {}
    out = []
    farmer = action.get("farmer") or []
    if farmer:
        out.append(("farmer", [str(token) for token in farmer]))
    for hand in (action.get("hands") or []):
        if hand:
            out.append(("unit", [str(token) for token in hand]))
    for order in (action.get("market") or []):
        if isinstance(order, (list, tuple)) and order:
            out.append(("market", [str(token) for token in order]))
    return out


def sequence(record):
    """What this seat chose this step, **in the order the engine was handed it**.

    This is the comparison, not the multiset: a turn's market block is filled in sequence and the price
    is refreshed after each fill, so `[SELL FERTILIZER 9, SELL WOOL 11]` and the same two orders swapped
    are two different decisions. The first version of this ruler compared multisets, which is how a
    100-coin loss got reported as "identical play" - five of that game's rows differ in exactly this way.
    """
    return tuple("%s:%s" % (channel, "|".join(tokens)) for channel, tokens in action_records(record))


def choice_signature(record):
    """The same choices ignoring their order. Kept because it separates 'reordered' from 'changed'."""
    return Counter(sequence(record))


def _verb_multiset(record):
    return Counter((channel, tokens[0]) for channel, tokens in action_records(record))


def same_choice(left, right):
    return sequence(left) == sequence(right)


def same_choice_ignoring_order(left, right):
    return choice_signature(left) == choice_signature(right)


#: Verb families used to say *what kind* of decision diverged. Anything the engine may add later
#: lands in `other` rather than being silently dropped into a nearby class.
FARM_WORK = {"PLANT", "WATER", "HARVEST", "TILL", "FERTILIZE", "PLACE",
             "COLLECT", "COLLECT_FERTILIZER", "CARE", "FEED", "PICKUP", "DROP", "DIG"}
MOVEMENT = {"NORTH", "SOUTH", "EAST", "WEST"}


def verb_class(token):
    head = str(token).split("|")[0]
    if head.startswith("SELL"):
        return "market_sale"
    if head.startswith("BUY"):
        return "market_purchase"
    if head == "HIRE":
        return "hiring"
    if head.startswith("BUILD"):
        return "farm_work"
    if head in MOVEMENT:
        return "movement"
    if head == "PASS":
        return "idle_or_pass"
    if head in FARM_WORK:
        return "farm_work"
    return "other"


def _chose(record):
    return bool(action_records(record))


def _step_classes(left, right):
    """Classes touched by one step's disagreement.

    The verbs are compared first: when the verb multisets match and the step still differs, the two
    seats made the same kind of decision at a different size or target, which is its own class because
    only one of the two is a change of programme. A step can touch two classes at once (one side moved,
    the other idled), so classes are counted as "differing steps touched", not "steps assigned".
    """
    left_verbs, right_verbs = _verb_multiset(left), _verb_multiset(right)
    if left_verbs == right_verbs:
        if choice_signature(left) == choice_signature(right):
            return {"order_only"}
        return {"same_verb_different_arguments"}
    touched = set()
    for (channel, verb) in (left_verbs - right_verbs) + (right_verbs - left_verbs):
        touched.add(verb_class(verb))
    return touched


def classes_by_day(episode, our_seat=0):
    left, right = _seat_stream(episode, our_seat), _seat_stream(episode, 1 - our_seat)
    steps = min(len(left), len(right))
    out = []
    for day_start in range(0, steps, STEPS_PER_DAY):
        window = range(day_start, min(day_start + STEPS_PER_DAY, steps))
        counts = Counter()
        for index in window:
            if not same_choice(left[index], right[index]):
                counts.update(_step_classes(left[index], right[index]))
        out.append({"day": day_start // STEPS_PER_DAY, "steps": len(list(window)), "classes": dict(counts)})
    return out


def divergence_classes(episode, our_seat=0):
    pooled = Counter()
    for day in classes_by_day(episode, our_seat):
        pooled.update(day["classes"])
    return dict(pooled)


def class_composition(rows, first_season_day, last_season_day):
    """Mean divergent steps touched per game by class, over a window of 1-based season days."""
    members = [day for row in rows for day in (row.get("classes_by_day") or [])
               if first_season_day <= day["day"] + 1 <= last_season_day]
    pooled = Counter()
    for day in members:
        pooled.update(day["classes"])
    if not pooled or not rows:
        return {}
    return {key: round(value / len(rows), 2) for key, value in sorted(pooled.items(),
                                                                     key=lambda kv: (-kv[1], kv[0]))}


def episode_label(path, episode):
    """The number a human can look up. The observer names files `episode-<id>-replay.json`, and the
    `id` field inside is a different (UUID) identifier, so the filename wins."""
    name = pathlib.Path(path).name
    match = re.search(r"(\d{6,})", name)
    if match:
        return match.group(1)
    identifier = episode.get("id")
    return str(identifier) if identifier is not None else name


def _side_actions_per_day(stream, steps):
    """One seat's own verb mix per season day, independent of what the other seat did."""
    out = []
    for day_start in range(0, steps, STEPS_PER_DAY):
        counts = Counter()
        for record in stream[day_start:day_start + STEPS_PER_DAY]:
            for _channel, tokens in action_records(record):
                counts[verb_class(tokens[0])] += 1
        out.append(dict(counts))
    return out


def measure(episode, our_seat=0):
    left, right = _seat_stream(episode, our_seat), _seat_stream(episode, 1 - our_seat)
    steps = min(len(left), len(right))
    agreement = [same_choice(left[index], right[index]) for index in range(steps)]
    first = next((index for index, ok in enumerate(agreement) if not ok), None)
    days = []
    for day_start in range(0, steps, STEPS_PER_DAY):
        window = agreement[day_start:day_start + STEPS_PER_DAY]
        if window:
            days.append({"day": day_start // STEPS_PER_DAY, "steps": len(window),
                         "agreeing": sum(1 for ok in window if ok)})
    day_classes = classes_by_day(episode, our_seat)
    pooled = Counter()
    for day in day_classes:
        pooled.update(day["classes"])
    order_only = sum(1 for index in range(steps)
                     if same_choice_ignoring_order(left[index], right[index])
                     and not same_choice(left[index], right[index]))
    return {"steps_compared": steps,
            "agreement_overall": round(sum(1 for ok in agreement if ok) / steps, 6) if steps else None,
            "agreement_ignoring_order_overall":
                round(sum(1 for index in range(steps)
                          if same_choice_ignoring_order(left[index], right[index])) / steps, 6) if steps else None,
            "order_only_steps": order_only,
            "first_divergence_step": first,
            "first_divergence_day": (first // STEPS_PER_DAY + 1) if first is not None else None,
            "first_divergence_hour_in_day": (first % STEPS_PER_DAY) if first is not None else None,
            "last_agreement_step": max((i for i, ok in enumerate(agreement) if ok), default=None),
            "divergence_is_permanent": bool(first is not None and not any(agreement[first + 1:])),
            "choosing_steps_ours": sum(1 for record in left[:steps] if _chose(record)),
            "choosing_steps_theirs": sum(1 for record in right[:steps] if _chose(record)),
            "divergence_classes": dict(pooled),
            "our_actions_per_day_by_class": _side_actions_per_day(left, steps),
            "their_actions_per_day_by_class": _side_actions_per_day(right, steps),
            "classes_by_day": day_classes,
            "days": days}


def self_test():
    """The two controls from the brief. Returns a dict; any value other than 'passes' bars the run."""

    def seat(farmer, market=(), hands=(), day=0, hour=0):
        return {"action": {"farmer": list(farmer), "market": [list(order) for order in market],
                           "hands": [list(hand) for hand in hands]},
                "observation": {"day": day, "hour": hour}}

    def episode(pairs):
        return {"steps": [[pairs[i][0], pairs[i][1]] for i in range(len(pairs))]}

    identical = [(seat(["PLANT", "WATER"], [("SELL", "WHEAT", 5)]), seat(["PLANT", "WATER"], [("SELL", "WHEAT", 5)]))
                 for _ in range(48)]
    control_a = measure(episode(identical))
    a_ok = (control_a["agreement_overall"] == 1.0 and control_a["first_divergence_step"] is None
            and control_a["steps_compared"] == 48)

    changed = [(seat(["PLANT"]), seat(["PLANT"])) for _ in range(48)]
    changed[11] = (seat(["PLANT"]), seat(["HIRE"]))
    control_b = measure(episode(changed))
    b_ok = (control_b["first_divergence_step"] == 11
            and control_b["agreement_overall"] == round(47 / 48.0, 6))
    return {"identical_streams": "passes" if a_ok else "FAIL %s" % control_a,
            "single_change_at_step_11": "passes" if b_ok else "FAIL %s" % control_b}


def spearman(xs, ys, permutations=20000, seed=20260929):
    def ranks(values):
        order = sorted(range(len(values)), key=lambda i: values[i])
        out = [0.0] * len(values)
        position = 0
        while position < len(order):
            tied = [order[position]]
            index = position + 1
            while index < len(order) and values[order[index]] == values[order[position]]:
                tied.append(order[index])
                index += 1
            average = (position + index - 1) / 2.0 + 1.0
            for item in tied:
                out[item] = average
            position = index
        return out

    if len(xs) < 3:
        return None
    rx, ry = ranks(xs), ranks(ys)
    mean_x, mean_y = sum(rx) / len(rx), sum(ry) / len(ry)
    covariance = sum((a - mean_x) * (b - mean_y) for a, b in zip(rx, ry))
    scale = (sum((a - mean_x) ** 2 for a in rx) * sum((b - mean_y) ** 2 for b in ry)) ** 0.5
    observed = covariance / scale if scale else 0.0
    generator = random.Random(seed)
    extreme = 0
    for _ in range(permutations):
        shuffled = ry[:]
        generator.shuffle(shuffled)
        covariance = sum((a - mean_x) * (b - mean_y) for a, b in zip(rx, shuffled))
        scale = (sum((a - mean_x) ** 2 for a in rx) * sum((b - mean_y) ** 2 for b in ry)) ** 0.5
        value = covariance / scale if scale else 0.0
        extreme += abs(value) >= abs(observed) - 1e-12
    return {"n": len(xs), "rho": round(observed, 4),
            "permutation_p_two_sided": round((extreme + 1) / (permutations + 1), 5),
            "permutations": permutations}


def own_results(state):
    """episode id -> (submission id, outcome) from the observer state.

    A replay file carries no record of which of our packages played it, so grouping by package has to
    come from the observer's own-results index.
    """
    joined = {}
    for submission_id, episodes in (state.get("own_results") or {}).items():
        for episode_id, outcome in (episodes or {}).items():
            joined[int(episode_id)] = (str(submission_id), outcome)
    return joined


def _stats(members):
    if not members:
        return {"n": 0}
    agreements = sorted(r["agreement_overall"] for r in members)
    middle = len(agreements) // 2
    median = agreements[middle] if len(agreements) % 2 else (agreements[middle - 1] + agreements[middle]) / 2.0
    pooled = Counter()
    for row in members:
        pooled.update(row["divergence_classes"])
    return {
        "n": len(members),
        "mean_agreement": round(sum(agreements) / len(agreements), 4),
        "median_agreement": round(median, 4),
        "clone_games_agreement_1": sum(1 for a in agreements if a == 1.0),
        "mean_agreement_by_day": _agreement_curve(members),
        "divergent_steps_per_game_days_1_21": class_composition(members, 1, 21),
        "divergent_steps_per_game_days_22_28": class_composition(members, 22, 28),
        "divergent_steps_touched_per_game_by_class":
            {key: round(value / len(members), 1) for key, value in
             sorted(pooled.items(), key=lambda kv: (-kv[1], kv[0]))},
    }


def package_summary(rows):
    """Rows grouped by the package that played them, so a pooled claim can be checked per package."""
    groups = {}
    for row in rows:
        groups.setdefault(row.get("submission_id") or "unknown", []).append(row)
    return {key: _stats(groups[key]) for key in sorted(groups)}


def bucket_summary(rows):
    """Rows are the scored ones. Groups are decided by the sign and size of the coin gap, not by rank.

    `divergent_steps_touched_per_game_by_class` counts a step under every class it touches, so the
    classes of one game can sum above its number of divergent steps.
    """
    groups = {
        "win": [r for r in rows if r["gap_ours_minus_theirs"] > 0],
        "tie": [r for r in rows if r["gap_ours_minus_theirs"] == 0],
        "loss_thin_le_2000": [r for r in rows if -2000 <= r["gap_ours_minus_theirs"] < 0],
        "loss_wide_gt_2000": [r for r in rows if r["gap_ours_minus_theirs"] < -2000],
    }
    return {name: _stats(members) for name, members in groups.items()}


def _agreement_curve(members):
    """Pooled per-day agreement: agreeing steps over compared steps, games that lack a day drop out."""
    agreeing = Counter()
    total = Counter()
    for row in members:
        for day in row.get("days") or []:
            agreeing[day["day"]] += day["agreeing"]
            total[day["day"]] += day["steps"]
    return [round(agreeing[day] / total[day], 4) for day in sorted(total)]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--episodes", nargs="+", default=[], help="recorded episode files")
    parser.add_argument("--episode-list", default=None,
                        help="file of episode paths, one per line (spaces and carriage returns stripped)")
    parser.add_argument("--our-team", default="OnlyFarms")
    parser.add_argument("--own-results", default=None,
                        help="observer state.json; joins each episode to the package of ours that played it")
    parser.add_argument("--out", default=str(ROOT / "src/agent/experiments/results/action-divergence-in-thin-losses/divergence.json"))
    args = parser.parse_args()

    paths = list(args.episodes)
    if args.episode_list:
        paths += [line.strip() for line in
                  pathlib.Path(args.episode_list).read_text(encoding="utf-8").splitlines() if line.strip()]
    if not paths:
        raise SystemExit("no episode files given")

    joined = {}
    if args.own_results:
        joined = own_results(json.loads(pathlib.Path(args.own_results).read_text(encoding="utf-8")))

    controls = self_test()
    print("self-test:", json.dumps(controls))
    if not all(value == "passes" for value in controls.values()):
        raise SystemExit("stop condition 1: the ruler failed its own control, refusing to emit episode numbers")

    rows = []
    for path in paths:
        try:
            episode = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        except Exception as error:
            rows.append({"file": str(path), "error": "%s: %s" % (type(error).__name__, str(error)[:180])})
            print("  FAILED to read %s" % str(path)[-46:], flush=True)
            continue
        names = episode.get("info", {}).get("TeamNames") or []
        if len(names) < 2:
            rows.append({"file": str(path), "error": "no TeamNames"})
            print("  FAILED no TeamNames in %s" % str(path)[-46:], flush=True)
            continue
        our_seat = names.index(args.our_team) if args.our_team in names else 0
        result = measure(episode, our_seat=our_seat)
        rewards = episode.get("rewards") or [None, None]
        gap = (rewards[our_seat] - rewards[1 - our_seat]) if rewards[0] is not None else None
        number = episode_label(path, episode)
        package = joined.get(int(number)) if number.isdigit() else None
        rows.append({"file": pathlib.Path(path).name, "episode_number": number,
                     "replay_uuid": episode.get("id"),
                     "submission_id": package[0] if package else None,
                     "recorded_outcome": package[1] if package else None,
                     "teams": names, "our_seat": our_seat, "gap_ours_minus_theirs": gap,
                     "steps": len(episode["steps"]), **result})
        row = rows[-1]
        # The console on this machine is GBK, so the printed opponent name is ASCII-replaced;
        # the JSON artifact keeps the exact name.
        print("  %-11s %-22s gap %s | agree %s | first divergence step %s (day %s hr %s) | permanent %s"
              % (episode_label(path, episode),
                 ascii_safe(row["teams"][1 - our_seat])[:22],
                 "%+9.0f" % gap if gap is not None else "     n/a",
                 "%.3f" % row["agreement_overall"] if row["agreement_overall"] is not None else " n/a",
                 row["first_divergence_step"], row["first_divergence_day"],
                 row["first_divergence_hour_in_day"], row["divergence_is_permanent"]), flush=True)

    scored = [r for r in rows if r.get("gap_ours_minus_theirs") is not None and r.get("agreement_overall") is not None]
    dead_seats = [r for r in scored if not r["choosing_steps_ours"] or not r["choosing_steps_theirs"]]
    document = {
        "kind": "action-stream-divergence",
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": " ".join([sys.executable, "tools/action_stream_divergence.py"] + sys.argv[1:]),
        "self_test": controls,
        "episodes_read": len(scored), "episodes_failed": len(rows) - len(scored),
        "episodes_with_a_seat_that_never_acted": [episode_label(r["file"], r) for r in dead_seats],
        "by_outcome": bucket_summary(scored),
        "by_package": package_summary(scored),
        "correlation_agreement_vs_abs_gap": spearman([-abs(r["gap_ours_minus_theirs"]) for r in scored],
                                                     [r["agreement_overall"] for r in scored]),
        "rows": rows,
        "caveats": [
            "agreement compares the choices each seat made from its own action record; identical farm "
            "geometry is not assumed, so the same verb on a different tile still counts as agreement",
            "the two seats live in one shared market and the shop randomness is not seat-invariant, so "
            "high agreement with different coins is neither luck nor a detail by itself",
            "no engine game was run: this is a description of recorded choices, not a counterfactual",
            "the link between agreement and a small coin gap is partly mechanical: two seats that choose "
            "the same thing in one shared market must end near each other, so a high correlation is not "
            "yet evidence that a small change would flip the result",
        ],
    }
    out = pathlib.Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for name, stats in document["by_outcome"].items():
        print("  %-20s n=%-3s mean agreement %s | per-game divergent steps %s"
              % (name, stats["n"], stats.get("mean_agreement"),
                 json.dumps(stats.get("divergent_steps_touched_per_game_by_class", {}))), flush=True)
    print("correlation of agreement with |gap|:", json.dumps(document["correlation_agreement_vs_abs_gap"]))
    for package, stats in document["by_package"].items():
        print("  package %-10s n=%-4s mean agreement %s | clones %s | day22-28 divergent steps %s"
              % (package, stats["n"], stats.get("mean_agreement"), stats.get("clone_games_agreement_1"),
                 json.dumps(stats.get("divergent_steps_per_game_days_22_28", {}))), flush=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
