"""Q54 -- option_consumer v1 component ablation (multi-arm trace harness).

Reuses the Q53 trace machinery (TraceRecorder / instrument_engine / frozen-artifact
loader / schema q53-trace-v1) but generalizes from a 2-arm (cand/ctrl) contrast to a
5-arm COMPONENT ABLATION:

    control              option_consumer OFF (clean baseline)
    v1_full              option_consumer ON, all sub-channels
    no_new_crop_capacity option_consumer ON, crop-cap push reverted to baseline
    no_new_land          option_consumer ON, land push disabled (max_paid_land=0)
    swap_sales_strategy  option_consumer ON (crop+land), extra-execution (target_hands)
                         reverted to baseline + all market/sell macro layers forced OFF

Each ablation arm removes exactly ONE channel from v1_full, so the per-arm paired
delta vs control (and vs v1_full) identifies which channel drives the shared-market
leakage (own_cash up / opp_cash up). This is the CAUSAL-identification experiment Q53
explicitly deferred to; it is SEPARATE from Q53's post-outcome 38/26 stratification
(no threshold re-selection on that slice).

Override keys are FROZEN here (pre-registered) and documented -- see ARMS below and
prereg option_consumer_v1_component_ablation_q54.json. They are not adapted to results.

Run:
    ./.venv/bin/python tools/expansion_opponent_attribution.py --smoke
    ./.venv/bin/python tools/expansion_opponent_attribution.py \
        --cache-root src/agent/experiments/results/attribution_q54 \
        --incumbent-seeds 300-363 --incumbent-path dist/sub-FERT-PAIR-001-af14b0f.tar.gz --workers 2
    ./.venv/bin/python tools/expansion_opponent_attribution.py --aggregate-only \
        --cache-root src/agent/experiments/results/attribution_q54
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

SCHEMA_VERSION = "q54-trace-v1"
SCOPE_LIMIT = (
    "Component ablation: identifies WHICH fixed_expansion_targets sub-channel drives the "
    "shared-market leakage, against a FIXED opponent. Causal claim is scoped to that "
    "fixed opponent (per Q53 6-point review #1, leakage magnitude does NOT generalize "
    "across opponent strength). Primary opponent = frozen old artifact af14b0f "
    "(55455634); secondary = real champion 55475353 (6ad08fe) as robustness check. "
    "NO promotion, NO upload. NOT a win-rate evaluation of the current incumbent."
)
OVERRIDE_KEYS = ("routing", "layers", "params_by_layer")

# Baseline crop caps = production (staged_land_expansion) values from src/agent/params/strategy.json
# (wheat_full_cap 50, strawberry_*_cap 34, melon_early_cap 15). fixed_expansion_targets v1 raises
# wheat->56, strawberry->40 (the 'new crop capacity' push); melon target 10 is below the
# 15 baseline so it is not a capacity increase. carrot/tomato v1 targets (8/0) are left at
# v1 since they are not 'new capacity' pushes.
BASE_CROP_CAPS = {"target_wheat": 50, "target_strawberry": 34, "target_melon": 15,
                  "target_carrot": 8, "target_tomato": 0, "min_crop_units": 32}

FIXED_EXPANSION_LAYERS = {"fixed_expansion_targets": True}
CONTROL_LAYERS = {"fixed_expansion_targets": False}
# Market/sell macro layers that, when forced OFF, give the production baseline sales behavior.
_SELL_MACRO_LAYERS = ("market_impact", "phase_policy", "macro_mix", "market_priority",
                      "opponent_supply_pressure")

ARMS = {
    "control": {
        "routing": "hungarian",
        "layers": dict(CONTROL_LAYERS),
        "params_by_layer": {},
        "desc": "fixed_expansion_targets OFF (clean baseline)",
    },
    "v1_full": {
        "routing": "hungarian",
        "layers": dict(FIXED_EXPANSION_LAYERS),
        "params_by_layer": {"fixed_expansion_targets": {}},
        "desc": "fixed_expansion_targets ON, all sub-channels (crop-cap + land + hands/execution)",
    },
    "no_new_crop_capacity": {
        "routing": "hungarian",
        "layers": dict(FIXED_EXPANSION_LAYERS),
        "params_by_layer": {"fixed_expansion_targets": dict(BASE_CROP_CAPS)},
        "desc": "fixed_expansion_targets ON but crop-cap push reverted to baseline "
                "(wheat 50/strawberry 34/melon 15); land + hands/execution push kept",
    },
    "no_new_land": {
        "routing": "hungarian",
        "layers": dict(FIXED_EXPANSION_LAYERS),
        "params_by_layer": {"fixed_expansion_targets": {"max_paid_land": 0,
                                                "min_cash_after_land": 10 ** 9}},
        "desc": "fixed_expansion_targets ON but land push disabled (max_paid_land=0); "
                "crop-cap + hands/execution push kept",
    },
    "swap_sales_strategy": {
        # crop + land push kept; extra-execution (target_hands) reverted to baseline
        # via target_hands=0 (planner uses max(hire,0)=production baseline hire) and
        # all market/sell macro layers forced OFF (production baseline sales).
        "routing": "hungarian",
        "layers": dict(FIXED_EXPANSION_LAYERS, **{k: False for k in _SELL_MACRO_LAYERS}),
        "params_by_layer": {"fixed_expansion_targets": {"target_hands": 0}},
        "desc": "fixed_expansion_targets ON (crop+land push) but extra-execution channel "
                "(target_hands=0 -> baseline hire) + all market/sell macro layers OFF; "
                "isolates 'production push, baseline sales/execution'",
    },
}
ARM_ORDER = ["control", "v1_full", "no_new_crop_capacity", "no_new_land", "swap_sales_strategy"]
_ANIMALS_OK = True  # re-probed in run_episode()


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
        "causal_claim": True,  # scoped -- see SCOPE_LIMIT; ablation is the causal tool
        "causal_scope": "fixed opponent only; not generalized across opponent strength",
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


def aggregate(cache_root, seeds, seats):
    """Fold all arm traces into per-arm paired deltas vs control and vs v1_full."""
    arms = ARM_ORDER
    # per (arm) -> list of per-cluster (own_cash, opp_cash, own_margin)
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
    v1 = by_arm["v1_full"]

    def _mean(vals, key):
        return sum(v[key] for v in vals) / len(vals) if vals else None

    def _paired(arm_rows, ref_rows, key):
        # match by (seed, seat)
        ref_map = {(r["seed"], r["seat"]): r for r in ref_rows}
        ds = [a[key] - ref_map[(a["seed"], a["seat"])][key]
              for a in arm_rows if (a["seed"], a["seat"]) in ref_map]
        return (sum(ds) / len(ds)) if ds else None

    out = {
        "schema_version": SCHEMA_VERSION,
        "causal_claim": True,
        "causal_scope": "fixed opponent only (per Q53 6-point #1); not generalized across opponent strength",
        "scope_limit": SCOPE_LIMIT,
        "n_clusters": len(seeds),
        "arms": {},
        "paired_delta_vs_control": {},
        "paired_delta_vs_v1_full": {},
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
        }
        if a != "control" and ctrl:
            out["paired_delta_vs_control"][a] = {
                "own_cash": _paired(rows, ctrl, "own_cash"),
                "opp_cash": _paired(rows, ctrl, "opp_cash"),
                "own_margin": _paired(rows, ctrl, "own_margin"),
            }
        if a != "v1_full" and v1:
            out["paired_delta_vs_v1_full"][a] = {
                "own_cash": _paired(rows, v1, "own_cash"),
                "opp_cash": _paired(rows, v1, "opp_cash"),
                "own_margin": _paired(rows, v1, "own_margin"),
            }
    # component attribution: the delta (vs control) of an ablation arm that DISABLES a
    # channel tells us how much that channel contributed to own/opp cash.
    out["component_attribution_note"] = (
        "For each ablation arm, paired_delta_vs_control[arm].opp_cash == how much the "
        "DISABLED channel contributed to opponent cash (leak). If disabling a channel "
        "drops opp_cash delta to ~0 while own_cash delta holds, that channel is the "
        "leak driver. Causal only within this fixed opponent context."
    )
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

    # alignment: every arm shares seed/seat/opponent (read from header sub-field)
    def _hdr(a):
        return (summaries[a] or {}).get("header") or {}

    opps = {_hdr(a).get("opponent_artifact_sha256_12") for a in arms if summaries[a]}
    add("alignment_seed_seat_opponent",
        len(opps) == 1 and all(summaries[a] and _hdr(a).get("seed") == seed for a in arms),
        {"arms": arms, "opponent_shas": list(opps)})

    # control OFF, all others ON (fixed_expansion_targets layer)
    oc = {a: _hdr(a).get("spec_override", {}).get("layers", {}).get("fixed_expansion_targets")
          for a in arms}
    add("control_option_consumer_off_others_on",
        oc.get("control") is False and all(oc[a] is True for a in arms if a != "control"),
        oc)

    # each ablation arm differs from v1_full by exactly its channel
    v1hdr = _hdr("v1_full")
    v1layers = v1hdr.get("spec_override", {}).get("layers", {})
    v1params = v1hdr.get("spec_override", {}).get("params_by_layer", {}).get("fixed_expansion_targets", {})
    for a in ("no_new_crop_capacity", "no_new_land", "swap_sales_strategy"):
        al = _hdr(a).get("spec_override", {}).get("layers", {})
        ap = _hdr(a).get("spec_override", {}).get("params_by_layer", {}).get("fixed_expansion_targets", {})
        diff_layers = {k: (al.get(k), v1layers.get(k)) for k in set(al) | set(v1layers) if al.get(k) != v1layers.get(k)}
        diff_params = {k: (ap.get(k), v1params.get(k)) for k in set(ap) | set(v1params) if ap.get(k) != v1params.get(k)}
        add("arm_%s_differs_from_v1_full" % a,
            bool(diff_layers or diff_params),
            {"layer_diffs": diff_layers, "param_diffs": diff_params})

    for a in arms:
        s = summaries[a]
        if not s:
            add("turn_rows_contiguous_%s" % a, False, {"missing": True})
            add("final_cash_matches_engine_state_%s" % a, False, {"missing": True})
            continue
        # contiguous: turns 0..718 (719 rows) -- Q53 fixed the phantom/early-done bug
        rows = s.get("n_turn_rows", 0)
        add("turn_rows_contiguous_%s" % a, rows == 719,
            {"rows": rows, "expected": 719})
        add("final_cash_matches_engine_state_%s" % a,
            s.get("status") == "DONE" and abs(float(s.get("own_final_cash", 0))
                                              - float(s.get("engine_state_own_reward", 0))) < 1e-6,
            {"own_final_cash": s.get("own_final_cash"),
             "engine_state_own_reward": s.get("engine_state_own_reward")})
        add("margin_equals_cash_difference_%s" % a,
            abs(float(s.get("own_final_margin", 0))
                - (float(s.get("own_final_cash", 0)) - float(s.get("opp_final_cash", 0)))) < 1e-6,
            {})
    return {"pass": all(c["pass"] for c in checks), "checks": checks}


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", default=os.path.join(ROOT, "src", "agent", "experiments",
                                                    "specs", "reverify_option_consumer_v1.json"))
    ap.add_argument("--cache-root", default=os.path.join(ROOT, "src", "agent", "experiments",
                                                         "results", "attribution_q54"))
    ap.add_argument("--incumbent-seeds", default="300-363")
    ap.add_argument("--incumbent-path",
                    default=os.path.join(ROOT, "dist", "sub-FERT-PAIR-001-af14b0f.tar.gz"),
                    help="Primary opponent = frozen old artifact af14b0f (55455634)")
    ap.add_argument("--seats", default="0,1")
    ap.add_argument("--turn-snapshots", default="all", choices=["all", "day"])
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--smoke", action="store_true",
                    help="single seed 300 seat 0, all 5 arms, all snapshots")
    ap.add_argument("--aggregate-only", action="store_true")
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
        res = aggregate(args.cache_root, seeds, seats)
        out = os.path.join(args.cache_root, "ablation_decomposition.json")
        with open(out, "w") as fh:
            json.dump(res, fh, indent=2)
        print("=== Q54 ablation decomposition (CAUSAL, scoped to fixed opponent) ===")
        print("n_clusters=%d missing=%d" % (res["n_clusters"], res["missing_count"]))
        for a in ARM_ORDER:
            ai = res["arms"][a]
            print("  %-20s n=%s own_cash=%.1f opp_cash=%.1f margin=%.1f"
                  % (a, ai["n"], ai["mean_own_cash"], ai["mean_opp_cash"], ai["mean_own_margin"]))
        for a in ("no_new_crop_capacity", "no_new_land", "swap_sales_strategy"):
            d = res["paired_delta_vs_control"].get(a, {})
            print("  delta(vs control) %-20s own=%s opp=%s margin=%s"
                  % (a, _r(d.get("own_cash")), _r(d.get("opp_cash")), _r(d.get("own_margin"))))
        print("wrote %s" % out)
        return 0

    run_all(seeds, seats, ARM_ORDER, args.cache_root, args.incumbent_path, args.turn_snapshots, args.workers)
    return 0


def _r(v):
    return "%.1f" % v if isinstance(v, (int, float)) else str(v)


if __name__ == "__main__":
    sys.exit(main())
