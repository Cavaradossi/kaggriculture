import json
import os

import pytest

from src.agent.capability import CAP_ID, ENV_VERSION, SOURCE_HASH
from src.agent.constants import SHED_CAPACITY
from src.agent.market_planner import (
    _allocate_seeds, build_market_orders as build_market,
)
from src.agent.state_parser import GameState


from src.agent.consumption import (LedgerValue, Provenance, Usage,
                                    can_score, can_enter_param_grid, CapabilityProfile)


CAPS_PATH = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "..", "src", "agent", "params", "caps.json"))


def _caps_doc():
    with open(CAPS_PATH) as f:
        return json.load(f)


def _write_caps(tmp_path, doc):
    p = tmp_path / "caps.json"
    p.write_text(json.dumps(doc) if not isinstance(doc, str) else doc)
    return str(p)

def test_cap002_score_only():
    v = LedgerValue(1.0, Provenance.LEDGER, Usage.SCORE)
    assert can_score(v) and not can_enter_param_grid(v)

def test_cap003_quota():
    v = LedgerValue(1.0, Provenance.LEDGER, Usage.QUOTA)
    assert can_score(v) and can_enter_param_grid(v)

def test_cap001_provisional():
    v = LedgerValue(1.0, Provenance.PROVISIONAL, Usage.QUOTA)
    assert not can_score(v) and not can_enter_param_grid(v)

def test_inv009_hash_mismatch_rejects_ledger_values():
    values = [
        LedgerValue(1.0, Provenance.LEDGER, Usage.QUOTA,
                    env_version="1.32.4", source_hash=SOURCE_HASH),
        LedgerValue(1.0, Provenance.LEDGER, Usage.QUOTA,
                    env_version=ENV_VERSION, source_hash="deadbeef"),
    ]
    for v in values:
        assert not can_score(v)
        assert not can_enter_param_grid(v)

def test_cap004_gated_unverified():
    v = LedgerValue(1.0, Provenance.GATED, Usage.QUOTA, cap_id="CAP_X")
    assert not can_enter_param_grid(v, CapabilityProfile())  # no verified cap -> reject


def test_profile_parses_capabilities():
    # CONS-001 regression: CapabilityProfile must read the nested "capabilities"
    # block. Otherwise is_consumable() returns False for every cap and the agent
    # silently stops buying seeds (the E1 false green).
    prof = CapabilityProfile(CAPS_PATH)
    assert prof.is_consumable(CAP_ID.BUY_USE_ORDER.value) is True
    assert prof.is_consumable(CAP_ID.HIRE_TIMING.value) is True
    assert prof.is_consumable("DOES_NOT_EXIST") is False


# --- CAP-005: version_specific hash match / mismatch ------------------------
# Every entry in the shipped caps.json is state=version_specific, so the whole
# capability set hangs off one hash comparison. This is the gate that was
# supposed to catch the 1.32.4 -> 1.32.6 drift and had no test at all.

def test_cap005_shipped_caps_are_pinned_to_the_code_constants():
    # THE drift gate. If the engine pin moves and caps.json is not re-derived,
    # every version_specific cap silently stops being consumable and the agent
    # quietly degrades instead of failing loudly.
    doc = _caps_doc()
    assert doc["env_version"] == ENV_VERSION, (
        f"caps.json pins {doc['env_version']!r} but capability.py pins "
        f"{ENV_VERSION!r} -- re-derive caps.json, do not edit the constant")
    assert doc["source_hash"] == SOURCE_HASH, (
        "caps.json source_hash is stale -- run tools/pin_env.py and re-derive")


def test_cap005_every_shipped_cap_is_consumable_under_a_matching_pin():
    prof = CapabilityProfile(CAPS_PATH)
    caps = _caps_doc()["capabilities"]
    assert caps, "caps.json has no capabilities"
    for cap_id in caps:
        assert prof.is_consumable(cap_id) is True, cap_id


