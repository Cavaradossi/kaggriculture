import pytest


@pytest.fixture(autouse=True)
def isolate_agent_global_state():
    """Keep mutable runtime caches from coupling otherwise independent tests."""
    from src.agent import budget, policy, strategy
    from src.agent.contracts import RunMode, set_run_mode
    import src.agent.planner_day as planner
    from src.agent.lib.prices import reset_path_cache

    set_run_mode(RunMode.ONLINE)
    budget.reset_cache()
    strategy.reset_cache()
    policy.reset_sessions()
    policy._PROFILE = None
    planner._WINNER_CACHE = None
    planner._DAILY_PRICE_HISTORY = {}
    planner._LAST_PRICE_SAMPLE_DAY = None
    reset_path_cache()
    yield
    set_run_mode(RunMode.ONLINE)
    budget.reset_cache()
    strategy.reset_cache()
    policy.reset_sessions()
    policy._PROFILE = None
    planner._WINNER_CACHE = None
    planner._DAILY_PRICE_HISTORY = {}
    planner._LAST_PRICE_SAMPLE_DAY = None
    reset_path_cache()
