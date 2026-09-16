import textwrap
import json
from pathlib import Path

from kaggle_environments import make

from tools.isolated_file_agent import IsolatedFileAgent
from tools.obs_codec import encode_observation
from tools.v45_robust_opening_transaction import (
    enumerate_candidates,
    engine_step_with_commit_log,
    expected_wheat_units,
    quantity_alphabet,
    select_compiled,
    transform_action,
)


def test_candidate_grammar_is_structural_and_bounded_by_alphabet():
    candidates = enumerate_candidates([5, 10, 15, 70])
    ids = {candidate["id"] for candidate in candidates}
    assert "single-neutral-10" in ids
    assert "single-neutral-70" not in ids
    assert "split-neutral-5-10" in ids
    assert "split-neutral-10-10" not in ids
    assert "carry-feed-10" in ids
    assert "legacy-obligation" in ids


def test_transform_changes_only_market_and_deletes_exact_feed_buy():
    parent0 = {"farmer": ["NORTH"], "hands": [["PASS"]], "market": [
        ["BUY_PRODUCT", "WHEAT", 70], ["SELL", "WHEAT", 70]
    ]}
    candidate = next(item for item in enumerate_candidates([5, 10, 70])
                     if item["id"] == "carry-feed-10")
    changed0 = transform_action(parent0, candidate, 0)
    assert changed0["farmer"] == parent0["farmer"]
    assert changed0["hands"] == parent0["hands"]
    assert changed0["market"] == [["BUY_PRODUCT", "WHEAT", 10], ["SELL", "WHEAT", 5]]
    parent1 = {"farmer": ["WEST"], "hands": [], "market": [
        ["SELL", "WHEAT", 13], ["BUY_PRODUCT", "WHEAT", 5], ["HIRE"]
    ]}
    changed1 = transform_action(parent1, candidate, 1)
    assert changed1["farmer"] == parent1["farmer"]
    assert changed1["market"] == [["SELL", "WHEAT", 13], ["HIRE"]]


def test_expected_units_count_split_orders_by_units():
    market = [
        ["BUY_PRODUCT", "WHEAT", 5],
        ["BUY_PRODUCT", "WHEAT", 10],
        ["SELL", "WHEAT", 15],
    ]
    assert expected_wheat_units(market) == {"BUY_PRODUCT": 15, "SELL": 15}


def test_quantity_alphabet_uses_wheat_quantities_and_buy_total():
    replay = {"steps": [None, [
        {"action": {"market": []}},
        {"action": {"market": [
            ["BUY_PRODUCT", "WHEAT", 7],
            ["BUY_PRODUCT", "WHEAT", 8],
            ["SELL", "WHEAT", 3],
            ["BUY_PRODUCT", "FERTILIZER", 99],
        ]}},
    ]]}
    rows = [{"our_seat": 0, "replay": replay}]
    assert quantity_alphabet(rows) == [3, 5, 7, 8, 15, 70]


def test_compilation_keeps_one_per_grammar_and_at_most_four():
    summaries = []
    for index, grammar in enumerate(["a", "a", "b", "c", "d", "e"]):
        summaries.append({
            "id": f"candidate-{index}", "grammar": grammar,
            "market0": [["SELL", "WHEAT", index + 1]],
            "passes_teacher_gate": True,
            "worst_cash_delta": 10 - index,
            "mean_cash_delta": 20 - index,
            "behavior_digest": f"digest-{index}",
        })
    compiled = select_compiled(summaries)
    assert len(compiled) == 4
    assert [item["grammar"] for item in compiled].count("a") == 1
    assert compiled[0]["id"] == "candidate-0"


def test_isolated_agent_can_reload_module_state_on_reset(tmp_path):
    source = tmp_path / "stateful.py"
    source.write_text(textwrap.dedent("""
        calls = 0
        def agent(observation, configuration=None):
            global calls
            calls += 1
            return {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", calls]]}
    """), encoding="utf-8")
    with IsolatedFileAgent(source, reload_on_reset=True) as agent:
        assert agent({}, {})["market"][0][2] == 1
        assert agent({}, {})["market"][0][2] == 2
        agent.reset()
        assert agent({}, {})["market"][0][2] == 1


def test_observation_codec_preserves_player_one_initial_step():
    env = make("kaggriculture", configuration={"seed": 1044545710})
    env.reset()
    encoded = encode_observation(env.state[1].observation, env.configuration)
    assert encoded["player"] == 1
    assert encoded["step"] == 0
    assert "private" in encoded


def test_engine_commit_instrumentation_counts_seats_and_leaves_no_sentinel():
    env = make("kaggriculture", configuration={"seed": 7})
    env.reset()
    actions = [
        {"farmer": ["PASS"], "hands": [], "market": [
            ["BUY_PRODUCT", "WHEAT", 3], ["SELL", "WHEAT", 3]
        ]},
        {"farmer": ["PASS"], "hands": [], "market": [
            ["BUY_PRODUCT", "WHEAT", 2], ["SELL", "WHEAT", 2]
        ]},
    ]
    events = engine_step_with_commit_log(env, actions)
    assert sum(event["ok"] and event["seat"] == 0 for event in events) == 6
    assert sum(event["ok"] and event["seat"] == 1 for event in events) == 4
    for state in env.state:
        assert all("__teacher_observed_seat__" not in farm
                   for farm in state.observation.farms)


def test_h5_v45_codec_impact_recheck_matches_historical_cells():
    root = Path(__file__).resolve().parents[2]
    evidence = root / "src/agent/experiments/results/h5_vs_v45_promotion_control"
    old_rows = [json.loads(line) for line in
                (evidence / "h2h.jsonl").read_text(encoding="utf-8").splitlines()]
    new_rows = [json.loads(line) for line in
                (evidence / "codec_fix_recheck.jsonl").read_text(encoding="utf-8").splitlines()]
    fields = ("seed", "candidate_first", "candidate_reward", "opponent_reward", "outcome")
    assert len(old_rows) == len(new_rows) == 16
    assert [[row[field] for field in fields] for row in old_rows] == [
        [row[field] for field in fields] for row in new_rows
    ]
    audit = json.loads((evidence / "codec_impact_audit.json").read_text(encoding="utf-8"))
    assert audit["comparison"]["identical_rows"] == 16
    assert audit["decision"] == "NO_IMPACT_ON_H5_REJECTION"