@pytest.mark.parametrize("field, bad", [
    ("env_version", "1.32.4"),
    ("source_hash", "9741c0470a8db98a70644491d5121ae6295413343d1a08ef9fcee35e0b76f2c5"),
])
def test_cap005_a_mismatched_pin_revokes_every_version_specific_cap(tmp_path, field, bad):
    # A version_specific cap under a foreign pin is unresolved, not verified.
    # The mismatch values are the REAL previous pin, so this is the exact drift
    # that shipped: 1.32.4 caps read by 1.32.6 code.
    doc = _caps_doc()
    doc[field] = bad
    prof = CapabilityProfile(_write_caps(tmp_path, doc))
    assert all(prof.is_consumable(c) is False for c in doc["capabilities"])


def test_cap005_verified_survives_a_pin_mismatch(tmp_path):
    # Only version_specific is pin-bound. A truly verified cap must NOT be
    # revoked by a bump, otherwise every engine release would disarm the agent.
    doc = _caps_doc()
    doc["env_version"] = "0.0.0"
    doc["source_hash"] = "deadbeef"
    doc["capabilities"]["CAP_ALWAYS"] = {"state": "verified"}
    prof = CapabilityProfile(_write_caps(tmp_path, doc))
    assert prof.is_consumable("CAP_ALWAYS") is True
    assert prof.is_consumable(CAP_ID.BUY_USE_ORDER.value) is False


def test_cap005_per_entry_pin_overrides_the_file_pin(tmp_path):
    # is_consumable falls back to the file-level pin only when the entry omits
    # its own. An entry carrying a stale pin must still be revoked.
    doc = _caps_doc()
    doc["capabilities"]["CAP_STALE"] = {
        "state": "version_specific", "env_version": "1.32.4", "source_hash": SOURCE_HASH}
    prof = CapabilityProfile(_write_caps(tmp_path, doc))
    assert prof.is_consumable("CAP_STALE") is False
    assert prof.is_consumable(CAP_ID.BUY_USE_ORDER.value) is True


# --- CAP-006: schema corruption must fail closed ----------------------------

@pytest.mark.parametrize("doc", [
    "{ this is not json",                      # unparseable
    "[]",                                       # valid JSON, wrong root type
    '"a string"',                               # valid JSON, wrong root type
    json.dumps({"env_version": ENV_VERSION}),   # no capabilities block
    json.dumps({"capabilities": []}),           # capabilities is not a mapping
    json.dumps({"capabilities": {"CAP_X": "verified"}}),   # entry is not a mapping
])
def test_cap006_corrupt_caps_never_raise_and_grant_nothing(tmp_path, doc):
    # Fail CLOSED, not loud: raising here propagates through policy._compose to
    # agent(), which answers empty_action() on every turn of the episode -- 720
    # PASSes and a [3000, 3000] false green. Refusing every cap keeps the unit
    # layer alive while blocking gated spend.
    prof = CapabilityProfile(_write_caps(tmp_path, doc))
    assert prof.is_consumable(CAP_ID.BUY_USE_ORDER.value) is False
    assert prof.is_consumable("CAP_X") is False


def test_cap006_unknown_state_is_refused(tmp_path):
    doc = _caps_doc()
    doc["capabilities"]["CAP_WEIRD"] = {"state": "probably_fine"}
    prof = CapabilityProfile(_write_caps(tmp_path, doc))
    assert prof.is_consumable("CAP_WEIRD") is False


def test_cap006_missing_file_grants_nothing():
    prof = CapabilityProfile("/nonexistent/caps.json")
    assert prof.is_consumable(CAP_ID.BUY_USE_ORDER.value) is False
    assert prof.corrupt is False          # absent is not corrupt, just empty


def test_cap006_corruption_is_observable(tmp_path):
    assert CapabilityProfile(_write_caps(tmp_path, "{ nope")).corrupt is True
    assert CapabilityProfile(CAPS_PATH).corrupt is False


