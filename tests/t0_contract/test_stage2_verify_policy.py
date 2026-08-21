from tools import stage2_verify


class ResettableOpponent:
    def __init__(self):
        self.reset_count = 0
        self.call_count = 0

    def reset(self):
        self.reset_count += 1


def test_stage2_file_opponent_resets_before_each_game(monkeypatch):
    opponent = ResettableOpponent()
    seen = []

    def fake_run_game(opp, seed, candidate_first, candidate):
        del candidate
        opp.call_count += 1
        seen.append((seed, candidate_first, opp.reset_count, opp.call_count))
        return 100 + opp.call_count, 90, "DONE"

    monkeypatch.setattr(stage2_verify, "run_game", fake_run_game)
    monkeypatch.setattr(stage2_verify, "imported_candidate", object())

    stage2_verify.run_gate_for(
        "file",
        [("fake", opponent, None)],
        [7, 8],
        combo=None,
    )

    assert seen == [
        (7, True, 1, 1),
        (7, False, 2, 2),
        (8, True, 3, 3),
        (8, False, 4, 4),
    ]


def test_stage2_close_opponents_closes_resettable_file_agents():
    class Closable:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    closable = Closable()
    plain = object()

    stage2_verify._close_opponents([
        ("closable", closable, None),
        ("plain", plain, None),
    ])

    assert closable.closed
