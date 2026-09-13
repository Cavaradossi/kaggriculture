"""E01 state-connected terminal suffix candidate; offline only."""
from __future__ import annotations

import argparse
import json
import sys
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.obs_codec import encode_observation
RESOURCE_ORDER = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON", "EGG", "MILK", "WOOL", "FERTILIZER")


def _inventory(obs):
    data = encode_observation(obs)
    farms = data.get("farms") or []
    player = int(data.get("player", 0) or 0)
    farm = farms[player] if isinstance(farms, list) and 0 <= player < len(farms) else {}
    inv = farm.get("inventory", {}) if isinstance(farm, dict) else {}
    return inv if isinstance(inv, dict) else {}


def liquidation_market(obs):
    inv = _inventory(obs)
    ops = []
    for sku in RESOURCE_ORDER:
        value = inv.get(sku, 0)
        if isinstance(value, (int, float)) and value > 0:
            ops.append(["SELL", sku, int(value)])
    return ops


class ConnectedSuffixAgent:
    def __init__(self, inner, fork_step=648):
        self.inner = inner
        self.fork_step = int(fork_step)
        self.prefix = []
        self.suffix_steps = []

    def reset(self):
        self.prefix = []
        self.suffix_steps = []
        reset = getattr(self.inner, "reset", None)
        if callable(reset):
            reset()

    def __call__(self, observation, configuration):
        data = encode_observation(observation)
        try:
            step = int(data.get("step", 0) or 0)
        except (TypeError, ValueError):
            step = 0
        action = deepcopy(self.inner(observation, configuration))
        if step < self.fork_step:
            self.prefix.append((step, deepcopy(action)))
            return action
        out = {"farmer": action.get("farmer", ["PASS"]), "hands": action.get("hands", []), "market": liquidation_market(observation)}
        self.suffix_steps.append((step, deepcopy(out)))
        return out


def run(agent_path, opponent_path, seed, seat):
    from tools.isolated_file_agent import IsolatedFileAgent
    from kaggle_environments import make
    with IsolatedFileAgent(str(Path(agent_path).resolve())) as inner, IsolatedFileAgent(str(Path(opponent_path).resolve())) as opp:
        cand = ConnectedSuffixAgent(inner)
        pair = [cand, opp] if int(seat) == 0 else [opp, cand]
        env = make("kaggriculture", configuration={"seed": int(seed)})
        env.run(pair)
        rewards = [float(s.reward or 0.0) for s in env.state]
        return {"seed": int(seed), "seat": int(seat), "rewards": rewards, "status": [str(s.status) for s in env.state], "prefix_len": len(cand.prefix), "suffix_len": len(cand.suffix_steps)}


def main():
    p = argparse.ArgumentParser(); p.add_argument("--agent", default=str(ROOT / "main.py")); p.add_argument("--opponent", required=True); p.add_argument("--seed", type=int, required=True); p.add_argument("--seat", type=int, default=0); p.add_argument("--out", type=Path); a = p.parse_args(); row = run(a.agent, a.opponent, a.seed, a.seat); text = json.dumps(row, indent=2); print(text); a.out and a.out.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
