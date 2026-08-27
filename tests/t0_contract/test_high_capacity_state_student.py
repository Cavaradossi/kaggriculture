import json
from pathlib import Path

import pytest
import tools.score_dp_teacher_vs_yarn14 as teacher_runner

from src.agent.state_feature_student import (
    PRODUCTION,
    extract,
    predict_details,
    structured_key,
)
from src.agent.state_parser import GameState
from tools.score_dp_teacher_vs_yarn14 import _day_option_evidence, _day_option_values
from tools.train_state_feature_student import load_rows, validate_formal_teacher
from tools.state_feature_student_eval import (
    _agent_tree_sha256,
    _load_checkpoint,
    _rss_mib,
)


ROOT = Path(__file__).resolve().parents[2]


def _observation():
    return json.loads(
        (ROOT / "tests" / "fixtures" / "server_obs_step0.json").read_text()
    )["observation"]


def test_features_are_online_observation_derivations():
    observation = _observation()
    features = extract(observation)
    assert features["day"] == 0
    assert features["hour"] == 0
    assert features["cash"] == 3000
    assert features["paid_land"] == 0
    assert features["market_price_wheat"] == 25
    assert features["market_supply_fertilizer"] == 10000
    assert "seed" not in features
    assert "future" not in features


def test_nonfinite_observation_values_are_safe_defaults():
    observation = _observation()
    observation["farms"][0]["money"] = float("inf")
    observation["market"]["prices"]["WHEAT"] = float("nan")
    features = extract(observation)
    assert features["cash"] == 0.0
    assert features["market_price_wheat"] == 0.0


def test_structured_key_is_not_day_only():
    first = extract(_observation())
    second = dict(first, cash=9000, shed_total=80, market_supply_wheat=20000)
    assert structured_key(first) != structured_key(second)


def test_table_utility_inference_falls_back_to_production_on_tie():
    observation = _observation()
    key = structured_key(extract(observation))
    artifact = {
        "options": [PRODUCTION, "dump_only"],
        "models": {
            "structured_table": {
                "defaults": {PRODUCTION: 0, "dump_only": -1},
                "table": {key: {PRODUCTION: 4, "dump_only": 4}},
            }
        },
    }
    details = predict_details(observation, artifact, "structured_table")
    assert details["option"] == PRODUCTION
    assert details["fallback"] is True


def test_table_unseen_bucket_falls_back_instead_of_using_global_option_mean():
    artifact = {
        "options": [PRODUCTION, "dump_only"],
        "models": {
            "structured_table": {
                "defaults": {PRODUCTION: 0, "dump_only": 100},
                "table": {"some-other-bucket": {PRODUCTION: 0, "dump_only": 100}},
            }
        },
    }
    details = predict_details(_observation(), artifact, "structured_table")
    assert details["option"] == PRODUCTION
    assert details["fallback"] is True


def test_cart_predicts_per_option_utility():
    artifact = {
        "options": [PRODUCTION, "dump_only"],
        "models": {
            "shallow_cart": {
                "trees": {
                    PRODUCTION: {"value": 1.0},
                    "dump_only": {
                        "feature": "cash",
                        "threshold": 2500,
                        "left": {"value": 0.0},
                        "right": {"value": 2.0},
                    },
                }
            }
        },
    }
    details = predict_details(_observation(), artifact, "shallow_cart")
    assert details["option"] == "dump_only"
    assert details["advantage"] == 1.0


def test_missing_step_recovers_from_day_hour_and_invalid_step_stays_invalid():
    observation = _observation()
    observation.pop("step", None)
    observation["day"] = 7
    observation["hour"] = 11
    state = GameState(observation)
    assert (state.step, state.day, state.hour) == (179, 7, 11)
    assert state.parse_valid

    observation["step"] = "invalid"
    invalid = GameState(observation)
    assert "invalid_step" in invalid.parse_warnings
    assert not invalid.parse_valid


def test_frontier_utilities_are_engine_margin_rankings():
    frontier = [
        {"margin": 10, "plan": [[1, PRODUCTION], [2, "dump_only"]]},
        {"margin": 14, "plan": [[1, "dump_only"], [2, PRODUCTION]]},
    ]
    values = _day_option_values(frontier, (PRODUCTION, "dump_only"))
    assert values[1] == {PRODUCTION: 10.0, "dump_only": 14.0}
    assert values[2] == {"dump_only": 10.0, PRODUCTION: 14.0}


def test_frontier_marks_floor_filled_options_as_censored():
    values, observed = _day_option_evidence(
        [{"margin": 10, "plan": [[1, PRODUCTION]]}],
        (PRODUCTION, "dump_only"),
    )
    assert values[1] == {PRODUCTION: 10.0, "dump_only": 10.0}
    assert observed[1] == {PRODUCTION: True, "dump_only": False}


