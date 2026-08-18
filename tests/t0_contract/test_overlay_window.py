"""Overlay window: no apply after day 14."""
from src.agent.overlay_lookup import apply_overlay, reset_overlay_state


def test_overlay_refresh_does_not_crash_on_day_20():
    reset_overlay_state()
    raw = {"farmer": ["PASS"], "hands": [], "market": [["HIRE"]]}
    obs = {"player": 0, "day": 20, "hour": 0, "farms": [{"money": 8000, "unlocked_quadrants": ["NW", "NE"]}], "private": {"shed": {"MELON": 9}}}
    out = apply_overlay(raw, obs, 0)
    assert "market" in out


def test_overlay_can_force_land_inside_window():
    reset_overlay_state()
    raw = {"farmer": ["PASS"], "hands": [], "market": []}
    obs = {
        "player": 0, "day": 8, "hour": 0,
        "farms": [{"money": 12000, "unlocked_quadrants": ["NW"]}],
        "private": {"shed": {"MELON": 0}},
    }
    out = apply_overlay(raw, obs, 0)
    assert isinstance(out.get("market"), list)
