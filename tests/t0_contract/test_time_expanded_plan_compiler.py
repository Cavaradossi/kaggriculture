import pytest

from tools.day_boundary_compiler import PRODUCTION_CONTINUATION
from tools.time_expanded_plan_compiler import (
    DPNode,
    SyntheticTransition,
    TimeExpandedCompiler,
    TransitionResult,
    observation_state_key,
)


def test_dp_requires_production_index_zero():
    try:
        TimeExpandedCompiler(
            search_days=(6,),
            options=("not_production", PRODUCTION_CONTINUATION),
            transition=SyntheticTransition(),
        )
    except ValueError as exc:
        assert "production continuation" in str(exc)
    else:
        raise AssertionError("compiler accepted a non-production index zero")


def test_dp_merges_same_state_and_keeps_best_score():
    options = (PRODUCTION_CONTINUATION, "raise_cash", "worse_same_state")

    def transition(node, option, day):
        margin = node.margin
        if option == "raise_cash":
            margin += 10
        elif option == "worse_same_state":
            margin -= 5
        return TransitionResult(
            option=option,
            dst_day=day + 1,
            state_key="merged",
            margin=margin,
            candidate_reward=margin,
            opponent_reward=0,
        )

    compiler = TimeExpandedCompiler(
        search_days=(6,),
        options=options,
        transition=transition,
        beam_width=8,
    )
    result = compiler.run(DPNode(day=6, state_key="root"), resume=False)
    assert len(result["frontier"]) == 1
    best = result["best"]
    assert best["state_key"] == "merged"
    assert best["score"] == 10
    assert best["plan"] == [[6, "raise_cash"]]


def test_dp_checkpoint_resume(tmp_path):
    ckpt = tmp_path / "compiler-checkpoint.json"
    transition = SyntheticTransition({
        PRODUCTION_CONTINUATION: 0,
        "option_a": 2,
    })
    compiler = TimeExpandedCompiler(
        search_days=(6, 7),
        options=(PRODUCTION_CONTINUATION, "option_a"),
        transition=transition,
        beam_width=2,
        checkpoint_path=str(ckpt),
        checkpoint_identity={"run_key": "run-a", "seed": 1, "seat": 0},
    )
    first = compiler.run(DPNode(day=6, state_key="root"), resume=False)
    assert ckpt.exists()

    transition2 = SyntheticTransition({
        PRODUCTION_CONTINUATION: -100,
        "option_a": -100,
    })
    resumed = TimeExpandedCompiler(
        search_days=(6, 7),
        options=(PRODUCTION_CONTINUATION, "option_a"),
        transition=transition2,
        beam_width=2,
        checkpoint_path=str(ckpt),
        checkpoint_identity={"run_key": "run-a", "seed": 1, "seat": 0},
    ).run(DPNode(day=6, state_key="root"), resume=True)
    assert resumed["best"] == first["best"]
    assert transition2.calls == []


def test_checkpoint_with_different_beam_is_rejected(tmp_path):
    ckpt = tmp_path / "beam-checkpoint.json"
    options = (PRODUCTION_CONTINUATION, "option_a")
    TimeExpandedCompiler(
        search_days=(6,), options=options,
        transition=SyntheticTransition({PRODUCTION_CONTINUATION: 0, "option_a": 2}),
        beam_width=1, checkpoint_path=str(ckpt),
        checkpoint_identity={"run_key": "run-a", "seed": 1, "seat": 0},
    ).run(DPNode(day=6, state_key="root"), resume=False)
    transition = SyntheticTransition({PRODUCTION_CONTINUATION: 0, "option_a": 2})
    with pytest.raises(ValueError, match="beam_width mismatch"):
        TimeExpandedCompiler(
            search_days=(6,), options=options, transition=transition,
            beam_width=2, checkpoint_path=str(ckpt),
            checkpoint_identity={"run_key": "run-a", "seed": 1, "seat": 0},
        ).run(DPNode(day=6, state_key="root"), resume=True)


def test_checkpoint_rejects_seed_or_seat_swap(tmp_path):
    ckpt = tmp_path / "identity-checkpoint.json"
    options = (PRODUCTION_CONTINUATION, "option_a")
    TimeExpandedCompiler(
        search_days=(6,), options=options,
        transition=SyntheticTransition({"option_a": 2}),
        beam_width=2, checkpoint_path=str(ckpt),
        checkpoint_identity={"run_key": "run-a", "seed": 1, "seat": 0},
    ).run(DPNode(day=6, state_key="root"), resume=False)

    for identity in (
        {"run_key": "run-a", "seed": 2, "seat": 0},
        {"run_key": "run-a", "seed": 1, "seat": 1},
    ):
        with pytest.raises(ValueError, match="checkpoint identity mismatch"):
            TimeExpandedCompiler(
                search_days=(6,), options=options,
                transition=SyntheticTransition({"option_a": 2}),
                beam_width=2, checkpoint_path=str(ckpt),
                checkpoint_identity=identity,
            ).run(DPNode(day=6, state_key="root"), resume=True)


def test_checkpoint_rejects_legacy_payload_without_provenance(tmp_path):
    ckpt = tmp_path / "legacy-checkpoint.json"
    ckpt.write_text(
        '{"kind":"time_expanded_plan_compiler_checkpoint","layer":0}',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="provenance schema mismatch"):
        TimeExpandedCompiler(
            search_days=(6,),
            options=(PRODUCTION_CONTINUATION, "option_a"),
            transition=SyntheticTransition({"option_a": 2}),
            beam_width=2,
            checkpoint_path=str(ckpt),
            checkpoint_identity={"run_key": "run-a", "seed": 1, "seat": 0},
        ).run(DPNode(day=6, state_key="root"), resume=True)


def test_observation_state_key_is_stable_and_changes_with_posture():
    obs = {
        "day": 6,
        "hour": 0,
        "farms": [
            {
                "money": 1500,
                "unlocked_quadrants": ["NW"],
                "tiles": [
                    [{"kind": "PLANT", "crop": "WHEAT"}],
                    [{"kind": "PASTURE", "animal": "COW"}],
                ],
            }
        ],
        "private": {"shed": {"WHEAT": 12}},
        "market": {"inventory": {"MELON": 10000}},
    }
    key1 = observation_state_key(obs, 0)
    key2 = observation_state_key(obs, 0)
    assert key1 == key2
    obs["farms"][0]["money"] = 3000
    assert observation_state_key(obs, 0) != key1