def test_cap006_a_corrupt_profile_still_produces_a_legal_turn(tmp_path):
    # The fallback has to be usable, not merely non-raising: with no consumable
    # cap the planner must still emit a well-formed (empty of gated buys) order
    # list rather than blowing up the turn.
    prof = CapabilityProfile(_write_caps(tmp_path, "{ nope"))
    plan = {"bootstrap_day0": True, "sell_products": [], "plant_caps": {"WHEAT": 16}}
    orders = build_market(_stub_state({"WHEAT": 0}, 3000), plan, _BUDGET, prof)
    assert all(o[0] not in ("BUY_SEED", "HIRE") for o in orders), orders
    assert all(isinstance(o, list) and o for o in orders), orders


def _stub_state(seeds, money, shed=None, inventories=None):
    """A real GameState, not a duck-type. The previous hand-rolled stub only
    implemented seeds/money/shed and silently went stale whenever the planner
    started reading another accessor (it broke on unit_positions()); building the
    observation is barely longer and cannot drift."""
    obs = {
        "player": 0, "day": 0, "hour": 0, "step": 0,
        "farms": [{"money": money, "tiles": [[None] * 10 for _ in range(10)],
                   "unlocked_quadrants": ["NW"], "farmer": [4, 4], "hands": []}],
        "private": {"shed": dict(shed or {}), "seeds": dict(seeds),
                    "inventories": [dict(i) for i in (inventories or [{}])]},
        "market": {}, "town": {},
    }
    return GameState(obs)


def test_seed_allocator_consumes_the_plan_priority_after_the_wheat_floor():
    # The expansion plan can only diversify if scarce seed cash buys the same
    # crops that the scheduler intends to plant. Existing WHEAT seeds satisfy
    # the mandatory cash-engine floor, leaving exactly 100 for one strawberry.
    state = _stub_state({"WHEAT": 25}, 3000)
    alloc = _allocate_seeds(
        state,
        {"WHEAT": 25, "MELON": 10, "STRAWBERRY": 10},
        free_tiles=10,
        budget=600,
        priority=["STRAWBERRY", "MELON", "WHEAT"],
    )
    assert alloc == {"STRAWBERRY": 1}


def test_market_planner_respects_profile():
    # CONS-002 regression: when the seed-buy cap is not consumable, build() must
    # emit no BUY_SEED orders. A dead gate would emit them anyway.
    plan = {"bootstrap_day0": True, "sell_products": []}

    class _BlockedProfile:
        def is_consumable(self, cap_id):
            return False

    orders = build_market(_stub_state({"WHEAT": 0, "CARROT": 0}, 3000),
                          plan, {"cash_reserve": 0.0}, _BlockedProfile())
    assert all(o[0] != "BUY_SEED" for o in orders)


@pytest.mark.parametrize("blocked_cap, forbidden_order, animal", [
    (CAP_ID.BUY_PRODUCT.value, "BUY_PRODUCT", "GOOSE"),
    (CAP_ID.BUY_ANIMAL.value, "BUY_ANIMAL", None),
])
def test_market_planner_gates_product_and_animal_spend(
        blocked_cap, forbidden_order, animal):
    class _SelectiveProfile:
        def is_consumable(self, cap_id):
            return cap_id != blocked_cap

    state = _stub_state({}, 5000, shed={"WHEAT": 0})
    state.farm["tiles"][0][0] = {"kind": "COOP"}
    if animal:
        state.farm["tiles"][0][0]["animal"] = animal
    plan = {
        "bootstrap_day0": False, "sell_products": [], "enable_animals": True,
        "animal_species": "GOOSE", "animal_target": 1, "plant_caps": {},
    }
    orders = build_market(state, plan, _BUDGET, _SelectiveProfile())
    assert all(order[0] != forbidden_order for order in orders), orders


