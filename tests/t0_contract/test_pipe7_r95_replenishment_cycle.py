import importlib.util
import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools/pipe7_r95_replenishment_cycle.py"
PREREG = ROOT / "src/agent/experiments/prereg/pipe7_r95_replenishment_cycle.json"


def load_tool():
    spec = importlib.util.spec_from_file_location("pipe7_r95_replenishment_cycle", TOOL)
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
    return [[action() for _ in range(720)] for _ in range(3)]


def namespace(routes, parent_reserve=10):
    def parent_agent(observation, configuration=None):
        return {"farmer": ["PASS"], "hands": [], "market": []}
    parent_agent.telemetry = {"supply_buy_units": 0}
    values = {
        "agent": parent_agent,
        "_r95_reserve": lambda obs: parent_reserve,
        "_IMPL": Impl(routes),
    }
    exec(load_tool()._SUFFIX, values)
    return values


def observation(step=10, shops=None):
    return {"step": step, "player": 0,
            "town": {"unlocked_shops": shops or []}}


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


def test_cycle_stops_before_first_positive_wheat_buy():
    routes = empty_routes()
    routes[0][55]["farmer"] = ["PICKUP", "WHEAT", 8]
    routes[0][60]["market"] = [["BUY_PRODUCT", "WHEAT", 4]]
    routes[0][61]["farmer"] = ["PICKUP", "WHEAT", 30]
    values = namespace(routes)
    assert values["_r95_reserve"](observation()) == 14
    assert values["_RC_REPORT"]["rc_boundary_steps"] == [60]


def test_max_with_parent_never_reduces_reserve_when_buy_is_near():
    routes = empty_routes()
    routes[0][12]["market"] = [["BUY_PRODUCT", "WHEAT", 1]]
    values = namespace(routes, parent_reserve=20)
    assert values["_r95_reserve"](observation()) == 20
    assert values["_RC_REPORT"]["rc_extensions"] == 0


def test_no_future_buy_counts_through_terminal_step():
    routes = empty_routes()
    routes[2][719]["hands"] = [["PICKUP", "WHEAT", 5]]
    values = namespace(routes)
    assert values["_r95_reserve"](observation(step=700)) == 11
    assert values["_RC_REPORT"]["rc_boundary_steps"] == [720]


def test_yarn_feed_uses_only_days_before_cycle_boundary():
    routes = empty_routes()
    routes[0][300]["market"] = [["BUY_PRODUCT", "WHEAT", 1]]
    values = namespace(routes)
    # Steps 287..299 cover days 11 and 12; only day 12 contributes six feed.
    assert values["_r95_reserve"](observation(step=286, shops=["YARN_STORE", "YARN_STORE"])) == 12


def test_route_ambiguity_falls_back_exactly_to_parent():
    routes = empty_routes()
    routes[0][11] = None
    values = namespace(routes, parent_reserve=17)
    assert values["_r95_reserve"](observation()) == 17
    assert values["_RC_REPORT"]["rc_errors"] == 1


def test_suffix_changes_only_reserve_consumer_and_keeps_r97_untouched():
    suffix = load_tool()._SUFFIX
    assert "_RC_PARENT_RESERVE = _r95_reserve" in suffix
    assert "def _r95_reserve(obs):" in suffix
    assert "def _r95_replenish" not in suffix
    assert "def _r97_supply" not in suffix
    assert "return parent" in suffix


def test_instrumentation_summary_requires_clusters_and_compares_r97():
    tool = load_tool()
    rows = [{
        "seed": 1, "status": ["DONE", "DONE"], "failure": None,
        "same_protocol_action_differences": 2, "attribution_failures": 0,
        "candidate_telemetry": {"rc_extensions": 1, "rc_extended_units": 4,
                                "rc_calls": 3, "supply_buy_units": 2},
        "shadow_parent_telemetry": {"supply_buy_units": 5},
    }]
    summary = tool.summarize_instrumentation(deepcopy(rows))
    assert summary["reserve_extension_seed_clusters"] == 1
    assert summary["behavior_different_seed_clusters"] == 1
    assert summary["supply_buy_units_delta"] == -3
