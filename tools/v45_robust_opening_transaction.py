#!/usr/bin/env python3
"""Compile a bounded V45 opening transaction with exact two-turn engine checks."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import statistics
import sys
from collections import Counter
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.isolated_file_agent import IsolatedFileAgent  # noqa: E402
from tools.replay_io import load_episode  # noqa: E402


PARENT_MARKET = [["BUY_PRODUCT", "WHEAT", 70], ["SELL", "WHEAT", 70]]
EMPTY_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def plain(value):
    return json.loads(json.dumps(value, allow_nan=False))


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_action(value):
    if not isinstance(value, dict):
        return deepcopy(EMPTY_ACTION)
    return {
        "farmer": deepcopy(value.get("farmer") or ["PASS"]),
        "hands": deepcopy(value.get("hands") or []),
        "market": deepcopy(value.get("market") or []),
    }


def select_teacher_rows(catalog, raw_root, limit=40):
    rows = []
    skipped = Counter()
    for entry in catalog.get("episodes", []):
        if entry.get("self_play"):
            skipped["self_play"] += 1
            continue
        seat = entry.get("our_seat")
        if seat not in (0, 1):
            skipped["missing_unique_our_seat"] += 1
            continue
        raw_path = Path(raw_root) / str(entry.get("raw_path", ""))
        if not raw_path.is_file():
            skipped["raw_missing"] += 1
            continue
        observed_hash = file_sha256(raw_path)
        if observed_hash != entry.get("sha256"):
            skipped["raw_hash_mismatch"] += 1
            continue
        replay = load_episode(str(raw_path))
        if len(replay.get("steps", [])) < 3:
            skipped["short_replay"] += 1
            continue
        rows.append({
            "episode_id": int(entry["episode_id"]),
            "seed": int(entry["seed"]),
            "our_seat": int(seat),
            "raw_path": str(raw_path),
            "raw_sha256": observed_hash,
            "replay": replay,
        })
        if len(rows) == limit:
            break
    return rows, dict(sorted(skipped.items()))


def opponent_market(row):
    opponent = 1 - row["our_seat"]
    action = row["replay"]["steps"][1][opponent].get("action") or {}
    return deepcopy(action.get("market") or [])


def quantity_alphabet(rows):
    quantities = {5, 70}
    for row in rows:
        market = opponent_market(row)
        buy_total = 0
        for order in market:
            if not (isinstance(order, list) and len(order) >= 3 and order[1] == "WHEAT"):
                continue
            try:
                quantity = int(order[2])
            except (TypeError, ValueError):
                continue
            if 1 <= quantity <= 100:
                quantities.add(quantity)
                if order[0] == "BUY_PRODUCT":
                    buy_total += quantity
        if 1 <= buy_total <= 100:
            quantities.add(buy_total)
    return sorted(quantities)


def enumerate_candidates(alphabet):
    alphabet = sorted(set(int(value) for value in alphabet if 1 <= int(value) <= 100))
    alphabet_set = set(alphabet)
    result = []
    for quantity in alphabet:
        if quantity != 70:
            result.append({
                "id": f"single-neutral-{quantity}",
                "grammar": "single_neutral",
                "market0": [["BUY_PRODUCT", "WHEAT", quantity], ["SELL", "WHEAT", quantity]],
                "delete_step1_buy5": False,
            })
    for first in alphabet:
        for second in alphabet:
            if second < first or first + second not in alphabet_set:
                continue
            result.append({
                "id": f"split-neutral-{first}-{second}",
                "grammar": "split_neutral",
                "market0": [
                    ["BUY_PRODUCT", "WHEAT", first],
                    ["BUY_PRODUCT", "WHEAT", second],
                    ["SELL", "WHEAT", first + second],
                ],
                "delete_step1_buy5": False,
            })
    for quantity in alphabet:
        if quantity > 5:
            result.append({
                "id": f"carry-feed-{quantity}",
                "grammar": "carry_feed",
                "market0": [
                    ["BUY_PRODUCT", "WHEAT", quantity],
                    ["SELL", "WHEAT", quantity - 5],
                ],
                "delete_step1_buy5": True,
            })
    result.append({
        "id": "legacy-obligation",
        "grammar": "legacy_obligation",
        "market0": [
            ["BUY_PRODUCT", "WHEAT", 5],
            ["BUY_PRODUCT", "WHEAT", 10],
            ["SELL", "WHEAT", 60],
        ],
        "delete_step1_buy5": False,
    })
    return result


def transform_action(parent_action, candidate, submitted_turn):
    action = safe_action(parent_action)
    if submitted_turn == 0:
        if action["market"] != PARENT_MARKET:
            raise RuntimeError(f"parent step-0 market drifted: {action['market']!r}")
        action["market"] = deepcopy(candidate["market0"])
        return action
    if submitted_turn != 1 or not candidate["delete_step1_buy5"]:
        return action
    target = ["BUY_PRODUCT", "WHEAT", 5]
    matches = [index for index, order in enumerate(action["market"]) if order == target]
    if len(matches) != 1:
        raise RuntimeError(f"carry-feed expected exactly one step-1 BUY WHEAT 5, got {len(matches)}")
    del action["market"][matches[0]]
    return action


def physical_snapshot(observation, seat):
    farm = plain(observation.farms[seat])
    farm.pop("money", None)
    return {"farm": farm, "private": plain(observation.private)}


def successful_wheat_units(log, seat):
    counts = Counter()
    for event in log:
        if event["seat"] == seat and event["ok"] and event["item"] == "WHEAT":
            counts[event["op"]] += 1
    return dict(counts)


def expected_wheat_units(market):
    counts = Counter()
    for order in market:
        if (isinstance(order, list) and len(order) >= 3
                and order[0] in {"BUY_PRODUCT", "SELL"} and order[1] == "WHEAT"):
            counts[order[0]] += int(order[2])
    return dict(counts)


def engine_step_with_commit_log(env, actions):
    import kaggle_environments.envs.kaggriculture.kaggriculture as engine

    sentinel = "__teacher_observed_seat__"
    for seat, farm in enumerate(env.state[0].observation.farms):
        farm[sentinel] = seat
    original = engine._commit_unit
    events = []

    def observed_commit(op, item, price, farm, private, market, shed_capacity=100):
        ok = original(op, item, price, farm, private, market, shed_capacity)
        events.append({
            "seat": farm.get(sentinel), "op": op, "item": item,
            "price": float(price), "ok": bool(ok),
        })
        return ok

    engine._commit_unit = observed_commit
    try:
        env.step(actions)
    finally:
        engine._commit_unit = original
        for state in env.state:
            for farm in state.observation.farms:
                farm.pop(sentinel, None)
    return events


def replay_action(row, submitted_turn, seat):
    return safe_action(row["replay"]["steps"][submitted_turn + 1][seat].get("action"))


def run_two_turns(parent, row, candidate=None, verify_replay=False):
    from kaggle_environments import make

    seat = row["our_seat"]
    opponent = 1 - seat
    env = make("kaggriculture", configuration={"seed": row["seed"]})
    env.reset()
    parent.reset()
    commit_logs = []
    submitted_actions = []
    for submitted_turn in (0, 1):
        parent_action = safe_action(parent(env.state[seat].observation, env.configuration))
        if verify_replay:
            expected_parent = replay_action(row, submitted_turn, seat)
            if parent_action != expected_parent:
                telemetry = parent.telemetry()
                raise RuntimeError(
                    f"parent/replay action mismatch episode={row['episode_id']} "
                    f"turn={submitted_turn}: {canonical(parent_action)} != "
                    f"{canonical(expected_parent)} telemetry={canonical(telemetry)}")
        our_action = (transform_action(parent_action, candidate, submitted_turn)
                      if candidate is not None else parent_action)
        other_action = replay_action(row, submitted_turn, opponent)
        actions = [None, None]
        actions[seat] = our_action
        actions[opponent] = other_action
        submitted_actions.append(deepcopy(our_action))
        commit_logs.append(engine_step_with_commit_log(env, actions))
        statuses = [str(state.status) for state in env.state]
        if statuses != ["ACTIVE", "ACTIVE"]:
            raise RuntimeError(
                f"two-turn execution did not remain ACTIVE episode={row['episode_id']} "
                f"turn={submitted_turn}: {statuses}")
    reconnect_action = safe_action(parent(env.state[seat].observation, env.configuration))
    return {
        "money": float(env.state[seat].observation.farms[seat].money),
        "physical": physical_snapshot(env.state[seat].observation, seat),
        "reconnect_action": reconnect_action,
        "submitted_actions": submitted_actions,
        "commit_logs": commit_logs,
    }


def candidate_scenario(parent, row, control, candidate):
    try:
        result = run_two_turns(parent, row, candidate=candidate)
        expected = expected_wheat_units(candidate["market0"])
        successful = successful_wheat_units(result["commit_logs"][0], row["our_seat"])
        return {
            "episode_id": row["episode_id"],
            "seed": row["seed"],
            "cash_delta": result["money"] - control["money"],
            "physical_equal": result["physical"] == control["physical"],
            "reconnect_equal": result["reconnect_action"] == control["reconnect_action"],
            "inserted_units_expected": expected,
            "inserted_units_successful": successful,
            "all_inserted_units_succeeded": successful == expected,
            "action_digest": hashlib.sha256(canonical(result["submitted_actions"]).encode()).hexdigest(),
            "error": None,
        }
    except BaseException as exc:
        return {
            "episode_id": row["episode_id"], "seed": row["seed"],
            "cash_delta": None, "physical_equal": False, "reconnect_equal": False,
            "inserted_units_expected": expected_wheat_units(candidate["market0"]),
            "inserted_units_successful": {}, "all_inserted_units_succeeded": False,
            "action_digest": None, "error": f"{type(exc).__name__}: {exc}",
        }


def summarize_candidate(candidate, scenarios, total_scenarios):
    deltas = [row["cash_delta"] for row in scenarios if row["cash_delta"] is not None]
    passes = (
        len(scenarios) == total_scenarios
        and len(deltas) == total_scenarios
        and all(row["physical_equal"] for row in scenarios)
        and all(row["reconnect_equal"] for row in scenarios)
        and all(row["all_inserted_units_succeeded"] for row in scenarios)
        and min(deltas, default=float("-inf")) > 0
    )
    return {
        "id": candidate["id"], "grammar": candidate["grammar"],
        "market0": candidate["market0"],
        "delete_step1_buy5": candidate["delete_step1_buy5"],
        "scenario_count": len(scenarios),
        "worst_cash_delta": min(deltas) if deltas else None,
        "mean_cash_delta": statistics.fmean(deltas) if deltas else None,
        "physical_mismatches": sum(not row["physical_equal"] for row in scenarios),
        "reconnect_mismatches": sum(not row["reconnect_equal"] for row in scenarios),
        "inserted_order_failures": sum(not row["all_inserted_units_succeeded"] for row in scenarios),
        "errors": sum(row["error"] is not None for row in scenarios),
        "passes_teacher_gate": passes,
        "behavior_digest": hashlib.sha256(
            canonical([row["action_digest"] for row in scenarios]).encode()).hexdigest(),
        "scenarios": scenarios,
    }


def simplicity(summary):
    return len(summary["market0"])


def rank_key(summary):
    return (
        -summary["worst_cash_delta"], -summary["mean_cash_delta"],
        simplicity(summary), canonical(summary["market0"]),
    )


def select_compiled(summaries, limit=4):
    passing = [summary for summary in summaries if summary["passes_teacher_gate"]]
    by_behavior = {}
    for summary in sorted(passing, key=rank_key):
        by_behavior.setdefault(summary["behavior_digest"], summary)
    by_grammar = {}
    for summary in sorted(by_behavior.values(), key=rank_key):
        by_grammar.setdefault(summary["grammar"], summary)
    return sorted(by_grammar.values(), key=rank_key)[:limit]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prereg", default="src/agent/experiments/prereg/v45_robust_opening_transaction.json")
    parser.add_argument("--agent", required=True)
    parser.add_argument("--raw-root", required=True)
    parser.add_argument("--output", default="src/agent/experiments/results/v45_robust_opening_transaction/teacher.json")
    args = parser.parse_args()

    prereg_path = ROOT / args.prereg
    prereg = json.loads(prereg_path.read_text(encoding="utf-8"))
    if file_sha256(args.agent) != prereg["controls"]["mechanism_control"]["source_sha256"]:
        raise SystemExit("parent source SHA-256 mismatch")
    catalog_path = ROOT / prereg["teacher_inputs"]["catalog"]
    if file_sha256(catalog_path) != prereg["teacher_inputs"]["catalog_sha256"]:
        raise SystemExit("catalog SHA-256 mismatch")
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    rows, skipped = select_teacher_rows(catalog, args.raw_root, limit=40)
    if len(rows) != 40:
        raise SystemExit(f"expected 40 hash-verified teacher rows, got {len(rows)}; skipped={skipped}")

    families = Counter(canonical(opponent_market(row)) for row in rows)
    alphabet = quantity_alphabet(rows)
    candidates = enumerate_candidates(alphabet)
    controls = {}
    summaries = []
    with IsolatedFileAgent(
            args.agent, startup_timeout=120, action_timeout=120,
            reload_on_reset=True) as parent:
        for row in rows:
            controls[row["episode_id"]] = run_two_turns(parent, row, verify_replay=True)
        for candidate in candidates:
            scenarios = []
            for row in rows:
                scenario = candidate_scenario(parent, row, controls[row["episode_id"]], candidate)
                scenarios.append(scenario)
                if (scenario["error"] or not scenario["physical_equal"]
                        or not scenario["reconnect_equal"]
                        or not scenario["all_inserted_units_succeeded"]
                        or scenario["cash_delta"] <= 0):
                    break
            summaries.append(summarize_candidate(candidate, scenarios, len(rows)))

    compiled = select_compiled(summaries, limit=4)
    teacher_pass = len(families) >= 8 and 1 <= len(compiled) <= 4
    document = {
        "kind": "v45_robust_opening_transaction_teacher",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "source": (
            f"python tools/v45_robust_opening_transaction.py --prereg {args.prereg} "
            f"--agent <sha256:{file_sha256(args.agent)}> --raw-root <local-audited> "
            f"--output {args.output}"),
        "boundary": "Replay prefixes are exact two-turn stress teachers only; they are not win-rate or promotion evidence.",
        "prereg_sha256": file_sha256(prereg_path),
        "catalog_sha256": file_sha256(catalog_path),
        "raw_hash_coverage": len(rows),
        "selected_episodes": [
            {key: row[key] for key in ("episode_id", "seed", "our_seat", "raw_sha256")}
            for row in rows
        ],
        "skipped_before_selection_complete": skipped,
        "opponent_first_turn_family_count": len(families),
        "opponent_first_turn_families": dict(sorted(families.items())),
        "quantity_alphabet": alphabet,
        "enumerated_candidate_count": len(candidates),
        "teacher_pass": teacher_pass,
        "decision": "ADVANCE_STAGE_P" if teacher_pass else "DECIDED_REJECT_TEACHER_GATE",
        "compiled_candidates": [
            {key: value for key, value in summary.items() if key != "scenarios"}
            for summary in compiled
        ],
        "candidate_summaries": summaries,
    }
    output = ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(document, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "teacher_pass": teacher_pass,
        "decision": document["decision"],
        "families": len(families),
        "alphabet": alphabet,
        "enumerated": len(candidates),
        "compiled": [item["id"] for item in compiled],
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
