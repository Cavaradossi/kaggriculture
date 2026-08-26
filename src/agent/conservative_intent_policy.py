"""File-free online inference and execution for conservative intent students."""

from contextlib import contextmanager

from src.agent.constants import CROPS


PRODUCTION = "production_continuation"
CROP_NAMES = tuple(CROPS)
ANIMAL_NAMES = ("COW", "SHEEP", "GOOSE")
SHED_ITEMS = (
    "WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
    "MILK", "WOOL", "EGG", "FERTILIZER", "COW", "SHEEP", "GOOSE",
)
MARKET_ITEMS = ("WHEAT", "CARROT", "TOMATO", "STRAWBERRY", "MELON",
                "MILK", "WOOL", "EGG", "FERTILIZER")

# Replaced by the frozen experiment artifact only after the preregistered gates.
_EMPTY_ARTIFACT = {
    "kind": "conservative_intent_student_artifact",
    "primary": "compact_structured_table",
    "models": {},
    "options": [PRODUCTION],
}
try:
    from src.agent.conservative_intent_artifact import ARTIFACT as DEFAULT_ARTIFACT
except ImportError:
    DEFAULT_ARTIFACT = _EMPTY_ARTIFACT


def _mapping(value):
    return value if isinstance(value, dict) else {}


def _sequence(value):
    return value if isinstance(value, (list, tuple)) else ()


def _number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def _player(observation):
    try:
        value = int(_number(_mapping(observation).get("player"), 0))
    except (TypeError, ValueError):
        value = 0
    return value if value in (0, 1) else 0


def _tile_rows(farm):
    for row in _sequence(_mapping(farm).get("tiles")):
        for tile in _sequence(row):
            if isinstance(tile, dict):
                yield tile


def _farm_features(prefix, farm, day):
    farm = _mapping(farm)
    out = {
        prefix + "cash": _number(farm.get("money")),
        prefix + "crew": 1 + len(_sequence(farm.get("hands"))),
        prefix + "paid_land": max(
            0, len(_sequence(farm.get("unlocked_quadrants") or ["NW"])) - 1
        ),
    }
    crop_counts = {name: 0 for name in CROP_NAMES}
    crop_young = {name: 0 for name in CROP_NAMES}
    crop_near = {name: 0 for name in CROP_NAMES}
    crop_mature = {name: 0 for name in CROP_NAMES}
    animals = {name: 0 for name in ANIMAL_NAMES}
    for tile in _tile_rows(farm):
        crop = tile.get("crop") or tile.get("crop_type")
        if crop in crop_counts:
            crop_counts[crop] += 1
            planted = int(_number(tile.get("planted_day"), day))
            age = max(0, int(day) - planted)
            maturity = max(1, int(CROPS[crop].get("first_yield_day", 1)))
            if age >= maturity:
                crop_mature[crop] += 1
            elif age + 2 >= maturity:
                crop_near[crop] += 1
            else:
                crop_young[crop] += 1
        animal = tile.get("animal") or tile.get("animal_type")
        if animal in animals:
            animals[animal] += 1
    for name in CROP_NAMES:
        lower = name.lower()
        out[prefix + "crop_" + lower] = crop_counts[name]
        out[prefix + "crop_" + lower + "_young"] = crop_young[name]
        out[prefix + "crop_" + lower + "_near"] = crop_near[name]
        out[prefix + "crop_" + lower + "_mature"] = crop_mature[name]
    for name in ANIMAL_NAMES:
        out[prefix + "animal_" + name.lower()] = animals[name]
    return out


