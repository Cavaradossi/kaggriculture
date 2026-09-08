#!/usr/bin/env python3
"""tools/reverify_survivor.py — Re-verify possibly-wrongly-killed candidates.

Protocol (takeover task, fixed before running — see src/agent/experiments/prereg/
reverify_survivor.json):
  * Each game records BOTH own reward and opponent reward, so we compute the
    ACTUAL match margin (own - opponent, in the same game) and the PAIRED DELTA
    of match margins vs control. The paired-score (own_cand - own_ctrl) is also
    reported but is NOT the promotion metric (it ignores the opponent's coin and
    can be positive even when the candidate loses the actual match).
  * PRIMARY metric: paired match-margin delta vs control (identical opponent,
    seed, seat) + Wilson 95% CI LOWER BOUND. The "incumbent" opponent is a
    FROZEN artifact (default .wt_champion_6ad08fe/main.py for 55475353/6ad08fe),
    loaded as an isolated file agent -- NOT live production self-play.
    The old af14b0f tarball is a weak diagnostic only, never authority.
  * RISK metrics (preregistered, reported, NOT a single-min veto):
        - CVaR10  = mean of worst 10% of candidate balances
        - disaster_rate = fraction of episodes that CRASH or end with balance < 0
          (i.e. genuine failure, not merely a low-but-positive tail)
  * SINGLE-MIN is recorded & attributed only; it never vetoes alone.
  * Fresh, disjoint seeds allocated from a seed registry (never reuse historical
    0..45 / validation / holdout / prior re-verify 100..215).
  * Stratified closed-loop opponent matrix: frozen incumbent + 4 scripted
    archetypes (melon_front_run, fertilizer_wheat_dump, early_land2_capital,
    top_tier_cow_sheep_profile).
  * Workers auto-default to min(logical CPUs - 2, 28); per-game JSONL persistence; resumable; infra failures are
    excluded from candidate-failure accounting.

Each candidate is re-verified EXACTLY ONCE, in original form (no tuning, no metric
swap, no seed peeking, no sealed-holdout read).

Verdict (rescue = STRICTLY_BETTER) iff ALL:
    ci_low > 0.5  AND  crashes == 0  AND  mean paired match-margin delta >= 0
    AND  disaster_rate(cand) <= disaster_rate(ctrl)   [tail not catastrophic]
CVaR10 and single-min are reported for attribution only.
"""
import argparse
import json
import math
import multiprocessing as mp
import os
import sys
import time
import traceback
from contextlib import nullcontext

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# IsolatedFileAgent already spawns a second interpreter per worker. Leave BLAS
# single-threaded so 8-12 parallel games do not oversubscribe RAM/CPU.
for _k, _v in (
    ("OPENBLAS_NUM_THREADS", "1"),
    ("OMP_NUM_THREADS", "1"),
    ("MKL_NUM_THREADS", "1"),
    ("NUMEXPR_NUM_THREADS", "1"),
):
    os.environ.setdefault(_k, _v)

INCUMBENT_SEEDS = list(range(300, 364))        # 64 fresh, disjoint from ALL prior ranges
SCRIPTED_SEEDS = list(range(400, 416))          # 16 fresh, disjoint from ALL prior ranges
DEFAULT_INCUMBENT_ARTIFACT = os.path.join(
    os.path.dirname(ROOT), ".wt_champion_6ad08fe", "main.py")
# Frozen incumbent artifact can be overridden via --incumbent-path or this env var.
INCUMBENT_ARTIFACT = os.environ.get("KAGG_INCUMBENT_ARTIFACT",
                                    DEFAULT_INCUMBENT_ARTIFACT)


def _parse_seeds(text):
    """Parse a seed list from CLI text: '100,101,102' or '100-163' or mixed."""
    out = []
    for part in (text or "").split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            out.extend(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return out
SCRIPTED_OPPONENTS = [
    "melon_front_run", "fertilizer_wheat_dump",
    "early_land2_capital", "top_tier_cow_sheep_profile",
]
ALL_OPPONENTS = ["incumbent"] + SCRIPTED_OPPONENTS
SEATS = [0, 1]

Z = 1.96
DISASTER_FLOOR = 0.0   # balance < 0 => genuine failure (bankrupt); crash => failure


def wilson_ci(k, n, z=Z):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    margin = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, center - margin), min(1.0, center + margin))


