"""Which steps of a player's own games never change, and which runs of steps never change.

Built for the operator's 2026-09-29 question about top-tier play: is the early game a fixed opening,
and across their different matches which turns -- or which *sequences* of turns -- carry the same action
every single time? A step that repeats across independent games against different opponents is not a
reaction to that opponent, so it is either a script or a rule whose trigger is always present. That is
the line between "copy the sequence" and "understand the mechanism", and this instrument only draws the
line; the causal reading is the consumer card's job.

Conventions, each asserted in tests before this file touched a real replay:
- Canonical action per step comes from `action_stream_divergence.sequence`: order-bearing and
  channel-tagged (`farmer:CULTIVATE|WHEAT`), so a reordered market block cannot count as equal.
- A step is fixed only when every game of that player chose it, and a player with fewer than
  `--min-episodes` games is reported as not judgable instead of as trivially 100% fixed.
- Memory: one replay file is ~12 MB and the observer corpus is 7.9 GB, so nothing is kept per game.
  Each player holds a per-step Counter of chosen actions plus the width of their shortest game, which
  is what every reading is bounded by. A fixed step's text is recovered from that Counter.
- Step numbers are 1-based, matching the repository's `step = (day-1)*24 + hour` arithmetic, and every
  day reports its own step count so a short final day is never compared against a full one.

Read-only over replay files: zero engine games, writes only to `--out`.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
from collections import Counter
from datetime import datetime, timezone

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from action_stream_divergence import sequence  # noqa: E402  the one canonical rendering, not a copy

STEPS_PER_DAY = 24
IDLE = "idle"


def _canonical(record):
    rendered = "|".join(sequence(record))
    return rendered or IDLE


def action_cache_row(episode, seat=0):
    """One seat's flat record: identity, outcome, money, and the whole action stream.

    The corpus costs a full 7.9 GB parse to answer any per-game question, and the tally keeps none of
    that text on purpose. This row is what to keep: written during the same single pass, it turns every
    later "which of our steps predicts the loss" question into a small local read.

    Outcome comes from the *difference* in rewards, not their sign: this engine's per-seat reward is
    each farmer's money, so both seats can be positive at once and a tie is a real third outcome.
    """
    names = (episode.get("info") or {}).get("TeamNames") or []
    steps = episode.get("steps") or []
    if len(names) <= seat or not steps:
        return None
    rewards = episode.get("rewards") or []
    margin = None
    if len(rewards) > max(seat, 1 - seat):
        margin = int(rewards[seat]) - int(rewards[1 - seat])
    last = steps[-1]
    money = None
    if isinstance(last, list) and len(last) > seat:
        farms = (last[seat].get("observation") or {}).get("farms") or []
        if len(farms) > seat:
            money = int(farms[seat].get("money") or 0)
    return {"episode": episode.get("id"), "player": names[seat], "seat": seat,
            "opponent": names[1 - seat] if len(names) > 1 - seat else None,
            "margin_coins": margin,
            "won": None if margin is None or margin == 0 else margin > 0,
            "money": money,
            "actions": [_canonical(step[seat]) for step in steps
                        if isinstance(step, list) and len(step) > seat]}


def _new_tally():
    return {"episodes": 0, "counts": [], "width": None, "ids": []}


def player_step_streams(episodes):
    """Player name -> per-step tally of choices, seats labelled from `info.TeamNames`."""
    players = {}
    for episode in episodes:
        names = (episode.get("info") or {}).get("TeamNames") or []
        steps = episode.get("steps") or []
        if len(names) < 2 or not steps:
            continue
        for seat, name in enumerate(names[:2]):
            tally = players.setdefault(name, _new_tally())
            stream = [_canonical(step[seat]) for step in steps if isinstance(step, list) and len(step) > seat]
            if not stream:
                continue
            tally["episodes"] += 1
            tally["ids"].append(episode.get("id"))
            tally["width"] = len(stream) if tally["width"] is None else min(tally["width"], len(stream))
            for index, token in enumerate(stream):
                if index == len(tally["counts"]):
                    tally["counts"].append(Counter())
                tally["counts"][index][token] += 1
    return players


def fixed_steps(tally):
    """Per-step agreement across all of a player's games; None when there is nothing to compare."""
    if not tally or tally["episodes"] < 2 or not tally["counts"] or tally["width"] is None:
        return None
    return [len(tally["counts"][index]) == 1 for index in range(tally["width"])]


def invariant_runs(tally, min_length=3):
    """Consecutive fixed blocks, 1-based, longest first, each carrying its shared action sequence."""
    mask = fixed_steps(tally)
    if mask is None:
        return []
    runs, start = [], None
    for index, ok in enumerate(mask + [False]):
        if ok and start is None:
            start = index
        elif not ok and start is not None:
            if index - start >= min_length:
                runs.append({"start_step": start + 1, "end_step": index, "length": index - start,
                             "day_start": start // STEPS_PER_DAY + 1,
                             "actions": [next(iter(tally["counts"][step]))
                                         for step in range(start, index)]})
            start = None
    return sorted(runs, key=lambda run: (-run["length"], run["start_step"]))