def extract_features(observation):
    """Extract symmetric online-observable features with explicit availability."""
    observation = _mapping(observation)
    player = _player(observation)
    farms = _sequence(observation.get("farms"))
    own = farms[player] if player < len(farms) else {}
    opponent_index = 1 - player
    opponent = farms[opponent_index] if opponent_index < len(farms) else {}
    day = max(0, int(_number(observation.get("day"), 0)))
    hour = max(0, int(_number(observation.get("hour"), 0)))
    out = {
        "day": day,
        "hour": hour,
        "liquidation_horizon": max(0, 30 - day),
        "opponent_available": int(opponent_index < len(farms)),
    }
    out.update(_farm_features("self_", own, day))
    out.update(_farm_features("opp_", opponent, day))

    private = _mapping(observation.get("private"))
    shed = _mapping(private.get("shed"))
    seeds = _mapping(private.get("seeds"))
    out["shed_available"] = int(isinstance(private.get("shed"), dict))
    out["seeds_available"] = int(isinstance(private.get("seeds"), dict))
    for item in SHED_ITEMS:
        out["shed_" + item.lower()] = max(0.0, _number(shed.get(item)))
    for crop in CROP_NAMES:
        out["seed_" + crop.lower()] = max(0.0, _number(seeds.get(crop)))

    market = _mapping(observation.get("market"))
    prices = _mapping(market.get("prices"))
    inventory = _mapping(market.get("inventory"))
    out["market_prices_available"] = int(isinstance(market.get("prices"), dict))
    out["market_inventory_available"] = int(isinstance(market.get("inventory"), dict))
    for item in MARKET_ITEMS:
        out["price_" + item.lower()] = max(0.0, _number(prices.get(item)))
        out["market_" + item.lower()] = max(0.0, _number(inventory.get(item)))
    out["phase"] = day // 3
    out["cash_bucket"] = int(out["self_cash"] // 2500)
    out["self_crop_total"] = sum(out["self_crop_" + name.lower()] for name in CROP_NAMES)
    out["opp_crop_total"] = sum(out["opp_crop_" + name.lower()] for name in CROP_NAMES)
    out["self_animal_total"] = sum(out["self_animal_" + name.lower()] for name in ANIMAL_NAMES)
    out["opp_animal_total"] = sum(out["opp_animal_" + name.lower()] for name in ANIMAL_NAMES)
    out["self_crop_bucket"] = int(out["self_crop_total"] // 8)
    out["self_animal_bucket"] = int(out["self_animal_total"] // 4)
    out["shed_total"] = sum(out["shed_" + item.lower()] for item in SHED_ITEMS)
    out["shed_bucket"] = int(out["shed_total"] // 20)
    return out


def _tree_leaf(tree, features):
    node = tree
    while isinstance(node, dict) and "feature" in node:
        value = _number(features.get(node["feature"]))
        node = node.get("left") if value <= _number(node.get("threshold")) else node.get("right")
    return _mapping(node)


def _tree_value(tree, features):
    leaf = _tree_leaf(tree, features)
    return _number(leaf.get("value"))


def _median(values):
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return 0.0
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def _quantile(values, probability):
    ordered = sorted(float(value) for value in values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * float(probability)
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def _predicted_advantage(model, features, option):
    kind = model.get("kind")
    if kind == "regression_cart":
        return _tree_value(_mapping(model.get("trees")).get(option), features)
    if kind == "grouped_bagged_cart":
        values = [
            _tree_value(_mapping(estimator.get("trees")).get(option), features)
            for estimator in _sequence(model.get("estimators"))
            if isinstance(estimator, dict)
        ]
        return _median(values)
    if kind == "compact_gbdt":
        option_model = _mapping(_mapping(model.get("models")).get(option))
        value = _number(option_model.get("baseline"))
        rate = _number(model.get("learning_rate"))
        for tree in _sequence(option_model.get("trees")):
            value += rate * _tree_value(tree, features)
        return value
    return None


def _committee_details(model, features, options):
    estimators = [
        estimator for estimator in _sequence(model.get("estimators"))
        if isinstance(estimator, dict)
    ]
    if not estimators:
        return {"intent": PRODUCTION, "stats": {}}
    votes = {option: 0 for option in options}
    predicted = {option: [] for option in options if option != PRODUCTION}
    for estimator in estimators:
        trees = _mapping(estimator.get("trees"))
        values = {
            option: _tree_value(trees.get(option), features)
            for option in options if option != PRODUCTION
        }
        for option, value in values.items():
            predicted[option].append(value)
        positives = [
            (value, -options.index(option), option)
            for option, value in values.items() if value > 0
        ]
        vote = max(positives)[2] if positives else PRODUCTION
        votes[vote] = votes.get(vote, 0) + 1
    candidates = [
        (count, -options.index(option), option)
        for option, count in votes.items() if option != PRODUCTION
    ]
    if not candidates:
        return {"intent": PRODUCTION, "stats": {"votes": votes}}
    count, _, option = max(candidates)
    vote_fraction = count / len(estimators)
    lower_advantage = _quantile(predicted[option], 0.10)
    stats = {
        "votes": votes,
        "vote_fraction": vote_fraction,
        "q10_advantage": lower_advantage,
        "median_advantage": _median(predicted[option]),
        "estimator_count": len(estimators),
    }
    if vote_fraction >= 0.80 and lower_advantage > 0:
        return {"intent": option, "stats": stats}
    return {"intent": PRODUCTION, "stats": stats}


def _eligible(stats):
    stats = _mapping(stats)
    return (
        int(_number(stats.get("groups"))) >= int(_number(stats.get("min_groups"), 3))
        and _number(stats.get("positive_rate")) >= _number(stats.get("positive_rate_min"), 0.60)
        and _number(stats.get("median_advantage")) > 0
    )


def _table_stats(model, features, option):
    for level_index, feature_names in enumerate(model.get("levels", ())):
        key = "|".join(str(int(_number(features.get(name)))) for name in feature_names)
        cell = _mapping(_mapping(model.get("cells")).get(str(level_index) + ":" + key))
        stats = _mapping(cell.get(option))
        if stats:
            return stats
    return _mapping(_mapping(model.get("default")).get(option))


def predict_details(observation, artifact=None, model_name=None):
    artifact = artifact or DEFAULT_ARTIFACT
    model_name = model_name or artifact.get("primary")
    model = _mapping(_mapping(artifact.get("models")).get(model_name))
    features = extract_features(observation)
    options = tuple(artifact.get("options", ()))
    if model.get("kind") == "calibrated_grouped_bagged_cart":
        details = _committee_details(model, features, options)
        details["features"] = features
        return details
    candidates = []
    for option_index, option in enumerate(options):
        if option == PRODUCTION:
            continue
        advantage = _predicted_advantage(model, features, option)
        if advantage is not None:
            stats = {"predicted_advantage": advantage}
            if advantage > 0:
                candidates.append((advantage, -option_index, option, stats))
            continue
        if model.get("kind") == "structured_table":
            stats = _table_stats(model, features, option)
        elif model.get("kind") == "pairwise_cart":
            stats = _tree_leaf(_mapping(model.get("trees")).get(option), features)
        else:
            stats = {}
        if _eligible(stats):
            candidates.append((
                _number(stats.get("median_advantage")),
                -option_index,
                option,
                stats,
            ))
    if not candidates:
        return {"intent": PRODUCTION, "features": features, "stats": {}}
    _, _, option, stats = max(candidates, key=lambda row: (row[0], row[1]))
    return {"intent": option, "features": features, "stats": dict(stats)}


def predict(observation, artifact=None, model_name=None):
    return predict_details(observation, artifact, model_name)["intent"]


def allowed_intent(name, allowed_intents):
    """Fail closed to continuation unless a predicted residual was calibrated."""
    if name == PRODUCTION:
        return PRODUCTION
    allowed = set(value for value in _sequence(allowed_intents) if isinstance(value, str))
    return name if name in allowed else PRODUCTION


def intent_spec(name):
    specs = {
        PRODUCTION: {},
        "wheat_cap_only": {"wheat_cap_override": 56},
        "dump_only": {"fert": True},
        "engine_min_land_dump": {
            "engine_land_reserve": True, "buy_land": True, "fert": True,
            "staged": {"first_land_day": 6, "first_land_min_herd": 0},
        },
        "engine_min_land_dump_d8": {
            "engine_land_reserve": True, "buy_land": True, "fert": True,
            "staged": {"first_land_day": 6, "first_land_min_herd": 0,
                       "second_land_day": 8, "second_land_min_herd": 0,
                       "max_paid_land": 2},
        },
        "engine_min_land_dump_d8_yarn14": {
            "engine_land_reserve": True, "buy_land": True, "fert": True,
            "staged": {"first_land_day": 6, "first_land_min_herd": 0,
                       "second_land_day": 8, "second_land_min_herd": 0,
                       "max_paid_land": 2, "yarn_branch_animals": 14},
        },
        "product_dump": {"product": True},
        "engine_min_land_dump_d8_yarn14_product": {
            "engine_land_reserve": True, "buy_land": True, "fert": True,
            "product": True,
            "staged": {"first_land_day": 6, "first_land_min_herd": 0,
                       "second_land_day": 8, "second_land_min_herd": 0,
                       "max_paid_land": 2, "yarn_branch_animals": 14},
        },
        "thin_herd_land3_dump": {
            "engine_land_reserve": True, "buy_land": True, "fert": True,
            "staged": {"first_land_day": 6, "second_land_day": 9,
                       "third_land_day": 11, "first_land_min_herd": 4,
                       "second_land_min_herd": 8, "third_land_min_herd": 10,
                       "max_paid_land": 3, "third_land_requires_yarn": False,
                       "cow_branch_animals": 10, "yarn_branch_animals": 10,
                       "wheat_full_cap": 60, "melon_early_cap": 20,
                       "strawberry_full_cap": 40},
        },
    }
    return dict(specs.get(name, {}))


@contextmanager
def intent_overrides(name):
    """Apply planner-only intent changes and restore globals on exit."""
    from src.agent import planner_day as planner
    from src.agent import strategy

    spec = intent_spec(name)
    old_reserve = planner.LAND_CASH_RESERVE
    staged = spec.get("staged") or {}
    wheat = spec.get("wheat_cap_override")
    layers = {}
    params = {}
    if wheat is not None:
        layers[strategy.L_WHEAT_CAP_OVERRIDE] = True
        params[strategy.L_WHEAT_CAP_OVERRIDE] = {"wheat_cap_override_value": int(wheat)}
    if staged:
        params[strategy.L_STAGED_CAP2] = staged
    try:
        if spec.get("engine_land_reserve"):
            planner.LAND_CASH_RESERVE = -1000
        with strategy.temporary_overrides(layers=layers, params_by_layer=params):
            yield
    finally:
        planner.LAND_CASH_RESERVE = old_reserve


def _orders(action):
    if not isinstance(action, dict) or not isinstance(action.get("market"), list):
        return []
    return [list(row) for row in action["market"] if isinstance(row, list) and row]


def apply_action(name, action, state):
    """Apply the action-level part of an intent; caller sanitizes afterward."""
    spec = intent_spec(name)
    if not spec:
        return action
    out = dict(action) if isinstance(action, dict) else {"farmer": ["PASS"], "hands": [], "market": []}
    orders = _orders(out)
    if spec.get("buy_land"):
        paid_land = max(0, len(_sequence(state.farm.get("unlocked_quadrants") or ["NW"])) - 1)
        has_land = any(row[0] == "BUY_LAND" for row in orders)
        if not has_land and state.day >= 6 and paid_land < 1 and state.money() >= 1000:
            orders.insert(0, ["BUY_LAND"])
    if spec.get("fert"):
        has_fert = any(len(row) > 1 and row[0] == "SELL" and row[1] == "FERTILIZER" for row in orders)
        qty = int(_number(state.shed().get("FERTILIZER")))
        if qty > 0 and not has_fert:
            orders.insert(0, ["SELL", "FERTILIZER", min(100, qty)])
    if spec.get("product"):
        sold = {row[1] for row in orders if len(row) > 1 and row[0] == "SELL"}
        extras = []
        for item in ("WHEAT", "MELON", "STRAWBERRY", "WOOL", "MILK"):
            qty = int(_number(state.shed().get(item)))
            if qty > 0 and item not in sold:
                extras.append(["SELL", item, min(100, qty)])
        orders = extras + orders
    out["market"] = orders[:10]
    out.setdefault("farmer", ["PASS"])
    out.setdefault("hands", [])
    return out
