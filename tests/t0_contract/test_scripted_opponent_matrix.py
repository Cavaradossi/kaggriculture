from kaggle_environments import make
import pytest

from tools import scripted_opponent_matrix
from tools.scripted_opponents import available_archetypes, make_scripted_opponent


def test_scripted_opponent_registry_contains_required_archetypes():
    assert set(available_archetypes()) == {
        "early_land2_capital",
        "fertilizer_wheat_dump",
        "melon_front_run",
        "melon_pressure_probe",
        "top_tier_cow_sheep_profile",
    }


def test_each_scripted_opponent_returns_schema_shaped_action():
    env = make("kaggriculture", configuration={"seed": 0})
    observation = env.reset()[0]["observation"]
    for name in available_archetypes():
        action = make_scripted_opponent(name)(observation, {})
        assert set(action) == {"farmer", "hands", "market"}
        assert isinstance(action["farmer"], list)
        assert isinstance(action["hands"], list)
        assert isinstance(action["market"], list)
        assert len(action["market"]) <= 10


@pytest.mark.promotion
def test_scripted_opponent_smoke_game_finishes_against_pass():
    env = make("kaggriculture", configuration={"seed": 0})
    env.run([make_scripted_opponent("early_land2_capital"), "pass"])
    assert [state.status for state in env.state] == ["DONE", "DONE"]


def test_scripted_matrix_build_report_uses_all_requested_opponents(monkeypatch):
    rows = [
        {
            "opponent": "melon_front_run",
            "seed": 0,
            "candidate_first": True,
            "candidate_reward": 10,
            "opponent_reward": 5,
            "candidate_status": "DONE",
            "opponent_status": "DONE",
        },
        {
            "opponent": "melon_front_run",
            "seed": 0,
            "candidate_first": False,
            "candidate_reward": 10,
            "opponent_reward": 5,
            "candidate_status": "DONE",
            "opponent_status": "DONE",
        },
    ]
    monkeypatch.setattr(scripted_opponent_matrix, "run_one", lambda *_args, **_kwargs: rows.pop(0))

    report = scripted_opponent_matrix.build_report(("melon_front_run",), [0], mirror=True)

    assert report["summary"]["games"] == 2
    assert report["summary"]["clusters"] == 1
    assert report["summary_by_opponent"]["melon_front_run"]["wins"] == 1


def test_scripted_matrix_delta_summary_clusters_by_opponent_and_seed():
    control = [
        {
            "opponent": "melon_front_run", "seed": 0, "candidate_first": True,
            "candidate_reward": 10, "opponent_reward": 8,
            "candidate_status": "DONE",
        },
        {
            "opponent": "melon_front_run", "seed": 0, "candidate_first": False,
            "candidate_reward": 10, "opponent_reward": 8,
            "candidate_status": "DONE",
        },
    ]
    candidate = [
        {
            "opponent": "melon_front_run", "seed": 0, "candidate_first": True,
            "candidate_reward": 12, "opponent_reward": 8,
            "candidate_status": "DONE",
        },
        {
            "opponent": "melon_front_run", "seed": 0, "candidate_first": False,
            "candidate_reward": 9, "opponent_reward": 8,
            "candidate_status": "DONE",
        },
    ]

    summary = scripted_opponent_matrix.summarize_delta(control, candidate)

    assert summary["clusters"] == 1
    assert summary["wins"] == 1
    assert summary["mean_reward_delta"] == 0.5