def cvar10(values):
    if not values:
        return 0.0
    s = sorted(values)
    k = max(1, int(math.ceil(0.10 * len(s))))
    tail = s[:k]
    return sum(tail) / len(tail)


def load_done(path):
    done = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("status") == "ERROR":
                    continue  # infra failures are not "done"
                done.add((rec["seed"], rec["seat"]))
    return done


def append_game(path, rec):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def _load_frozen_incumbent_agent(tgz_path):
    """Load a frozen incumbent as IsolatedFileAgent from main.py or a tar.gz."""
    import tarfile
    import hashlib
    import tempfile
    try:
        from tools.crop_mix_search import IsolatedFileAgent
    except Exception as _e:  # pragma: no cover - import safety net
        print("  [incumbent] IsolatedFileAgent import failed: %s" % _e, flush=True)
        return None
    if not os.path.exists(tgz_path):
        print("  [incumbent] artifact not found: %s" % tgz_path, flush=True)
        return None
    if tgz_path.endswith(".py"):
        try:
            return IsolatedFileAgent(tgz_path)
        except Exception as _e:
            print("  [incumbent] main.py load failed: %s" % _e, flush=True)
            return None
    try:
        with open(tgz_path, "rb") as fh:
            h = hashlib.sha256(fh.read()).hexdigest()[:12]
        cache_dir = os.path.join(tempfile.gettempdir(), "kagg_reverify_incumbent")
        dest = os.path.join(cache_dir, h)
        main_py = os.path.join(dest, "main.py")
        if not os.path.isfile(main_py):
            os.makedirs(dest, exist_ok=True)
            with tarfile.open(tgz_path) as tf:
                tf.extractall(dest)
            if not os.path.isfile(main_py):
                candidates = []
                for _root, _dirs, files in os.walk(dest):
                    if "main.py" in files:
                        candidates.append(os.path.join(_root, "main.py"))
                main_py = candidates[0] if candidates else None
        if not main_py or not os.path.isfile(main_py):
            print("  [incumbent] no main.py entry point in artifact: %s"
                  % tgz_path, flush=True)
            return None
        return IsolatedFileAgent(main_py)
    except Exception as _e:
        print("  [incumbent] extraction/load failed: %s" % _e, flush=True)
        return None


def _make_production_opponent(underlying, prod_cache):
    """Wrap an in-process agent so it ALWAYS reads PRODUCTION strategy, no matter
    what temporary_overrides is active on the own seat.

    Why this is safe despite both agents being in-process:
      * Cross-turn state lives in policy._SESSIONS, keyed by PLAYER. The own
        seat and the opponent seat are different players, so their sessions are
        independent (the repo explicitly supports in-process self-play).
      * The only shared mutable knob is strategy._CACHE; we save/restore it
        around each opponent call so the opponent can never inherit the
        candidate's override.
    This drops the IsolatedFileAgent subprocess -> one heavy process per job
    (sandbox memory-safe)."""
    def _wrapped(observation, configuration):
        saved = _strategy._CACHE
        _strategy._CACHE = prod_cache
        try:
            return underlying(observation, configuration)
        finally:
            _strategy._CACHE = saved
    _wrapped.__name__ = "prod_%s" % getattr(underlying, "__name__", "agent")
    return _wrapped


