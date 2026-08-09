"""T6 / E2E-006: multi-seed coverage of the town-shop unlock space.

WHY THERE IS NO PINNED seed->shop TABLE
---------------------------------------
The obvious fixture -- a hardcoded {shop: seed} map probed once -- is WRONG for
this env, and the first version of this file shipped exactly that bug. In
kaggle-environments 1.32.4, `_end_of_day` builds ONE rng per day::

    rng = random.Random((seed * 1_000_003) ^ day)
    for player_id, farm in enumerate(obs0.farms):
        ...
        _spawn_weeds(farm, board_size, weed_chance, rng)   # <-- consumes rng
    ...
    choice = rng.choice(sorted(remaining))                 # <-- shop unlock

and `_spawn_weeds` draws once per EMPTY unlocked tile::

    if farm["tiles"][y][x] is None and rng.random() < weed_chance:

`and` short-circuits, so the number of draws equals the number of empty tiles --
which is a function of how much the agents have planted/built. The shop unlock
therefore reads a different point of the stream for different agents. Probed
with ["pass","pass"], seed 0 yields YARN_STORE; probed with our agent it yields
ICE_CREAM_SHOP. A table pinned against one agent is void for the other, and
would go stale on every strategy change.

So the mapping is DISCOVERED at run time with the real agent and only its
*coverage* is asserted. That keeps the actual E2E-006 claim -- "the agent handles
every possible first shop, not just the one seed 0 happens to draw" -- while
staying immune to strategy churn.
"""
import ast
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from main import agent  # noqa: E402
from src.agent.constants import SHOPS  # noqa: E402
from src.agent.contracts import RunMode, set_run_mode  # noqa: E402

# Day 3 is the first unlock (townShopUnlockInterval=3, 24 turns/day), so 80 turns
# is the cheapest episode that reveals a first shop; 120 additionally exercises a
# couple of days of the observation-driven branch without paying for 720.
SCAN_STEPS = 80
SURVIVAL_STEPS = 120
# Empirically all 8 shops appear within seeds 0..30 for the current agent. The cap
# is slack, not a prediction: if a strategy change reshuffles the draw, the scan
# widens on its own and only fails if 8 shops really cannot be produced.
SCAN_SEED_CAP = 48

_SCAN_CACHE = None


def _run(seed, steps):
    set_run_mode(RunMode.LOCAL_DEV)
    env = make("kaggriculture", configuration={"seed": seed, "episodeSteps": steps})
    env.run([agent, "pass"])
    return env, env.steps[-1][0]["observation"]


def _first_shop(obs):
    shops = obs["town"]["unlocked_shops"]
    return shops[0] if shops else None


def _scan():
    """seed -> first shop, for the real agent. Stops as soon as all 8 are covered."""
    global _SCAN_CACHE
    if _SCAN_CACHE is None:
        found = {}
        for seed in range(SCAN_SEED_CAP):
            _, obs = _run(seed, SCAN_STEPS)
            found.setdefault(_first_shop(obs), seed)
            if set(found) >= set(SHOPS):
                break
        _SCAN_CACHE = found
    return _SCAN_CACHE


def test_e2e006_seed_scan_covers_every_first_shop():
    """Guards the fixture: without full coverage the survival claim below is
    only a claim about whichever shops happened to show up."""
    found = _scan()
    missing = set(SHOPS) - set(found)
    assert not missing, (
        "scanned seeds 0..%d with the real agent and never saw %s as a first shop; "
        "widen SCAN_SEED_CAP or investigate the unlock draw"
        % (SCAN_SEED_CAP - 1, sorted(missing)))


@pytest.mark.parametrize("shop", sorted(SHOPS))
def test_e2e006_agent_survives_every_first_shop(shop):
    seed = _scan().get(shop)
    assert seed is not None, "no seed found for %s (see the coverage test)" % shop
    env, obs = _run(seed, SURVIVAL_STEPS)
    assert [s.status for s in env.state] == ["DONE", "DONE"], (shop, seed)
    # The second unlock lands on day 6 (turn 144) > SURVIVAL_STEPS, so the longer
    # episode must still report the same first shop the scan saw at 80 turns.
    assert _first_shop(obs) == shop, (shop, seed, obs["town"]["unlocked_shops"])


def test_e2e006_full_episode_on_a_non_default_seed():
    """E2E-001 pins seed 0. Run a full episode on a different seed so the
    profitable path is not a seed-0 artefact."""
    seed = sorted(_scan().values())[-1]
    env, _ = _run(seed, 720)
    assert [s.status for s in env.state] == ["DONE", "DONE"]
    reward = env.state[0].reward
    assert reward > 3500, "not profitable on seed %d (reward=%s)" % (seed, reward)


