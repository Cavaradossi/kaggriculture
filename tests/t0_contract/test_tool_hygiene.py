import gzip
import json

from tools import opponent_shelf
from tools.analyze_replay import detect_our_seat
from tools.raw_replay_probe import find_team_seat, resolve_team_names
from tools.replay_io import discover_episode_files


def _minimal_replay(team_names=("Hoo Woo", "Opponent")):
    step = [
        {
            "observation": {
                "day": 0,
                "hour": 0,
                "farms": [
                    {"money": 1, "tiles": [], "unlocked_quadrants": ["NW"]},
                    {"money": 0, "tiles": [], "unlocked_quadrants": ["NW"]},
                ],
                "town": {"unlocked_shops": []},
            },
            "action": {"farmer": ["PASS"], "hands": [], "market": []},
        },
        {
            "observation": {
                "day": 0,
                "hour": 0,
                "farms": [
                    {"money": 0, "tiles": [], "unlocked_quadrants": ["NW"]},
                    {"money": 1, "tiles": [], "unlocked_quadrants": ["NW"]},
                ],
                "town": {"unlocked_shops": []},
            },
            "action": {"farmer": ["PASS"], "hands": [], "market": []},
        },
    ]
    return {
        "info": {"EpisodeId": 7, "TeamNames": list(team_names), "seed": 1},
        "steps": [step],
        "rewards": [1.0, 0.0],
        "statuses": ["DONE", "DONE"],
    }


def test_opponent_shelf_extract_sources_do_not_reference_deleted_worktree():
    paths = []
    for spec in opponent_shelf.EXTRACT_SOURCES:
        for key in ("notebook", "fallback", "fallback_nb"):
            if spec.get(key):
                paths.append(str(spec[key]))
    assert not any("kaggriculture-salemali7-opp-wheat" in path for path in paths)


def test_analyze_replay_default_detects_all_operator_aliases():
    replay = _minimal_replay(team_names=("OnlyFarms", "Opponent"))
    assert detect_our_seat(replay) == 0
    replay = _minimal_replay(team_names=("Hoo Woo", "Opponent"))
    assert detect_our_seat(replay) == 0


def test_raw_replay_probe_default_detects_all_operator_aliases():
    aliases = resolve_team_names(None)
    assert find_team_seat(_minimal_replay(team_names=("OnlyFarms", "Opponent")), aliases) == 0
    assert find_team_seat(_minimal_replay(team_names=("Opponent", "Hoo Woo")), aliases) == 1


def test_replay_discovery_used_by_shop_causality_sees_json_and_gz(tmp_path):
    plain = tmp_path / "episode-7-replay.json"
    packed = tmp_path / "episode-8-replay.json.gz"
    raw = json.dumps(_minimal_replay()).encode()
    plain.write_bytes(raw)
    other = _minimal_replay(team_names=("Opponent", "Hoo Woo"))
    other["info"]["EpisodeId"] = 8
    packed.write_bytes(gzip.compress(json.dumps(other).encode()))
    found = {path.split("\\")[-1].split("/")[-1] for path in discover_episode_files(str(tmp_path))}
    assert found == {"episode-7-replay.json", "episode-8-replay.json.gz"}