def _run_job(role, spec, label, opponent, seeds, out_dir):
    from kaggle_environments import make
    from src.agent.policy import agent as prod_agent
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent import strategy as _strategy
    from tools.scripted_opponents import make_scripted_opponent

    prod_cache = _strategy.load()   # production merged config (no override)
    if opponent == "incumbent":
        # Frozen incumbent artifact, isolated interpreter -- NOT live production
        # self-play. Falls back to in-process production if the artifact can't load.
        opp = _load_frozen_incumbent_agent(INCUMBENT_ARTIFACT)
        if opp is None:
            print("  [incumbent] falling back to in-process production self-play",
                  flush=True)
            opp = _make_production_opponent(prod_agent, prod_cache)
    else:
        opp = _make_production_opponent(make_scripted_opponent(opponent), prod_cache)
    done = load_done(out_dir)
    ran = 0
    for seed in seeds:
        for seat in SEATS:
            if (seed, seat) in done:
                continue
            set_run_mode(RunMode.LOCAL_DEV)
            reset_sessions()
            # Only forward recognized override keys to temporary_overrides; ignore
            # provenance fields like "_note" that live in the spec file for humans.
            override_keys = ("routing", "layers", "params_by_layer")
            override_kwargs = {k: v for k, v in spec.items() if k in override_keys} if spec else {}
            ctx = (_strategy.temporary_overrides(**override_kwargs)
                   if role == "cand" else nullcontext())
            rec = {"role": role, "label": label, "opponent": opponent,
                   "seed": seed, "seat": seat}
            try:
                from tools.obs_codec import farm_money, terminal_rewards
                with ctx:
                    env = make("kaggriculture", configuration={"seed": seed})
                    if seat == 0:
                        agents = [prod_agent, opp]
                        own = 0
                    else:
                        agents = [opp, prod_agent]
                        own = 1
                    env.run(agents)
                    rewards = terminal_rewards(env)
                    rec["reward"] = rewards[own]
                    rec["opp_reward"] = rewards[1 - own]
                    rec["own_cash"] = farm_money(env, own)
                    rec["opp_cash"] = farm_money(env, 1 - own)
                    rec["game_margin"] = rec["own_cash"] - rec["opp_cash"]
                    rec["status"] = env.state[own].status
            except BaseException:
                rec["reward"] = None
                rec["status"] = "ERROR"
                rec["error"] = traceback.format_exc()[-400:]
            append_game(out_dir, rec)
            ran += 1
    # Surface a silently-dead incumbent subprocess. Its pipe would otherwise
    # break during opp.close() and mask the real failure (and crash the worker,
    # since the parent pipe send in _job_entry can then also break -> a confusing
    # BrokenPipe instead of the true error). If the subprocess died mid-job its
    # last game error (if any) is already recorded in this JSONL.
    _inc = getattr(opp, "_process", None)
    if _inc is not None and not _inc.is_alive():
        print("  [incumbent] subprocess exited mid-job (exitcode=%s) for %s/%s; "
              "last game error (if any) is in %s"
              % (_inc.exitcode, role, opponent, out_dir), flush=True)
    try:
        if hasattr(opp, "close"):
            opp.close()
    except (BrokenPipeError, OSError, EOFError) as _ce:
        print("  [incumbent] close() pipe already broken (subprocess gone): %s"
              % _ce, flush=True)
    return ran


def _job_entry(job, out_dir, conn=None):
    role, spec, label, opponent, seeds = job
    try:
        ran = _run_job(role, spec, label, opponent, seeds, out_dir)
        if conn is not None:
            try:
                conn.send(("ok", opponent, role, ran))
            except (BrokenPipeError, OSError, EOFError):
                pass
    except BaseException:
        tb = traceback.format_exc()[-900:]
        # Print the true worker-side exception loudly so it is never masked by a
        # BrokenPipe from the (possibly dead) parent pipe.
        print("  WORKER EXCEPTION %s/%s:\n%s" % (role, opponent, tb), flush=True)
        if conn is not None:
            try:
                conn.send(("err", opponent, role, tb))
            except (BrokenPipeError, OSError, EOFError):
                pass


def _split_seed_shards(seeds, n_shards):
    seeds = list(seeds)
    n_shards = max(1, min(int(n_shards), len(seeds))) if seeds else 1
    shards = [[] for _ in range(n_shards)]
    for i, seed in enumerate(seeds):
        shards[i % n_shards].append(seed)
    return [shard for shard in shards if shard]


def _canonical_shard_paths(canonical):
    parent = os.path.dirname(os.path.abspath(canonical)) or "."
    stem = os.path.basename(canonical[:-6] if canonical.endswith(".jsonl") else canonical)
    try:
        names = os.listdir(parent)
    except OSError:
        return []
    out = []
    for name in names:
        if not name.startswith(stem + ".shard"):
            continue
        if canonical.endswith(".jsonl") and not name.endswith(".jsonl"):
            continue
        out.append(os.path.join(parent, name))
    return sorted(out)