def opening_invariant_steps(tally):
    """How many steps, counted from step 1, every one of that player's games plays identically."""
    mask = fixed_steps(tally)
    if mask is None:
        return None
    count = 0
    for ok in mask:
        if not ok:
            break
        count += 1
    return count


def fixedness_by_day(tally, days=30):
    """Fraction of fixed steps inside each day, over that day's own step count."""
    mask = fixed_steps(tally)
    if mask is None:
        return []
    curve = []
    for day in range(1, days + 1):
        window = mask[(day - 1) * STEPS_PER_DAY: day * STEPS_PER_DAY]
        if not window:
            break
        curve.append({"day": day, "steps": len(window),
                      "fixed_fraction": round(sum(window) / len(window), 4)})
    return curve


def collect_paths(replay_dir=None, episode_list=None):
    if episode_list:
        return [pathlib.Path(line.strip()) for line in
                pathlib.Path(episode_list).read_text(encoding="utf-8").splitlines() if line.strip()]
    if replay_dir:
        return sorted(pathlib.Path(replay_dir).rglob("*.json"))
    raise SystemExit("either --replay-dir or --episode-list is required")


def iter_episodes(paths):
    """Yield one episode at a time; the corpus is gigabytes and never fits in memory together."""
    for path in paths:
        try:
            blob = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            yield {"unreadable": str(path), "error": repr(exc)[:120]}
            continue
        items = blob if isinstance(blob, list) else [blob]
        for item in items:
            if isinstance(item, dict) and "steps" in item:
                item.setdefault("id", path.stem)
                yield item


def summarise(players, min_episodes=3, min_run=3):
    table = []
    for name, tally in sorted(players.items()):
        mask = fixed_steps(tally)
        table.append({"player": name,
                      "episodes": tally["episodes"],
                      "judgable": bool(mask is not None and tally["episodes"] >= min_episodes),
                      "opening_invariant_steps": opening_invariant_steps(tally),
                      "fixed_fraction_overall": round(sum(mask) / len(mask), 4) if mask else None,
                      "steps_compared": len(mask) if mask else 0,
                      "longest_invariant_runs": invariant_runs(tally, min_length=min_run)[:5],
                      "fixedness_by_day": fixedness_by_day(tally)})
    return table


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-dir", default=None)
    parser.add_argument("--episode-list", default=None, help="file of replay paths, one per line")
    parser.add_argument("--min-episodes", type=int, default=3)
    parser.add_argument("--min-run", type=int, default=3)
    parser.add_argument("--top", type=int, default=20, help="how many players to print")
    parser.add_argument("--dump-actions", default=None,
                        help="also write one NDJSON row per seat per episode, in this same pass")
    parser.add_argument("--out", required=True, type=pathlib.Path)
    args = parser.parse_args(argv)

    paths = collect_paths(args.replay_dir, args.episode_list)
    state = {"parsed": 0, "unreadable": 0}

    def counted():
        for episode in iter_episodes(paths):
            if "unreadable" in episode:
                state["unreadable"] += 1
                continue
            state["parsed"] += 1
            yield episode

    sink = None
    if args.dump_actions:
        sink_path = pathlib.Path(args.dump_actions)
        sink_path.parent.mkdir(parents=True, exist_ok=True)
        sink = sink_path.open("w", encoding="utf-8")

    def teed(episodes):
        """Write the per-game rows while the same pass builds the tally: one 7.9 GB read, not two."""
        for episode in episodes:
            if sink:
                for seat in (0, 1):
                    row = action_cache_row(episode, seat)
                    if row:
                        sink.write(json.dumps(row, ensure_ascii=False) + "\n")
            yield episode

    try:
        players = player_step_streams(teed(counted()))
    finally:
        if sink:
            sink.close()
    table = summarise(players, min_episodes=args.min_episodes, min_run=args.min_run)
    judgable = [row for row in table if row["judgable"]]
    payload = {"kind": "replay_action_fixedness",
               "captured_at": datetime.now(timezone.utc).isoformat(),
               "source": " ".join([sys.executable, "tools/replay_action_fixedness.py", *(argv or [])]),
               "replay_files_seen": len(paths), "episodes_parsed": state["parsed"],
               "episodes_unreadable": state["unreadable"], "players_named": len(players),
               "min_episodes_to_judge": args.min_episodes,
               "players_judgable": len(judgable),
               "caveat": "fixed means 'identical across this player's own games', which is a statement "
                         "about their policy, not about the value of that action; seat identity comes "
                         "from info.TeamNames and two agents of one team appear as two names",
               "table": table}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    order = sorted(judgable, key=lambda row: (-(row["opening_invariant_steps"] or 0), row["player"]))
    print("episodes %d (unreadable %d), players named %d, judgable at >=%d games: %d"
          % (state["parsed"], state["unreadable"], len(players), args.min_episodes, len(judgable)))
    for row in order[:args.top]:
        print("  %-26s games %3d  opening fixed %5s  overall fixed %6s  longest run %s"
              % (row["player"][:26], row["episodes"], row["opening_invariant_steps"],
                 row["fixed_fraction_overall"],
                 row["longest_invariant_runs"][0]["length"] if row["longest_invariant_runs"] else 0))
    print("written:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
