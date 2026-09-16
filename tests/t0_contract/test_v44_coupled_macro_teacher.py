from tools.run_v44_coupled_macro_teacher import (
    VARIANT_BUNDLES,
    add_bundle,
    summarize,
)


def test_bundle_appends_land_and_seed_without_overwriting_parent_action():
    action, changed, reason = add_bundle(
        {"farmer": ["PASS"], "hands": [], "market": [["SELL", "WHEAT", 1]]},
        "land_plus_tomato",
    )
    assert changed
    assert reason == "applied"
    assert action["market"][-2:] == [
        ["BUY_LAND"],
        ["BUY_SEED", "TOMATO", 4],
    ]


def test_bundle_respects_existing_land_and_market_capacity():
    existing, changed, reason = add_bundle(
        {"market": [["BUY_LAND"]]},
        "land_plus_wheat",
    )
    assert not changed
    assert reason == "parent_already_buys_land"
    assert existing["market"] == [["BUY_LAND"]]

    full, changed, reason = add_bundle(
        {"market": [["SELL", "WHEAT", 1] for _ in range(9)]},
        "land_plus_wheat",
    )
    assert not changed
    assert reason == "market_slots"
    assert len(full["market"]) == 9


def test_variant_bundles_are_explicit_and_summary_keeps_failures():
    assert set(VARIANT_BUNDLES) == {
        "land_only",
        "land_plus_tomato",
        "land_plus_wheat",
    }
    rows = [
        {
            "variant": "land_plus_tomato",
            "offset": 6,
            "outcome": 1.0,
            "delta": 12,
            "changed": True,
            "status": ["DONE", "DONE"],
            "control_status": ["DONE", "DONE"],
        },
        {
            "variant": "land_plus_tomato",
            "offset": 6,
            "outcome": 0.0,
            "delta": -4,
            "changed": True,
            "status": ["ERROR", "DONE"],
            "control_status": ["DONE", "DONE"],
            "failure": "engine error",
        },
    ]
    report = summarize(rows)
    assert report["land_plus_tomato@6"]["changed_games"] == 2
    assert report["land_plus_tomato@6"]["errors_or_failures"] == 1
    assert report["land_plus_tomato@6"]["wins"] == 1
