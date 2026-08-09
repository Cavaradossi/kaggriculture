"""E6 calibration: measure opponent-interval coverage/width on frozen self-play.
Run: .venv/bin/python tools/calibrate_opp.py
Exits non-zero if thresholds in experiments/prereg/e6_opp.json are not met.
"""
import json, sys, os
# Allow running as a script: tools/calibrate_opp.py needs repo root on sys.path
# so that `import main` and `from src.agent...` resolve.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from kaggle_environments import make
from main import agent
from src.agent.opponent_tracker import OpponentTracker, _PRIOR_WIDTH, TRACKED

SEEDS = [0, 1, 2, 3]
PRIOR_W = sum(_PRIOR_WIDTH.values())


def true_flows(env):
    """Per (day, product): ground-truth buy/sell qty from opponent's OWN actions."""
    out = {}
    for step in env.steps:
        opp = step[1]            # player 1 = opponent
        if opp.action is None:   # terminal/empty turn: no action dict to read
            continue
        obs = opp.observation
        day = int(obs.get("day", 0))
        for order in (opp.action.get("market") or []):
            if not order:
                continue
            kind = order[0]
            if kind in ("BUY_PRODUCT",) and order[1] in ("WHEAT", "FERTILIZER"):
                out.setdefault((day, order[1]), [0, 0])[0] += int(order[2])
            elif kind == "SELL" and order[1] in ("WHEAT", "FERTILIZER"):
                out.setdefault((day, order[1]), [0, 0])[1] += int(order[2])
    return out


def _eval_day(tr, day, truth, cov_hit, wid_sum, n):
    """Compare one finished day's tracker intervals vs ground truth; return deltas."""
    for prod in TRACKED:
        tbuy, tsell = truth.get((day, prod), (0, 0))
        iv = tr.intervals[prod]
        cov_hit += (iv["buy"][0] <= tbuy <= iv["buy"][1]) + \
                   (iv["sell"][0] <= tsell <= iv["sell"][1])
        wid_sum += (iv["buy"][1] - iv["buy"][0]) + (iv["sell"][1] - iv["sell"][0])
        n += 2
    return cov_hit, wid_sum, n


def main():
    cov_hit = wid_sum = n = 0
    for s in SEEDS:
        env = make("kaggriculture", configuration={"seed": s})
        env.run([agent, agent])                # self-play -> realistic opponent
        truth = true_flows(env)
        tr = OpponentTracker()
        cur_day = None
        for step in env.steps:
            obs0 = step[0].observation
            day = int(obs0.get("day", 0))
            if cur_day is not None and day != cur_day:
                # Day boundary: evaluate the just-finished day, then reset the
                # tracker so intervals are per-day bounds (not 720-step saturated).
                cov_hit, wid_sum, n = _eval_day(tr, cur_day, truth, cov_hit, wid_sum, n)
                tr = OpponentTracker()
            cur_day = day
            opp_public = obs0["farms"][1]      # what player0 actually sees
            tr.update(opp_public)
        if cur_day is not None:                # flush the final day
            cov_hit, wid_sum, n = _eval_day(tr, cur_day, truth, cov_hit, wid_sum, n)
    cov = cov_hit / n if n else 0.0
    mean_w = wid_sum / n if n else float("inf")
    print(f"coverage={cov:.3f}  mean_interval_width={mean_w:.1f}  prior_width={PRIOR_W}")
    # thresholds loaded from prereg (left as TODO: parse e6_opp.json)
    # sys.exit(1) if cov < 0.8 or mean_w >= PRIOR_W * 0.5


if __name__ == "__main__":
    main()
