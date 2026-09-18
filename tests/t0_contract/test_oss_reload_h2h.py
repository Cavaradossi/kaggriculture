from tools import oss_reload_h2h as h2h


def test_summarize_seed_clusters_and_verdict_inputs():
    rows = [
        {"seed": 1, "margin": 10, "status": ["DONE", "DONE"]},
        {"seed": 1, "margin": -5, "status": ["DONE", "DONE"]},
        {"seed": 2, "margin": 3, "status": ["DONE", "DONE"]},
        {"seed": 2, "margin": 4, "status": ["DONE", "DONE"]},
        {"seed": 3, "margin": -1, "status": ["DONE", "DONE"]},
        {"seed": 3, "margin": -2, "status": ["DONE", "DONE"]},
    ]

    summary = h2h.summarize(rows)

    assert summary["n"] == 3
    assert summary["wins"] == 2
    assert summary["draws"] == 0
    assert summary["losses"] == 1
    assert summary["game_wins"] == 3
    assert summary["game_losses"] == 3
    assert summary["crashes"] == 0


def test_summarize_counts_non_done_as_crash():
    rows = [
        {"seed": 1, "margin": 0, "status": ["DONE", "DONE"]},
        {"seed": 1, "margin": 0, "status": ["ERROR", "DONE"]},
    ]

    summary = h2h.summarize(rows)

    assert summary["draws"] == 1
    assert summary["crashes"] == 1
