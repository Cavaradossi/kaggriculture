"""Census of the step-2 rival fingerprint that `80b97ae30c0f.py:960` keys a whole-plan swap on.

The shipped byte holds exactly one entry, `_V93_ROUTE_BY_RIVAL = {(229.0, 9989): 128}`, and per `:972`
it can only fire on a season whose first two unlocked shops include YARN_STORE. Before any arm is
built, ask whether that key has a population to serve in OUR OWN online games:
  1. how many cached games match the existing entry;
  2. how many games fall in a fingerprint group seen >=3 times (rule 6: no repeated individuals, no
     mechanism claim);
  3. whether our result stratifies inside a group (rule 25: self-contrast on our own wins/losses).

Two instrument bugs were found while writing this and are fixed here rather than glossed over: the
seat-1 observation carries no `step` key, so the step is taken positionally; and
`town.unlocked_shops` is still empty at step 2 - the router reads shops at step 144, so this script
reads them there too. Zero engine games.
"""
import gzip
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, "D:/project/kaggriculture-wt/landing-20260928")
from tools import winrate_gate  # noqa: E402  reuse the repository interval, do not re-derive it

OUR_NAME = "OnlyFarms"
EPISODES = Path("replay/submissions/56662072/episodes")
EXISTING_KEY = (229.0, 9989)
FINGERPRINT_STEP = 2
SHOP_STEP = 144


def load(path):
    raw = path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def our_seats(episode):
    """Seats labelled OnlyFarms. Two of them means our byte played our byte: the rival is us."""
    return [i for i, a in enumerate(episode["info"]["Agents"]) if a.get("Name") == OUR_NAME]


def result_and_gap(episode, seat):
    ours, theirs = episode["rewards"][seat], episode["rewards"][1 - seat]
    if ours is None or theirs is None:
        return "unknown", None
    if ours > theirs:
        return "win", ours - theirs
    if ours < theirs:
        return "loss", ours - theirs
    return "draw", 0.0


def main():
    rows, dropped = [], Counter()
    for path in sorted(EPISODES.glob("*.json")):
        episode = load(path)
        seats = our_seats(episode)
        if len(seats) == 0:
            dropped["no OnlyFarms seat"] += 1
            continue
        if len(seats) == 2:
            dropped["self-play (both seats OnlyFarms)"] += 1
            continue
        seat = seats[0]
        steps = episode["steps"]
        if len(steps) <= SHOP_STEP:
            dropped["short episode"] += 1
            continue
        try:
            obs_fp = steps[FINGERPRINT_STEP][seat]["observation"]
            rival = obs_fp["farms"][1 - int(obs_fp["player"])]
            money = round(float(rival["money"]), 3)
            wheat = int(obs_fp["market"]["inventory"]["WHEAT"])
            shops = tuple((steps[SHOP_STEP][seat]["observation"].get("town", {})
                           .get("unlocked_shops") or [])[:2])
        except (KeyError, TypeError, ValueError, IndexError) as exc:
            dropped[f"unparsable: {type(exc).__name__}"] += 1
            continue
        res, gap = result_and_gap(episode, seat)
        rows.append({"file": path.name, "seat": seat, "money": money, "wheat": wheat,
                     "shops": list(shops), "yarn": "YARN_STORE" in shops,
                     "result": res, "cash_gap": gap})

    print(f"parsed {len(rows)} episodes, dropped {dict(dropped) or '{}'}")
    if not rows:
        return
    print(f"known-answer check: rows with 2 shop names at step {SHOP_STEP}:"
          f" {sum(len(r['shops']) == 2 for r in rows)}/{len(rows)};"
          f" seat split {Counter(r['seat'] for r in rows)}")
    print("shop keys: " + str(Counter(tuple(r["shops"]) for r in rows).most_common(5)))

    exact = Counter((r["money"], r["wheat"]) for r in rows)
    print(f"\ndistinct exact step-{FINGERPRINT_STEP} fingerprints: {len(exact)} over {len(rows)}"
          f" games; largest group {max(exact.values())}")
    for key, n in exact.most_common(6):
        print(f"   {key} n={n}")
    print(f"existing entry {EXISTING_KEY}: hits {exact.get(EXISTING_KEY, 0)}")

    print(f"\nYARN_STORE seasons (the only ones the branch can fire in):"
          f" {sum(r['yarn'] for r in rows)}/{len(rows)}")

    coarse = defaultdict(list)
    for r in rows:
        coarse[(round(r["money"] / 25) * 25, r["wheat"] // 100 * 100)].append(r)
    repeat = {k: v for k, v in coarse.items() if len(v) >= 3}
    print(f"coarse buckets (money 25-wide, wheat 100-wide): {len(coarse)},"
          f" {len(repeat)} with >=3 games, covering"
          f" {sum(len(v) for v in repeat.values())}/{len(rows)} games")
    print("buckets with >=3 games: our W/L/D, YARN count, mean terminal cash gap")
    for key, group in sorted(repeat.items(), key=lambda kv: -len(kv[1])):
        tally = Counter(g["result"] for g in group)
        gaps = [g["cash_gap"] for g in group if g["cash_gap"] is not None]
        mean = sum(gaps) / len(gaps) if gaps else float("nan")
        print(f"  rival money~{key[0]:>6} wheat~{key[1]:>5} n={len(group):>3}"
              f"  W{tally.get('win', 0)}/L{tally.get('loss', 0)}/D{tally.get('draw', 0)}"
              f"  yarn={sum(g['yarn'] for g in group)}  mean gap {mean:+.0f}")

    tally = Counter(r["result"] for r in rows)
    wins, losses = tally.get("win", 0), tally.get("loss", 0)
    ci = winrate_gate.wilson_ci(wins, wins + losses)
    print(f"\noverall {dict(tally)}; decided-game win share {wins / (wins + losses):.3f}"
          f" over {wins + losses} decided games, Wilson 95% [{ci[0]:.3f}, {ci[1]:.3f}]")
    Path(".scratch/rival_fingerprint_census.json").write_text(
        json.dumps(rows, indent=1), encoding="utf-8")
    print("rows written: .scratch/rival_fingerprint_census.json")


if __name__ == "__main__":
    main()