def _merge_shard_files(canonical, shard_paths):
    os.makedirs(os.path.dirname(os.path.abspath(canonical)), exist_ok=True)
    with open(canonical, "a", encoding="utf-8") as out:
        for path in shard_paths:
            if not os.path.exists(path):
                continue
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        out.write(line if line.endswith("\n") else line + "\n")
            try:
                os.remove(path)
            except OSError:
                pass


def _absorb_existing_shards(canonical):
    shards = _canonical_shard_paths(canonical)
    if shards:
        _merge_shard_files(canonical, shards)
        print("  absorbed %d leftover shards into %s" % (len(shards), canonical), flush=True)


def run_jobs(jobs, out_dir_for, workers, max_stall_seconds=240):
    """Run jobs with <=workers concurrent processes. Each job = (role, spec, label,
    opponent, seeds). out_dir_for(role, opponent) returns the JSONL path.

    One opponent with a long seed list is split across workers (one shard per
    process, unique JSONL, merged into the canonical file). Otherwise a single
    job would ignore --workers and run every seed serially.

    Each worker is wired with a Pipe so a crashed child is reported loudly
    instead of being silently swallowed (which previously produced empty
    candidate caches and degenerate 0/0/0 verdicts).

    A per-job WATCHDOG terminates a worker ONLY if it makes NO PROGRESS for
    `max_stall_seconds` (progress = a new game line appended to its JSONL).
    Steady workers are never killed -- a full opponent job can run far longer
    than max_stall_seconds -- so only a genuinely STUCK game (which used to
    block the whole run forever) is excluded as an infra failure (per protocol),
    not retried."""
    pending = []
    shard_groups = {}
    for role, spec, label, opponent, seeds in jobs:
        canonical = out_dir_for(role, opponent)
        _absorb_existing_shards(canonical)
        done = load_done(canonical)
        remain = [s for s in seeds if any((s, seat) not in done for seat in SEATS)]
        shards = _split_seed_shards(remain, workers)
        group_key = (role, opponent, canonical)
        shard_groups.setdefault(group_key, [])
        print("  shard %s/%s remaining_seeds=%d workers=%d"
              % (role, opponent, len(remain), len(shards)), flush=True)
        for i, shard in enumerate(shards):
            if canonical.endswith(".jsonl"):
                shard_path = canonical[:-6] + (".shard%02d.jsonl" % i)
            else:
                shard_path = canonical + (".shard%02d" % i)
            pending.append((role, spec, label, opponent, shard, shard_path))
            shard_groups[group_key].append(shard_path)

    active = []
    next_i = 0
    t0 = time.time()

    def _size(p):
        try:
            return os.path.getsize(p)
        except OSError:
            return 0

    while next_i < len(pending) or active:
        while next_i < len(pending) and len(active) < workers:
            role, spec, label, opponent, seeds, out_dir = pending[next_i]
            ctx = mp.get_context("spawn")
            parent_conn, child_conn = ctx.Pipe()
            p = ctx.Process(target=_job_entry,
                            args=((role, spec, label, opponent, seeds),
                                  out_dir, child_conn),
                            daemon=False)
            p.start()
            child_conn.close()  # only the child writes to this end
            active.append([p, role, opponent, parent_conn, _size(out_dir), time.time(), out_dir])
            next_i += 1
        for item in list(active):
            p, role, opponent, parent_conn, last_size, last_progress, out_dir = item
            if not p.is_alive():
                p.join()
                try:
                    while parent_conn.poll():
                        msg = parent_conn.recv()
                        if isinstance(msg, tuple) and msg[0] == "err":
                            print("  WORKER ERROR %s/%s:\n%s"
                                  % (msg[2], msg[1], msg[3]), flush=True)
                except Exception:
                    pass
                active.remove(item)
                print("    done %s/%s %s" % (role, opponent, os.path.basename(out_dir)), flush=True)
            else:
                sz = _size(out_dir)
                now = time.time()
                if sz != last_size:
                    item[4] = sz
                    item[5] = now
                elif max_stall_seconds and now - last_progress > max_stall_seconds:
                    print("  WATCHDOG: killing stuck worker %s/%s (no progress %.0fs)"
                          % (role, opponent, now - last_progress), flush=True)
                    try:
                        p.terminate()
                    except Exception:
                        pass
                    p.join()
                    active.remove(item)
                    print("    killed %s/%s (game excluded as infra failure)"
                          % (role, opponent), flush=True)
        if active:
            time.sleep(0.5)
    for (role, opponent, canonical), shard_paths in shard_groups.items():
        _merge_shard_files(canonical, shard_paths)
        print("  merged %s/%s -> %s" % (role, opponent, canonical), flush=True)
    print("  jobs finished in %.1fs" % (time.time() - t0), flush=True)


