"""RESEARCH 4.43 risk probe: does the challenger's deeper layer tail fit inside actTimeout?

The card's gate is coins, but a package that spends its turn budget does not get to play. The challenger
carries 13 layer bindings that the in-slot byte does not (the cha20 chain ending in `ig_agent`), and every
layer is a Python call on the hot path, so the tail is a latency risk before it is a strategy question.
The brief defers the latency CHECK to release verification; this is not that check, it is a cheap ceiling
probe run now so that a timeout surprise cannot arrive after the panel has already spent 45 minutes.

Method: play the byte against the base at a block of seeds that has no rows in the ladder cache, wrapping
only the timed agent with two `perf_counter` reads (no logic change), and report the distribution of
per-call wall time. Caveat: this ran while the 513-cluster panel was using 12 workers on the same machine,
so these numbers are an upper bound, not the quiet-machine figure.
"""

import json
import os
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

os.environ["PYTHONHASHSEED"] = "0"
CODE_ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(CODE_ROOT))

from kaggle_environments import make  # noqa: E402
from tools import oss_ladder  # noqa: E402

CANDIDATE = "36812d632b18"
OPPONENT = "80b97ae30c0f"
SEEDS = [19900, 19901, 19902, 19903]
EPISODE_STEPS = 720


def rows_for(seed):
    """Cache rows whose filename carries this seed: names are <left>__<right>__<seed>__<seat>.json.

    A glob pattern here was wrong twice over (`*__19900_*.json` also matches seed 199001), and a probe
    that silently counts someone else's rows would report "block not free" for the wrong reason.
    """
    hits = []
    for path in oss_ladder.CACHE.glob("*.json"):
        parts = path.stem.split("__")
        if len(parts) >= 3 and parts[2] == str(seed):
            hits.append(path)
    return hits


def timed(entry, sink):
    def wrapper(observation, configuration=None):
        start = time.perf_counter()
        action = entry(observation, configuration)
        sink.append((time.perf_counter() - start) * 1000.0)
        return action
    return wrapper


def play(seat):
    """One episode with the challenger in `seat`; returns its per-call times and the engine timeout."""
    ours = oss_ladder.kaggle_entry(oss_ladder.resolve(CANDIDATE))
    theirs = oss_ladder.kaggle_entry(oss_ladder.resolve(OPPONENT))
    calls = []
    agents = [None, None]
    agents[seat] = timed(ours, calls)
    agents[1 - seat] = theirs
    env = make("kaggriculture", configuration={"episodeSteps": EPISODE_STEPS, "seed": SEEDS[seat % 2]},
               debug=False)
    env.run(agents)
    # The engine compares its own measured duration against configuration.actTimeout
    # (kaggle_environments/core.py:631), so that is the number to report against.
    timeout = getattr(env.configuration, "actTimeout", None)
    return calls, timeout


def dist(calls):
    ordered = sorted(calls)
    def pct(q):
        return round(ordered[min(len(ordered) - 1, int(q * len(ordered)))], 2)
    return {
        "calls": len(calls),
        "mean_ms": round(statistics.fmean(calls), 2),
        "p50_ms": pct(0.50), "p95_ms": pct(0.95), "p99_ms": pct(0.99),
        "max_ms": round(max(calls), 2),
        "sum_seconds": round(sum(calls) / 1000.0, 2),
        "over_500ms": sum(1 for c in calls if c > 500),
        "over_1000ms": sum(1 for c in calls if c > 1000),
    }


def main():
    pre = {str(seed): len(rows_for(seed)) for seed in SEEDS}
    print("cache rows already on the probe seeds (must be 0):", pre)
    if any(pre.values()):
        print("STOP: the probe block is not empty; refusing to mix a timing run with panel evidence.")
        return 1
    out = {"kind": "research-4.43-latency-ceiling-probe",
           "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "source": "python src/agent/experiments/results/v9-3-ig-agent-challenger/latency_probe.py",
           "caveat": "measured while the 513-cluster panel held 12 workers on this machine; upper bound",
           "candidate": CANDIDATE, "opponent": OPPONENT, "probe_seeds": SEEDS,
           "cache_rows_on_probe_seeds": pre, "episodes": []}
    for seat in (0, 1):
        calls, act_timeout = play(seat)
        row = {"seat": seat, "act_timeout_seconds": act_timeout, **dist(calls)}
        out["episodes"].append(row)
        print("challenger in seat %d: %d calls, mean %sms p95 %sms max %sms over 1s: %d (actTimeout %s)" % (
            seat, row["calls"], row["mean_ms"], row["p95_ms"], row["max_ms"],
            row["over_1000ms"], act_timeout))
    post = {str(seed): len(rows_for(seed)) for seed in SEEDS}
    out["cache_rows_after"] = post
    print("cache rows after the probe (must still be 0):", post)
    target = Path(__file__).with_name("latency_probe.json")
    target.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
