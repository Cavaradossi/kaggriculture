from copy import deepcopy

import pytest

from tools.legacy_config import ALIASES, translate_spec


@pytest.mark.parametrize("old,new", ALIASES.items())
def test_historical_keys_are_translated_only_offline(old, new):
    spec = {"candidate": {"layers": {old: True}, "params_by_layer": {old: {"limit": 4}}}}
    before = deepcopy(spec)
    result = translate_spec(spec)
    assert result["candidate"] == {"layers": {new: True}, "params_by_layer": {new: {"limit": 4}}}
    assert spec == before
    assert translate_spec(result) == result
    with pytest.raises(ValueError, match="conflicting"):
        translate_spec({"layers": {old: True, new: True}})