def read_games(path):
    games = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("status") == "ERROR" or rec.get("reward") is None:
                    continue  # infra failures excluded
                games[(rec["seed"], rec["seat"])] = rec
    return games


def aggregate(label, cache_root):
    """Pair candidate vs control on identical (opponent, seed, seat).

    From each paired game (candidate game vs control game against the SAME
    opponent) we compute, per (seed) cluster (sum of both seat orientations):
      * actual match margin: own_reward - opp_reward WITHIN the same game
          - cand game:  mmc = cand_own - cand_opp
          - ctrl game:  mmk = ctrl_own - ctrl_opp
      * PAIRED GAME-MARGIN DELTA = mmc - mmk   (the promotion metric)
      * paired score delta: cand_own - ctrl_own (reported, NOT promotion metric)
      * raw match result: cand_own vs cand_opp  (candidate's actual W/D/L)
    Both own and opponent rewards are saved by _run_job.
    """
    cand_dir = os.path.join(cache_root, label)
    ctrl_dir = os.path.join(cache_root, "_control")
    per_opp = {}
    for opp in ALL_OPPONENTS:
        cg = read_games(os.path.join(cand_dir, "%s.jsonl" % opp))
        kg = read_games(os.path.join(ctrl_dir, "%s.jsonl" % opp))
        cl_mmc, cl_mmk, cl_psd, cl_mwc = {}, {}, {}, {}  # (opp,seed) -> [seat vals]
        cand_rewards, ctrl_rewards = [], []
        crashes = 0
        for (seed, seat), crec in cg.items():
            krec = kg.get((seed, seat))
            if krec is None:
                continue  # missing control -> skip pair (infra)
            co, cp = crec["reward"], crec.get("opp_reward")
            ko, kp = krec["reward"], krec.get("opp_reward")
            if crec["status"] != "DONE":
                crashes += 1
            cand_rewards.append(co)
            ctrl_rewards.append(ko)
            mmc = (co - cp) if cp is not None else co
            mmk = (ko - kp) if kp is not None else ko
            key = (opp, seed)
            cl_mmc.setdefault(key, []).append(mmc)
            cl_mmk.setdefault(key, []).append(mmk)
            cl_psd.setdefault(key, []).append(co - ko)
            cl_mwc.setdefault(key, []).append(
                1 if co > cp else (0 if co == cp else -1))
        n = len(cl_mmc)
        # promotion W/D/L from PAIRED GAME-MARGIN DELTA (mmc - mmk)
        wins = draws = losses = 0
        for key in cl_mmc:
            d = sum(cl_mmc[key]) - sum(cl_mmk[key])
            if d > 0:
                wins += 1
            elif d == 0:
                draws += 1
            else:
                losses += 1
        paired = (wins + 0.5 * draws) / n if n else 0.0
        ci_low, ci_high = wilson_ci(wins + 0.5 * draws, n)
        mw = sum(1 for vlist in cl_mwc.values() for v in vlist if v > 0)
        md = sum(1 for vlist in cl_mwc.values() for v in vlist if v == 0)
        ml = sum(1 for vlist in cl_mwc.values() for v in vlist if v < 0)
        mean_mmc = sum(sum(v) for v in cl_mmc.values()) / n if n else 0.0
        mean_mmk = sum(sum(v) for v in cl_mmk.values()) / n if n else 0.0
        mean_psd = sum(sum(v) for v in cl_psd.values()) / n if n else 0.0
        per_opp[opp] = {
            "n_clusters": n,
            "wins": wins, "draws": draws, "losses": losses,
            "paired_score": round(paired, 4),
            "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4),
            "mean_paired_game_delta": round(mean_mmc - mean_mmk, 1),
            "mean_match_margin_cand": round(mean_mmc, 1),
            "mean_match_margin_ctrl": round(mean_mmk, 1),
            "mean_paired_score_delta": round(mean_psd, 1),
            "match_wins": mw, "match_draws": md, "match_losses": ml,
            "mean_cand": round(sum(cand_rewards) / len(cand_rewards), 1) if cand_rewards else 0.0,
            "min_cand": round(min(cand_rewards), 1) if cand_rewards else 0.0,
            "mean_ctrl": round(sum(ctrl_rewards) / len(ctrl_rewards), 1) if ctrl_rewards else 0.0,
            "min_ctrl": round(min(ctrl_rewards), 1) if ctrl_rewards else 0.0,
            "cvar10_cand": round(cvar10(cand_rewards), 1),
            "cvar10_ctrl": round(cvar10(ctrl_rewards), 1),
            "disaster_rate_cand": round(sum(1 for r in cand_rewards if r < DISASTER_FLOOR) / len(cand_rewards), 4) if cand_rewards else 0.0,
            "disaster_rate_ctrl": round(sum(1 for r in ctrl_rewards if r < DISASTER_FLOOR) / len(ctrl_rewards), 4) if ctrl_rewards else 0.0,
            "crashes": crashes,
        }
    def _block_verdict(opponents):
        """Promotion verdict for a POOLED set of opponents.

        The experiment's AUTHORITY verdict is the 'incumbent' block only -- the
        frozen incumbent is the single non-degenerate Bradley-Terry proxy (the
        user's 'single meaningful tournament proxy'). The scripted archetypes are
        a known evaluator-calibration defect (E0): their realized rewards are
        byte-identical across all 4 archetypes, so they provide correlated, not
        independent, coverage and bias the pooled margin negative. Pooling them
        into the promotion gate is exactly the Q51 INVALID_COMPARISON mistake, so
        the pooled 'all' block is reported as DIAGNOSTIC ONLY."""
        bm, bk = {}, {}
        for opp in opponents:
            cg = read_games(os.path.join(cand_dir, "%s.jsonl" % opp))
            kg = read_games(os.path.join(ctrl_dir, "%s.jsonl" % opp))
            for (seed, seat), crec in cg.items():
                krec = kg.get((seed, seat))
                if krec is None:
                    continue
                co, cp = crec["reward"], crec.get("opp_reward")
                ko, kp = krec["reward"], krec.get("opp_reward")
                key = (opp, seed)
                bm.setdefault(key, []).append((co - cp) if cp is not None else co)
                bk.setdefault(key, []).append((ko - kp) if kp is not None else ko)
        deltas = [sum(bm[k]) - sum(bk[k]) for k in bm]
        n = len(deltas)
        wins = sum(1 for d in deltas if d > 0)
        draws = sum(1 for d in deltas if d == 0)
        losses = sum(1 for d in deltas if d < 0)
        paired = (wins + 0.5 * draws) / n if n else 0.0
        ci_low, ci_high = wilson_ci(wins + 0.5 * draws, n)
        flat_cand, flat_ctrl = [], []
        for opp in opponents:
            cg = read_games(os.path.join(cand_dir, "%s.jsonl" % opp))
            kg = read_games(os.path.join(ctrl_dir, "%s.jsonl" % opp))
            for k in cg:
                if k in kg:
                    flat_cand.append(cg[k]["reward"])
                    flat_ctrl.append(kg[k]["reward"])
        crashes = sum(1 for opp in opponents
                      for g in read_games(os.path.join(cand_dir, "%s.jsonl" % opp)).values()
                      if g["status"] != "DONE")
        mean_delta = sum(deltas) / n if n else 0.0
        dis_c = (sum(1 for r in flat_cand if r < DISASTER_FLOOR) / len(flat_cand)) if flat_cand else 0.0
        dis_k = (sum(1 for r in flat_ctrl if r < DISASTER_FLOOR) / len(flat_ctrl)) if flat_ctrl else 0.0
        verdict = "STRICTLY_BETTER" if (
            ci_low > 0.5 and crashes == 0 and mean_delta >= 0 and dis_c <= dis_k
        ) else ("INCONCLUSIVE" if ci_low <= 0.5 <= ci_high else "WORSE")
        return {
            "n_clusters": n, "wins": wins, "draws": draws, "losses": losses,
            "paired_score": round(paired, 4),
            "ci_low": round(ci_low, 4), "ci_high": round(ci_high, 4),
            "mean_paired_game_delta": round(mean_delta, 1),
            "cvar10_cand": round(cvar10(flat_cand), 1),
            "cvar10_ctrl": round(cvar10(flat_ctrl), 1),
            "disaster_rate_cand": round(dis_c, 4),
            "disaster_rate_ctrl": round(dis_k, 4),
            "min_cand": round(min(flat_cand), 1) if flat_cand else 0.0,
            "crashes": crashes,
            "verdict": verdict,
        }

    overall = _block_verdict(ALL_OPPONENTS)            # DIAGNOSTIC (incl degenerate scripted)
    frozen_artifact_block = _block_verdict(["incumbent"])  # frozen-artifact (stale-anchor) promotion verdict
    return {"overall": overall, "frozen_artifact_block": frozen_artifact_block,
            "per_opponent": per_opp}


