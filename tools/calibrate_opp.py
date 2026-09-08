"""E6 calibration: measure opponent-interval coverage/width on frozen self-play.

Run: .venv/bin/python tools/calibrate_opp.py
Exits non-zero if the thresholds in experiments/prereg/e6_opp.json are not met.

INDEX ALIGNMENT (this is the subtle part -- getting it wrong silently shifts
every measurement by one turn):

  kaggle_environments assigns the submitted action onto the live state, runs the
  interpreter, and only THEN snapshots. So `env.steps[i+1][p].action` is the
  action that PRODUCED `env.steps[i+1]`, i.e. it was executed during the
  transition obs_i -> obs_{i+1}, while the interpreter's step counter read `i`.

  Therefore, for transition i:
      executed orders   = env.steps[i+1][p].action["market"]
      town consumption  = _town_consume(step=i, town=obs_i.town)
      execution day     = i // TURNS_PER_DAY
  Ground truth is attributed by EXECUTION day for the same reason; keying it off
  obs.day at the recording index misfiles every end-of-day trade.
"""
import json, sys, os, time
# Allow running as a script: tools/calibrate_opp.py needs repo root on sys.path
# so that `import main` and `from src.agent...` resolve.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kaggle_environments import make
from src.agent.policy import agent
from src.agent.opponent_tracker import OpponentTracker, _PRIOR_WIDTH, TRACKED
from src.agent.constants import TURNS_PER_DAY

SEEDS = [0, 1, 2, 3]
# Mean UNINFORMED width per interval. Each product contributes 2 intervals
# (buy, sell) of equal prior width, so the per-interval mean is the mean of
# _PRIOR_WIDTH -- NOT its sum. Comparing a per-interval mean width against the
# summed prior was an apples-to-oranges test that let a hollow tracker pass.
PRIOR_MEAN_W = sum(_PRIOR_WIDTH.values()) / len(_PRIOR_WIDTH)
PREREG = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "src", "agent", "experiments", "prereg", "e6_opp.json")


def _thresholds():
    with open(PREREG) as f:
        return json.load(f)["thresholds"]


def _market_orders(agent_state):
    a = agent_state.action
    return (a.get("market") or []) if isinstance(a, dict) else []


def true_day_flows(env):
    """Ground truth {(day, product): [buy, sell]} from the opponent's OWN orders,
    attributed to the day the orders were EXECUTED."""
    out = {}
    for i in range(len(env.steps) - 1):
        day = i // TURNS_PER_DAY
        for order in _market_orders(env.steps[i + 1][1]):
            if not isinstance(order, (list, tuple)) or len(order) < 3:
                continue
            kind, item = order[0], order[1]
            if item not in TRACKED:
                continue
            if kind == "BUY_PRODUCT":
                out.setdefault((day, item), [0, 0])[0] += int(order[2])
            elif kind == "SELL":
                out.setdefault((day, item), [0, 0])[1] += int(order[2])
    return out


def _eval_day(tr, day, truth, acc):
    """Compare one finished day's intervals vs ground truth; accumulate stats."""
    for prod in TRACKED:
        tbuy, tsell = truth.get((day, prod), (0, 0))
        iv = tr.intervals[prod]
        for side, tval in (("buy", tbuy), ("sell", tsell)):
            lo, hi = iv[side]
            acc["cov"] += 1 if lo <= tval <= hi else 0
            acc["wid"] += hi - lo
            acc["n"] += 1
            # Anti-false-green guard: coverage alone is satisfiable by a wide
            # interval that learned nothing. The conservation signal claims the
            # LOWER bound is the exact recovered gross flow, so track how far
            # the point estimate actually sits from truth, and count the
            # non-trivial cases (truth > 0) separately.
            acc["mae"] += abs(lo - tval)
            acc["exact"] += 1 if lo == tval else 0
            if tval > 0:
                acc["nz_n"] += 1
                acc["nz_exact"] += 1 if lo == tval else 0
            acc["per"].setdefault((prod, side), [0, 0.0, 0])
            row = acc["per"][(prod, side)]
            row[0] += 1 if lo <= tval <= hi else 0
            row[1] += hi - lo
            row[2] += 1
            if not (lo <= tval <= hi) and len(acc["miss"]) < 10:
                acc["miss"].append((day, prod, side, tval, lo, hi))


def main():
    th = _thresholds()
    acc = {"cov": 0, "wid": 0.0, "n": 0, "per": {}, "miss": [],
           "mae": 0.0, "exact": 0, "nz_n": 0, "nz_exact": 0}
    durations = []

    for s in SEEDS:
        env = make("kaggriculture", configuration={"seed": s})
        env.run([agent, agent])                # self-play -> realistic opponent
        truth = true_day_flows(env)
        tr = OpponentTracker()
        cur_day = None

        for i in range(len(env.steps) - 1):
            obs_now = env.steps[i][0].observation
            if not obs_now.get("market"):
                continue                       # pre-initialization frame
            day = i // TURNS_PER_DAY
            # Fold in the transition that straddles the boundary BEFORE closing
            # the day, then open a new window keeping the inventory baseline.
            if cur_day is not None and day != cur_day:
                _eval_day(tr, cur_day, truth, acc)
                tr.start_new_window()
            cur_day = day

            t0 = time.perf_counter()
            tr.update(
                obs_now["farms"][1],           # what player 0 actually sees
                market=obs_now["market"],
                own_orders=_market_orders(env.steps[i + 1][0]),
                town=obs_now.get("town"),
                step=i,
            )
            durations.append((time.perf_counter() - t0) * 1000.0)

        if cur_day is not None:                # flush the final day
            _eval_day(tr, cur_day, truth, acc)

    cov = acc["cov"] / acc["n"] if acc["n"] else 0.0
    mean_w = acc["wid"] / acc["n"] if acc["n"] else float("inf")
    durations.sort()
    p99 = durations[int(len(durations) * 0.99)] if durations else 0.0

    exact_rate = acc["exact"] / acc["n"] if acc["n"] else 0.0
    nz_rate = acc["nz_exact"] / acc["nz_n"] if acc["nz_n"] else float("nan")
    print(f"seeds={SEEDS} intervals_scored={acc['n']}")
    print(f"coverage={cov:.3f}  mean_interval_width={mean_w:.1f}  "
          f"prior_mean_width={PRIOR_MEAN_W:.0f}  p99_update_ms={p99:.4f}")
    print(f"point_estimate: exact={exact_rate:.3f}  mae={acc['mae'] / max(1, acc['n']):.3f}  "
          f"exact_on_nonzero={nz_rate:.3f} (n={acc['nz_n']})")
    for key in sorted(acc["per"]):
        hit, wid, n = acc["per"][key]
        print(f"   {key[0]:<10} {key[1]:<4} coverage={hit / n:.3f} "
              f"mean_width={wid / n:.1f}  (n={n})")
    for m in acc["miss"]:
        print("   MISS day=%d %s %s truth=%d interval=[%s, %s]" % m)

    cov_ok = cov >= th["coverage_lower_bound"]
    wid_ok = mean_w < PRIOR_MEAN_W * th["width_narrowing_factor"]
    p99_ok = p99 <= th["p99_update_budget_ms"]
    print(f"PASS coverage={cov_ok} width={wid_ok} p99={p99_ok}")
    if not (cov_ok and wid_ok and p99_ok):
        print("E6 CALIBRATION FAILED")
        sys.exit(1)
    print("E6 CALIBRATION OK")


if __name__ == "__main__":
    main()
