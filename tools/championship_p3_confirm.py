#!/usr/bin/env python3
"""CHAMP-P3-CONFIRM three-block evaluator.

Does not call championship_oracle.decide_verdict. Does not split decide().
Block B is the only place CVaR10_cand >= CVaR10_ctrl is defined.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.championship_eval import cluster_wdl, play_pair  # noqa: E402
from tools.championship_oracle import (  # noqa: E402
    append_jsonl, enrich_block, load_jsonl, utc_now, write_heartbeat,
    write_summary,
)
from tools.reverify_survivor import _parse_seeds, cvar10  # noqa: E402

DISASTER_FLOOR = 0.0
PAIRS = (
    "lookup_vs_production",
    "lookup_vs_frozen",
    "production_vs_frozen",
)
RESULTS = os.path.join(
    ROOT, "src", "agent", "experiments", "results", "championship",
)


def incumbent_path():
    env_p = os.environ.get("KAGG_INCUMBENT_ARTIFACT") or ""
    if env_p and os.path.isfile(env_p):
        return env_p
    nested = os.path.join(ROOT, ".wt_champion_6ad08fe", "main.py")
    if os.path.isfile(nested):
        return nested
    sibling = os.path.join(os.path.dirname(ROOT), ".wt_champion_6ad08fe", "main.py")
    return sibling


def _job_key(row):
    return (row["pair"], int(row["seed"]), int(row["seat"]))


def disaster_rate(rows):
    if not rows:
        return 0.0
    n = 0
    for row in rows:
        own = float(row.get("own") or 0.0)
        if row.get("crash") or own < DISASTER_FLOOR:
            n += 1
    return n / len(rows)


def match_by_seed_seat(left, right):
    idx = {(int(r["seed"]), int(r["seat"])): r for r in right}
    paired = []
    missing = []
    for rec in left:
        key = (int(rec["seed"]), int(rec["seat"]))
        other = idx.get(key)
        if other is None:
            missing.append(key)
            continue
        paired.append((rec, other))
    return paired, missing


def block_a(rows):
    named = [r for r in rows if r.get("pair") == "lookup_vs_production"]
    block = enrich_block(named) if named else enrich_block([])
    block["pair"] = "lookup_vs_production"
    block["role"] = "promotion"
    return block, named


def block_c(rows):
    named = [r for r in rows if r.get("pair") == "lookup_vs_frozen"]
    block = enrich_block(named) if named else enrich_block([])
    block["pair"] = "lookup_vs_frozen"
    block["role"] = "report_only"
    return block, named


def block_b(rows):
    cand = [r for r in rows if r.get("pair") == "lookup_vs_frozen"]
    ctrl = [r for r in rows if r.get("pair") == "production_vs_frozen"]
    paired, missing = match_by_seed_seat(cand, ctrl)
    cand_own = [float(a.get("own") or 0.0) for a, _ in paired]
    ctrl_own = [float(b.get("own") or 0.0) for _, b in paired]
    deltas = [c - k for c, k in zip(cand_own, ctrl_own)]
    cand_margin = [float(a.get("game_margin") or 0.0) for a, _ in paired]
    ctrl_margin = [float(b.get("game_margin") or 0.0) for _, b in paired]
    return {
        "pair": "matched_vs_frozen",
        "role": "risk",
        "n_matched": len(paired),
        "missing_pairs": missing,
        "cvar10_own_cand": cvar10(cand_own) if cand_own else 0.0,
        "cvar10_own_ctrl": cvar10(ctrl_own) if ctrl_own else 0.0,
        "mean_own_cand": (sum(cand_own) / len(cand_own)) if cand_own else 0.0,
        "mean_own_ctrl": (sum(ctrl_own) / len(ctrl_own)) if ctrl_own else 0.0,
        "mean_incremental_own": (sum(deltas) / len(deltas)) if deltas else 0.0,
        "cvar10_margin_cand": cvar10(cand_margin) if cand_margin else 0.0,
        "cvar10_margin_ctrl": cvar10(ctrl_margin) if ctrl_margin else 0.0,
        "disaster_rate_cand": disaster_rate([a for a, _ in paired]),
        "disaster_rate_ctrl": disaster_rate([b for _, b in paired]),
        "crashes_cand": sum(1 for a, _ in paired if a.get("crash")),
        "crashes_ctrl": sum(1 for _, b in paired if b.get("crash")),
        "lookup_vs_frozen_n": len(cand),
        "production_vs_frozen_n": len(ctrl),
    }


def decide_p3_confirm(block_a_stats, block_b_stats, *, split, power_used=False,
                      expected_clusters=8):
    """Preregistered CHAMP-P3-CONFIRM decision. Not STRICTLY_BETTER."""
    crashes = int(block_a_stats.get("crashes") or 0)
    n = int(block_a_stats.get("n_clusters") or 0)
    wins = int(block_a_stats.get("wins") or 0)
    losses = int(block_a_stats.get("losses") or 0)
    mean = float(block_a_stats.get("mean_cluster_margin") or 0.0)
    ci_low = float(block_a_stats.get("ci_low") or 0.0)
    matched = int(block_b_stats.get("n_matched") or 0)
    cvar_c = float(block_b_stats.get("cvar10_own_cand") or 0.0)
    cvar_k = float(block_b_stats.get("cvar10_own_ctrl") or 0.0)
    dis_c = float(block_b_stats.get("disaster_rate_cand") or 0.0)
    dis_k = float(block_b_stats.get("disaster_rate_ctrl") or 0.0)

    if crashes:
        return {
            "verdict": "CONFIRMATION_FAILED",
            "reason": "crash_or_illegal",
            "next": "stop",
            "promotion": False,
        }
    if n < int(expected_clusters):
        return {
            "verdict": "INCONCLUSIVE",
            "reason": "incomplete_clusters",
            "next": "wait",
            "promotion": False,
        }
    if mean <= 0 or wins < 6:
        return {
            "verdict": "CONFIRMATION_FAILED",
            "reason": "below_6W2L_or_nonpositive_mean",
            "next": "stop",
            "promotion": False,
        }

    wilson_ok = ci_low > 0.5
    min_shape_ok = (wins >= 7) and mean > 0
    power_shape = (wins >= 6) and (not wilson_ok) and mean > 0
    if split in ("confirm_min", "confirm") and power_shape and not power_used:
        return {
            "verdict": "POWER_ADDENDUM",
            "reason": "6W2L_class_wilson_fail",
            "next": "run_1078_1085_merge_once",
            "promotion": False,
            "wins": wins,
            "losses": losses,
            "ci_low": ci_low,
        }
    if not wilson_ok or not min_shape_ok:
        return {
            "verdict": "CONFIRMATION_FAILED",
            "reason": "wilson_or_min_shape_fail",
            "next": "stop",
            "promotion": False,
            "ci_low": ci_low,
            "wins": wins,
        }
    if matched < n * 2:
        return {
            "verdict": "INCONCLUSIVE",
            "reason": "block_b_unmatched",
            "next": "wait",
            "promotion": False,
        }
    if cvar_c < cvar_k:
        return {
            "verdict": "CONFIRMATION_FAILED",
            "reason": "cvar10_cand_worse_than_ctrl",
            "next": "stop",
            "promotion": False,
            "cvar10_own_cand": cvar_c,
            "cvar10_own_ctrl": cvar_k,
        }
    if dis_c > dis_k:
        return {
            "verdict": "CONFIRMATION_FAILED",
            "reason": "disaster_cand_worse_than_ctrl",
            "next": "stop",
            "promotion": False,
        }
    nxt = {
        "confirm_min": "validation",
        "confirm": "validation",
        "confirm_merged": "validation",
        "validation": "holdout",
        "holdout": "port_then_release",
    }.get(split, "stop")
    return {
        "verdict": "CONFIRM_PASS",
        "reason": "block_a_wilson_and_block_b_cvar",
        "next": nxt,
        "promotion": False,
        "split": split,
        "ci_low": ci_low,
        "wins": wins,
        "cvar10_own_cand": cvar_c,
        "cvar10_own_ctrl": cvar_k,
        "note": "Do not map this to tool STRICTLY_BETTER. Upload still needs port equivalence and incumbent slot.",
    }


def assemble(rows, seeds, split, power_used, expected_clusters):
    a_stats, _ = block_a(rows)
    b_stats = block_b(rows)
    c_stats, _ = block_c(rows)
    decision = decide_p3_confirm(
        a_stats, b_stats, split=split, power_used=power_used,
        expected_clusters=expected_clusters,
    )
    crashes = sum(1 for r in rows if r.get("crash"))
    return {
        "experiment_id": "CHAMP-P3-CONFIRM",
        "split": split,
        "decision": decision,
        "verdict": decision["verdict"],
        "oracle_tool_strictly_better": "not_used",
        "block_a": a_stats,
        "block_b": b_stats,
        "block_c": c_stats,
        "seeds": seeds,
        "n_rows": len(rows),
        "crashes": crashes,
        "power_used": power_used,
        "note": (
            "Block A is the promotion Wilson gate vs production. "
            "Block B is matched CVaR vs frozen. Block C is report-only."
        ),
    }


def _agents():
    from src.agent.policy import agent as prod_agent
    from tools.overlay_distill_agent import OverlayDistillAgent
    from tools.crop_mix_search import IsolatedFileAgent

    lookup = OverlayDistillAgent()
    frozen = IsolatedFileAgent(incumbent_path())
    return {
        "lookup": lookup,
        "production": prod_agent,
        "frozen": frozen,
    }


def pair_agents(agents, pair):
    if pair == "lookup_vs_production":
        return agents["lookup"], agents["production"]
    if pair == "lookup_vs_frozen":
        return agents["lookup"], agents["frozen"]
    if pair == "production_vs_frozen":
        return agents["production"], agents["frozen"]
    raise KeyError(pair)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", default="1070-1077")
    ap.add_argument("--split", default="confirm_min",
                    choices=["confirm_min", "confirm", "confirm_merged",
                             "validation", "holdout"])
    ap.add_argument("--power-used", action="store_true")
    ap.add_argument("--expected-clusters", type=int, default=8)
    ap.add_argument("--max-turns", type=int, default=None)
    ap.add_argument("--out", default="")
    ap.add_argument("--jsonl", default="")
    ap.add_argument("--status", default="")
    args = ap.parse_args()
    if os.environ.get("CHAMP_WIDE") == "1":
        raise SystemExit("CHAMP_WIDE must be unset for P3 confirm")
    seeds = _parse_seeds(args.seeds)
    split = args.split
    out_path = args.out or os.path.join(RESULTS, "phase3_confirm_%s.json" % split)
    jsonl_path = args.jsonl or os.path.join(
        RESULTS, "phase3_confirm_%s.jsonl" % split,
    )
    status_path = args.status or os.path.join(
        RESULTS, "phase3_confirm_%s_status.json" % split,
    )
    expected = len(PAIRS) * len(seeds) * 2
    prior = load_jsonl(jsonl_path)
    done = {_job_key(r) for r in prior}
    rows = list(prior)
    t0 = time.perf_counter()
    started_at = utc_now()
    interrupted = False
    agents = _agents()
    frozen = agents["frozen"]

    def heartbeat(state, last=None, payload=None):
        elapsed = time.perf_counter() - t0
        n_done = len(rows)
        remaining = max(0, expected - n_done)
        rate = elapsed / max(1, n_done - len(prior)) if n_done > len(prior) else 0.0
        eta = rate * remaining if rate > 0 else None
        write_heartbeat(status_path, {
            "experiment_id": "CHAMP-P3-CONFIRM",
            "state": state,
            "pid": os.getpid(),
            "started_at": started_at,
            "heartbeat_at": utc_now(),
            "done": n_done,
            "expected": expected,
            "resume_skipped": len(prior),
            "last": last,
            "elapsed_s": round(elapsed, 3),
            "sec_per_new_game": round(rate, 3) if rate else None,
            "eta_s": round(eta, 1) if eta is not None else None,
            "jsonl": jsonl_path,
            "out": out_path,
            "split": split,
            "verdict": (payload or {}).get("verdict"),
            "resume_cmd": (
                "python tools/championship_p3_confirm.py --seeds %s --split %s "
                "--jsonl %s --out %s --status %s"
                % (args.seeds, split, jsonl_path, out_path, status_path)
            ),
            "watch_cmd": "python tools/championship_status.py %s" % status_path,
        })

    heartbeat("running")
    try:
        for pair in PAIRS:
            cand, opp = pair_agents(agents, pair)
            for seed in seeds:
                for cand_first in (True, False):
                    seat = 0 if cand_first else 1
                    key = (pair, int(seed), int(seat))
                    if key in done:
                        print("skip %s s%d seat%s" % (pair, seed, seat), flush=True)
                        continue
                    rec = play_pair(
                        cand, opp, seed, cand_first=cand_first,
                        max_turns=args.max_turns,
                    )
                    rec["pair"] = pair
                    rec["opponent"] = pair.split("_vs_")[-1]
                    rec["horizon"] = "720" if args.max_turns is None else (
                        "partial_%d" % args.max_turns
                    )
                    rows.append(rec)
                    done.add(key)
                    append_jsonl(jsonl_path, rec)
                    print("%s s%d seat%s margin=%s own=%s crash=%s" % (
                        pair, seed, rec["seat"], rec["game_margin"],
                        rec["own"], rec["crash"],
                    ), flush=True)
                    payload = assemble(
                        rows, seeds, split, args.power_used,
                        args.expected_clusters,
                    )
                    payload["incomplete"] = True
                    payload["elapsed_s"] = round(time.perf_counter() - t0, 3)
                    write_summary(out_path, payload)
                    heartbeat("running", last={
                        "pair": pair, "seed": int(seed), "seat": int(seat),
                        "game_margin": rec.get("game_margin"),
                        "own": rec.get("own"), "crash": rec.get("crash"),
                    }, payload=payload)
    except KeyboardInterrupt:
        interrupted = True
        print("interrupted; jsonl is resume-safe", flush=True)
    finally:
        try:
            frozen.close()
        except Exception:
            pass

    payload = assemble(rows, seeds, split, args.power_used, args.expected_clusters)
    payload["incomplete"] = len(rows) < expected or interrupted
    payload["interrupted"] = interrupted
    payload["expected_rows"] = expected
    payload["elapsed_s"] = round(time.perf_counter() - t0, 3)
    payload["jsonl"] = jsonl_path
    if payload["incomplete"] and payload["verdict"] == "CONFIRM_PASS":
        payload["verdict"] = "INCONCLUSIVE"
        payload["decision"]["verdict"] = "INCONCLUSIVE"
        payload["decision"]["reason"] = "incomplete_run"
        payload["decision"]["next"] = "resume"
    write_summary(out_path, payload)
    heartbeat("interrupted" if interrupted else "complete", payload=payload)
    print("wrote %s verdict=%s rows=%d/%d" % (
        out_path, payload["verdict"], len(rows), expected,
    ), flush=True)
    return 130 if interrupted else 0


if __name__ == "__main__":
    sys.exit(main() or 0)
