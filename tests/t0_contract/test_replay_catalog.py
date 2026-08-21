import importlib.util
import json
import os

import pytest


ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _load_tool(name):
    path = os.path.join(ROOT, "tools", name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


replay_io = _load_tool("replay_io")
replay_catalog = _load_tool("replay_catalog")
sync_replays = _load_tool("sync_submission_replays")
build_replay_pool = _load_tool("build_replay_pool")


def _replay(episode_id=7, names=("Hoo Woo", "Opponent")):
    farm = {
        "money": 4321, "tiles": [[None] * 10 for _ in range(10)],
        "farmer": [4, 4], "hands": [], "unlocked_quadrants": ["NW", "NE"],
    }
    observation = {
        "day": 6, "hour": 1, "farms": [farm, dict(farm)],
        "private": {"shed": {}, "seeds": {}, "inventories": [{}]},
    }
    return {
        "info": {"EpisodeId": episode_id, "TeamNames": list(names), "seed": 3},
        "module_version": "1.32.6", "statuses": ["DONE", "DONE"],
        "rewards": [4321, 4000],
        "steps": [[{"observation": observation, "action": {"market": [["BUY_LAND"]]}},
                   {"observation": observation, "action": {}}]],
    }


def test_catalog_requires_an_exact_team_match(tmp_path):
    path = tmp_path / "episode-7-replay.json"
    path.write_text(json.dumps(_replay(names=("A", "B"))))
    with pytest.raises(replay_io.ReplayError, match="team"):
        replay_io.episode_record(str(path), raw_root=str(tmp_path), team="Hoo Woo")


def test_catalog_record_is_deterministic_and_tracks_lineage(tmp_path):
    path = tmp_path / "episode-7-replay.json"
    path.write_text(json.dumps(_replay(), sort_keys=True))
    one = replay_io.episode_record(str(path), raw_root=str(tmp_path), team="Hoo Woo")
    two = replay_io.episode_record(str(path), raw_root=str(tmp_path), team="Hoo Woo")
    assert one == two
    assert one["episode_id"] == 7
    assert one["our_seat"] == 0
    assert one["seats"][0]["max_quadrants"] == 2
    assert one["sha256"] and one["raw_path"] == "episode-7-replay.json"


def test_catalog_marks_self_play_without_guessing_a_primary_seat(tmp_path):
    path = tmp_path / "episode-7-replay.json"
    path.write_text(json.dumps(_replay(names=("Hoo Woo", "Hoo Woo"))))
    record = replay_io.episode_record(str(path), raw_root=str(tmp_path), team="Hoo Woo")
    assert record["self_play"] is True
    assert record["our_seats"] == [0, 1]
    assert record["our_seat"] is None


def test_recursive_discovery_rejects_duplicate_episode_ids(tmp_path):
    for directory in (tmp_path / "a", tmp_path / "b"):
        directory.mkdir()
        (directory / "episode-7-replay.json").write_text(json.dumps(_replay()))
    paths = replay_io.discover_episode_files(str(tmp_path))
    with pytest.raises(replay_io.ReplayError, match="duplicate"):
        replay_io.build_collection(paths, raw_root=str(tmp_path), team="Hoo Woo")


def test_strict_discovery_rejects_malformed_json(tmp_path):
    (tmp_path / "broken.json").write_text("{")
    with pytest.raises(replay_io.ReplayError, match="invalid replay JSON"):
        replay_io.discover_episode_files(str(tmp_path), strict=True)


def test_catalog_audit_rejects_an_uncataloged_replay(tmp_path):
    first = tmp_path / "episode-7-replay.json"
    first.write_text(json.dumps(_replay(7), sort_keys=True))
    document = replay_catalog.manifest(
        str(tmp_path), "submission", "1", team="Hoo Woo"
    )
    second = tmp_path / "episode-8-replay.json"
    second.write_text(json.dumps(_replay(8), sort_keys=True))
    failures = replay_catalog.audit(document, str(tmp_path))
    assert failures == ["uncataloged raw replay: episode-8-replay.json"]


def test_submission_sync_requires_coverage_of_current_episode_window():
    document = {"episodes": [{"episode_id": 7}]}
    with pytest.raises(sync_replays.ReplayError, match=r"missing=\[8\]"):
        sync_replays.require_listing_coverage(document, [{"id": "7"}, {"id": "8"}])


def test_submission_sync_allows_historical_episodes_outside_current_window():
    document = {"episodes": [{"episode_id": 7}, {"episode_id": 8}, {"episode_id": 9}]}
    sync_replays.require_listing_coverage(document, [{"id": "8"}, {"id": "9"}])


def test_frozen_pool_builder_enforces_its_declared_quality_floor(tmp_path):
    path = tmp_path / "episode-7-replay.json"
    path.write_text(json.dumps(_replay(7), sort_keys=True))
    with pytest.raises(ValueError, match="60000 quality floor"):
        build_replay_pool.build(str(tmp_path), [7])