def test_market_planner_does_not_spend_unconfirmed_sale_cash():
    state = _stub_state({"WHEAT": 1}, 1000, shed={"FERTILIZER": 1})
    state.hour = 2
    plan = {"bootstrap_day0": False, "sell_products": ["FERTILIZER"],
            "plant_caps": {}, "buy_land_target": 0, "buy_land": 0}
    orders = build_market(state, plan, {"cash_reserve": 0.0, "shed_buffer": 0}, None)
    assert orders == [["SELL", "FERTILIZER", 1]]


# --- INV-004: the shed inequality must reach the EMITTED orders -------------
# check_shed_inequality() was ledger-only until now: it was unit-tested in
# t2_ledger but nothing consumed it, so a violation could not actually be
# prevented. These tests pin the wiring, not the formula.

_ANIMAL_PLAN = {
    "bootstrap_day0": False,
    "sell_products": [],
    "enable_animals": True,
    "animal_species": "GOOSE",
    "plant_caps": {},
}
_BUDGET = {"cash_reserve": 0.0, "shed_buffer": 10, "shed_warn_threshold": 90}


def _with_coop(state):
    """Put an empty COOP on the board so the BUY_ANIMAL branch is reachable."""
    state.farm["tiles"][0][0] = {"kind": "COOP"}
    return state


def test_inv004_sells_excess_wheat_before_buying_animal_at_shed_limit():
    # A preceding excess-WHEAT sale may create safe headroom for the animal.
    shed = {"WHEAT": SHED_CAPACITY - _BUDGET["shed_buffer"]}
    state = _with_coop(_stub_state({}, 5000, shed=shed))
    orders = build_market(state, _ANIMAL_PLAN, _BUDGET, None)
    assert ["SELL", "WHEAT", 90] in orders
    assert ["BUY_ANIMAL", "GOOSE", 1] in orders
    assert orders.index(["SELL", "WHEAT", 90]) < orders.index(["BUY_ANIMAL", "GOOSE", 1])


def test_inv004_allows_buy_animal_when_headroom_exists():
    state = _with_coop(_stub_state({}, 5000, shed={"WHEAT": 5}))
    orders = build_market(state, _ANIMAL_PLAN, _BUDGET, None)
    assert ["BUY_ANIMAL", "GOOSE", 1] in orders, orders


def test_buy_animal_uses_cash_after_same_turn_hire_prefix():
    state = _with_coop(_stub_state({}, 380, shed={"WHEAT": 0}))
    state.hour = 1
    state.farm["hires_today"] = 5
    plan = dict(
        _ANIMAL_PLAN,
        hire_count=10,
    )
    orders = build_market(state, plan, _BUDGET, None)
    assert orders.count(["HIRE"]) == 5
    assert all(order[0] != "BUY_ANIMAL" for order in orders), orders


def test_shop_conditioned_herd_buys_the_largest_species_deficit():
    state = _stub_state({}, 5000, shed={"WHEAT": 20})
    state.farm["tiles"][0][0] = {"kind": "PASTURE"}
    state.farm["tiles"][0][1] = {"kind": "PASTURE", "animal": "COW"}
    plan = dict(_ANIMAL_PLAN, animal_species="COW", animal_target=6,
                animal_targets={"COW": 2, "SHEEP": 4})
    orders = build_market(state, plan, _BUDGET, None)
    assert ["BUY_ANIMAL", "SHEEP", 1] in orders, orders


def test_inv004_counts_backpack_inbound_and_sells_before_buying():
    # The shed alone looks fine, but end-of-day _drop_inventories_to_shed will
    # push these backpacks in and overflow gets silently DISCARDED. A shed-only
    # check would wave the buy through; the invariant must not.
    shed = {"WHEAT": 40}
    packs = [{"CARROT": 30}, {"TOMATO": 20}]     # 40 + 50 = 90 = cap - buffer
    state = _with_coop(_stub_state({}, 5000, shed=shed, inventories=packs))
    orders = build_market(state, _ANIMAL_PLAN, _BUDGET, None)
    assert ["SELL", "WHEAT", 40] in orders
    assert ["BUY_ANIMAL", "GOOSE", 1] in orders


