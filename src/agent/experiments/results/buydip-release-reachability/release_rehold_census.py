"""CARD-BUYDIP-RELEASE-REHOLD-20260929: does the released-then-re-held order actually happen in play?

The live package 36812d632b18 carries a buy-the-dip layer (source lines 6911-6953). A due release
appends a BUY_PRODUCT order, and the split block in the SAME call walks `market` and can take part of
that order back into `pending`, re-arming `since`. So `bd_released` can count units that were never
left in the market, and a deadline can be extended by the code that was supposed to honour it. The
operator's audit reproduced that in constructed state; what has not been established is the natural
frequency, and an unreachable defect is not worth a release cycle.

Measurement unit: one game of the live bytes against our base package (so the wheat price path is a
real competition, not a passive market). Mirrored seats are one observation, not two, so this runs one
seat per seed (docs/MODELING.md 8.4.2 item 4).
"""
import argparse
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

CODE_ROOT = Path(__file__).resolve().parents[5]
if not (CODE_ROOT / "tools" / "oss_ladder.py").exists():
    raise SystemExit("wrong repository root: %s" % CODE_ROOT)
sys.path.insert(0, str(CODE_ROOT))

from kaggle_environments import make  # noqa: E402
from kaggle_environments.agent import get_last_callable  # noqa: E402

PAYLOADS = Path("D:/project/kaggriculture/.research/oss_reproduce_20260921/payloads")
CANDIDATE = PAYLOADS / "36812d632b18.py"
BASE = PAYLOADS / "80b97ae30c0f.py"
BAND = (19000, 19015)


def last_callable_of(namespace):
    """The platform's rule (kaggle_environments.agent.get_last_callable) applied to a namespace.

    `get_last_callable` is not reusable here: it compiles and execs the source again in a dictionary of
    its own, so taking the entry that way yields a second copy of the package whose `_bd_apply` is not
    the one being recorded. Insertion order is what the rule reads, and a re-assigned name keeps its
    original position, which is why `kaggle_agent = ...` and `_BD_ENTRY = ...` do not become the entry.
    """
    callables = [value for value in namespace.values() if callable(value)]
    if not callables:
        raise SystemExit("no callable in the candidate namespace")
    return callables[-1]


class Layer:
    """The candidate loaded fresh, with its dip layer wrapped so each call is recorded."""

    def __init__(self, path):
        source = path.read_text(encoding="utf-8")
        self.namespace = {"__name__": "candidate_layer", "__file__": str(path)}
        exec(compile(source, str(path), "exec"), self.namespace)
        self.unpatched_entry = last_callable_of(self.namespace)
        self.report = self.namespace["_BD_REPORT"]
        self.state = self.namespace["_BD_STATE"]
        self.original = self.namespace["_bd_apply"]
        self.calls = []
        self.namespace["_bd_apply"] = self._wrapped
        self.entry = last_callable_of(self.namespace)
        if self.entry is not self.unpatched_entry:
            raise SystemExit("patching _bd_apply changed which callable is last; the entry is no longer "
                             "the one the platform would bind")

    def _wrapped(self, observation, action):
        player = int(observation["player"])
        pending_before = int(self.state.get(player, {}).get("pending", 0))
        since_before = self.state.get(player, {}).get("since")
        released_before = int(self.report.get("bd_released", 0))
        split_before = int(self.report.get("bd_split", 0))
        result = self.original(observation, action)
        pending_after = int(self.state.get(player, {}).get("pending", 0))
        released_delta = int(self.report.get("bd_released", 0)) - released_before
        self.calls.append({
            "step": int(observation["step"]),
            "pending_before": pending_before,
            "pending_after": pending_after,
            "released": released_delta,
            "split": int(self.report.get("bd_split", 0)) - split_before,
            # Units that came back into the holding pen inside the same call that released them.
            "re_held": pending_after - (pending_before - released_delta),
            "since_before": since_before,
            "since_after": self.state.get(player, {}).get("since"),
            "wheat_price": int((observation["market"]["prices"] or {}).get("WHEAT", 0)),
        })
        return result

    def reset(self):
        self.calls = []

    def __call__(self, observation, configuration=None):
        return self.entry(observation, configuration)