def test_e2e006_same_seed_is_reproducible():
    a, _ = _run(4, SURVIVAL_STEPS)
    b, _ = _run(4, SURVIVAL_STEPS)
    assert a.state[0].reward == b.state[0].reward


# ----------------------------------------------------------- hidden-seed checks

# `configuration` is the only channel the episode seed could arrive on, and
# `env.info` is where the env parks the real value. Matching a bare "seed" key
# everywhere is NOT equivalent: CROPS[crop]["seed"] is a crop's SEED PRICE
# (kaggriculture.py:12-16), and flagging it made an earlier version of this test
# report six offenders in correct code.
_SEED_BEARING_ROOTS = {"configuration", "config", "cfg", "conf", "env", "info"}


def _root_name(node):
    """Left-most Name of an attribute/subscript chain: CROPS[c]['seed'] -> CROPS."""
    while isinstance(node, (ast.Subscript, ast.Attribute)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _seed_reads(tree, rel):
    hits = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Constant) \
                and node.slice.value == "seed" \
                and _root_name(node.value) in _SEED_BEARING_ROOTS:
            hits.append("%s:%d subscript" % (rel, node.lineno))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "get" and node.args \
                and isinstance(node.args[0], ast.Constant) \
                and node.args[0].value == "seed" \
                and _root_name(node.func.value) in _SEED_BEARING_ROOTS:
            hits.append("%s:%d .get" % (rel, node.lineno))
    return hits


def _agent_sources():
    for cur, dirs, files in os.walk(os.path.join(ROOT, "src", "agent")):
        dirs[:] = [d for d in dirs if d != "__pycache__"]
        for fn in sorted(files):
            if fn.endswith(".py"):
                path = os.path.join(cur, fn)
                with open(path) as f:
                    yield os.path.relpath(path, ROOT), ast.parse(f.read(), filename=path)


def test_e2e006_agent_never_reads_the_hidden_seed():
    offenders = []
    for rel, tree in _agent_sources():
        offenders.extend(_seed_reads(tree, rel))
    assert offenders == [], "agent reads the hidden episode seed: %s" % offenders


@pytest.mark.parametrize("snippet,expected", [
    ('x = configuration["seed"]', 1),
    ('x = cfg.get("seed", 0)', 1),
    ('x = env.info["seed"]', 1),
    ('x = CROPS[crop]["seed"]', 0),          # crop seed PRICE -- must not fire
    ('x = private["seeds"].get("CARROT")', 0),
])
def test_e2e006_seed_scan_fires_on_reads_and_not_on_crop_prices(snippet, expected):
    """Mutation guard: narrowing the pattern above must not have disarmed it."""
    assert len(_seed_reads(ast.parse(snippet), "t.py")) == expected


def test_e2e006_the_env_never_hands_the_agent_a_seed():
    """Behavioural counterpart to the source scan.

    Note the exact scrubbing semantics, which are easy to get wrong:
    `resolve_episode_seed` does NOT delete the key, it assigns None
    (kaggle_environments/utils.py:227-230). So `"seed" in configuration` stays
    True while the value is None -- which also means a defensive
    `configuration.get("seed", 0)` would return None, not 0, and any arithmetic
    on it would raise inside the 1s act timeout. Hence: assert the VALUE.
    """
    set_run_mode(RunMode.LOCAL_DEV)
    seen = []

    def spy(observation, configuration):
        seen.append(dict(configuration).get("seed", "ABSENT"))
        return agent(observation, configuration)

    env = make("kaggriculture", configuration={"seed": 11, "episodeSteps": 60})
    env.run([spy, "pass"])
    assert seen, "spy agent was never called"
    leaked = [v for v in seen if v not in (None, "ABSENT")]
    assert leaked == [], "configuration exposed the episode seed: %s" % sorted(set(leaked))
    assert env.info.get("seed") == 11, "env should retain the real seed for replay"


def test_e2e006_agent_does_not_import_random_without_seeding():
    """A bare `random` call would make replays non-reproducible and break the
    mirror tests' determinism assumption."""
    offenders = []
    for rel, tree in _agent_sources():
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any(
                    a.name.split(".")[0] == "random" for a in node.names):
                offenders.append(rel)
            if isinstance(node, ast.ImportFrom) and (
                    node.module or "").split(".")[0] == "random":
                offenders.append(rel)
    assert offenders == [], "non-deterministic randomness in the agent: %s" % offenders
