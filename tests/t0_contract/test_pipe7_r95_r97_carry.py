import copy
import importlib.util
import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_r95_r97_carry.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_r97_carry.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_r95_r97_carry", TOOL)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class Chassis:
    def __init__(self, routes):
        self.players = [{"route": 0}]
        self.routes = routes


class Impl:
    def __init__(self, routes):
        self.chassis = Chassis(routes)


def empty_routes():
    action = lambda: {"farmer": ["PASS"], "hands": [], "market": []}
    return [[action() for _ in range(719)] for _ in range(3)]


def action(quantity=5):
    return {"farmer": ["PASS"], "hands": [],
            "market": [["BUY_PRODUCT", "WHEAT", quantity]]}


def observation(step=252, position=(0, 0)):
    return {"step": step, "player": 0,
            "farms": [{"farmer": list(position)}]}


def namespace(routes, trimmed_quantity=0):
    def parent_agent(obs, configuration=None):
        return action(5)
    parent_agent.telemetry = {"supply_buy_units": 0, "errors": 0}
    values = {
        "agent": parent_agent,
        "_r95_replenish": lambda obs, before: action(trimmed_quantity),
        "_IMPL": Impl(routes),
        "copy": copy,
    }
    exec(load_tool()._SUFFIX, values)
    return values


def test_builder_preserves_exact_parent_prefix_and_compiles(tmp_path):
    tool = load_tool()
    card = json.loads(PREREG.read_text(encoding="utf-8"))
    parent = card["controls"]["mechanism_control"]
    output = tmp_path / "candidate.py"
    built = tool.build_candidate(ROOT / parent["source"], output, parent["source_sha256"])
    source = output.read_text(encoding="utf-8")
    marker = source.index(tool.MARKER)
    prefix = source[:marker].rstrip("\n") + "\n"
    assert tool.common.sha256_bytes(prefix.encode()) == parent["source_sha256"]
    assert built["candidate_sha256"] == tool.common.file_sha256(output)
    compile(source, str(output), "exec")


def test_farmer_certificate_crosses_nights_via_default_spawn():
    routes = empty_routes()
    routes[0][301]["farmer"] = ["PICKUP", "WHEAT", 2]
    values = namespace(routes)
    certificate = values["_carry_certified_demand"](observation(), action())
    assert certificate == {"target_step": 301, "commitment": 2, "restored": 0}


def test_out_of_access_pickup_is_skipped_until_certified_farmer_pickup():
    routes = empty_routes()
    routes[0][288]["farmer"] = ["EAST"]
    routes[0][289]["farmer"] = ["EAST"]
    routes[0][301]["farmer"] = ["PICKUP", "WHEAT", 4]
    # Night step 311 resets farmer to (4,4), so step 312 is certifiable again.
    routes[0][312]["farmer"] = ["PICKUP", "WHEAT", 1]
    values = namespace(routes)
    certificate = values["_carry_certified_demand"](observation(), action())
    assert certificate["target_step"] == 312
    assert certificate["commitment"] == 1


def test_unknown_future_hands_do_not_contribute_demand():
    routes = empty_routes()
    routes[0][301]["hands"] = [["PICKUP", "WHEAT", 9]]
    values = namespace(routes)
    assert values["_carry_certified_demand"](observation(), action()) is None


def test_restoration_is_bounded_across_multiple_r95_calls():
    routes = empty_routes()
    routes[0][301]["farmer"] = ["PICKUP", "WHEAT", 2]
    values = namespace(routes)
    first = values["_r95_replenish"](observation(), action(5))
    second = values["_r95_replenish"](observation(step=254), action(5))
    assert first["market"][0][2] == 2
    assert second["market"][0][2] == 0
    report = values["_CARRY_REPORT"]
    assert report["carry_commitment_units"] == 2
    assert report["carry_restored_units"] == 2
    assert report["carry_invariant_errors"] == 0


def test_unsupported_parent_shape_falls_back_to_trimmed_result():
    routes = empty_routes()
    values = namespace(routes)
    values["_CARRY_PARENT_R95"] = lambda obs, before: {
        "farmer": ["NORTH"], "hands": [], "market": []}
    result = values["_r95_replenish"](observation(), action())
    assert result == {"farmer": ["NORTH"], "hands": [], "market": []}
    assert values["_CARRY_REPORT"]["carry_errors"] == 1


def test_summary_clusters_certificate_behavior_and_r97_delta():
    tool = load_tool()
    rows = [{
        "seed": 1, "status": ["DONE", "DONE"], "failure": None,
        "same_protocol_action_differences": 1, "attribution_failures": 0,
        "candidate_telemetry": {"carry_certificates": 1,
                                "carry_commitment_units": 2,
                                "carry_restored_units": 2,
                                "supply_buy_units": 1},
        "shadow_parent_telemetry": {"supply_buy_units": 3},
    }]
    summary = tool.summarize_instrumentation(deepcopy(rows))
    assert summary["certified_pickup_seed_clusters"] == 1
    assert summary["behavior_different_seed_clusters"] == 1
    assert summary["commitment_invariant_failures"] == 0
    assert summary["supply_buy_units_delta"] == -2
