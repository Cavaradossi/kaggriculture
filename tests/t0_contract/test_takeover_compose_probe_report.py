"""The seam probe's report must be written by the tool, not captured from stdout.

`kaggle_environments` prints its `open_spiel_env`/`pyspiel` warning on **stdout**, so
`takeover_compose.py probe > evidence.json` produces a file that begins with a warning line
and cannot be parsed as JSON. Three evidence files in `late_window_actor_20260929` were
captured that way.
"""

import json

from tools import takeover_compose


def test_the_probe_report_writer_is_the_documented_path_for_evidence(tmp_path, capsys):
    results = [{"payload": "a" * 12, "seed": 9700, "cash": [10, 20], "chassis_turns": 480}]
    out = tmp_path / "seam_probe.json"

    takeover_compose.write_probe_report(results, out)

    captured = capsys.readouterr()
    assert json.loads(out.read_text(encoding="utf-8")) == results
    assert not captured.out.lstrip().startswith("["), \
        "the JSON document must land in the file, not on stdout"
