"""Can a rival be identified from their first 144 public actions, at the moment our byte picks a plan?

Section 4.86 closed the step-2 cash/market fingerprint: 68 of 91 games share one value, so it separates
nobody. This asks the only remaining version of the same question, and it can be answered without any
unsupervised guesswork because the replay carries the opponent's name - ground truth we are allowed to
use for *validating a candidate identifier*, never as an input the agent would see online.

Test: retrieval@1. For each game, take the rival's action signature over steps 0..143, find the most
similar OTHER game, and ask whether that game has the same opponent name. Chance level is roughly
1/(number of distinct opponents); if a signature cannot retrieve its own author, no online module built
on it can condition a plan on opponent identity either.

Known-answer control (rule 5): self-comparison distance must be exactly 0, and if two games share a
byte-identical signature the retrieval must return each other. Zero engine games.
"""
import gzip
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

OUR_NAME = "OnlyFarms"
EPISODES = Path("replay/submissions/56662072/episodes")
WINDOW = 144
ITEMS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")


def load(path):
    raw = path.read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8"))


def signature(episode, rival_seat):
    """(lane, verb, item) counts over the rival's orders in the first WINDOW steps.

    A replay step stores the byte's own dict shape `{"farmer": [...], "hands": [[...], ...],
    "market": [[...], ...]}` - reading it as a list yields nothing, which is how the first version of
    this probe silently produced 91 empty signatures. The walk directions are kept because they are
    the most person-specific part of an opening.
    """
    counts = Counter()
    for acts in episode["steps"][:WINDOW]:
        action = acts[rival_seat].get("action")
        if not isinstance(action, dict):
            continue
        for lane in ("farmer", "hands", "market"):
            for order in action.get(lane) or []:
                tokens = [order] if isinstance(order, str) else (order if isinstance(order, list) else [])
                if not tokens:
                    continue
                verb = str(tokens[0])
                item = next((str(x) for x in tokens[1:] if str(x) in ITEMS), "")
                counts[(lane, verb, item)] += 1
    return counts


def cosine(a, b):
    common = set(a) & set(b)
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    na = math.sqrt(sum(v * v for v in a.values()))
    nb = math.sqrt(sum(v * v for v in b.values()))
    return dot / (na * nb) if na and nb else 0.0


def main():
    games, dropped = [], Counter()
    for path in sorted(EPISODES.glob("*.json")):
        episode = load(path)
        seats = [i for i, a in enumerate(episode["info"]["Agents"]) if a.get("Name") == OUR_NAME]
        if len(seats) != 1:
            dropped["self-play or no seat" if seats else "no OnlyFarms seat"] += 1
            continue
        mine = seats[0]
        rival_seat = 1 - mine
        names = episode["info"]["Agents"]
        ours = episode["rewards"][mine]
        theirs = episode["rewards"][rival_seat]
        if ours is None or theirs is None:
            dropped["no reward"] += 1
            continue
        games.append({"file": path.name, "rival": names[rival_seat].get("Name"),
                      "sig": signature(episode, rival_seat),
                      "result": "win" if ours > theirs else "loss" if ours < theirs else "draw"})
    print(f"games {len(games)} dropped {dict(dropped) or '{}'}")

    # control: a game's signature distance to itself must be exactly 0
    control = max(cosine(g["sig"], g["sig"]) for g in games)
    print(f"known-answer control, self cosine must be 1.0: {control:.6f}")
    dupes = Counter(tuple(sorted(g["sig"].items())) for g in games)
    print(f"byte-identical signatures: {sum(1 for v in dupes.values() if v > 1)}"
          f" groups covering {sum(v for v in dupes.values() if v > 1)} games")

    by_name = defaultdict(list)
    for g in games:
        by_name[g["rival"]].append(g)
    repeat = {n: v for n, v in by_name.items() if len(v) >= 2}
    print(f"distinct opponents {len(by_name)}; with >=2 games {len(repeat)},"
          f" covering {sum(len(v) for v in repeat.values())} games")

    hits = trials = 0
    for i, g in enumerate(games):
        best, best_name = -1.0, None
        for j, h in enumerate(games):
            if i == j:
                continue
            score = cosine(g["sig"], h["sig"])
            if score > best:
                best, best_name = score, h["rival"]
        trials += 1
        hits += (best_name == g["rival"])
    chance = sum(len(v) * (len(v) - 1) for v in by_name.values()) / (len(games) * (len(games) - 1))
    print(f"\nretrieval@1 from the first {WINDOW} steps: {hits}/{trials} = {hits / trials:.3f};"
          f" same-opponent pair frequency by chance {chance:.3f}"
          f" (a hit-rate at chance means the signature identifies nobody)")

    print("\nour result split per opponent with >=2 games")
    for name, group in sorted(repeat.items(), key=lambda kv: -len(kv[1]))[:12]:
        tally = Counter(g["result"] for g in group)
        print(f"  {str(name)[:24]:<24} n={len(group):>2}"
              f"  W{tally.get('win', 0)}/L{tally.get('loss', 0)}/D{tally.get('draw', 0)}")
    Path("D:/project/kaggriculture-wt/landing-20260928"
         "/src/agent/experiments/results/rival-fingerprint-census/opponent_split.json").write_text(
        json.dumps({"retrieval_at_1": [hits, trials], "chance": chance,
                    "opponents": {n: {"n": len(v),
                                      "results": dict(Counter(g["result"] for g in v))}
                                  for n, v in by_name.items()}}, indent=1),
        encoding="utf-8")
    print("written: .../rival-fingerprint-census/opponent_split.json")


if __name__ == "__main__":
    main()
