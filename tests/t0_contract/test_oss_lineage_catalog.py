from pathlib import Path

from tools.audit_open_source import assert_external_evidence
import json

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = ROOT / "replay_catalog" / "references" / "oss-families.json"
CENSUS = ROOT / "replay_catalog" / "references" / "top-tape-census-2026-09-08.json"
CAPTURES = ROOT / "replay_catalog" / "references" / "oss-captures-2026-09-14.json"
V5_CAPTURES = ROOT / "replay_catalog" / "references" / "oss-captures-2026-09-14-v5.json"
PROBE = ROOT / "replay_catalog" / "references" / "oss-ingest-probe-2026-09-14.json"


def _load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_oss_families_has_required_provenance_and_shopforge_members():
    doc = assert_external_evidence(_load(FAMILIES), FAMILIES)
    assert doc["kind"] == "oss_family_fingerprint"
    shopforge = next(f for f in doc["families"] if f["family_id"] == "tape-shopforge-yarn144-egg648")
    assert shopforge["land2"] == {"day": 6, "hour": 6, "step": 150}
    overlays = {m["source"]: m["overlay"] for m in shopforge["members"]}
    assert overlays["flexonafft/kaggriculture-farm-signal-engine"] == "none"
    assert overlays["aurax7/kaggriculture-reactive-router"] == "repair"
    assert len(shopforge["tape_sha256"]) == 4


def test_oss_families_has_shoprouter_13_distinct_from_shopforge():
    doc = assert_external_evidence(_load(FAMILIES), FAMILIES)
    shop13 = next(
        f for f in doc["families"] if f["family_id"] == "tape-shoprouter-first2shops144-plan648-13"
    )
    shopforge = next(f for f in doc["families"] if f["family_id"] == "tape-shopforge-yarn144-egg648")
    assert shop13["n_tapes"] == 13
    assert len(shop13["tape_sha256"]) == 13
    assert shop13["switches"][0] == {"step": 144, "feature": "first_two_shops"}
    assert shop13["switches"][1] == {"step": 648, "feature": "terminal_plan_2"}
    assert shop13["land2"] == {"day": 6, "hour": 6, "step": 150}
    members = {m["source"]: m["overlay"] for m in shop13["members"]}
    assert shop13["named_shop_pairs"] == 15
    assert shop13["unnamed_pairs_share_plan"] == 0
    assert members["yhay81/shop-router-0909"] == "repair"
    assert members["guruprasaathas111/kaggriculture-structured-economic-policy-v2"] == "economic"
    assert members["reyhanksatria/kaggriculture-dynamic-route-agent"] == "repair"
    assert members["tetsutani/market-smart-farming-kaggriculture"] == "terminal_search"
    assert members["dmitriigluzdov/kaggriculture-two-coins-one-sheep-lb-2650"] == "repair"
    assert members["crystalbaby/market-smart-farming-kaggriculture"] == "clone"
    assert members["prvsiyan/kaggriculture-frontier-the-soil-remembers-rain"] == "livestock"
    assert members["ahmedberatozer/kaggriculture-v41-review-candidate"] == "repair"
    assert members["aurax7/kaggriculture-shop-router-reactive-v4"] == "repair"
    assert members["aurax7/kaggriculture-shop-router-reactive-v5"] == "repair"
    assert members["guruprasaathas111/kaggriculture-master-engine-v53e01d74d8f"] == "clone"
    assert shopforge["n_tapes"] == 4
    shared = "291af96e4f62a5dee66bab2d74b6f2fbeebc918faf77cc36ec7bf9e59e42b919"
    assert shared in shop13["tape_sha256"]
    assert shared in shopforge["tape_sha256"]
    assert shop13["tape_sha256"] != shopforge["tape_sha256"]
    ids = [f["family_id"] for f in doc["families"]]
    assert ids.count("tape-shopforge-yarn144-egg648") == 1
    assert ids.count("tape-shoprouter-first2shops144-plan648-13") == 1
    shop0913 = next(
        f for f in doc["families"]
        if f["family_id"] == "tape-shoprouter-0913-first2shops144-plan648-29"
    )
    assert shop0913["n_tapes"] == 29
    assert shop0913["n_routes"] == 64
    assert len(shop0913["tape_sha256"]) == 29
    assert shop0913["switches"][0] == {"step": 144, "feature": "first_two_shops_64worlds"}
    assert shop0913["switches"][1] == {"step": 648, "feature": "terminal_plan_1"}
    assert set(shop0913["tape_sha256"]).isdisjoint(set(shop13["tape_sha256"]))
    members_0913 = {m["source"]: m["overlay"] for m in shop0913["members"]}
    assert members_0913["yhay81/shop-router-0913"] == "none"


def test_top_tape_census_keys_rows_by_submission_not_as_current_board():
    doc = assert_external_evidence(_load(CENSUS), CENSUS)
    assert doc["kind"] == "public_tape_census"
    assert doc["captured_at"].startswith("2026-09-08T23:14:26")
    assert doc["n_rows"] == 100
    assert len(doc["rows"]) == 100
    spataro = next(r for r in doc["rows"] if r["submission_id"] == 56089825)
    assert spataro["family_id"] == "not_walk_tape"
    assert spataro["rank_score_role"] == "magnitude_only_not_current_board"
    assert all(r.get("submission_id") for r in doc["rows"])


def test_oss_20260914_captures_and_probe_carry_provenance():
    captures = assert_external_evidence(_load(CAPTURES), CAPTURES)
    probe = assert_external_evidence(_load(PROBE), PROBE)
    assert captures["kind"] == "oss_notebook_capture_index"
    assert probe["kind"] == "oss_ingest_identity_probe"
    ids = {row["kernel_id"] for row in captures["captures"]}
    assert "ahmedberatozer/kaggriculture-v41-review-candidate" in ids
    assert "yhay81/shop-router-0913" in ids
    v41 = next(
        row for row in captures["captures"]
        if row["kernel_id"] == "ahmedberatozer/kaggriculture-v41-review-candidate"
    )
    assert v41["family_id"] == "tape-shoprouter-first2shops144-plan648-13"
    assert probe["vs_pass_seed0"]["ahmed_v41"]["status"] == "DONE"
    assert all(game["winner"] == "v41" for game in probe["h2h_seed0_both_seats"] if "v41" in (game["a"], game["b"]) and game["a"] == "v41")


def test_oss_20260914_v5_capture_carries_provenance_and_identity_probe():
    captures = assert_external_evidence(_load(V5_CAPTURES), V5_CAPTURES)
    assert captures["kind"] == "oss_notebook_capture_index"
    row = captures["captures"][0]
    assert row["kernel_id"] == "aurax7/kaggriculture-shop-router-reactive-v5"
    assert row["notebook_sha256"] == "95766a037a346c3905d417f26c927636e53e007666903c461e0fd2675332ece1"
    assert row["decoded_main_sha256"] == "7c821bdf746ce1c0bb6c8c5f4af82b53232251e2e4edd51d36f265eab861e3ea"
    assert row["identity_probe"]["status"] == "DONE"
    assert row["identity_probe"]["reward"] == 204781.0
    assert row["family_id"] == "tape-shoprouter-first2shops144-plan648-13"
    assert row["lineage_status"] == "DEDUP_CONFIRMED_BY_OSS_FAMILIES"