def play(seed, candidate_seat):
    """One game: the candidate against the base, and the candidate's own call log."""
    layer = Layer(CANDIDATE)
    base_source = BASE.read_text(encoding="utf-8")
    base_namespace = {"__name__": "base_layer", "__file__": str(BASE)}
    exec(compile(base_source, str(BASE), "exec"), base_namespace)
    base_entry = get_last_callable(base_source, path=str(BASE))
    agents = [None, None]
    agents[candidate_seat] = layer
    agents[1 - candidate_seat] = base_entry
    environment = make("kaggriculture", configuration={"seed": int(seed), "episodeSteps": 720})
    environment.run(agents)
    statuses = [str(step.get("status", "")) for step in environment.steps[-1]]
    if statuses != ["DONE", "DONE"]:
        raise SystemExit("episode did not finish cleanly on seed %s: %s" % (seed, statuses))
    cash = [int(farm["money"]) for farm in environment.steps[-1][0]["observation"]["farms"]]
    return layer.calls, cash[candidate_seat] - cash[1 - candidate_seat]


def summarise(calls):
    released_steps = [c for c in calls if c["released"] > 0]
    reheld = [c for c in released_steps if c["re_held"] > 0]
    rearmed = [c for c in reheld if c["since_after"] is not None
               and (c["since_before"] is None or c["since_after"] > c["since_before"])]
    return {
        "calls": len(calls),
        "release_steps": len(released_steps),
        "units_released": sum(c["released"] for c in released_steps),
        "release_steps_that_re_held": len(reheld),
        "units_re_held": sum(c["re_held"] for c in reheld),
        "re_holds_that_re_armed_the_deadline": len(rearmed),
        "wheat_price_at_re_hold": (statistics.fmean([c["wheat_price"] for c in reheld]) if reheld else None),
    }


def constructed_positive_control():
    """The detector must see the event, or a zero in play means nothing.

    Built the way the audit described it: a holding pen that is due for release, a wheat price above the
    recent average, and a market slot free. The release block should append 8 units and the split block
    should take some of them straight back and re-time the deadline.
    """
    layer = Layer(CANDIDATE)
    step = 300
    layer.state[0] = {"hist": [(step - k, 40) for k in range(1, 13)],
                      "pending": 8, "since": step - 6}
    observation = {"step": step, "player": 0,
                   "market": {"prices": {"WHEAT": 100}},
                   "farms": [{"money": 50000}], "private": {}}
    calls = []
    original_append = layer.calls.append
    layer.calls = calls
    layer.original.__globals__["_BD_REPORT"].update(bd_released=0, bd_split=0)
    layer({"step": step, "player": 0, "market": {"prices": {"WHEAT": 100}},
           "farms": [{"money": 50000}], "private": {}})
    del observation, original_append
    summary = summarise(calls)
    return summary


def natural_frequency(seeds):
    games = []
    for index, seed in enumerate(seeds):
        calls, margin = play(seed, index % 2)
        row = {"seed": seed, "candidate_seat": index % 2, "margin": margin}
        row.update(summarise(calls))
        games.append(row)
        print("seed %-9d seat %d margin %+7d | release steps %3d units %4d | re-held %3d steps %4d units"
              % (seed, row["candidate_seat"], margin, row["release_steps"], row["units_released"],
                 row["release_steps_that_re_held"], row["units_re_held"]), flush=True)
    return games


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--control-only", action="store_true")
    parser.add_argument("--seeds", type=int, default=16)
    parser.add_argument("--out", type=Path,
                        default=Path(__file__).resolve().parent / "release_rehold_census.json")
    args = parser.parse_args()

    control = constructed_positive_control()
    print("constructed control:", json.dumps(control))
    if args.control_only:
        return 0
    if not (control["release_steps"] and control["units_re_held"] > 0):
        raise SystemExit("the detector could not see the constructed case; the natural zero would be meaningless")

    seeds = list(range(BAND[0], BAND[0] + args.seeds))
    games = natural_frequency(seeds)
    busiest = max(game["calls"] for game in games)
    if busiest < 600:
        # The engine calls an agent once per step, so a game should log ~719 calls. Reading almost
        # nothing means the recorder is not in the path that ran, and a zero below would be meaningless.
        raise SystemExit("the recorder saw at most %d calls in a game; it is not recording the agent "
                         "that played" % busiest)
    document = {
        "kind": "buydip-release-rehold-natural-frequency",
        "recorder_call_floor_per_game": 600,
        "busiest_game_calls": busiest,
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "source": "python src/agent/experiments/results/buydip-release-reachability/release_rehold_census.py "
                  "--seeds %d" % args.seeds,
        "candidate": CANDIDATE.name,
        "opponent": BASE.name,
        "band": "%d-%d" % BAND,
        "games": len(games),
        "detector_positive_control": control,
        "totals": {key: sum(game[key] for game in games) for key in
                   ("release_steps", "units_released", "release_steps_that_re_held", "units_re_held",
                    "re_holds_that_re_armed_the_deadline")},
        "per_game": games,
    }
    args.out.write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("\ntotals:", json.dumps(document["totals"]))
    print("wrote", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
