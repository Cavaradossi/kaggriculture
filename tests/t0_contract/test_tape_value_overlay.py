"""Contract tests for the step-143 selector overlay.

The claim under test is narrow and absolute: the overlay changes exactly one decision, changes
nothing else, and when its guard does not fire it is the parent. These tests cover the text, the
module, and the fallback unit; the byte-for-byte action-stream proof runs in the engine through
``tools/tape_value_overlay.py --stage verify``, because no hand-written fixture can show that a
season-long tape is untouched.
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "tape_value_overlay", ROOT / "tools" / "tape_value_overlay.py")
overlay = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(overlay)

KEYS = ["day", "hour", "own_money", "own_empty", "own_weeds", "opp_money", "opp_weeds",
        "price_WHEAT", "price_MELON", "shop_total"]
ARMS = ["base"] + ["plan%d" % index for index in range(13)]


@pytest.fixture(scope="module")
def model():
    return overlay.synthetic_model(ARMS, KEYS)


@pytest.fixture(scope="module")
def packages(tmp_path_factory, model):
    root = tmp_path_factory.mktemp("overlay")
    built = {}
    for name, margin in (("guard_off", overlay.GUARD_OFF_MARGIN),
                         ("always_fire", overlay.ALWAYS_FIRE_MARGIN)):
        folder = root / name
        built[name] = (overlay.build_package(folder, model, margin, name), folder)
    return built


def synthetic_observation(money=5000.0, shops=3):
    """The smallest observation the extractor reads without raising; every field is optional."""
    farm = {"money": money, "hands": [], "unlocked_quadrants": [],
            "tiles": [[{"kind": "EMPTY"}, {"kind": "WEED"}, {"kind": "WHEAT"}]]}
    return {"step": 143, "day": 5, "hour": 14, "player": 0,
            "farms": [farm, dict(farm, money=money - 400.0)],
            "market": {"prices": {"WHEAT": 12.0, "MELON": 3.0}, "inventory": {"WHEAT": 90}},
            "town": {"unlocked_shops": ["BAKERY", "YARN_STORE"] * shops}}


def test_the_generated_block_namespaces_everything_it_adds(model):
    added = overlay._module_level_names(overlay.generated_block(model, 0.0))
    assert {"_tape_extract", "_tape_decide", "_tape_INIT", "_tape_MARGIN",
            "_tape_DEFAULT_ARM"} <= added
    assert not added & overlay._module_level_names(overlay.ENTRY.read_text(encoding="utf-8")), \
        "the overlay would shadow a name the shipped entry already uses"


def test_the_renamed_extractor_agrees_with_the_capture_library(model):
    namespace = {}
    exec(compile(overlay.generated_block(model, 0.0), "overlay_block", "exec"), namespace)
    observation = synthetic_observation()
    assert namespace["_tape_extract"](observation, 143) == overlay.extract(observation, 143)


def test_the_parent_text_survives_the_patch_unchanged_elsewhere(packages, model):
    source = overlay.ENTRY.read_text(encoding="utf-8")
    _, folder = packages["guard_off"]
    patched = (folder / "main.py").read_text(encoding="utf-8")
    head = source.split(overlay.ROUTING_BLOCK)[0]
    assert patched.startswith(head + overlay.OVERRIDE_BLOCK)
    block = overlay.generated_block(model, overlay.GUARD_OFF_MARGIN)
    stripped = patched.replace(overlay.OVERRIDE_BLOCK, overlay.ROUTING_BLOCK, 1)
    assert stripped.endswith(block)
    assert stripped[:-len(block)] == source, "something outside the registered change was edited"


def test_a_candidate_folder_is_the_shipped_file_shape_and_carries_the_parents_tapes(packages):
    for manifest, folder in packages.values():
        assert manifest["files"] == ["LICENSE.txt", "actions.json", "main.py"]
        assert manifest["tapes_sha256_candidate"] == overlay.digest(overlay.TAPES)
        assert sorted(p.name for p in folder.iterdir()) == \
            ["LICENSE.txt", "actions.json", "main.py", "overlay_manifest.json"]


def test_the_manifest_names_exactly_the_added_bindings(packages, model):
    manifest, _ = packages["always_fire"]
    added = overlay._module_level_names(overlay.generated_block(model, overlay.ALWAYS_FIRE_MARGIN))
    assert {"selected_plan", "FORCED_CONTINUATION_COUNT", "TABLE_FIELDS"} <= added
    assert manifest["added_module_names"] == sorted(added)
    assert manifest["tape_library_count"] == 13
    assert manifest["model_keys"] == len(KEYS)
    assert manifest["entry_source_sha256"] == overlay.digest(overlay.ENTRY)
    assert manifest["feature_library_sha256"] == overlay.digest(overlay.FEATURE_LIBRARY)


def test_guard_off_answers_nothing_and_forced_fire_answers_the_top_arm(packages):
    _, quiet_folder = packages["guard_off"]
    _, loud_folder = packages["always_fire"]
    quiet = overlay.load_entry(quiet_folder, "quiet")
    loud = overlay.load_entry(loud_folder, "loud")
    observation = synthetic_observation()
    assert quiet.selected_plan(observation, 143) is None
    assert quiet._tape_decide(quiet._tape_extract(observation, 143)) == "base"
    assert loud.selected_plan(observation, 143) == 12
    assert loud._tape_decide(loud._tape_extract(observation, 143)) == "plan12"


def test_a_missing_price_silences_the_table_even_when_it_would_fire(packages):
    _, loud_folder = packages["always_fire"]
    loud = overlay.load_entry(loud_folder, "loud")
    broken = synthetic_observation()
    broken["market"]["prices"]["WHEAT"] = None
    assert loud.selected_plan(broken, 143) is None
    assert loud.selected_plan(synthetic_observation(), 143) == 12, "the guard must not be always-on"


def test_an_unanswerable_observation_falls_back_to_the_parents_routing(packages):
    _, loud_folder = packages["always_fire"]
    loud = overlay.load_entry(loud_folder, "loud")
    for broken in (None, {}, {"farms": "not-a-list"}, {"player": 5, "farms": [], "town": {},
                                                     "market": {}, "step": 143}):
        assert loud.selected_plan(broken, 143) is None


def test_a_plan_index_outside_the_tape_library_is_refused(packages, monkeypatch):
    _, loud_folder = packages["always_fire"]
    loud = overlay.load_entry(loud_folder, "loud")
    observation = synthetic_observation()
    for answer in ("plan99", "plan-1", "nonsense", "plan", "base"):
        monkeypatch.setattr(loud, "_tape_decide", lambda features, answer=answer: answer)
        assert loud.selected_plan(observation, 143) is None, "%s leaked through" % answer
    monkeypatch.setattr(loud, "_tape_decide", lambda features: "plan0")
    assert loud.selected_plan(observation, 143) == 0


def test_a_table_that_ranks_only_some_continuations_can_still_answer_a_high_index(tmp_path):
    """The bound is the tape library, not the number of arms the table happens to rank."""
    partial = overlay.synthetic_model(["base", "plan9", "plan12"], KEYS)
    manifest = overlay.build_package(tmp_path / "partial", partial, overlay.ALWAYS_FIRE_MARGIN, "partial")
    entry = overlay.load_entry(tmp_path / "partial", "partial")
    assert manifest["model_arms"] == ["base", "plan12", "plan9"]
    assert entry.selected_plan(synthetic_observation(), 143) == 12


def test_the_report_says_where_its_own_seeds_came_from():
    assert overlay.band_class([960050, 960051]) == "the label band this card is already spending"
    assert overlay.band_class([960145]) == "the band this card's preregistration promises never to read"
    assert "fresh gate 2 band" in overlay.band_class([960210])
    assert overlay.band_class([960050, 960210]) == \
        "the label band this card is already spending, the fresh gate 2 band"
    assert overlay.band_class([7]) == "seeds outside every registered band"
