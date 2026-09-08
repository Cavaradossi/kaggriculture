"""Offline translation of historical experiment keys; never imported online."""
from copy import deepcopy

ALIASES = {
    "e6_consumer": "opponent_flow_consumer",
    "option_consumer": "fixed_expansion_targets",
    "option_consumer_v2": "reserve_guarded_expansion",
    "option_consumer_v3": "supply_conditioned_expansion",
    "option_consumer_q56": "supply_crop_controller",
    "herd_feed_oracle": "herd_feed_budget",
    "resource_oracle": "fixed_resource_targets",
    "staged_cap2": "staged_land_expansion",
}


def translate_keys(mapping):
    result = deepcopy(mapping)
    for old, new in ALIASES.items():
        if old not in result:
            continue
        if new in result:
            raise ValueError(f"conflicting legacy and current keys: {old}, {new}")
        result[new] = result.pop(old)
    return result


def translate_spec(spec):
    if isinstance(spec, list):
        return [translate_spec(item) for item in spec]
    if not isinstance(spec, dict):
        return spec
    return {key: translate_keys(value) if key in ("layers", "params", "params_by_layer")
            and isinstance(value, dict) else translate_spec(value)
            for key, value in spec.items()}
