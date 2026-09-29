"""Reproduce two known defects in the frozen submitted source, without full games.

These are synthetic implementation counterexamples, not policy experiments.
No candidate bytes, task plan, thresholds, or parameter values are changed.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib
import json
import os
import runpy
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
PARENT_SHA256 = "36812d632b181fee7e0f249fa3a1eb364e0d373d6e4211f4e49803e8dd3582aa"
ENGINE_SHA256 = "bc8a54879ef02c7ea64b8b333d6a976f0ea65c4949149d01f463f23bccee653e"
DEFAULT_PARENT = ROOT / "src/agent/experiments/fixtures/measured_bytes/v9_3_layer_stack_main.py"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def modelpx_counterexample(globals_: dict, engine) -> dict:
    from kaggle_environments import make

    # Initialization obtains schema-correct farms/private fields. There is no
    # env.run or action step: this observation is subsequently synthetic.
    env = make("kaggriculture", configuration={"seed": 424242})
    env.reset(num_agents=2)
    obs = copy.deepcopy(env.state[0].observation)
    obs["step"], obs["day"], obs["hour"] = 588, 24, 12
    obs["town"]["unlocked_shops"] = ["SMOOTHIE_SHOP"] * 6
    obs["private"]["shed"] = {"MILK": 6}
    obs["market"]["inventory"]["MILK"] = 9900
    obs["market"]["prices"]["MILK"] = globals_["_r37_market_price"]("MILK", 9900)
    parent_action = {"farmer": ["PASS"], "hands": [], "market": []}

    # The real pinned town phase is an independent oracle for this component.
    oracle_obs = copy.deepcopy(obs)
    before = dict(oracle_obs["market"]["inventory"])
    engine._town_consume(
        SimpleNamespace(configuration=env.configuration),
        [SimpleNamespace(observation=oracle_obs)], obs["step"],
    )
    actual_draw = {
        item: int(before[item] - oracle_obs["market"]["inventory"][item])
        for item in ("MILK", "STRAWBERRY", "WOOL")
    }
    existing_correct_helper = globals_["_v9_town_draw"](
        obs["town"]["unlocked_shops"], obs["step"])
    require(all(actual_draw[item] == existing_correct_helper[item]
                for item in actual_draw), "existing helper disagrees with engine")

    # Make the source's route-presence guard true; no future tape is changed.
    globals_["_IMPL"].chassis.players[0] = {"route": 0}
    globals_["_MPX_HIST"].clear()
    original_draw = globals_["_mpx_draw_units"]
    original_action = globals_["_mpx_apply"](obs, copy.deepcopy(parent_action))
    original_model_draw = original_draw("MILK", obs["step"])
    try:
        globals_["_MPX_HIST"].clear()
        globals_["_mpx_draw_units"] = lambda item, step: globals_["_v9_town_draw"](
            obs["town"]["unlocked_shops"], step).get(item, 0)
        corrected_component_action = globals_["_mpx_apply"](
            obs, copy.deepcopy(parent_action))
    finally:
        globals_["_mpx_draw_units"] = original_draw

    require(original_model_draw == 1 and actual_draw["MILK"] == 6,
            "known consumption mismatch no longer reproduced")
    require(original_action["market"] == [["SELL", "MILK", 3]],
            "original synthetic action drifted")
    require(corrected_component_action == parent_action,
            "correct-consumption synthetic action drifted")
    return {
        "status": "KNOWN_SOURCE_COUNTEREXAMPLE_REPRODUCED",
        "source_functions": ["_mpx_draw_units", "_mpx_apply"],
        "observation_scope": "synthetic schema-correct input; trajectory reachability not established",
        "input": {"step": 588, "day": 24, "hour": 12,
                  "shops": obs["town"]["unlocked_shops"], "shed": {"MILK": 6},
                  "milk_market_inventory": 9900,
                  "milk_quote": obs["market"]["prices"]["MILK"],
                  "native_route": 0, "parent_action": parent_action},
        "source_model_milk_draw": original_model_draw,
        "engine_town_phase_draw": actual_draw,
        "existing_source_helper_matches_engine": True,
        "original_action": original_action,
        "correct_consumption_component_action": corrected_component_action,
        "cause": "The source ignores actual shop types and multiplicities when inferring rival flow and predicting prices.",
        "limit": "Only this consumption calculation is substituted in memory. This is not an engine continuation, profitable-action label, or submitted candidate.",
    }


def buydip_counterexample(globals_: dict) -> dict:
    original_state = {"hist": [(100, 10), (105, 10)], "pending": 8, "since": 100}
    globals_["_BD_STATE"].clear()
    globals_["_BD_STATE"][0] = copy.deepcopy(original_state)
    globals_["_BD_REPORT"].update(
        bd_split=0, bd_pending_units=0, bd_released=0, bd_errors=0)
    observation = {"step": 106, "player": 0, "market": {"prices": {"WHEAT": 20}}}
    action = {"farmer": ["PASS"], "hands": [], "market": []}
    result = globals_["_bd_apply"](observation, copy.deepcopy(action))
    after = copy.deepcopy(globals_["_BD_STATE"][0])
    counters = dict(globals_["_BD_REPORT"])
    require(result["market"] == [["BUY_PRODUCT", "WHEAT", 4]],
            "known release-then-resplit action no longer reproduced")
    require(after["pending"] == 4 and after["since"] == 106,
            "known deadline reset no longer reproduced")
    require(counters["bd_released"] == 8,
            "known attempted-release counter no longer reproduced")
    return {
        "status": "KNOWN_SOURCE_COUNTEREXAMPLE_REPRODUCED",
        "source_function": "_bd_apply",
        "state_before": original_state, "observation": observation,
        "parent_action": action, "final_action": result,
        "state_after": after, "telemetry": counters,
        "cause": "An overdue release is appended, then the same loop treats it as a new expensive purchase, halves it, and restarts its deadline.",
        "limit": "Synthetic function state, not a demonstrated live trajectory. bd_released counts a pre-rewrite request; no purchase has been executed by this probe.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path, default=DEFAULT_PARENT)
    parser.add_argument("--out", type=Path, default=HERE / "source_audit.json")
    args = parser.parse_args()
    require(os.environ.get("PYTHONHASHSEED") == "0",
            "set PYTHONHASHSEED=0 before starting the interpreter")
    parent = args.parent.resolve()
    require(sha256(parent) == PARENT_SHA256, "frozen parent hash mismatch")
    engine = importlib.import_module(
        "kaggle_environments.envs.kaggriculture.kaggriculture")
    engine_path = Path(engine.__file__).resolve()
    require(sha256(engine_path) == ENGINE_SHA256, "pinned engine hash mismatch")
    loaded = runpy.run_path(str(parent))
    globals_ = loaded["ig_agent"].__globals__
    report = {
        "kind": "purchase-order-preservation-source-audit-counterexamples",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source": subprocess.list2cmdline([sys.executable, "-X", "utf8", *sys.argv]),
        "source_cwd": str(Path.cwd()),
        "required_launch_environment": {"PYTHONHASHSEED": "0"},
        "script_sha256": sha256(Path(__file__)),
        "parent_path": str(parent), "parent_sha256": PARENT_SHA256,
        "engine_path": str(engine_path), "engine_sha256": ENGINE_SHA256,
        "full_games_in_this_script": 0,
        "task_plan_changed": False, "candidate_changed": False,
        "purpose": "Preserve already discovered implementation counterexamples; neither benefit claims nor new candidate selection.",
        "modelpx": modelpx_counterexample(globals_, engine),
        "buydip": buydip_counterexample(globals_),
        "prior_manual_regression_disclosure": {
            "status": "REGRESSION_DIAGNOSTIC",
            "preregistration": "UNREGISTERED_POSTHOC",
            "promotable": False,
            "full_games": 1, "seed": 424242, "opponent": "pass",
            "entry": "ig_agent", "statuses": ["DONE", "DONE"],
            "source": "Earlier in-memory instrumentation in this conversation, before this script; no full trajectory artifact retained.",
            "observations": {"mpx_fires": 10, "mpx_units": 27,
                             "bd_split": 0, "bd_released": 0,
                             "nonzero_internal_error_counters": {}},
            "evidence_limit": "Retrospective disclosure of the extra correctness run, not independently auditable episode evidence. These telemetry values are not recomputed here and cannot support efficacy or promotion.",
        },
        "decision": "SOURCE_DEFECTS_REPRODUCED_BENEFIT_UNMEASURED",
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(args.out), "full_games": 0,
                      "decision": report["decision"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
