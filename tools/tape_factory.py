"""Offline tape record/replay for CARD-OFFLINE-TAPE-FACTORY Stage 0.

Does not import root ``main.py``. Production 0909 is loaded only through
``IsolatedFileAgent``. Stage 1 beam search is not implemented on this card.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.engine_contract import PACKAGE_VERSION, verify_installed_engine
from tools.isolated_file_agent import IsolatedFileAgent, action_digest
from tools.obs_codec import encode_observation, farm_money
from tools.tape_ood import classify_route, examiner_class

ROUTE_STEP = 144
FINAL_PLAN_STEP = 648
PREREG = ROOT / "src" / "agent" / "experiments" / "prereg" / "offline_tape_factory.json"
RESULTS = ROOT / "src" / "agent" / "experiments" / "results" / "offline_tape_factory"
DEFAULT_AGENT = ROOT / "main.py"
PASS = "pass"


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_prereg():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def canonical_action(action):
    return json.loads(json.dumps(action, sort_keys=True, allow_nan=False))


class TapePlayer:
    """Stateless lookup of recorded submitted actions, indexed by ``obs.step``."""

    def __init__(self, actions):
        self.actions = [canonical_action(item) for item in list(actions or [])]

    def __call__(self, observation, configuration=None):
        obs = encode_observation(observation)
        try:
            step = int(obs.get("step", 0) or 0)
        except (TypeError, ValueError):
            step = 0
        if 0 <= step < len(self.actions):
            return deepcopy(self.actions[step])
        nh = 0
        farms = obs.get("farms") or []
        player = int(obs.get("player", 0) or 0)
        if isinstance(farms, (list, tuple)) and 0 <= player < len(farms):
            farm = farms[player] or {}
            hands = farm.get("hands") or []
            if isinstance(hands, (list, tuple)):
                nh = len(hands)
        return {"farmer": ["PASS"], "hands": [["PASS"] for _ in range(nh)], "market": []}


class RecordingAgent:
    def __init__(self, inner):
        self.inner = inner
        self.actions = []
        self.steps = []
        self.shops_by_step = {}
        self.failure = None

    def __call__(self, observation, configuration):
        obs = encode_observation(observation)
        try:
            step = int(obs.get("step", 0) or 0)
        except (TypeError, ValueError):
            step = 0
        shops = list((obs.get("town") or {}).get("unlocked_shops") or [])
        self.shops_by_step[step] = shops
        try:
            action = self.inner(observation, configuration)
        except BaseException as exc:
            self.failure = repr(exc)
            action = {"farmer": ["PASS"], "hands": [], "market": []}
        stored = canonical_action(action)
        self.actions.append(stored)
        self.steps.append(step)
        return deepcopy(stored)


def run_stage_1(*_args, **_kwargs):
    raise RuntimeError(
        "Stage 1 engine_rollout_beam_at_named_fork is not authorized on CARD-OFFLINE-TAPE-FACTORY"
    )


def _statuses(env):
    return [str(row.status) for row in env.state]


def _rewards(env):
    return [float(row.reward or 0.0) for row in env.state]


def fork_events_from_recording(shops_by_step):
    ordered = sorted((int(step), list(shops)) for step, shops in shops_by_step.items())
    f1 = None
    f4 = []
    prev_len = 0
    for step, shops in ordered:
        if f1 is None and step >= ROUTE_STEP and len(shops) >= 2:
            route = classify_route(shops)
            f1 = {
                "step": step,
                "pair": list(shops[:2]),
                "unlocked_shops": shops,
                "route": route,
            }
        if prev_len >= 2 and len(shops) > prev_len:
            f4.append({"step": step, "unlocked_shops": shops})
        prev_len = len(shops)
    f2 = None
    if f1 is not None:
        route = f1["route"]
        f2 = {
            "yarn_in_first_two": bool(route.get("yarn_in_first_two")),
            "route_kind": route.get("route_kind"),
            "plan_id": route.get("plan_id"),
            "in_support": bool(route.get("in_support")),
            "shop_key_ood": bool(route.get("shop_key_ood")),
        }
    return {
        "F1_first_two_shops_step_144": f1,
        "F2_yarn_in_first_two": f2,
        "F3_final_plan_step_648": any(step >= FINAL_PLAN_STEP for step, _ in ordered),
        "F4_later_shop_unlocks": f4,
    }


def _play(env_agents, seed):
    from kaggle_environments import make

    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.run(env_agents)
    return env


def record_episode(agent, seed, seat, opponent=PASS, opponent_id=None):
    """Record submitted actions from ``agent``. ``opponent`` may be builtin or callable."""
    recorder = RecordingAgent(agent)
    pair = [recorder, opponent] if int(seat) == 0 else [opponent, recorder]
    env = _play(pair, seed)
    statuses = _statuses(env)
    rewards = _rewards(env)
    forks = fork_events_from_recording(recorder.shops_by_step)
    route = (forks["F1_first_two_shops_step_144"] or {}).get("route")
    if route is None:
        final_shops = []
        if recorder.shops_by_step:
            final_shops = recorder.shops_by_step[max(recorder.shops_by_step)]
        route = classify_route(final_shops)
    our_reward = rewards[int(seat)] if int(seat) < len(rewards) else farm_money(env, seat)
    illegal = any(item in {"ERROR", "INVALID"} for item in statuses)
    if opponent_id is None:
        opponent_id = opponent if isinstance(opponent, str) else "file"
    return {
        "kind": "recorded_episode_tape",
        "schema_version": 1,
        "engine_pin": "kaggle-environments==%s" % PACKAGE_VERSION,
        "seed": int(seed),
        "seat": int(seat),
        "opponent": opponent_id,
        "source_agent": "production_0909",
        "examiner_class": examiner_class(opponent_id),
        "submitted_actions": recorder.actions,
        "action_steps": recorder.steps,
        "action_sha256": action_digest(recorder.actions) if not recorder.failure else None,
        "n_actions": len(recorder.actions),
        "fork_events": forks,
        "route": route,
        "unlocked_shops": (forks["F1_first_two_shops_step_144"] or {}).get("unlocked_shops")
        or (recorder.shops_by_step.get(max(recorder.shops_by_step)) if recorder.shops_by_step else []),
        "status": statuses,
        "rewards": rewards,
        "our_reward": float(our_reward),
        "opp_reward": float(rewards[1 - int(seat)]) if len(rewards) == 2 else None,
        "crash": recorder.failure,
        "illegal": illegal,
        "env_steps": len(env.steps),
    }


def replay_recorded_tape(tape, opponent=PASS):
    seed = int(tape["seed"])
    seat = int(tape["seat"])
    recorder = RecordingAgent(TapePlayer(tape["submitted_actions"]))
    pair = [recorder, opponent] if seat == 0 else [opponent, recorder]
    env = _play(pair, seed)
    statuses = _statuses(env)
    rewards = _rewards(env)
    our_reward = rewards[seat] if seat < len(rewards) else farm_money(env, seat)
    illegal = any(item in {"ERROR", "INVALID"} for item in statuses)
    return {
        "kind": "replayed_episode_tape",
        "seed": seed,
        "seat": seat,
        "opponent": opponent,
        "submitted_actions": recorder.actions,
        "action_sha256": action_digest(recorder.actions) if not recorder.failure else None,
        "n_actions": len(recorder.actions),
        "status": statuses,
        "rewards": rewards,
        "our_reward": float(our_reward),
        "crash": recorder.failure,
        "illegal": illegal,
        "env_steps": len(env.steps),
    }


def compare_record_replay(recorded, replayed):
    reasons = []
    if recorded.get("crash") or replayed.get("crash"):
        reasons.append("crash")
    if recorded.get("illegal") or replayed.get("illegal"):
        reasons.append("illegal")
    if recorded.get("status") != ["DONE", "DONE"] or replayed.get("status") != ["DONE", "DONE"]:
        reasons.append("not_done")
    if recorded.get("n_actions") != replayed.get("n_actions"):
        reasons.append("action_count")
    rec_actions = recorded.get("submitted_actions") or []
    rep_actions = replayed.get("submitted_actions") or []
    n = min(len(rec_actions), len(rep_actions))
    mismatch_steps = [i for i in range(n) if rec_actions[i] != rep_actions[i]]
    if mismatch_steps or len(rec_actions) != len(rep_actions):
        reasons.append("action_mismatch")
    if float(recorded.get("our_reward") or 0.0) != float(replayed.get("our_reward") or 0.0):
        reasons.append("cash_mismatch")
    route = recorded.get("route") or {}
    if route.get("shop_key_ood"):
        reasons.append("shop_key_ood")
    if route.get("plan_id") == 0 and route.get("route_kind") == "unknown":
        reasons.append("plan_0_marked_unknown")
    if recorded.get("examiner_class") != "builtin_not_eval01":
        reasons.append("examiner_not_builtin_pass")
    return {
        "ok": not reasons,
        "reasons": reasons,
        "n_action_mismatches": len(mismatch_steps),
        "first_mismatch_step": mismatch_steps[0] if mismatch_steps else None,
        "recorded_reward": recorded.get("our_reward"),
        "replayed_reward": replayed.get("our_reward"),
        "plan_id": route.get("plan_id"),
        "route_kind": route.get("route_kind"),
    }


def identity_vs_pass(agent, expected_reward, expected_digest):
    recorded = record_episode(agent, seed=0, seat=0, opponent=PASS)
    digest = recorded.get("action_sha256")
    reward = recorded.get("our_reward")
    ok = (
        recorded.get("status") == ["DONE", "DONE"]
        and recorded.get("crash") is None
        and not recorded.get("illegal")
        and digest == expected_digest
        and float(reward) == float(expected_reward)
    )
    return {
        "ok": ok,
        "digest": digest,
        "expected_digest": expected_digest,
        "reward": reward,
        "expected_reward": expected_reward,
        "status": recorded.get("status"),
        "n_actions": recorded.get("n_actions"),
        "route": recorded.get("route"),
        "crash": recorded.get("crash"),
    }, recorded


def write_json(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def append_jsonl(path, payload):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, allow_nan=False) + "\n")


def write_heartbeat(path, **fields):
    payload = {"updated_at": utc_now(), "pid": os.getpid()}
    payload.update(fields)
    write_json(path, payload)


def strip_actions(tape):
    row = dict(tape)
    row.pop("submitted_actions", None)
    row.pop("action_steps", None)
    return row


def run_stage0(agent_path=None, out_dir=None):
    prereg = load_prereg()
    if not prereg["stage_0"]["authorized"] or prereg["stage_1"]["authorized"]:
        raise RuntimeError("prereg Stage 0/1 authorization mismatch")
    verify_installed_engine()
    agent_path = str(Path(agent_path or DEFAULT_AGENT).resolve())
    out = Path(out_dir or RESULTS)
    out.mkdir(parents=True, exist_ok=True)
    tapes_dir = out / "tapes"
    tapes_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out / "games.jsonl"
    if jsonl_path.exists():
        jsonl_path.unlink()
    heartbeat = out / "heartbeat.json"
    started = time.perf_counter()
    started_at = utc_now()
    identity_spec = prereg["stage_0"]["identity"]
    block = prereg["stage_0"]["replay_block"]
    seeds = list(range(int(block["lo"]), int(block["hi"]) + 1))
    seats = list(block["seats"])
    total = len(seeds) * len(seats)
    mismatches = []
    rows = []

    write_heartbeat(
        heartbeat,
        started_at=started_at,
        current="identity seed=0 seat=0",
        completed=0,
        total=total,
    )

    with IsolatedFileAgent(agent_path) as agent:
        identity, identity_tape = identity_vs_pass(
            agent,
            identity_spec["expected_reward"],
            identity_spec["expected_behavior_fingerprint"],
        )
        write_json(out / "identity.json", {
            "captured_at": utc_now(),
            "source": "python tools/tape_factory.py stage0",
            "kind": "tape_factory_identity",
            **identity,
        })
        if not identity["ok"]:
            decision = {
                "card": "CARD-OFFLINE-TAPE-FACTORY",
                "status": "DECIDED_REJECT",
                "reason": "identity_fingerprint_drift",
                "identity": identity,
                "stage_1_ran": False,
                "root_main_py_changed": False,
                "captured_at": utc_now(),
            }
            write_json(out / "decision.json", decision)
            return decision

        completed = 0
        for seed in seeds:
            for seat in seats:
                completed += 1
                label = "seed=%s seat=%s" % (seed, seat)
                write_heartbeat(
                    heartbeat,
                    started_at=started_at,
                    current=label,
                    completed=completed,
                    total=total,
                )
                agent.reset()
                recorded = record_episode(agent, seed, seat, opponent=PASS)
                replayed = replay_recorded_tape(recorded, opponent=PASS)
                cmp = compare_record_replay(recorded, replayed)
                tape_name = "seed-%s-seat-%s.json" % (seed, seat)
                tape_payload = dict(recorded)
                tape_payload["replay"] = strip_actions(replayed)
                tape_payload["compare"] = cmp
                write_json(tapes_dir / tape_name, tape_payload)
                row = {
                    "seed": seed,
                    "seat": seat,
                    "ok": cmp["ok"],
                    "reasons": cmp["reasons"],
                    "recorded_reward": recorded.get("our_reward"),
                    "replayed_reward": replayed.get("our_reward"),
                    "action_sha256": recorded.get("action_sha256"),
                    "replay_sha256": replayed.get("action_sha256"),
                    "n_actions": recorded.get("n_actions"),
                    "status": recorded.get("status"),
                    "route_kind": (recorded.get("route") or {}).get("route_kind"),
                    "plan_id": (recorded.get("route") or {}).get("plan_id"),
                    "examiner_class": recorded.get("examiner_class"),
                    "tape": str((tapes_dir / tape_name).relative_to(ROOT)).replace("\\", "/"),
                }
                append_jsonl(jsonl_path, row)
                rows.append(row)
                if not cmp["ok"]:
                    mismatches.append(row)

    elapsed = time.perf_counter() - started
    passed = not mismatches
    decision = {
        "card": "CARD-OFFLINE-TAPE-FACTORY",
        "class": "FOUNDATION",
        "status": "DECIDED_ACCEPT_FOUNDATION" if passed else "DECIDED_REJECT",
        "submission_capable": False,
        "stage_0": "record_and_replay",
        "stage_1_ran": False,
        "root_main_py_changed": False,
        "upload": False,
        "captured_at": utc_now(),
        "source": "python tools/tape_factory.py stage0",
        "engine_pin": "kaggle-environments==%s" % PACKAGE_VERSION,
        "identity": identity,
        "n_record_replay": len(rows),
        "n_expected": total,
        "n_ok": sum(1 for row in rows if row["ok"]),
        "mismatches": mismatches,
        "wall_clock_seconds": round(elapsed, 3),
        "limit_minutes": prereg["stage_0"]["wall_clock"]["limit_minutes"],
        "seeds": "%s-%s" % (block["lo"], block["hi"]),
        "next": "STOP_AND_REPORT" if passed else "fix Stage 0 plumbing",
    }
    write_json(out / "decision.json", decision)
    write_heartbeat(
        heartbeat,
        started_at=started_at,
        current="done",
        completed=total,
        total=total,
        elapsed_seconds=round(elapsed, 3),
    )
    return decision


def _build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("identity")
    rec = sub.add_parser("record")
    rec.add_argument("--seed", type=int, required=True)
    rec.add_argument("--seat", type=int, default=0)
    rec.add_argument("--out", type=Path)
    sub.add_parser("stage0")
    return parser


def main(argv=None):
    args = _build_parser().parse_args(argv)
    verify_installed_engine()
    agent_path = str(DEFAULT_AGENT)
    if args.command == "identity":
        with IsolatedFileAgent(agent_path) as agent:
            prereg = load_prereg()
            report, _tape = identity_vs_pass(
                agent,
                prereg["stage_0"]["identity"]["expected_reward"],
                prereg["stage_0"]["identity"]["expected_behavior_fingerprint"],
            )
        print(json.dumps(report, indent=2, allow_nan=False))
        return 0 if report["ok"] else 1
    if args.command == "record":
        with IsolatedFileAgent(agent_path) as agent:
            tape = record_episode(agent, args.seed, args.seat)
        replayed = replay_recorded_tape(tape)
        cmp = compare_record_replay(tape, replayed)
        payload = {"record": strip_actions(tape), "replay": strip_actions(replayed), "compare": cmp}
        text = json.dumps(payload, indent=2, allow_nan=False)
        if args.out:
            write_json(args.out, {**tape, "compare": cmp, "replay": strip_actions(replayed)})
        print(text)
        return 0 if cmp["ok"] else 1
    if args.command == "stage0":
        decision = run_stage0()
        print(json.dumps({k: decision[k] for k in (
            "status", "n_ok", "n_record_replay", "wall_clock_seconds", "identity",
        ) if k in decision}, indent=2, allow_nan=False))
        return 0 if decision["status"] == "DECIDED_ACCEPT_FOUNDATION" else 1
    raise SystemExit("unknown command")


if __name__ == "__main__":
    sys.exit(main())
