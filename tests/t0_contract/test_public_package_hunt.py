from tools.public_package_hunt import FROZEN_SLUGS, MAX_NEW, select_new_slugs


def test_hunt_skips_frozen_fourteen():
    listed = [{"slug": slug} for slug in sorted(FROZEN_SLUGS)]
    listed.append({"slug": "example/new-kernel"})
    chosen, skipped = select_new_slugs(listed, limit=MAX_NEW)
    assert "example/new-kernel" in {row["slug"] for row in chosen}
    assert set(skipped) == FROZEN_SLUGS
    assert all(row["slug"] not in FROZEN_SLUGS for row in chosen)


def test_hunt_caps_at_ten():
    listed = [{"slug": "author/kernel-%02d" % i} for i in range(15)]
    chosen, skipped = select_new_slugs(listed, limit=MAX_NEW)
    assert skipped == []
    assert len(chosen) == 10
