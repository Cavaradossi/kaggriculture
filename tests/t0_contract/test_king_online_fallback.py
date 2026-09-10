"""King outer ONLINE fallback. Does not claim the official env feeds these."""
import main as production_main


def _schema_valid(action):
    assert isinstance(action, dict)
    assert set(action) >= {"farmer", "hands", "market"}
    assert isinstance(action["farmer"], list)
    assert isinstance(action["hands"], list)
    assert isinstance(action["market"], list)


def test_illegal_player_returns_schema_pass():
    obs = {"player": "abc", "farms": [{"hands": [["NORTH"], ["SOUTH"]]}]}
    action = production_main.agent(obs, {})
    _schema_valid(action)
    assert action["farmer"] == ["PASS"]
    assert action["hands"] == [["PASS"], ["PASS"]]
    assert action["market"] == []


def test_non_dict_observation_returns_schema_valid_action():
    action = production_main.agent(["not", "a", "dict"], {})
    _schema_valid(action)
