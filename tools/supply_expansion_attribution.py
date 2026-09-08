"""Q55 -- option_consumer v3 adaptive crop-cap push: 3-arm attribution + promotion gate.

Reuses the Q53 trace machinery (TraceRecorder / instrument_engine / frozen-artifact
loader / schema q53-trace-v1) generalized to a 3-ARM candidate comparison:

    control        all option_consumer layers OFF  (production baseline)
    v1_crop_push   option_consumer ON (fixed crop-cap push; mirror Q54 v1_full)
    v3_adaptive    option_consumer_v3 ON (opponent-conditioned DYNAMIC crop caps
                   + v1 land/hands push; the tested candidate)

Phase A (this tool, offline, fixed opponent): per-arm paired (own_cash, opp_cash,
margin) vs control, 64-cluster mean + Wilson95 CI, on BOTH opponents:
  * weak opponent  af14b0f (55455634)  -> externality check (v1 gave +637 opp cash)
  * strong champion 55475353 (6ad08fe) -> margin-preservation check (v1 gave +1699)

Core criteria (prereg Q55):
  C1 preserve margin:  margin_delta[v3](strong) >= margin_delta[v1](strong)
  C2 no weak-opp externality:  opp_cash_delta[v3](weak) <= 0
  C3 still positive vs production:  margin_delta[v3](strong) > 0

Phase B (separate, only if Phase A passes): tools/winrate_gate.py --mode file
(BLUEPRINT double gate W/D/L, STRICTLY_BETTER).

Override keys are FROZEN in ARMS (pre-registered) and NOT adapted to results.
Run:
    ./.venv/bin/python tools/supply_expansion_attribution.py --smoke
    ./.venv/bin/python tools/supply_expansion_attribution.py \
        --cache-root src/agent/experiments/results/attribution_q55 \
        --incumbent-seeds 300-363 --incumbent-path dist/sub-FERT-PAIR-001-af14b0f.tar.gz --workers 2
    ./.venv/bin/python tools/supply_expansion_attribution.py --aggregate-only \
        --cache-root src/agent/experiments/results/attribution_q55
"""
import argparse
import gzip
import importlib.util
import json
import os
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _load_trace_attribution():
    """Load the Q53 trace module without relying on package layout."""
    spec = importlib.util.spec_from_file_location(
        "q53_trace", os.path.join(ROOT, "tools", "expansion_trace_attribution.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


trace_attribution = _load_trace_attribution()
TraceRecorder = trace_attribution.TraceRecorder
instrument_engine = trace_attribution.instrument_engine
_traced_interpreter = trace_attribution._traced_interpreter
_load_frozen_artifact_agent = trace_attribution._load_frozen_artifact_agent
_animal_fields_available = trace_attribution._animal_fields_available
_artifact_sha = trace_attribution._artifact_sha
_parse_seeds = trace_attribution._parse_seeds
summarize_trace = trace_attribution.summarize_trace

SCHEMA_VERSION = "q55-trace-v1"
SCOPE_LIMIT = (
    "Phase A: 3-arm offline attribution of fixed_expansion_targets v3 against a FIXED "
    "opponent (weak af14b0f AND strong champion 55475353). Causal claim is scoped "
    "to each fixed opponent (per Q53 6-point #1, leakage magnitude does not "
    "generalize across opponent strength) -- but v3's whole design is opponent-"
    "conditioned, so the weak-vs-strong contrast is the intended test, not a "
    "generalization violation. NO promotion from Phase A alone; Phase B "
    "(tools/winrate_gate.py) is required and is gated on Phase A passing."
)
OVERRIDE_KEYS = ("routing", "layers", "params_by_layer")

# Baseline (production) caps -- informational; v3 reads these from its params.
# Each arm's override layers is EXPLICIT AND COMPLETE (all three fixed_expansion_targets
# flags set) so the recorded spec_override unambiguously states the intended
# isolation and the smoke layer-check can verify it. temporary_overrides merges
# these over strategy.json, so explicitly disabling the siblings is a no-op vs
# the default but makes the per-arm contract self-documenting.
CONTROL_LAYERS = {"fixed_expansion_targets": False, "reserve_guarded_expansion": False,
                  "supply_conditioned_expansion": False}
FIXED_EXPANSION_LAYERS = {"fixed_expansion_targets": True, "reserve_guarded_expansion": False,
             "supply_conditioned_expansion": False}
SUPPLY_EXPANSION_LAYERS = {"fixed_expansion_targets": False, "reserve_guarded_expansion": False,
             "supply_conditioned_expansion": True}

ARMS = {
    "control": {
        "routing": "hungarian",
        "layers": dict(CONTROL_LAYERS),
        "params_by_layer": {},
        "desc": "all fixed_expansion_targets layers OFF (production baseline)",
    },
    "v1_crop_push": {
        "routing": "hungarian",
        "layers": dict(FIXED_EXPANSION_LAYERS),
        "params_by_layer": {"fixed_expansion_targets": {}},
        "desc": "fixed_expansion_targets ON (fixed crop-cap push; mirror Q54 v1_full) -- v3's baseline",
    },
    "v3_adaptive": {
        "routing": "hungarian",
        "layers": dict(SUPPLY_EXPANSION_LAYERS),
        "params_by_layer": {"supply_conditioned_expansion": {}},
        "desc": "supply_conditioned_expansion ON (opponent-conditioned dynamic crop caps "
                "+ v1 land/hands push) -- tested candidate",
    },
}
ARM_ORDER = ["control", "v1_crop_push", "v3_adaptive"]
_ANIMALS_OK = True  # re-probed in run_episode


def trace_path(cache_root, arm, seed, seat):
    return os.path.join(cache_root, "traces", arm,
                        "seed%d_seat%d.jsonl.gz" % (seed, seat))


def run_episode(arm, seed, seat, opp, artifact_sha, turn_snapshots, out_path):
    """Run ONE traced episode for `arm` and write its trace atomically."""
    global _ANIMALS_OK
    from kaggle_environments import make
    from src.agent.policy import agent as prod_agent
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from src.agent import strategy as _strategy
    from src.agent.planner_day import decide as _decide  # noqa: F401 (ensures import side-effects)

    spec = ARMS[arm]
    _ANIMALS_OK = _animal_fields_available()
    rec = TraceRecorder(seed, seat, arm, turn_snapshots=turn_snapshots)
    override = {k: spec.get(k) for k in OVERRIDE_KEYS}
    ctx = _strategy.temporary_overrides(
        routing=override.get("routing"),
        layers=override.get("layers") or {},
        params_by_layer=override.get("params_by_layer") or {})

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    summary = {"arm": arm, "seed": seed, "seat": seat}
    try:
        with ctx:
            env = make("kaggriculture", configuration={"seed": seed})
            env.interpreter = _traced_interpreter(env.interpreter, rec)
            agents = [prod_agent, opp] if seat == 0 else [opp, prod_agent]
            own = seat
            with instrument_engine(rec):
                env.run(agents)
            own_reward = float(env.state[own].reward or 0.0)
            opp_reward = float(env.state[1 - own].reward or 0.0)
            farms = env.state[0].observation.farms
            summary.update({
                "status": env.state[own].status,
                "own_final_cash": float(farms[own]["money"]),
                "opp_final_cash": float(farms[1 - own]["money"]),
                "engine_state_own_reward": own_reward,
                "engine_state_opp_reward": opp_reward,
                "own_final_margin": float(farms[own]["money"]) - float(farms[1 - own]["money"]),
                "turns_recorded": rec.snapshots,
                "rows": len(rec.rows),
            })
    except BaseException:
        summary.update({"status": "ERROR", "error": traceback.format_exc()[-800:]})

    header = {
        "kind": "header",
        "schema_version": SCHEMA_VERSION,
        "scope_limit": SCOPE_LIMIT,
        "causal_claim": True,  # scoped -- see SCOPE_LIMIT; Phase A is arm-vs-control attribution
        "causal_scope": "fixed opponent only (per Q53 6-point #1); v3 is opponent-conditioned so weak-vs-strong contrast is the intended test",
        "phase_a_criteria": {
            "C1_preserve_margin_vs_v1_strong": "margin_delta[v3](strong) >= margin_delta[v1](strong)",
            "C2_no_weak_opp_externality": "opp_cash_delta[v3](weak) <= 0",
            "C3_positive_vs_production_strong": "margin_delta[v3](strong) > 0",
        },
        "episode_id": rec.episode_id,
        "arm": arm,
        "arm_desc": spec["desc"],
        "seed": seed,
        "seat": seat,
        "own_player": seat,
        "opponent": "frozen_artifact",
        "opponent_artifact": os.path.relpath(INCUMBENT_ARTIFACT, ROOT),
        "opponent_artifact_sha256_12": artifact_sha,
        "turns_per_day": rec.tpd,
        "turn_snapshots": turn_snapshots,
        "animal_fields": "available" if _ANIMALS_OK else "unavailable",
        "day_boundary": "turn snapshot taken AFTER interpreter(); is_day_boundary=true "
                        "rows are AFTER engine _end_of_day",
        "cash_source": 'farms[player]["money"] engine state snapshot (no ledger rebuild)',
        "opponent_balance_source": "full offline env state (both farms)",
        "spec_override": override,
    }
    end = dict(summary)
    end["kind"] = "episode_end"

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    tmp = out_path + ".tmp"
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        fh.write(json.dumps(header) + "\n")
        for row in rec.rows:
            fh.write(json.dumps(row) + "\n")
        fh.write(json.dumps(end) + "\n")
    os.replace(tmp, out_path)
    return summary


INCUMBENT_ARTIFACT = None


def _run_seed_chunk(seeds, seats, arms, cache_root, artifact_path, turn_snapshots, conn=None):
    global INCUMBENT_ARTIFACT
    INCUMBENT_ARTIFACT = artifact_path
    done, failed = 0, 0
    try:
        sha = _artifact_sha(artifact_path)
        opp = _load_frozen_artifact_agent(artifact_path)
        if opp is None:
            msg = ("frozen artifact failed to load: %s -- refusing to fall back to "
                   "production self-play" % artifact_path)
            print("  [artifact] %s" % msg, flush=True)
            if conn is not None:
                _safe_send(conn, ("err", msg))
            return 0, 0
        try:
            for seed in seeds:
                for seat in seats:
                    for arm in arms:
                        out = trace_path(cache_root, arm, seed, seat)
                        if os.path.exists(out):
                            continue
                        t0 = time.time()
                        s = run_episode(arm, seed, seat, opp, sha, turn_snapshots, out)
                        ok = s.get("status") == "DONE"
                        done += 1
                        failed += 0 if ok else 1
                        print("  [%s] seed=%d seat=%d %s margin=%s (%.1fs)"
                              % (arm, seed, seat, s.get("status"),
                                 s.get("own_final_margin"), time.time() - t0), flush=True)
                        if not ok:
                            print("     error: %s" % str(s.get("error"))[-400:], flush=True)
        finally:
            try:
                if hasattr(opp, "close"):
                    opp.close()
            except (BrokenPipeError, OSError, EOFError) as exc:
                print("  [artifact] close() pipe broken: %s" % exc, flush=True)
    except BaseException:
        tb = traceback.format_exc()
        print("WORKER EXCEPTION:\n%s" % tb, flush=True)
        if conn is not None:
            _safe_send(conn, ("err", tb[-800:]))
        return done, failed
    if conn is not None:
        _safe_send(conn, ("ok", done, failed))
    return done, failed


def _safe_send(conn, payload):
    try:
        conn.send(payload)
    except (BrokenPipeError, OSError, EOFError):
        pass


def run_all(seeds, seats, arms, cache_root, artifact_path, turn_snapshots, workers=1):
    if workers and workers > 1:
        import multiprocessing as mp
        ctx = mp.get_context("spawn")
        n = max(1, workers)
        chunks = [seeds[i::n] for i in range(n)]
        conns = []
        procs = []
        for ch in chunks:
            pconn, cconn = ctx.Pipe()
            conns.append(pconn)
            p = ctx.Process(target=_run_seed_chunk,
                            args=(ch, seats, arms, cache_root, artifact_path, turn_snapshots, cconn))
            p.start()
            procs.append(p)
        for p in procs:
            p.join()
        for p in procs:
            if p.exitcode != 0:
                print("  [warn] worker exitcode=%s" % p.exitcode, flush=True)
        return
    _run_seed_chunk(seeds, seats, arms, cache_root, artifact_path, turn_snapshots)


# --------------------------------------------------------------------------- #
# aggregation
# --------------------------------------------------------------------------- #
def _read_summary(cache_root, arm, seed, seat):
    p = trace_path(cache_root, arm, seed, seat)
    if not os.path.exists(p):
        return None
    try:
        return summarize_trace(p)
    except Exception:
        return None


def _boot_ci(values, n=2000, seed=12345):
    """Percentile bootstrap 95% CI for the mean. Returns (lo, hi) or None.

    The prereg claimed Wilson/CI; for continuous margin/cash deltas a
    percentile bootstrap over the per-cluster values is the honest analog
    (Wilson applies to the win-rate PROPORTIONS evaluated in Phase B).
    """
    import random
    if not values:
        return None
    vals = list(values)
    m = len(vals)
    if m < 2:
        return (vals[0], vals[0])
    rng = random.Random(seed)
    acc = sorted(sum(rng.choice(vals) for _ in range(m)) / m for _ in range(n))
    lo = acc[int(0.025 * (n - 1))]
    hi = acc[int(0.975 * (n - 1))]
    return (lo, hi)


def _infer_opponent(cache_root):
    base = os.path.basename(cache_root or "")
    if "champion" in base or "55475353" in base or "6ad08fe" in base:
        return "strong_55475353"
    if "af14b0f" in base or "weak" in base or "FERT" in base or base.startswith("attribution_q55"):
        return "weak_af14b0f"
    return "unknown"


def aggregate(cache_root, seeds, seats, opponent_label=None):
    """Fold all arm traces into per-arm paired deltas vs control.

    Emits the Phase A quantities needed for C1/C2/C3, with bootstrap 95% CIs
    on every per-arm mean and every paired delta (the prereg claimed
    Wilson/CI; for continuous margin/cash deltas the percentile bootstrap over
    the 128 paired clusters is the correct analog -- Wilson is for the Phase B
    win-rate proportions).
    """
    opponent = opponent_label or _infer_opponent(cache_root)
    arms = ARM_ORDER
    by_arm = {a: [] for a in arms}
    missing = []
    for seed in seeds:
        for seat in seats:
            for a in arms:
                s = _read_summary(cache_root, a, seed, seat)
                if s is None or s.get("status") != "DONE":
                    missing.append((a, seed, seat))
                    continue
                by_arm[a].append({
                    "seed": seed, "seat": seat,
                    "own_cash": float(s.get("own_final_cash", 0.0)),
                    "opp_cash": float(s.get("opp_final_cash", 0.0)),
                    "own_margin": float(s.get("own_final_margin", 0.0)),
                })
    ctrl = by_arm["control"]

    def _mean(vals, key):
        return sum(v[key] for v in vals) / len(vals) if vals else None

    def _paired_list(arm_rows, ref_rows, key):
        ref_map = {(r["seed"], r["seat"]): r for r in ref_rows}
        return [a[key] - ref_map[(a["seed"], a["seat"])][key]
                for a in arm_rows if (a["seed"], a["seat"]) in ref_map]

    def _paired(arm_rows, ref_rows, key):
        ds = _paired_list(arm_rows, ref_rows, key)
        return (sum(ds) / len(ds)) if ds else None

    out = {
        "schema_version": SCHEMA_VERSION,
        "opponent": opponent,
        "causal_claim": True,
        "causal_scope": "fixed opponent only; v3 opponent-conditioned so weak-vs-strong is the intended test",
        "scope_limit": SCOPE_LIMIT,
        "n_clusters": len(seeds),
        "arms": {},
        "paired_delta_vs_control": {},
        "missing_pairs": missing[:50],
        "missing_count": len(missing),
    }
    for a in arms:
        rows = by_arm[a]
        out["arms"][a] = {
            "desc": ARMS[a]["desc"],
            "n": len(rows),
            "mean_own_cash": _mean(rows, "own_cash"),
            "mean_opp_cash": _mean(rows, "opp_cash"),
            "mean_own_margin": _mean(rows, "own_margin"),
            "ci_own_cash": _boot_ci([v["own_cash"] for v in rows]),
            "ci_opp_cash": _boot_ci([v["opp_cash"] for v in rows]),
            "ci_own_margin": _boot_ci([v["own_margin"] for v in rows]),
        }
        if a != "control" and ctrl:
            ds_own = _paired_list(rows, ctrl, "own_cash")
            ds_opp = _paired_list(rows, ctrl, "opp_cash")
            ds_margin = _paired_list(rows, ctrl, "own_margin")
            out["paired_delta_vs_control"][a] = {
                "own_cash": _paired(rows, ctrl, "own_cash"),
                "opp_cash": _paired(rows, ctrl, "opp_cash"),
                "own_margin": _paired(rows, ctrl, "own_margin"),
                "ci_own_cash": _boot_ci(ds_own),
                "ci_opp_cash": _boot_ci(ds_opp),
                "ci_own_margin": _boot_ci(ds_margin),
            }
    # Phase A verdict hints (informational; authoritative rule is in the prereg)
    def _v(d, k):
        return d.get(k) if isinstance(d, dict) else None
    v1 = out["paired_delta_vs_control"].get("v1_crop_push", {})
    v3 = out["paired_delta_vs_control"].get("v3_adaptive", {})
    out["phase_a_verdict_hints"] = {
        "C1_preserve_margin_vs_v1": {
            "v1_margin_delta": _v(v1, "own_margin"),
            "v1_margin_delta_ci": _v(v1, "ci_own_margin"),
            "v3_margin_delta": _v(v3, "own_margin"),
            "v3_margin_delta_ci": _v(v3, "ci_own_margin"),
            "note": "C1 met if v3_margin_delta >= v1_margin_delta within CI. opponent=%s" % opponent,
        },
        "C2_no_weak_opp_externality": {
            "v3_opp_cash_delta": _v(v3, "opp_cash"),
            "v3_opp_cash_delta_ci": _v(v3, "ci_opp_cash"),
            "note": "C2 met if v3_opp_cash_delta <= 0 (no positive cash externality to weak opponent). opponent=%s" % opponent,
        },
        "C3_positive_vs_production": {
            "v3_margin_delta": _v(v3, "own_margin"),
            "v3_margin_delta_ci": _v(v3, "ci_own_margin"),
            "note": "C3 met if v3_margin_delta > 0 (still positive vs production). opponent=%s" % opponent,
        },
    }
    return out


# --------------------------------------------------------------------------- #
# smoke
# --------------------------------------------------------------------------- #
def smoke_checks(cache_root, seed, seat):
    checks = []
    arms = ARM_ORDER
    summaries = {}
    for a in arms:
        s = _read_summary(cache_root, a, seed, seat)
        summaries[a] = s

    def add(name, ok, detail=None):
        checks.append({"check": name, "pass": bool(ok), "detail": detail or {}})

    def _hdr(a):
        return (summaries[a] or {}).get("header") or {}

    # alignment: every arm shares seed/seat/opponent
    opps = {_hdr(a).get("opponent_artifact_sha256_12") for a in arms if summaries[a]}
    add("alignment_seed_seat_opponent",
        len(opps) == 1 and all(summaries[a] and _hdr(a).get("seed") == seed for a in arms),
        {"arms": arms, "opponent_shas": list(opps)})

    # layer config: control OFF/OFF; v1 ON/OFF; v3 OFF/ON
    def _lay(a):
        return _hdr(a).get("spec_override", {}).get("layers", {})
    add("control_layers_off",
        _lay("control").get("fixed_expansion_targets") is False
        and _lay("control").get("supply_conditioned_expansion") is False, _lay("control"))
    add("v1_crop_push_option_consumer_on_v3_off",
        _lay("v1_crop_push").get("fixed_expansion_targets") is True
        and _lay("v1_crop_push").get("supply_conditioned_expansion") is False, _lay("v1_crop_push"))
    add("v3_adaptive_option_consumer_v3_on_v1_off",
        _lay("v3_adaptive").get("supply_conditioned_expansion") is True
        and _lay("v3_adaptive").get("fixed_expansion_targets") is False, _lay("v3_adaptive"))

    # v3 differs from v1 by its layer (dynamic cap behavior follows at runtime)
    add("v3_layer_distinct_from_v1",
        _lay("v3_adaptive").get("supply_conditioned_expansion") is True
        and _lay("v1_crop_push").get("fixed_expansion_targets") is True
        and _lay("v3_adaptive").get("fixed_expansion_targets") is not True,
        {"v1_layers": _lay("v1_crop_push"), "v3_layers": _lay("v3_adaptive")})

    for a in arms:
        s = summaries[a]
        status = (s or {}).get("status")
        if not s or status != "DONE":
            # An ERROR/None trace must FAIL the integrity checks, never crash
            # (float(None)) and never emit a false PASS.
            add("turn_rows_contiguous_%s" % a, False,
                {"missing": s is None, "status": status})
            add("final_cash_matches_engine_state_%s" % a, False,
                {"missing": s is None, "status": status})
            add("margin_equals_cash_difference_%s" % a, False,
                {"missing": s is None, "status": status})
            continue
        rows = s.get("n_turn_rows", 0)
        add("turn_rows_contiguous_%s" % a, rows == 719, {"rows": rows, "expected": 719})
        own_cash = s.get("own_final_cash")
        engine_reward = s.get("engine_state_own_reward")
        ok_cash = (isinstance(own_cash, (int, float))
                   and isinstance(engine_reward, (int, float))
                   and abs(float(own_cash) - float(engine_reward)) < 1e-6)
        add("final_cash_matches_engine_state_%s" % a, ok_cash,
            {"own_final_cash": own_cash, "engine_state_own_reward": engine_reward})
        own_margin = s.get("own_final_margin")
        opp_cash = s.get("opp_final_cash")
        ok_margin = (isinstance(own_margin, (int, float))
                     and isinstance(own_cash, (int, float))
                     and isinstance(opp_cash, (int, float))
                     and abs(float(own_margin) - (float(own_cash) - float(opp_cash))) < 1e-6)
        add("margin_equals_cash_difference_%s" % a, ok_margin, {})
    return {"pass": all(c["pass"] for c in checks), "checks": checks}


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=os.path.join(ROOT, "src", "agent", "experiments",
                                                    "specs", "reverify_option_consumer_v1.json"))
    ap.add_argument("--cache-root", default=os.path.join(ROOT, "src", "agent", "experiments",
                                                         "results", "attribution_q55"))
    ap.add_argument("--incumbent-seeds", default="300-363")
    ap.add_argument("--incumbent-path",
                    default=os.path.join(ROOT, "dist", "sub-FERT-PAIR-001-af14b0f.tar.gz"),
                    help="Primary weak opponent = frozen old artifact af14b0f (55455634)")
    ap.add_argument("--seats", default="0,1")
    ap.add_argument("--turn-snapshots", default="all", choices=["all", "day"])
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--smoke", action="store_true",
                    help="single seed 300 seat 0, all 3 arms, all snapshots")
    ap.add_argument("--aggregate-only", action="store_true")
    ap.add_argument("--opponent", default=None, choices=["weak", "strong"],
                    help="label for the fixed opponent in the decomposition (optional; "
                         "inferred from --cache-root basename if omitted)")
    args = ap.parse_args()

    global INCUMBENT_ARTIFACT
    INCUMBENT_ARTIFACT = args.incumbent_path
    seeds = _parse_seeds(args.incumbent_seeds)
    seats = [int(x) for x in args.seats.split(",")]

    if args.smoke:
        cache = args.cache_root
        seed, seat = 300, 0
        print("SMOKE: seed=%d seat=%d arms=%s turn_snapshots=%s" % (seed, seat, ARM_ORDER, args.turn_snapshots))
        for arm in ARM_ORDER:
            s = run_episode(arm, seed, seat, _load_frozen_artifact_agent(args.incumbent_path),
                            _artifact_sha(args.incumbent_path), args.turn_snapshots,
                            trace_path(cache, arm, seed, seat))
            print("  [%s] %s margin=%s" % (arm, s.get("status"), s.get("own_final_margin")))
        rep = smoke_checks(cache, seed, seat)
        print("=== SMOKE %s ===" % ("PASS" if rep["pass"] else "FAIL"))
        for c in rep["checks"]:
            print("  [%s] %s" % ("ok" if c["pass"] else "FAIL", c["check"]))
        with open(os.path.join(cache, "smoke_report.json"), "w") as fh:
            json.dump(rep, fh, indent=2)
        return 0 if rep["pass"] else 1

    if args.aggregate_only:
        opp = {"weak": "weak_af14b0f", "strong": "strong_55475353"}.get(args.opponent)
        res = aggregate(args.cache_root, seeds, seats, opponent_label=opp)
        out = os.path.join(args.cache_root, "attribution_q55_decomposition.json")
        with open(out, "w") as fh:
            json.dump(res, fh, indent=2)
        print("=== Q55 Phase A decomposition (scoped to fixed opponent) ===")
        print("n_clusters=%d missing=%d" % (res["n_clusters"], res["missing_count"]))
        for a in ARM_ORDER:
            ai = res["arms"][a]
            print("  %-14s n=%s own_cash=%.1f opp_cash=%.1f margin=%.1f"
                  % (a, ai["n"], ai["mean_own_cash"], ai["mean_opp_cash"], ai["mean_own_margin"]))
        for a in ("v1_crop_push", "v3_adaptive"):
            d = res["paired_delta_vs_control"].get(a, {})
            print("  delta(vs control) %-14s own=%s opp=%s margin=%s"
                  % (a, _r(d.get("own_cash")), _r(d.get("opp_cash")), _r(d.get("own_margin"))))
        print("wrote %s" % out)
        return 0

    run_all(seeds, seats, ARM_ORDER, args.cache_root, args.incumbent_path, args.turn_snapshots, args.workers)
    return 0


def _r(v):
    return "%.1f" % v if isinstance(v, (int, float)) else str(v)


if __name__ == "__main__":
    sys.exit(main())
