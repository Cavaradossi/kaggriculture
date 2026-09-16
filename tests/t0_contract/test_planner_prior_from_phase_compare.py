import json

from tools.planner_prior_from_phase_compare import build_prior


def _row(group, role, reward, margin, prod_sell, liq_sell, cash18, tomato):
    return {
        "group": group,
        "role": role,
        "reward": reward,
        "margin": margin,
        "land_unlocks": [{"day": 9, "quadrants": 3}],
        "day_end": {"18": {"money": cash18}},
        "phase_counts": {
            "production": {"verb:SELL": prod_sell, "sell:TOMATO": tomato},
            "liquidation": {"verb:SELL": liq_sell},
        },
        "peak_crops": {"TOMATO": tomato},
        "peak_animals": {"COW": 1},
    }


def test_prior_keeps_descriptive_warning_and_quality():
    phase_report = {
        "source": "phase",
        "rows": [
            _row("top_loss", "loss_winner_seat", 20, 5, 12, 2, 100, 3),
            _row("top_loss", "top_loss_seat", 15, -5, 7, 2, 80, 1),
        ],
    }
    catalog = {
        "captured_at": "2026-09-16T00:00:00+00:00",
        "selection_policy": {"losses_per_team": 2, "scan_limit": 30},
        "leaderboard": [{
            "rank": 1,
            "team_id": 10,
            "scanned_public": 4,
            "candidate_losses_in_scan": 3,
            "n_losses": 1,
            "skipped_close_losses": 1,
            "skipped_action_similar_losses": 0,
            "losses": [{"loss_margin": 5000, "seat_action_match_rate": 0.1}],
        }],
    }

    prior = build_prior(phase_report, top_loss_catalog=catalog)

    assert "not counterfactual value" in prior["warning"]
    assert prior["sample_quality"]["n_losses"] == 1
    assert prior["sample_quality"]["teams"][0]["candidate_losses_in_scan"] == 3


def test_prior_computes_winner_minus_loser_contrast():
    phase_report = {
        "source": "phase",
        "rows": [
            _row("top_loss", "loss_winner_seat", 20, 5, 12, 2, 100, 3),
            _row("top_loss", "top_loss_seat", 15, -5, 7, 4, 80, 1),
        ],
    }

    prior = build_prior(phase_report)
    contrast = prior["contrasts"]["top_loss_winner_minus_loser"]

    assert contrast["production_sell_commands_mean"] == 5
    assert contrast["liquidation_sell_commands_mean"] == -2
    assert contrast["day_end_cash_mean"]["18"] == 20
    assert contrast["production_sell_units_mean"]["TOMATO"] == 2
    assert contrast["peak_animals_mean"]["COW"] == 0
    json.dumps(prior, sort_keys=True)
