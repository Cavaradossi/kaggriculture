"""The recorded citation must be the command that actually ran.

AGENTS.md rule 1 makes `source` the exact command. These two tests are the difference between the
fixed behaviour and the bug: the old code rebuilt the string from the submission ids, so a run with
extra flags wrote a command that was not the one that produced the file.
"""
import sys
from pathlib import Path

from tools.submission_episode_snapshot import ROOT, recorded_command


def test_every_argument_appears_in_the_recorded_command():
    argv = [str(ROOT / "tools" / "submission_episode_snapshot.py"),
            "--identity", "replay_catalog/references/operator-identity.json",
            "--out", ".research/whatever/snapshot.json",
            "--submission-id", "56575557", "--submission-id", "56506987"]
    command = recorded_command(argv)
    for argument in argv[1:]:
        assert argument in command, (argument, command)
    assert command.startswith("python tools/submission_episode_snapshot.py"), command


def test_a_script_outside_the_repository_is_still_named():
    command = recorded_command([str(Path(sys.executable).parent / "elsewhere.py"), "--out", "x.json"])
    assert command.split()[0] == "python"
    assert "--out x.json" in command
    assert "elsewhere.py" in command