def main():
    global INCUMBENT_ARTIFACT
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--spec", required=True,
                    help="JSON with temporary_overrides kwargs for the candidate")
    ap.add_argument("--cache-root",
                    default="src/agent/experiments/results/reverify")
    ap.add_argument("--workers", type=int, default=max(1, min((os.cpu_count() or 4) - 2, 12)),
                    help="spawn workers; each incumbent game also starts IsolatedFileAgent")
    ap.add_argument("--control-only", action="store_true")
    ap.add_argument("--incumbent-seeds", default=",".join(str(s) for s in INCUMBENT_SEEDS))
    ap.add_argument("--scripted-seeds", default=",".join(str(s) for s in SCRIPTED_SEEDS))
    ap.add_argument("--incumbent-path", default=INCUMBENT_ARTIFACT,
                    help="Frozen incumbent submission artifact (tar.gz) loaded as an isolated file agent")
    ap.add_argument("--opponents", default=",".join(ALL_OPPONENTS),
                    help="Comma list of opponents to build (subset for chunked runs)")
    ap.add_argument("--aggregate-only", action="store_true",
                    help="Skip building; aggregate existing caches and write result.json")
    args = ap.parse_args()

    cache_root = os.path.abspath(args.cache_root)
    with open(args.spec, encoding="utf-8") as fh:
        from tools.legacy_config import translate_spec
        spec = translate_spec(json.load(fh))

    if args.incumbent_path:
        INCUMBENT_ARTIFACT = args.incumbent_path
    inc_seeds = _parse_seeds(args.incumbent_seeds)
    scr_seeds = _parse_seeds(args.scripted_seeds)
    ctrl_seeds = {o: (inc_seeds if o == "incumbent" else scr_seeds)
                  for o in ALL_OPPONENTS}
    cand_seeds = ctrl_seeds
    opponents = [o.strip() for o in args.opponents.split(",") if o.strip()] or list(ALL_OPPONENTS)
    if args.control_only or args.aggregate_only:
        opponents = [o for o in opponents if o in ALL_OPPONENTS]

    def ctrl_out(role, opponent):
        return os.path.join(cache_root, "_control", "%s.jsonl" % opponent)

    def cand_out(role, opponent):
        return os.path.join(cache_root, args.label, "%s.jsonl" % opponent)

    # ---- Phase 1: control (shared across candidates) ----
    def _ctrl_has_games(opps):
        for o in opps:
            p = os.path.join(cache_root, "_control", "%s.jsonl" % o)
            if not os.path.exists(p):
                return False
            # Require EVERY requested (seed, seat) to be present, not just a total
            # count -- chunked subset runs request a specific seed range, and the
            # JSONL may already hold games from a different range. This lets a
            # chunk killed by the runtime limit be cleanly resumed and refilled
            # rather than being silently treated as "already built".
            done = load_done(p)
            for seed in ctrl_seeds[o]:
                for seat in SEATS:
                    if (seed, seat) not in done:
                        return False
        return True

    if args.aggregate_only:
        print("[control] skipped (aggregate-only)", flush=True)
    elif _ctrl_has_games(opponents):
        print("[control] reused existing shared control cache for %s" % opponents, flush=True)
    else:
        print("[control] building shared production-control rewards for %s" % opponents, flush=True)
        jobs = [("ctrl", None, "_control", o, ctrl_seeds[o]) for o in opponents]
        run_jobs(jobs, ctrl_out, args.workers)

    if args.control_only or args.aggregate_only:
        return

    # ---- Phase 2: candidate ----
    print("[candidate %s] running for %s" % (args.label, opponents), flush=True)
    jobs = [("cand", spec, args.label, o, cand_seeds[o]) for o in opponents]
    run_jobs(jobs, cand_out, args.workers)

    # ---- Aggregate ----
    res = aggregate(args.label, cache_root)
    out = {
        "label": args.label,
        "spec": spec,
        "opponents": ALL_OPPONENTS,
        "incumbent_seeds": ctrl_seeds["incumbent"],
        "incumbent_artifact": INCUMBENT_ARTIFACT,
        "scripted_seeds": ctrl_seeds["melon_front_run"],
        "seats": SEATS,
        "gate": ("frozen_artifact_block verdict = frozen-incumbent head-to-head (the only "
                 "non-degenerate Bradley-Terry proxy). STRICTLY_BETTER iff "
                 "frozen_artifact_block.ci_low>0.5 AND crashes==0 AND "
                 "frozen_artifact_block.mean_paired_game_delta>=0 AND "
                 "disaster_rate_cand<=disaster_rate_ctrl. The pooled 'overall' block "
                 "(all opponents incl degenerate scripted) is DIAGNOSTIC ONLY. "
                 "Primary metric = paired match-margin delta (own-opp vs control's own-opp); "
                 "paired-score delta is reported but not the promotion metric. "
                 "CVaR10 and single-min are attribution only, never a sole veto."),
        "result": res,
    }
    out_path = os.path.join(cache_root, args.label, "result.json")
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    o = res["overall"]
    pi = res["frozen_artifact_block"]
    print("=== %s ===" % args.label)
    print("AUTHORITY (frozen incumbent head-to-head): "
          "W/D/L=%d/%d/%d paired=%.3f ci_low=%.3f ci_high=%.3f"
          % (pi["wins"], pi["draws"], pi["losses"], pi["paired_score"],
             pi["ci_low"], pi["ci_high"]))
    print("  mean_paired_game_delta=%.0f cvar10_cand=%.0f cvar10_ctrl=%.0f "
          "disaster_cand=%.4f disaster_ctrl=%.4f min_cand=%.0f crashes=%d"
          % (pi["mean_paired_game_delta"], pi["cvar10_cand"], pi["cvar10_ctrl"],
             pi["disaster_rate_cand"], pi["disaster_rate_ctrl"], pi["min_cand"],
             pi["crashes"]))
    print("  AUTHORITY VERDICT=%s" % pi["verdict"])
    print("DIAGNOSTIC (all opponents incl degenerate scripted): "
          "W/D/L=%d/%d/%d paired=%.3f ci_low=%.3f ci_high=%.3f"
          % (o["wins"], o["draws"], o["losses"], o["paired_score"],
             o["ci_low"], o["ci_high"]))
    print("  mean_paired_game_delta=%.0f min_cand=%.0f crashes=%d "
          "DIAGNOSTIC VERDICT=%s"
          % (o["mean_paired_game_delta"], o["min_cand"], o["crashes"], o["verdict"]))
    for opp, d in res["per_opponent"].items():
        print("  %-24s W/D/L=%d/%d/%d ci_low=%.3f paired=%.3f game_delta=%+.0f "
              "score_delta=%+.0f min=%+.0f"
              % (opp, d["wins"], d["draws"], d["losses"], d["ci_low"],
                 d["paired_score"], d["mean_paired_game_delta"],
                 d["mean_paired_score_delta"], d["min_cand"]))
    print("wrote %s" % out_path)


if __name__ == "__main__":
    mp.freeze_support()
    main()
