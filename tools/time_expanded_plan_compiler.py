#!/usr/bin/env python3
"""Time-expanded offline plan compiler for D.1.

This is a foundation asset, not an online policy.  It runs a deterministic
dynamic program over day-boundary macro options.  The DP core is pure and
testable; the engine transition uses the pinned Kaggriculture environment as
the counterfactual scorer, so option values come from rollouts rather than a
hand-written terminal heuristic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from tools.day_boundary_compiler import (  # noqa: E402
    PRODUCTION_CONTINUATION,
    _copy_action,
    _day_hour,
    _intent_by_name,
    _obs_pair,
    act_with_intent,
    option_names,
)

PASS_ACTION = {"farmer": ["PASS"], "hands": [], "market": []}


def _stable_hash(payload: Mapping[str, Any], n: int = 16) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:n]


def _bucket(value: Any, width: int) -> int:
    try:
        return int(float(value) // max(1, int(width)))
    except (TypeError, ValueError, OverflowError):
        return 0


def observation_state_key(observation: Mapping[str, Any], player: int) -> str:
    """Declared coarse merge key for day-boundary DP states."""
    try:
        player = int(player)
    except (TypeError, ValueError):
        player = 0
    farms = observation.get("farms") if isinstance(observation, Mapping) else []
    farm = farms[player] if isinstance(farms, list) and 0 <= player < len(farms) else {}
    private = observation.get("private") if isinstance(observation, Mapping) else {}
    market = observation.get("market") if isinstance(observation, Mapping) else {}
    tiles = farm.get("tiles") if isinstance(farm, Mapping) else []
    crops: Dict[str, int] = {}
    herd = 0
    if isinstance(tiles, list):
        for row in tiles:
            if not isinstance(row, list):
                continue
            for tile in row:
                if not isinstance(tile, Mapping):
                    continue
                if tile.get("kind") == "PLANT":
                    crop = str(tile.get("crop") or "")
                    crops[crop] = crops.get(crop, 0) + 1
                elif tile.get("kind") in ("COOP", "PASTURE") and tile.get("animal"):
                    herd += 1
    shed = private.get("shed") if isinstance(private, Mapping) else {}
    inv = market.get("inventory") if isinstance(market, Mapping) else {}
    shallow = {}
    for item in ("MELON", "STRAWBERRY", "WOOL", "MILK", "FERTILIZER"):
        shallow[item] = _bucket((inv or {}).get(item, 10000), 50)
    payload = {
        "day": observation.get("day", 0) if isinstance(observation, Mapping) else 0,
        "hour": observation.get("hour", 0) if isinstance(observation, Mapping) else 0,
        "land": tuple((farm.get("unlocked_quadrants") or ["NW"]) if isinstance(farm, Mapping) else ["NW"]),
        "cash": _bucket(farm.get("money", 0) if isinstance(farm, Mapping) else 0, 250),
        "herd": herd,
        "crops": {k: crops[k] for k in sorted(crops)},
        "shed": {k: _bucket(v, 10) for k, v in sorted((shed or {}).items())},
        "market": shallow,
    }
    return _stable_hash(payload)


@dataclass(frozen=True)
class DPNode:
    """One compiler state at a day boundary."""

    day: int
    state_key: str
    plan: Tuple[Tuple[int, str], ...] = field(default_factory=tuple)
    score: float = 0.0
    margin: float = 0.0
    candidate_reward: float = 0.0
    opponent_reward: float = 0.0
    crashes: int = 0

    @property
    def node_key(self) -> str:
        return "%02d:%s" % (int(self.day), self.state_key)

    def to_json(self) -> Dict[str, Any]:
        return {
            "day": self.day,
            "state_key": self.state_key,
            "plan": [[d, name] for d, name in self.plan],
            "score": self.score,
            "margin": self.margin,
            "candidate_reward": self.candidate_reward,
            "opponent_reward": self.opponent_reward,
            "crashes": self.crashes,
        }

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> "DPNode":
        return cls(
            day=int(data.get("day", 0)),
            state_key=str(data.get("state_key", "root")),
            plan=tuple((int(d), str(name)) for d, name in (data.get("plan") or [])),
            score=float(data.get("score", 0.0)),
            margin=float(data.get("margin", 0.0)),
            candidate_reward=float(data.get("candidate_reward", 0.0)),
            opponent_reward=float(data.get("opponent_reward", 0.0)),
            crashes=int(data.get("crashes", 0)),
        )


@dataclass(frozen=True)
class TransitionResult:
    """Result of adding one option to a DP node and scoring with an oracle."""

    option: str
    dst_day: int
    state_key: str
    margin: float
    candidate_reward: float
    opponent_reward: float
    crash: bool = False
    metadata: Mapping[str, Any] = field(default_factory=dict)


TransitionFn = Callable[[DPNode, str, int], TransitionResult]


class TimeExpandedCompiler:
    """Forward DP over day-boundary option commitments."""

    def __init__(
        self,
        search_days: Sequence[int],
        options: Sequence[str],
        transition: TransitionFn,
        beam_width: int = 16,
        checkpoint_path: Optional[str] = None,
        checkpoint_identity: Optional[Mapping[str, Any]] = None,
        production_name: str = PRODUCTION_CONTINUATION,
    ) -> None:
        if not options:
            raise ValueError("options must not be empty")
        if options[0] != production_name:
            raise ValueError("production continuation must be option index 0")
        self.search_days = tuple(int(d) for d in search_days)
        self.options = tuple(options)
        self.transition = transition
        self.beam_width = max(1, int(beam_width))
        self.checkpoint_path = checkpoint_path
        self.checkpoint_identity = dict(checkpoint_identity or {})
        if self.checkpoint_path and not self.checkpoint_identity:
            raise ValueError("checkpoint_identity is required when checkpoint_path is set")
        self.production_name = production_name

    def _expected_checkpoint_identity(self, initial: DPNode) -> Dict[str, Any]:
        identity = dict(self.checkpoint_identity)
        identity["initial_node_sha256"] = hashlib.sha256(
            json.dumps(
                initial.to_json(), sort_keys=True, separators=(",", ":"),
                ensure_ascii=True,
            ).encode("utf-8")
        ).hexdigest()
        return identity

    def _save(
        self,
        layer: int,
        nodes: Sequence[DPNode],
        checkpoint_identity: Mapping[str, Any],
    ) -> None:
        if not self.checkpoint_path:
            return
        payload = {
            "kind": "time_expanded_plan_compiler_checkpoint",
            "schema_version": 2,
            "checkpoint_identity": dict(checkpoint_identity),
            "layer": int(layer),
            "search_days": list(self.search_days),
            "option_names": list(self.options),
            "beam_width": self.beam_width,
            "nodes": [node.to_json() for node in nodes],
        }
        os.makedirs(os.path.dirname(os.path.abspath(self.checkpoint_path)), exist_ok=True)
        directory = os.path.dirname(os.path.abspath(self.checkpoint_path))
        fd, temporary = tempfile.mkstemp(prefix=".compiler-", suffix=".json", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=2, ensure_ascii=False)
                fh.write("\n")
            os.replace(temporary, self.checkpoint_path)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)

    def _load(
        self, checkpoint_identity: Mapping[str, Any]
    ) -> Optional[Tuple[int, List[DPNode]]]:
        if not self.checkpoint_path or not os.path.isfile(self.checkpoint_path):
            return None
        with open(self.checkpoint_path, encoding="utf-8") as fh:
            payload = json.load(fh)
        if payload.get("kind") != "time_expanded_plan_compiler_checkpoint":
            raise ValueError("checkpoint kind mismatch: %s" % self.checkpoint_path)
        if int(payload.get("schema_version", 0)) != 2:
            raise ValueError("checkpoint provenance schema mismatch: %s" % self.checkpoint_path)
        if payload.get("checkpoint_identity") != dict(checkpoint_identity):
            raise ValueError("checkpoint identity mismatch: %s" % self.checkpoint_path)
        if tuple(payload.get("search_days") or []) != self.search_days:
            raise ValueError("checkpoint search_days mismatch: %s" % self.checkpoint_path)
        if tuple(payload.get("option_names") or []) != self.options:
            raise ValueError("checkpoint option_names mismatch: %s" % self.checkpoint_path)
        if int(payload.get("beam_width", 0)) != self.beam_width:
            raise ValueError("checkpoint beam_width mismatch: %s" % self.checkpoint_path)
        nodes = [DPNode.from_json(row) for row in payload.get("nodes") or []]
        return int(payload.get("layer", 0)), nodes

    @staticmethod
    def _select(nodes: Iterable[DPNode], beam_width: int) -> List[DPNode]:
        best_by_key: Dict[str, DPNode] = {}
        for node in nodes:
            prev = best_by_key.get(node.node_key)
            if prev is None or (node.score, -node.crashes) > (prev.score, -prev.crashes):
                best_by_key[node.node_key] = node
        ranked = sorted(
            best_by_key.values(),
            key=lambda n: (n.score, n.margin, -n.crashes, n.state_key),
            reverse=True,
        )
        return ranked[:beam_width]

    def run(self, initial: DPNode, resume: bool = True) -> Dict[str, Any]:
        checkpoint_identity = self._expected_checkpoint_identity(initial)
        loaded = self._load(checkpoint_identity) if resume else None
        if loaded:
            start_layer, frontier = loaded
        else:
            start_layer, frontier = 0, [initial]
            self._save(0, frontier, checkpoint_identity)
        layers = [{"layer": start_layer, "nodes": [n.to_json() for n in frontier]}]
        for layer_index, day in enumerate(self.search_days[start_layer:], start_layer + 1):
            candidates: List[DPNode] = []
            for node in frontier:
                for option in self.options:
                    result = self.transition(node, option, int(day))
                    score = float("-inf") if result.crash else float(result.margin)
                    candidates.append(DPNode(
                        day=int(result.dst_day),
                        state_key=result.state_key,
                        plan=node.plan + ((int(day), option),),
                        score=score,
                        margin=float(result.margin),
                        candidate_reward=float(result.candidate_reward),
                        opponent_reward=float(result.opponent_reward),
                        crashes=node.crashes + int(bool(result.crash)),
                    ))
            frontier = self._select(candidates, self.beam_width)
            self._save(layer_index, frontier, checkpoint_identity)
            layers.append({"layer": layer_index, "nodes": [n.to_json() for n in frontier]})
        best = max(frontier, key=lambda n: (n.score, n.margin, -n.crashes))
        return {
            "kind": "time_expanded_plan_compiler_result",
            "production_continuation_index": 0,
            "search_days": list(self.search_days),
            "option_names": list(self.options),
            "beam_width": self.beam_width,
            "best": best.to_json(),
            "frontier": [n.to_json() for n in frontier],
            "layers": layers,
            "not_behavior_clone": True,
            "p5_terminal_forbidden": True,
            "scorer": "official_engine_terminal"
            if not isinstance(self.transition, SyntheticTransition)
            else "synthetic_test_transition",
        }


class SyntheticTransition:
    """Small deterministic transition for unit tests and dry-run manifests."""

    def __init__(self, rewards: Optional[Mapping[str, float]] = None) -> None:
        self.rewards = dict(rewards or {})
        self.calls: List[Tuple[str, str, int]] = []

    def __call__(self, node: DPNode, option: str, day: int) -> TransitionResult:
        self.calls.append((node.node_key, option, int(day)))
        margin = float(node.margin) + float(self.rewards.get(option, 0.0))
        return TransitionResult(
            option=option,
            dst_day=int(day) + 1,
            state_key=_stable_hash({"prev": node.state_key, "day": int(day), "option": option}),
            margin=margin,
            candidate_reward=margin,
            opponent_reward=0.0,
        )


class EngineTransition:
    """Official-engine transition oracle for D.1 Synthesize."""

    def __init__(
        self,
        seed: int,
        opponent_factory: Callable[[], Callable[[Mapping[str, Any], Any], Mapping[str, Any]]],
        candidate_first: bool = True,
    ) -> None:
        self.seed = int(seed)
        self.opponent_factory = opponent_factory
        self.candidate_first = bool(candidate_first)

    def __call__(self, node: DPNode, option: str, day: int) -> TransitionResult:
        rec = run_engine_plan(
            seed=self.seed,
            opponent_factory=self.opponent_factory,
            candidate_first=self.candidate_first,
            plan=node.plan + ((int(day), option),),
            state_key_day=int(day) + 1,
            close_opponent=False,
        )
        return TransitionResult(
            option=option,
            dst_day=int(day) + 1,
            state_key=str(rec["state_key"]),
            margin=float(rec["game_margin"]),
            candidate_reward=float(rec["candidate_reward"]),
            opponent_reward=float(rec["opponent_reward"]),
            crash=bool(rec.get("crash")),
            metadata=rec,
        )


def _plan_lookup(plan: Sequence[Tuple[int, str]]) -> Dict[int, str]:
    return {int(day): str(name) for day, name in plan}


def _pass_factory():
    def agent(_obs, _cfg):
        return dict(PASS_ACTION)

    return agent


def run_engine_plan(
    seed: int,
    opponent_factory: Callable[[], Callable[[Mapping[str, Any], Any], Mapping[str, Any]]],
    candidate_first: bool,
    plan: Sequence[Tuple[int, str]],
    state_key_day: Optional[int] = None,
    max_steps: Optional[int] = None,
    close_opponent: bool = True,
    trace_day_boundaries: bool = False,
) -> Dict[str, Any]:
    from kaggle_environments import make
    from src.agent.contracts import RunMode, set_run_mode
    from src.agent.policy import reset_sessions
    from tools.obs_codec import terminal_rewards

    set_run_mode(RunMode.LOCAL_DEV)
    reset_sessions()
    env = make("kaggriculture", configuration={"seed": int(seed)})
    env.reset()
    opp = opponent_factory()
    try:
        reset_opponent = getattr(opp, "reset", None)
        if callable(reset_opponent):
            reset_opponent()
        lookup = _plan_lookup(plan)
        key = "terminal"
        steps = 0
        trace = []
        traced_days = set()
        while not env.done:
            if max_steps is not None and steps >= int(max_steps):
                break
            obs0, obs1 = _obs_pair(env)
            teacher_obs = obs0 if candidate_first else obs1
            day, hour = _day_hour(teacher_obs)
            if trace_day_boundaries and hour == 0 and day not in traced_days:
                traced_days.add(day)
                trace.append({
                    "day": int(day),
                    "hour": int(hour),
                    "player": 0 if candidate_first else 1,
                    "observation": teacher_obs,
                    "teacher_option": lookup.get(day, PRODUCTION_CONTINUATION),
                })
            if state_key_day is not None and key == "terminal" and day >= int(state_key_day) and hour == 0:
                key = observation_state_key(teacher_obs, 0 if candidate_first else 1)
            option = lookup.get(day, PRODUCTION_CONTINUATION)
            intent = _intent_by_name(option)
            cfg = env.configuration
            if candidate_first:
                a0 = act_with_intent(obs0, cfg, intent, player=0)
                a1 = opp(obs1, cfg)
            else:
                a0 = opp(obs0, cfg)
                a1 = act_with_intent(obs1, cfg, intent, player=1)
            env.step([_copy_action(a0), _copy_action(a1)])
            steps += 1
    finally:
        if close_opponent:
            close = getattr(opp, "close", None)
            if callable(close):
                close()
    rewards = terminal_rewards(env)
    seat = 0 if candidate_first else 1
    status = str(env.state[seat].status)
    cand = float(rewards[seat])
    opp_r = float(rewards[1 - seat])
    if key == "terminal":
        key = "terminal:" + _stable_hash({"seed": int(seed), "plan": list(plan), "seat": seat})
    return {
        "kind": "time_expanded_engine_plan_rollout",
        "seed": int(seed),
        "candidate_first": bool(candidate_first),
        "plan": [[int(d), name] for d, name in plan],
        "state_key_day": state_key_day,
        "state_key": key,
        "candidate_reward": cand,
        "opponent_reward": opp_r,
        "game_margin": cand - opp_r,
        "crash": status not in ("ACTIVE", "DONE", "INACTIVE"),
        "status_candidate": status,
        "scorer": "official_engine_terminal",
        "not_live_tetsuya": True,
        "not_behavior_clone": True,
        "p5_terminal_forbidden": True,
        "day_boundary_trace": trace,
    }


def _parse_days(value: str) -> Tuple[int, ...]:
    out = []
    for part in str(value).split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            out.extend(range(int(lo), int(hi) + 1))
        else:
            out.append(int(part))
    return tuple(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--days", default="6-8")
    ap.add_argument("--beam", type=int, default=4)
    ap.add_argument("--checkpoint")
    ap.add_argument("--out-json")
    ap.add_argument("--synthetic", action="store_true", help="Run without Kaggle environment.")
    args = ap.parse_args()

    names = option_names()
    if names[0] != PRODUCTION_CONTINUATION:
        raise SystemExit("production continuation must be option index 0")
    days = _parse_days(args.days)
    initial = DPNode(day=days[0] if days else 0, state_key="root")
    if args.synthetic:
        transition: TransitionFn = SyntheticTransition({
            PRODUCTION_CONTINUATION: 0.0,
            names[1] if len(names) > 1 else PRODUCTION_CONTINUATION: 1.0,
        })
    else:
        transition = EngineTransition(args.seed, _pass_factory, candidate_first=True)
    result = TimeExpandedCompiler(
        search_days=days,
        options=names,
        transition=transition,
        beam_width=args.beam,
        checkpoint_path=args.checkpoint,
        checkpoint_identity={
            "tool": "time_expanded_plan_compiler",
            "mode": "synthetic" if args.synthetic else "engine",
            "seed": int(args.seed),
            "candidate_first": True,
        } if args.checkpoint else None,
    ).run(initial, resume=bool(args.checkpoint))
    if args.out_json:
        os.makedirs(os.path.dirname(os.path.abspath(args.out_json)), exist_ok=True)
        with open(args.out_json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
    print(json.dumps({"kind": result["kind"], "best": result["best"], "scorer": result["scorer"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
