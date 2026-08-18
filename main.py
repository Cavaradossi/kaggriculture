"""Kaggle submission entry point.

CRITICAL -- do not reorder the bindings in this file.

``kaggle_environments.agent.get_last_callable`` selects the submitted agent as::

    return [v for v in env.values() if callable(v)][-1]

i.e. the LAST callable bound in this module's globals, *by name, not by intent*.
It then truncates the call arguments to that callable's ``co_argcount``::

    args = args[: agent.__code__.co_argcount]

An earlier revision of this file bound ``agent`` first and ``print_build_id``
second. Kaggle therefore selected ``print_build_id`` (co_argcount 0), called it
with zero arguments once per turn, and received ``None`` -- an invalid action,
which the engine silently replaces with the default PASS. The agent no-opped for
all 720 turns of every episode and finished on exactly the 3000 starting money,
with no traceback anywhere, because nothing ever raised.

Therefore: ``agent`` MUST be the final callable bound at module scope, and it
MUST accept exactly two positional parameters. ``tools/package.py`` enforces
both properties at build time -- see the SUB-001 check there.
"""

from src.agent.build_id import print_build_id
from src.agent.policy import agent as _agent_impl

# Submission always binds L1. Do not read env here: Kaggle injects variables,
# and a silent L0 swap would be another SUB-001-class no-op. Load
# ``src.agent.l0_starter.agent`` directly in local tests.

print_build_id()  # BLUEPRINT §8: step0 first-line BUILD_ID echo


# Keep this definition LAST. See the module docstring.
def agent(observation, configuration):
    return _agent_impl(observation, configuration)
