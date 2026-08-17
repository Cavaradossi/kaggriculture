"""CHAMP-P1: micro teacher vs pinned engine helpers."""
from kaggle_environments.envs.kaggriculture import kaggriculture as kg

from tools import micro_teacher as mt


def test_hire_fib_matches_engine():
    assert mt.hire_cost(0) == kg._hire_cost(0, kg.FARM_HAND_COST_MULT)
    assert mt.hire_cost(1) == kg._hire_cost(1, kg.FARM_HAND_COST_MULT)
    assert mt.hire_cost(2) == 2
    assert mt.hire_cost(3) == 3
    farm, private = mt.new_scene(100)
    mt.apply_hires(farm, private, 4)
    # 1+1+2+3 = 7
    assert farm["money"] == 93
    assert farm["hires_today"] == 4
    naive_left = 100 - 4
    assert naive_left != farm["money"]


def test_plant_day_must_water_or_weed():
    farm_t, priv_t = mt.new_scene()
    farm_n, priv_n = mt.new_scene()
    fx, fy = farm_t["farmer"]
    priv_t["seeds"]["WHEAT"] = 1
    priv_n["seeds"]["WHEAT"] = 1
    mt.apply_unit(farm_t, priv_t, ["PLANT", "WHEAT"], day=0)
    mt.apply_unit(farm_n, priv_n, ["PLANT", "WHEAT"], day=0)
    mt.teacher_water_plant_day(farm_t, priv_t, 0)
    mt.naive_skip_water(farm_n, priv_n, 0)
    mt.end_plant_day(farm_t, 0)
    mt.end_plant_day(farm_n, 0)
    assert farm_t["tiles"][fy][fx]["kind"] == "PLANT"
    assert farm_n["tiles"][fy][fx]["kind"] == "WEED"
    report = mt.dominate_report(1, 0, extra={"kept_plant": True})
    assert report["dominates"]


def test_sell_only_from_shed():
    farm, private = mt.new_scene(0)
    private["inventories"][0]["WHEAT"] = 5
    private["shed"]["WHEAT"] = 2
    sold_teacher = mt.teacher_sell_shed_only(farm, private, "WHEAT", 9, price=25)
    assert sold_teacher == 2
    assert farm["money"] == 50
    farm2, private2 = mt.new_scene(0)
    private2["inventories"][0]["WHEAT"] = 5
    sold_naive = mt.naive_sell_from_hand(farm2, private2, "WHEAT", 5, price=25)
    assert sold_naive == 0
    assert farm2["money"] == 0
    assert mt.dominate_report(farm["money"], farm2["money"])["dominates"]


def test_two_unfed_days_animal_escapes():
    farm, private = mt.new_scene()
    fx, fy = farm["farmer"]
    farm["tiles"][fy][fx] = kg._new_animal("COW", 0)
    private["inventories"][0]["WHEAT"] = 1
    mt.teacher_feed(farm, private, 0)
    mt.end_animal_day(farm, 0)
    assert "animal" in farm["tiles"][fy][fx]
    farm_n, priv_n = mt.new_scene()
    farm_n["tiles"][fy][fx] = kg._new_animal("COW", 0)
    mt.naive_skip_feed(farm_n, priv_n, 0)
    mt.end_animal_day(farm_n, 0)
    mt.naive_skip_feed(farm_n, priv_n, 1)
    mt.end_animal_day(farm_n, 1)
    assert farm_n["tiles"][fy][fx].get("kind") == "PASTURE"
    assert "animal" not in farm_n["tiles"][fy][fx]


def test_option_scores_use_margin_not_own_cash():
    snap = {"cash": 5000, "paid_land": 0, "shed_used": 0, "crew": 2, "day": 10}
    # Expanding spends 1000; if opponent is 4500, maintain margin is +500,
    # expand is 5000-1000-4500= -500.
    out = mt.option_scores(snap, opp_cash_hat=4500)
    assert out["winner"] == "maintain"
    snap["shed_used"] = 40
    out2 = mt.option_scores(snap, opp_cash_hat=4500)
    assert out2["winner"] == "liquidate"
