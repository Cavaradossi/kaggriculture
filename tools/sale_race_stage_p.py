#!/usr/bin/env python3
"""Compile and evaluate bounded clone-gated sale-reservation horizons."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent, ObservedAgent  # noqa: E402
from tools.sale_race_continuation import resolve_source, run, sha256  # noqa: E402
from tools.winrate_gate import wilson_ci  # noqa: E402
from tools.package import build_file_agent, canonical_content_sha256, inspect, smoke  # noqa: E402

PREREG = ROOT / "src/agent/experiments/prereg/ledger_pruned_sale_race_continuation.json"
RESULTS = ROOT / "src/agent/experiments/results/ledger_pruned_sale_race_continuation"
GENERATED = RESULTS / "generated"

WRAPPER = r'''

# LEDGER-FEAS Stage-P compiled arm. Offline selection only; no ledger import.
_LP_PARENT = agent
_LP_ORIG_RESERVE = _r36_reserve
_LP_HORIZON = __HORIZON__
_LP_STATE = {}
_LP_REPORT = dict(lp_clone_turns=0, lp_horizon_turns=0, lp_errors=0)

def _lp_positions_equal(farms, player):
    own, rival = farms[player], farms[1-player]
    return len(own['hands']) > 0 and own['hands'] == rival['hands'] and own['farmer'] == rival['farmer']

def _lp_clone(observation, state):
    farms = observation['farms']; player = int(observation['player'])
    if len(farms[player]['hands']) > 0:
        state['hist'].append(_lp_positions_equal(farms, player))
        if len(state['hist']) > 6: state['hist'].pop(0)
    return len(state['hist']) >= 4 and sum(state['hist']) >= 4 and _r37_similarity(observation) >= .95

def _r36_reserve(obs, action):
    player = int(obs['player']); horizon = _LP_STATE.get(player, {}).get('horizon', 0)
    if horizon > _R37_HORIZONS.get(player, 2):
        saved = _R37_HORIZONS.get(player); _R37_HORIZONS[player] = horizon
        try: return _LP_ORIG_RESERVE(obs, action)
        finally:
            if saved is None: _R37_HORIZONS.pop(player, None)
            else: _R37_HORIZONS[player] = saved
    return _LP_ORIG_RESERVE(obs, action)

def agent(observation, configuration=None):
    try:
        player = int(observation['player']); step = int(observation['step'])
        state = _LP_STATE.get(player)
        if state is None or step <= state['step']:
            state = _LP_STATE[player] = {'step': -1, 'hist': [], 'horizon': 0}
        if step == 0: _LP_REPORT.update(lp_clone_turns=0, lp_horizon_turns=0, lp_errors=0)
        state['step'] = step; state['horizon'] = 0
        standard = configuration is None or all(configuration.get(k, v) == v for k, v in
            [('boardSize', 10), ('turnsPerDay', 24), ('shedCapacity', 100), ('maxMarketOrdersPerTurn', 10)])
        if standard and 216 <= step < 696 and _lp_clone(observation, state):
            _LP_REPORT['lp_clone_turns'] += 1
            state['horizon'] = _LP_HORIZON
            _LP_REPORT['lp_horizon_turns'] += 1
    except Exception:
        _LP_REPORT['lp_errors'] += 1
    action = _LP_PARENT(observation, configuration)
    _LP_REPORT.update(getattr(_LP_PARENT, 'telemetry', {}))
    return action

agent.telemetry = _LP_REPORT
agent = globals().pop('agent')
'''


def build_candidates(prereg, source_root):
    parent = resolve_source(prereg["sources"]["parent"], source_root)
    if sha256(parent) != prereg["sources"]["parent_sha256"]:
        raise RuntimeError("parent source hash mismatch")
    source = parent.read_text(encoding="utf-8")
    GENERATED.mkdir(parents=True, exist_ok=True)
    built = {}
    for horizon in range(4, 9):
        path = GENERATED / f"stage_p_h{horizon}.py"
        path.write_text(source + WRAPPER.replace("__HORIZON__", str(horizon)), encoding="utf-8")
        built[str(horizon)] = {"path": str(path.relative_to(ROOT)), "sha256": sha256(path)}
    return built


def _one_task(payload):
    candidate_path, target_path, opponent_path, opponent_id, seed, seat, horizon = payload
    with IsolatedFileAgent(candidate_path, startup_timeout=120, action_timeout=120) as candidate:
        with IsolatedFileAgent(target_path, startup_timeout=120, action_timeout=120) as target:
            with IsolatedFileAgent(opponent_path, startup_timeout=120, action_timeout=120) as opponent:
                candidate_run = run(candidate, opponent, seed, seat)
                opponent.reset()
                target_run = run(target, opponent, seed, seat)
    return {
        "opponent": opponent_id, "seed": seed, "seat": seat, "horizon": horizon,
        "candidate_status": candidate_run["status"], "target_status": target_run["status"],
        "candidate_failure": candidate_run["failure"], "target_failure": target_run["failure"],
        "candidate_reward": candidate_run["reward"], "target_reward": target_run["reward"],
        "reward_delta": candidate_run["reward"] - target_run["reward"],
        "candidate_actions_sha256": hashlib.sha256(
            json.dumps(candidate_run["actions"], separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest(),
        "target_actions_sha256": hashlib.sha256(
            json.dumps(target_run["actions"], separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest(),
        "changed_actions": sum(a != b for a, b in zip(candidate_run["actions"], target_run["actions"])),
        "telemetry": candidate_run["telemetry"],
    }


def _cluster_scores(rows, horizon):
    selected = [row for row in rows if row["horizon"] == horizon]
    clusters = {}
    for row in selected:
        clusters.setdefault((row["opponent"], row["seed"]), []).append(row["reward_delta"])
    scored = []
    for (opponent, seed), deltas in sorted(clusters.items()):
        margin = sum(deltas)
        score = 1.0 if margin > 0 else 0.0 if margin < 0 else 0.5
        scored.append({"opponent": opponent, "seed": seed, "seat_sum_delta": margin, "score": score})
    by_opponent = {}
    for row in scored:
        by_opponent.setdefault(row["opponent"], []).append(row["score"])
    wins = sum(row["score"] == 1.0 for row in scored)
    draws = sum(row["score"] == 0.5 for row in scored)
    ci_low, ci_high = wilson_ci(wins + 0.5 * draws, len(scored))
    return {
        "clusters": scored,
        "score": sum(row["score"] for row in scored) / len(scored),
        "opponent_scores": {key: sum(values) / len(values) for key, values in sorted(by_opponent.items())},
        "mean_seat_sum_delta": sum(row["seat_sum_delta"] for row in scored) / len(scored),
        "wins": wins, "draws": draws, "losses": len(scored) - wins - draws,
        "wilson_ci_low": ci_low, "wilson_ci_high": ci_high,
    }


def evaluate(prereg, source_root, split, workers, frozen_horizon=None):
    built = build_candidates(prereg, source_root)
    target = resolve_source(prereg["sources"]["parity_target"], source_root)
    if sha256(target) != prereg["sources"]["parity_target_sha256"]:
        raise RuntimeError("parity target source hash mismatch")
    seed_key = "stage_s_holdout_seeds" if split == "stage_s" else f"stage_p_{split}_seeds"
    seeds = prereg["data"][seed_key]
    horizons = [int(frozen_horizon)] if frozen_horizon is not None else list(range(4, 9))
    tasks = []
    for opponent_id, raw_path in prereg["data"]["opponents"].items():
        opponent = resolve_source(raw_path, source_root)
        for seed in seeds:
            for seat in (0, 1):
                for horizon in horizons:
                    tasks.append((str(ROOT / built[str(horizon)]["path"]), str(target), str(opponent),
                                  opponent_id, seed, seat, horizon))
    started = time.perf_counter()
    rows = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_one_task, task) for task in tasks]
        for future in as_completed(futures):
            rows.append(future.result())
    rows.sort(key=lambda r: (r["horizon"], r["opponent"], r["seed"], r["seat"]))
    failures = [row for row in rows if row["candidate_failure"] or row["target_failure"]
                or row["candidate_status"] != ["DONE", "DONE"]
                or row["target_status"] != ["DONE", "DONE"]
                or row["telemetry"].get("lp_errors", 0)]
    summaries = {str(h): _cluster_scores(rows, h) for h in horizons}
    if split == "train":
        eligible = [h for h in horizons if h > 4 and summaries[str(h)]["score"] >= .5
                    and min(summaries[str(h)]["opponent_scores"].values()) >= .5]
        # Prefer paired score, then margin, then the smaller intervention.
        selected = max(eligible, key=lambda h: (summaries[str(h)]["score"],
                                                summaries[str(h)]["mean_seat_sum_delta"], -h)) if eligible else None
    else:
        selected = int(frozen_horizon)
    chosen = summaries.get(str(selected)) if selected is not None else None
    reasons = []
    if failures: reasons.append("crash_error_or_not_done")
    if selected is None: reasons.append("no_non_parent_horizon_passed_train")
    if chosen and (chosen["score"] < .5 or min(chosen["opponent_scores"].values()) < .5):
        reasons.append("noninferiority_failed")
    if split == "stage_s" and chosen and chosen["wilson_ci_low"] <= .5:
        reasons.append("wilson_superiority_failed")
    if selected is not None and not any(row["horizon"] == selected and row["changed_actions"] > 0 for row in rows):
        reasons.append("compiled_rule_did_not_change_actions")
    return {
        "kind": f"ledger_pruned_sale_race_stage_p_{split}",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": f"python tools/sale_race_stage_p.py {split}",
        "card_id": prereg["card_id"], "split": split,
        "parent_sha256": prereg["sources"]["parent_sha256"],
        "target_sha256": sha256(target), "generated": built,
        "selected_horizon": selected, "summaries": summaries, "rows": rows,
        "summary": {"tasks": len(tasks), "games": len(tasks) * 2, "failures": len(failures),
                    "wall_clock_seconds": round(time.perf_counter() - started, 3)},
        "gate": {"passed": not reasons, "reasons": reasons},
    }


def identity_report(train_path=RESULTS / "stage_p_train.json"):
    """Hash identical probe keys for parent, selected candidate, and target."""
    train = json.loads(Path(train_path).read_text(encoding="utf-8"))
    selected = int(train["selected_horizon"])
    rows = train["rows"]
    probe_keys = sorted({(row["opponent"], row["seed"], row["seat"]) for row in rows})

    def digest(horizon, field):
        indexed = {(row["opponent"], row["seed"], row["seat"]): row
                   for row in rows if row["horizon"] == horizon}
        payload = [{"opponent": key[0], "seed": key[1], "seat": key[2],
                    "action_trace_sha256": indexed[key][field]} for key in probe_keys]
        return hashlib.sha256(json.dumps(payload, sort_keys=True,
                                         separators=(",", ":")).encode()).hexdigest()

    fingerprints = {
        "parent_h4": digest(4, "candidate_actions_sha256"),
        f"candidate_h{selected}": digest(selected, "candidate_actions_sha256"),
        "target_v44": digest(selected, "target_actions_sha256"),
    }


def package_report(train_path=RESULTS / "stage_p_train.json"):
    from kaggle_environments import make

    train = json.loads(Path(train_path).read_text(encoding="utf-8"))
    selected = int(train["selected_horizon"])
    candidate = GENERATED / f"stage_p_h{selected}.py"
    archive = RESULTS / f"candidate_h{selected}.tar.gz"
    build_file_agent(str(archive), str(candidate))
    archive_info = inspect(str(archive))
    env = make("kaggriculture", configuration={"seed": 0})
    observation = json.loads(json.dumps(env.state[0].observation))
    configuration = json.loads(json.dumps(env.configuration))
    smoke_result = smoke(str(archive), observation, configuration)
    passed = (archive_info["names"] == ["main.py"] and archive_info["has_root_main"]
              and not archive_info["escaping"] and not archive_info["pycache"]
              and smoke_result["ok"] and smoke_result["selected"] == "agent"
              and smoke_result["argcount"] == 2 and not smoke_result["empty"]
              and not smoke_result["outside"])
    return {
        "kind": "sale_race_candidate_package_audit",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/sale_race_stage_p.py package",
        "selected_horizon": selected, "candidate_sha256": sha256(candidate),
        "archive": str(archive.relative_to(ROOT)),
        "canonical_package_sha256": canonical_content_sha256(str(archive)),
        "archive_info": archive_info,
        "smoke": {key: value for key, value in smoke_result.items() if key != "extract_dir"},
        "gate": {"passed": passed, "reasons": [] if passed else ["PACKAGE_AUDIT_FAILED"]},
    }
    candidate = fingerprints[f"candidate_h{selected}"]
    return {
        "kind": "sale_race_fixed_probe_behavior_identity",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": "python tools/sale_race_stage_p.py identity",
        "protocol": "stage_p_train frozen opponent x seed x both-seat submitted-action traces",
        "probe_count": len(probe_keys), "selected_horizon": selected,
        "fingerprints": fingerprints,
        "candidate_differs_from_parent": candidate != fingerprints["parent_h4"],
        "candidate_differs_from_target": candidate != fingerprints["target_v44"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "train", "validation", "stage_s", "identity", "package"))
    parser.add_argument("--source-root", default=r"D:\project\Kaggriculture")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--frozen-horizon", type=int)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    if args.command == "build":
        print(json.dumps(build_candidates(prereg, args.source_root), indent=2))
        return 0
    if args.command == "identity":
        report = identity_report()
        out = args.out or RESULTS / "behavior_identity.json"
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0 if report["candidate_differs_from_parent"] and report["candidate_differs_from_target"] else 2
    if args.command == "package":
        report = package_report()
        out = args.out or RESULTS / "package_audit.json"
        out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0 if report["gate"]["passed"] else 2
    if args.command in ("validation", "stage_s") and args.frozen_horizon is None:
        raise SystemExit("--frozen-horizon is required for validation/stage_s")
    report = evaluate(prereg, args.source_root, args.command, args.workers, args.frozen_horizon)
    out = args.out or RESULTS / f"stage_p_{args.command}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"selected_horizon": report["selected_horizon"],
                      "summary": report["summary"], "gate": report["gate"],
                      "summaries": report["summaries"]}, indent=2))
    return 0 if report["gate"]["passed"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
