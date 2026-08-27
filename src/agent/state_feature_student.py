"""Pure ONLINE-observable features and static option-utility inference."""

import math

PRODUCTION = "production_continuation"
CROPS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON")
PRODUCTS = ("EGG", "MILK", "WOOL", "FERTILIZER")
ANIMALS = ("GOOSE", "COW", "SHEEP")
MARKET_ITEMS = CROPS + PRODUCTS


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _sequence(value):
    return value if isinstance(value, list) else []


def _number(value):
    try:
        out = float(value)
        return out if math.isfinite(out) and out >= 0 else 0.0
    except (TypeError, ValueError, OverflowError):
        return 0.0


def _tile_counts(farm):
    counts = {"crop_%s" % crop.lower(): 0 for crop in CROPS}
    counts.update({"animal_%s" % animal.lower(): 0 for animal in ANIMALS})
    for row in _sequence(_mapping(farm).get("tiles")):
        for tile in _sequence(row):
            tile = _mapping(tile)
            crop = str(tile.get("crop") or tile.get("crop_type") or "").upper()
            if crop in CROPS:
                counts["crop_%s" % crop.lower()] += 1
            animals = tile.get("animals")
            if isinstance(animals, dict):
                for animal in ANIMALS:
                    counts["animal_%s" % animal.lower()] += int(
                        _number(animals.get(animal))
                    )
            animal = str(tile.get("animal") or "").upper()
            if animal in ANIMALS:
                counts["animal_%s" % animal.lower()] += 1
    return counts


def extract(observation):
    """Return only fields derivable from the current observation."""
    obs = _mapping(observation)
    player = int(_number(obs.get("player")))
    farms = _sequence(obs.get("farms"))
    own = _mapping(farms[player]) if 0 <= player < len(farms) else {}
    opponents = [
        _mapping(farm) for index, farm in enumerate(farms)
        if index != player and isinstance(farm, dict)
    ]
    opp = opponents[0] if opponents else {}
    own_tiles = _tile_counts(own)
    opp_tiles = _tile_counts(opp)
    private = _mapping(obs.get("private"))
    shed = _mapping(private.get("shed"))
    market = _mapping(obs.get("market"))
    prices = _mapping(market.get("prices"))
    supply = _mapping(market.get("inventory"))
    unlocked = _sequence(own.get("unlocked_quadrants"))
    features = {
        "day": _number(obs.get("day")),
        "hour": _number(obs.get("hour")),
        "cash": _number(own.get("money")),
        "paid_land": max(0, len(unlocked) - 1),
        "unlocked_quadrants": len(unlocked),
        "crew": len(_sequence(own.get("hands"))),
        "herd": sum(own_tiles["animal_%s" % a.lower()] for a in ANIMALS),
        "crop_cohorts": sum(own_tiles["crop_%s" % c.lower()] for c in CROPS),
        "shed_total": sum(_number(value) for value in shed.values()),
        "opponent_cash": _number(opp.get("money")),
        "opponent_observable_supply": sum(
            opp_tiles["crop_%s" % c.lower()] for c in CROPS
        ),
        "liquidation_horizon": max(0, 30 - int(_number(obs.get("day")))),
        "player": player,
    }
    features.update(own_tiles)
    for crop in CROPS:
        key = crop.lower()
        features["crop_cap_%s" % key] = own_tiles["crop_%s" % key]
        features["shed_%s" % key] = _number(shed.get(crop))
        features["opp_crop_%s" % key] = opp_tiles["crop_%s" % key]
    for animal in ANIMALS:
        key = animal.lower()
        features["shed_%s" % key] = _number(shed.get(animal))
        features["opp_animal_%s" % key] = opp_tiles["animal_%s" % key]
    for item in MARKET_ITEMS:
        key = item.lower()
        features["market_price_%s" % key] = _number(prices.get(item))
        features["market_supply_%s" % key] = _number(supply.get(item))
        features["shed_%s" % key] = _number(shed.get(item))
    return features


def structured_key(features):
    """Moderately dense economic-state buckets, not a day-only lookup."""
    return "|".join(str(value) for value in (
        int(features.get("day", 0)) // 3,
        int(features.get("hour", 0)) // 6,
        int(features.get("cash", 0)) // 1500,
        int(features.get("paid_land", 0)),
        int(features.get("crew", 0)) // 3,
        int(features.get("herd", 0)) // 4,
        int(features.get("crop_cohorts", 0)) // 8,
        int(features.get("shed_total", 0)) // 20,
        int(features.get("market_supply_wheat", 0)) // 5000,
        int(features.get("market_supply_fertilizer", 0)) // 5000,
        int(features.get("opponent_observable_supply", 0)) // 8,
        int(features.get("liquidation_horizon", 0)) // 5,
        int(features.get("player", 0)),
    ))


def _tree_value(features, tree):
    node = tree
    while isinstance(node, dict) and "feature" in node:
        node = node.get("left") if (
            features.get(node.get("feature"), 0) <= node.get("threshold", 0)
        ) else node.get("right")
    return float(node.get("value", 0.0)) if isinstance(node, dict) else 0.0


def predict_details(observation, artifact, model_name):
    features = extract(observation)
    model = _mapping(_mapping(artifact.get("models")).get(model_name))
    options = tuple(artifact.get("options") or (PRODUCTION,))
    scores = {option: 0.0 for option in options}
    if model_name == "structured_table":
        key = structured_key(features)
        table = _mapping(model.get("table"))
        if key in table:
            values = _mapping(table.get(key))
            scores = {option: float(values.get(option, 0.0)) for option in options}
    elif model_name == "shallow_cart":
        trees = _mapping(model.get("trees"))
        scores = {
            option: _tree_value(features, _mapping(trees.get(option)))
            for option in options
        }
    ranked = sorted(
        options,
        key=lambda option: (-scores[option], option != PRODUCTION, option),
    )
    option = ranked[0] if ranked else PRODUCTION
    production_score = scores.get(PRODUCTION, 0.0)
    return {
        "option": option,
        "scores": scores,
        "advantage": scores.get(option, 0.0) - production_score,
        "features": features,
        "fallback": option == PRODUCTION,
    }


def predict(observation, artifact, model_name):
    return predict_details(observation, artifact, model_name)["option"]
