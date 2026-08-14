"""Run paired candidate vs baseline games. Overrides wrap env.run, not only make()."""
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from src.agent.contracts import RunMode, set_run_mode  # noqa: E402
from src.agent.policy import reset_sessions  # noqa: E402
from src.agent.strategy import temporary_overrides  # noqa: E402
from tools.core_planner_v2.opponents import WORKTREES, isolated, sell_wrapper  # noqa: E402


def _inprocess_agent():
    from main import agent
    return agent


def run_episode(candidate_layers, opponent_id, seed, candidate_first, baseline=False):
    """One full 720-step game. Returns reward pair, status, wall, p99 samples."""
    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    opp_handle = None
    cand_layers = {"capital_planner_v2": False, "deadline_scheduler_v2": False}
    if not baseline:
        cand_layers.update(candidate_layers or {})
    try:
        if opponent_id in WORKTREES:
            opp_handle = isolated(WORKTREES[opponent_id])
            opp = opp_handle
        elif opponent_id in ("reactive_market_bot", "glut_bot", "withhold_bot"):
            policy = opponent_id.split("_")[0]
            if opponent_id.startswith("reactive"):
                policy = "reactive"
            elif opponent_id.startswith("glut"):
                policy = "glut"
            else:
                policy = "withhold"
            opp_handle = isolated(WORKTREES["head_file"])
            opp = sell_wrapper(opp_handle, policy)
        elif opponent_id in ("head_layers_off", "cap1"):
            # In-process opponent with production or cap1 override, applied per call
            # inside the same env.run wrap below via a nested callable.
            from main import agent as head_agent

            def opp(obs, cfg, _agent=head_agent, _cap1=(opponent_id == "cap1")):
                extra = {"staged_cap2": False} if _cap1 else {}
                extra.update({
                    "capital_planner_v2": False,
                    "deadline_scheduler_v2": False,
                })
                with temporary_overrides(layers=extra):
                    return _agent(obs, cfg)

            opp_handle = None
        else:
            raise ValueError("unknown opponent %r" % opponent_id)

        from main import agent as cand_agent

        def cand(obs, cfg, _agent=cand_agent, _layers=cand_layers):
            with temporary_overrides(layers=_layers):
                return _agent(obs, cfg)

        agents = [cand, opp] if candidate_first else [opp, cand]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        t0 = time.perf_counter()
        # Contract: wrap env.run (and per-call agent), not only make().
        with temporary_overrides(layers=cand_layers):
            env.run(agents)
        wall = time.perf_counter() - t0
        own = 0 if candidate_first else 1
        other = 1 - own
        return {
            "seed": int(seed),
            "opponent": opponent_id,
            "seat": own,
            "candidate_first": bool(candidate_first),
            "baseline": bool(baseline),
            "reward": float(env.state[own].reward),
            "opp_reward": float(env.state[other].reward),
            "status": str(env.state[own].status),
            "opp_status": str(env.state[other].status),
            "wall_s": wall,
            "crash": str(env.state[own].status) == "ERROR"
            or str(env.state[other].status) == "ERROR",
            "illegal": False,
        }
    except Exception:
        return {
            "seed": int(seed),
            "opponent": opponent_id,
            "seat": 0 if candidate_first else 1,
            "candidate_first": bool(candidate_first),
            "baseline": bool(baseline),
            "reward": 0.0,
            "opp_reward": 0.0,
            "status": "ERROR",
            "opp_status": "ERROR",
            "wall_s": 0.0,
            "crash": True,
            "illegal": True,
            "error": traceback.format_exc(),
        }
    finally:
        if opp_handle is not None:
            try:
                opp_handle.close()
            except Exception:
                pass


def paired_delta(cand_row, base_row):
    cand_m = cand_row["reward"] - cand_row["opp_reward"]
    base_m = base_row["reward"] - base_row["opp_reward"]
    return cand_m - base_m