def test_frontier_utilities_match_the_traced_plan_prefix():
    frontier = [
        {"margin": 100, "plan": [[1, "dump_only"], [2, "dump_only"]]},
        {"margin": 20, "plan": [[1, PRODUCTION], [2, "dump_only"]]},
        {"margin": 30, "plan": [[1, PRODUCTION], [2, PRODUCTION]]},
    ]
    values, observed = _day_option_evidence(
        frontier, (PRODUCTION, "dump_only"),
        reference_plan=[[1, PRODUCTION], [2, PRODUCTION]],
    )
    assert values[2] == {"dump_only": 20.0, PRODUCTION: 30.0}
    assert observed[2] == {PRODUCTION: True, "dump_only": True}


def test_teacher_source_hash_excludes_mutable_results(tmp_path, monkeypatch):
    (tmp_path / "src" / "agent" / "experiments" / "results").mkdir(parents=True)
    (tmp_path / "tools").mkdir()
    (tmp_path / "main.py").write_text("VALUE = 1\n", encoding="utf-8")
    (tmp_path / "src" / "agent" / "policy.py").write_text(
        "VALUE = 2\n", encoding="utf-8"
    )
    for name in (
        "d1_teacher_gap_eval.py", "day_boundary_compiler.py",
        "engine_plan_teacher.py", "obs_codec.py",
        "score_dp_teacher_vs_yarn14.py", "time_expanded_plan_compiler.py",
        "winrate_gate.py",
    ):
        (tmp_path / "tools" / name).write_text("VALUE = 3\n", encoding="utf-8")
    result = tmp_path / "src" / "agent" / "experiments" / "results" / "run.json"
    result.write_text('{"n": 1}\n', encoding="utf-8")
    monkeypatch.setattr(teacher_runner, "ROOT", str(tmp_path))
    before = teacher_runner._source_tree_sha256()
    result.write_text('{"n": 2}\n', encoding="utf-8")
    assert teacher_runner._source_tree_sha256() == before


def test_formal_fit_rejects_top1_only_rows():
    source = {
        "games": [{
            "seed": 1,
            "candidate_first": True,
            "best_plan": [[1, "dump_only"]],
            "teacher_rows": [{
                "day": 1,
                "observation": _observation(),
                "teacher_option": "dump_only",
            }],
        }]
    }
    with pytest.raises(SystemExit, match="requires option_values"):
        load_rows(source, require_utilities=True)


def test_formal_teacher_rejects_incomplete_preflight():
    source = {
        "context": {
            "card_id": "HIGH-CAPACITY-STATE-DISTILL-002",
            "engine_package_version": "1.32.7",
            "engine_source_sha256": "engine-sha",
        },
        "seeds": [27000],
        "days": [1, 2, 3, 4],
        "n_done": 2,
        "crashes": 0,
        "games": [],
    }
    prereg = {
        "id": "HIGH-CAPACITY-STATE-DISTILL-002",
        "engine": {
            "package": "kaggle-environments==1.32.7",
            "kaggriculture_py_sha256": "engine-sha",
        },
        "splits": {"train": "27000-27031"},
    }
    with pytest.raises(SystemExit, match="formal teacher provenance failed"):
        validate_formal_teacher(source, prereg)


def test_formal_teacher_uses_only_executable_day_boundaries():
    import inspect

    source = inspect.getsource(validate_formal_teacher)
    assert "range(1, 30)" in source
    assert "range(1, 31)" not in source


def test_production_off_path_does_not_import_student():
    for relative in ("main.py", "src/agent/policy.py"):
        source = (ROOT / relative).read_text(encoding="utf-8")
        assert "state_feature_student" not in source


def test_worker_rss_telemetry_is_available():
    rss = _rss_mib()
    assert rss is not None
    assert rss > 0


def test_checkpoint_reuse_rejects_different_run_key(tmp_path):
    checkpoint = tmp_path / "job.json"
    checkpoint.write_text(json.dumps({"run_key": "old"}), encoding="utf-8")
    with pytest.raises(SystemExit, match="checkpoint run-key mismatch"):
        _load_checkpoint(str(checkpoint), "new")


def test_agent_tree_hash_covers_online_sources_not_results(tmp_path):
    entry = tmp_path / "main.py"
    source = tmp_path / "src" / "agent" / "policy.py"
    result = tmp_path / "src" / "agent" / "experiments" / "results" / "run.json"
    source.parent.mkdir(parents=True)
    result.parent.mkdir(parents=True)
    entry.write_text("VALUE = 1\n", encoding="utf-8")
    source.write_text("VALUE = 2\n", encoding="utf-8")
    result.write_text('{"n": 1}\n', encoding="utf-8")
    before = _agent_tree_sha256(str(entry))
    result.write_text('{"n": 2}\n', encoding="utf-8")
    assert _agent_tree_sha256(str(entry)) == before
    source.write_text("VALUE = 3\n", encoding="utf-8")
    assert _agent_tree_sha256(str(entry)) != before