def test_inv004_credits_sells_that_precede_the_buy():
    # _process_market walks the queue by index, so the SELL emitted first frees
    # room before the BUY is quoted. A naive point check against the current
    # shed would reject this buy; the sequential projection must accept it.
    # (Not WHEAT: with animals on it is stripped from sell_products as feed.)
    shed = {"TOMATO": SHED_CAPACITY - _BUDGET["shed_buffer"]}
    plan = dict(_ANIMAL_PLAN, sell_products=["TOMATO"])
    state = _with_coop(_stub_state({}, 5000, shed=shed))
    orders = build_market(state, plan, _BUDGET, None)
    ops = [o[0] for o in orders]
    assert "BUY_ANIMAL" in ops, orders
    assert ops.index("SELL") < ops.index("BUY_ANIMAL"), orders


def test_inv004_proactive_flush_is_live_outside_the_animal_branch():
    # Regression: the flush used to be nested under `enable_animals`, which is
    # False in params/budget.json -- i.e. it never ran. With animals off and the
    # shed over the warn threshold it must still liquidate.
    shed = {"TOMATO": 95}
    plan = {"bootstrap_day0": False, "sell_products": [], "plant_caps": {}}
    orders = build_market(_stub_state({}, 100, shed=shed), plan, _BUDGET, None)
    assert ["SELL", "TOMATO", 95] in orders, orders


@pytest.mark.parametrize("quantity", [90, 99, 100])
def test_sch006_warn_flush_covers_shed_90_99_100_boundaries(quantity):
    plan = {"bootstrap_day0": False, "sell_products": [], "plant_caps": {}}
    orders = build_market(
        _stub_state({}, 100, shed={"TOMATO": quantity}), plan, _BUDGET, None
    )
    assert ["SELL", "TOMATO", quantity] in orders, orders


def test_sch006_backpack_inbound_counts_toward_the_warn_flush():
    # End-of-day backpacks are about to enter the shed. A shed-only threshold
    # check would miss 89+1 and then risk discard in _drop_inventories_to_shed.
    plan = {"bootstrap_day0": False, "sell_products": [], "plant_caps": {}}
    state = _stub_state(
        {}, 100, shed={"TOMATO": 89}, inventories=[{"CARROT": 1}]
    )
    orders = build_market(state, plan, _BUDGET, None)
    assert ["SELL", "TOMATO", 89] in orders, orders


def test_inv004_flush_does_not_duplicate_an_existing_sell():
    shed = {"TOMATO": 95}
    plan = {"bootstrap_day0": False, "sell_products": ["TOMATO"], "plant_caps": {}}
    orders = build_market(_stub_state({}, 100, shed=shed), plan, _BUDGET, None)
    assert [o for o in orders if o[0] == "SELL"] == [["SELL", "TOMATO", 95]], orders


def test_inv004_flush_never_liquidates_the_feed_reserve():
    # Keep three days of goose feed while turning the excess into cash/headroom.
    state = _stub_state({}, 100, shed={"WHEAT": 95})
    state.farm["tiles"][0][0] = {"kind": "COOP", "animal": "GOOSE"}
    orders = build_market(state, _ANIMAL_PLAN, _BUDGET, None)
    assert ["SELL", "WHEAT", 92] in orders


def test_mixed_pasture_animals_reserve_feed_but_sell_excess_wheat():
    state = _stub_state({}, 100, shed={"WHEAT": 20})
    for x, animal in enumerate(("COW", "SHEEP", "SHEEP", "SHEEP", "SHEEP")):
        state.farm["tiles"][0][x] = {
            "kind": "PASTURE", "animal": animal, "fed_today": False,
        }
    plan = dict(_ANIMAL_PLAN, animal_species="COW", animal_mix={"COW": 1, "SHEEP": 4},
                sell_products=["WHEAT"])
    state.hour = 2
    orders = build_market(state, plan, _BUDGET, None)
    assert ["SELL", "WHEAT", 5] in orders
