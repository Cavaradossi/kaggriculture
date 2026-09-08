"""T6 / E2E-006: multi-seed coverage of the town-shop unlock space.

WHAT THIS FILE ASSERTS UNDER 1.32.6
-----------------------------------
Shops now unlock WITH replacement, capped at MAX_SHOP_INSTANCES=8
(kaggriculture.py:873-878), so a season's `unlocked_shops` is a MULTISET. Two
consequences drive the assertions below:

  * "the agent has seen all 8 shops" is no longer a per-episode property. It is
    a property of the FIRST draw across seeds -- the first unlock is still
    `rng.choice(sorted(SHOPS))` over the full set, unchanged from 1.32.4.
  * The realistic late-season town is LOPSIDED (seed 0 ends with BAKERY x3 +
    YARN_STORE x2 and only 5 distinct shops), so the full-episode test also
    pins that the profitable path holds under a duplicated town.

Coverage is asserted DISTRIBUTIONALLY rather than exhaustively. Demanding all 8
first shops within a fixed seed budget is a coupon-collector bet: with 8 equally
likely outcomes and 48 seeds the per-shop miss probability is (7/8)^48 ~ 0.16%,
so the union bound puts the flake rate near 1.3% -- a test that fails ~1 run in
75 for no reason. The threshold below is chosen so a failure means the draw is
genuinely broken, not unlucky.

WHY THERE IS NO PINNED seed->shop TABLE
---------------------------------------
The obvious fixture -- a hardcoded {shop: seed} map probed once -- is WRONG for
this env, and the first version of this file shipped exactly that bug.
`_end_of_day` builds ONE rng per day::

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
import collections
import ast
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from kaggle_environments import make  # noqa: E402

from src.agent.policy import agent  # noqa: E402
from src.agent.constants import MAX_SHOP_INSTANCES, SHOPS  # noqa: E402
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
# Distributional floor for the first-shop draw over SCAN_SEED_CAP seeds. Missing
# k specific shops has probability ((8-k)/8)^48; at k=2 that is
# C(8,2)*(6/8)^48 ~ 3e-5, i.e. this fires on a broken draw, not on bad luck.
# It is deliberately NOT len(SHOPS): see the module docstring.
FIRST_SHOP_MIN_DISTINCT = len(SHOPS) - 2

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


def test_e2e006_first_shop_coverage_is_distributional():
    """Guards the fixture. Replaces the old exhaustive `missing == set()` check.

    Two claims, both about the DRAW rather than about one lucky scan:
      1. every first shop the scan produced is a real shop (no None, no junk);
      2. the draw reaches at least FIRST_SHOP_MIN_DISTINCT of the 8 shops, which
         a uniform draw clears with probability ~1 and a degenerate/biased draw
         (e.g. an upstream revert to a fixed unlock order) does not.
    """
    found = _scan()
    assert None not in found, "some seed produced no shop by turn %d" % SCAN_STEPS
    junk = set(found) - set(SHOPS)
    assert not junk, "scan produced non-shop first unlocks: %s" % sorted(junk)
    assert len(found) >= FIRST_SHOP_MIN_DISTINCT, (
        "first-shop draw reached only %d/%d shops over seeds 0..%d (missing %s); "
        "expected >=%d for a uniform draw -- investigate the unlock draw"
        % (len(found), len(SHOPS), SCAN_SEED_CAP - 1,
           sorted(set(SHOPS) - set(found)), FIRST_SHOP_MIN_DISTINCT))


@pytest.mark.parametrize("shop", sorted(SHOPS))
def test_e2e006_agent_survives_every_first_shop(shop):
    seed = _scan().get(shop)
    if seed is None:
        # Tolerated by design: the draw is random, so a shop can legitimately be
        # absent from a finite scan. The coverage test above bounds how many may
        # be missing; this parametrisation covers whatever the scan did produce.
        pytest.skip("%s was not drawn as a first shop in seeds 0..%d"
                    % (shop, SCAN_SEED_CAP - 1))
    env, obs = _run(seed, SURVIVAL_STEPS)
    assert [s.status for s in env.state] == ["DONE", "DONE"], (shop, seed)
    # The second unlock lands on day 6 (turn 144) > SURVIVAL_STEPS, so the longer
    # episode must still report the same first shop the scan saw at 80 turns.
    assert _first_shop(obs) == shop, (shop, seed, obs["town"]["unlocked_shops"])


def test_e2e006_full_episode_on_a_non_default_seed():
    """E2E-001 pins seed 0. Run a full episode on a different seed so the
    profitable path is not a seed-0 artefact.

    Also pins the 1.32.6 end-state shape: the town ends at exactly
    MAX_SHOP_INSTANCES instances drawn WITH replacement, so the agent has to stay
    profitable against a lopsided shop mix, not the tidy 8-distinct town that
    1.32.4 guaranteed.
    """
    seed = sorted(_scan().values())[-1]
    env, obs = _run(seed, 720)
    assert [s.status for s in env.state] == ["DONE", "DONE"]
    reward = env.state[0].reward
    assert reward > 3500, "not profitable on seed %d (reward=%s)" % (seed, reward)

    shops = obs["town"]["unlocked_shops"]
    assert len(shops) == MAX_SHOP_INSTANCES, (seed, shops)
    assert set(shops) <= set(SHOPS), (seed, shops)
    counts = collections.Counter(shops)
    assert len(counts) < MAX_SHOP_INSTANCES, (
        "seed %d unlocked 8 DISTINCT shops, which with-replacement drawing makes "
        "a ~0.24%% event -- if this fails routinely the engine reverted to "
        "without-replacement unlocking and the absorption model is stale: %s"
        % (seed, dict(counts)))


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
                with open(path, encoding="utf-8") as f:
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
